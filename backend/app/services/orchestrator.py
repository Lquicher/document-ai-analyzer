from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from app.schemas import AnalyzeResponse, LLMDocumentInterpretation, StatusLiteral, ToolTraceEntry
from app.services.openai_document_interpreter import (
    OpenAIInterpreterError,
    interpret_document_with_local_rules,
    interpret_document_with_openai,
)
from app.tools.extract_document_content import SUPPORTED_EXTENSIONS, extract_document_content
from app.tools.generate_clarifying_questions import generate_clarifying_questions
from app.tools.validate_document_fields import validate_document_fields


def analyze_document(
    file_name: str,
    file_bytes: bytes,
    max_file_size_mb: int = 10,
    max_text_chars: int = 30000,
    enable_ocr: bool = True,
) -> AnalyzeResponse:
    """
    Explicit agentic workflow:
    1) validate file
    2) extract content
    3) interpret content with OpenAI (or local fallback)
    4) validate fields
    5) decide final status
    6) generate clarifying questions when needed
    7) validate final output with Pydantic
    """
    warnings: list[str] = []
    tool_trace: list[ToolTraceEntry] = []

    try:
        # 1) Validate file constraints early.
        extension = Path(file_name).suffix.lower()
        file_size_mb = len(file_bytes) / (1024 * 1024)
        if extension not in SUPPORTED_EXTENSIONS:
            tool_trace.append(
                ToolTraceEntry(
                    tool="validate_file",
                    reason=f"Unsupported extension {extension or '[none]'}.",
                    success=False,
                )
            )
            return _error_response(
                summary="Unsupported file type. Upload a PDF or image.",
                warnings=warnings,
                tool_trace=tool_trace,
            )

        if file_size_mb > max_file_size_mb:
            tool_trace.append(
                ToolTraceEntry(
                    tool="validate_file",
                    reason=f"File exceeds max size ({max_file_size_mb} MB).",
                    success=False,
                )
            )
            return _error_response(
                summary="File is too large for processing.",
                warnings=warnings,
                tool_trace=tool_trace,
            )

        tool_trace.append(
            ToolTraceEntry(
                tool="validate_file",
                reason="File extension and size are valid.",
                success=True,
            )
        )

        # 2) Tool: extract_document_content
        base_text, content_description, extraction_warnings, extraction_success = extract_document_content(
            file_name=file_name,
            file_bytes=file_bytes,
            enable_ocr=enable_ocr,
        )
        warnings.extend(extraction_warnings)
        tool_trace.append(
            ToolTraceEntry(
                tool="extract_document_content",
                reason=content_description,
                success=extraction_success,
            )
        )

        if len(base_text) > max_text_chars:
            base_text = base_text[:max_text_chars]
            warnings.append(f"Extracted text was truncated to {max_text_chars} characters.")

        if not extraction_success or not base_text.strip():
            tool_trace.append(
                ToolTraceEntry(
                    tool="decide_final_status",
                    reason="No readable content available after extraction.",
                    success=False,
                )
            )
            return _error_response(
                summary="Could not extract readable content from the document.",
                warnings=warnings,
                tool_trace=tool_trace,
            )

        # 3) Tool: OpenAI interpreter service (server-side only).
        llm_result = _default_llm_result()
        openai_error: str | None = None
        try:
            llm_result = interpret_document_with_openai(base_text=base_text, content_description=content_description)
            tool_trace.append(
                ToolTraceEntry(
                    tool="openai_document_interpreter",
                    reason="OpenAI interpreted classification, summary, and extracted fields.",
                    success=True,
                )
            )
        except OpenAIInterpreterError as exc:
            openai_error = str(exc)
            warnings.append(openai_error)
            tool_trace.append(
                ToolTraceEntry(
                    tool="openai_document_interpreter",
                    reason="OpenAI interpretation failed.",
                    success=False,
                )
            )

            if _allow_openai_fallback():
                llm_result = interpret_document_with_local_rules(base_text=base_text)
                tool_trace.append(
                    ToolTraceEntry(
                        tool="local_document_interpreter",
                        reason="Local fallback interpreter used after OpenAI failure.",
                        success=True,
                    )
                )
            else:
                return _error_response(
                    summary="OpenAI interpretation failed and fallback is disabled.",
                    warnings=warnings,
                    tool_trace=tool_trace,
                )

        warnings.extend(llm_result.warnings)

        # 4) Tool: validate_document_fields
        validation_result = validate_document_fields(llm_result.document_type, llm_result.extracted_data)
        warnings.extend(validation_result["warnings"])
        tool_trace.append(
            ToolTraceEntry(
                tool="validate_document_fields",
                reason=(
                    "Validation completed: "
                    f"missing={len(validation_result['missing_fields'])}, "
                    f"empty={len(validation_result['empty_fields'])}, "
                    f"ambiguous={len(validation_result['ambiguous_fields'])}, "
                    f"issues={len(validation_result['consistency_issues'])}."
                ),
                success=validation_result["is_complete"],
            )
        )

        # 5) Helper: decide status from extraction + interpretation + validation.
        status = decide_final_status(
            extraction_success=extraction_success,
            llm_result=llm_result,
            validation_result=validation_result,
        )
        tool_trace.append(
            ToolTraceEntry(
                tool="decide_final_status",
                reason="Status decided from extraction, interpretation, and validation.",
                success=status == "success",
            )
        )

        needs_clarification = status == "needs_review"
        clarifying_questions: list[str] = []

        # 6) Tool: generate_clarifying_questions when review is required.
        if needs_clarification:
            missing_fields = _unique(
                [
                    *validation_result["missing_fields"],
                    *validation_result["empty_fields"],
                ]
            )
            ambiguous_fields = _unique(
                [
                    *validation_result["ambiguous_fields"],
                    *(["document_type"] if llm_result.document_type == "unknown" else []),
                ]
            )

            generated_questions = generate_clarifying_questions(
                document_type=llm_result.document_type,
                missing_fields=missing_fields,
                ambiguous_fields=ambiguous_fields,
                consistency_issues=validation_result["consistency_issues"],
                warnings=warnings,
            )

            clarifying_questions = _unique([*llm_result.clarifying_questions, *generated_questions])
            if len(clarifying_questions) < 2:
                clarifying_questions = _ensure_min_two_questions(clarifying_questions)

            tool_trace.append(
                ToolTraceEntry(
                    tool="generate_clarifying_questions",
                    reason="Generated follow-up questions for review case.",
                    success=len(clarifying_questions) >= 2,
                )
            )

        payload: dict[str, Any] = {
            "status": status,
            "document_type": llm_result.document_type,
            "summary": _build_summary(status, llm_result, validation_result, openai_error),
            "extracted_data": llm_result.extracted_data,
            "warnings": _unique(warnings),
            "needs_clarification": needs_clarification,
            "clarifying_questions": clarifying_questions if needs_clarification else [],
            "tool_trace": tool_trace,
        }

        # 7) Final structured-output validation with Pydantic.
        try:
            response = AnalyzeResponse.model_validate(payload)
            response.tool_trace = [
                *response.tool_trace,
                ToolTraceEntry(
                    tool="pydantic_final_validation",
                    reason="Final response validated against AnalyzeResponse schema.",
                    success=True,
                ),
            ]
            return response
        except ValidationError as exc:
            warnings.append(f"Final response validation failed: {exc}")
            tool_trace.append(
                ToolTraceEntry(
                    tool="pydantic_final_validation",
                    reason="Final response validation failed.",
                    success=False,
                )
            )
            return _error_response(
                summary="Final response validation failed.",
                warnings=warnings,
                tool_trace=tool_trace,
            )

    except Exception as exc:
        warnings.append(f"Unexpected error while processing file: {exc}")
        tool_trace.append(
            ToolTraceEntry(
                tool="orchestrator",
                reason="Unhandled exception in orchestration.",
                success=False,
            )
        )
        return _error_response(
            summary="An unexpected server error occurred during analysis.",
            warnings=warnings,
            tool_trace=tool_trace,
        )


def decide_final_status(
    extraction_success: bool,
    llm_result: LLMDocumentInterpretation,
    validation_result: dict[str, Any],
) -> StatusLiteral:
    if not extraction_success:
        return "error"
    if llm_result.document_type == "unknown":
        return "needs_review"
    if llm_result.needs_clarification:
        return "needs_review"
    if not validation_result.get("is_complete", False):
        return "needs_review"
    return "success"


def _build_summary(
    status: StatusLiteral,
    llm_result: LLMDocumentInterpretation,
    validation_result: dict[str, Any],
    openai_error: str | None,
) -> str:
    if status == "error":
        return "Document analysis failed due to controlled processing errors."

    if status == "needs_review":
        missing = [
            *validation_result.get("missing_fields", []),
            *validation_result.get("empty_fields", []),
            *validation_result.get("ambiguous_fields", []),
        ]
        if missing:
            return (
                f"Document classified as {llm_result.document_type}, but important fields are incomplete: "
                + ", ".join(_unique(missing))
                + "."
            )
        return llm_result.summary or f"Document classified as {llm_result.document_type} but requires manual review."

    if openai_error:
        return llm_result.summary or "Document processed successfully using local fallback interpretation."
    return llm_result.summary or f"Document classified as {llm_result.document_type} and processed successfully."


def _error_response(summary: str, warnings: list[str], tool_trace: list[ToolTraceEntry]) -> AnalyzeResponse:
    return AnalyzeResponse(
        status="error",
        document_type="unknown",
        summary=summary,
        extracted_data={},
        warnings=_unique(warnings),
        needs_clarification=False,
        clarifying_questions=[],
        tool_trace=tool_trace,
    )


def _default_llm_result() -> LLMDocumentInterpretation:
    return LLMDocumentInterpretation(
        document_type="unknown",
        summary="LLM interpretation was not executed.",
        extracted_data={},
        warnings=[],
        needs_clarification=False,
        clarifying_questions=[],
    )


def _unique(values: list[str]) -> list[str]:
    seen: set[str] = set()
    output: list[str] = []
    for value in values:
        if value not in seen:
            output.append(value)
            seen.add(value)
    return output


def _ensure_min_two_questions(questions: list[str]) -> list[str]:
    output = _unique(questions)
    fallback_questions = [
        "Can you provide the missing document details manually?",
        "Can you upload a clearer or complete version of the document?",
    ]
    for question in fallback_questions:
        if len(output) >= 2:
            break
        if question not in output:
            output.append(question)
    return output


def _allow_openai_fallback() -> bool:
    value = os.getenv("ALLOW_OPENAI_FALLBACK", "true").strip().lower()
    return value in {"1", "true", "yes", "on"}

