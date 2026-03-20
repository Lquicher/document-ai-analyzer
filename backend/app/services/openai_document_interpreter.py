import json
import os
import re

from openai import OpenAI
from pydantic import ValidationError

from app.schemas import LLMDocumentInterpretation


class OpenAIInterpreterError(Exception):
    """Controlled error for OpenAI interpretation failures."""


def interpret_document_with_openai(base_text: str, content_description: str) -> LLMDocumentInterpretation:
    """
    Calls OpenAI server-side and requests structured interpretation:
    - document_type
    - summary
    - extracted_data
    - warnings
    - needs_clarification
    - clarifying_questions
    """
    api_key = (os.getenv("OPENAI_API_KEY") or "").strip()
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

    if not api_key or _looks_like_placeholder_key(api_key):
        raise OpenAIInterpreterError("OPENAI_API_KEY is not configured on the server.")
    if not base_text.strip():
        raise OpenAIInterpreterError("There is no extracted text to interpret.")

    timeout_seconds = _read_timeout_seconds("OPENAI_TIMEOUT_SECONDS", 20.0)
    client = OpenAI(api_key=api_key, timeout=timeout_seconds, max_retries=1)

    system_prompt = (
        "You are a strict document analysis assistant. "
        "Do not invent values that are not explicitly present in the document text. "
        "If a value is missing or ambiguous, leave it out of extracted_data and set needs_clarification=true. "
        "Classify document_type using only these values: "
        "lab_result, academic_document, medical_document, support_document, other, unknown. "
        "Return ONLY valid JSON."
    )

    user_prompt = (
        "Analyze the following document content.\n"
        f"Content description: {content_description}\n\n"
        "Document text:\n"
        f"{base_text}\n\n"
        "Output JSON schema:\n"
        "{\n"
        '  "document_type": "academic_document",\n'
        '  "summary": "string",\n'
        '  "extracted_data": {},\n'
        '  "warnings": [],\n'
        '  "needs_clarification": false,\n'
        '  "clarifying_questions": []\n'
        "}\n"
        "Keep warnings concise. If needs_clarification=true, include clear questions."
    )

    try:
        response = client.chat.completions.create(
            model=model,
            temperature=0,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
    except Exception as exc:
        raise OpenAIInterpreterError(f"OpenAI API request failed: {exc}") from exc

    raw_content = ""
    if response.choices and response.choices[0].message:
        raw_content = response.choices[0].message.content or ""

    payload = _parse_json_payload(raw_content)
    try:
        return LLMDocumentInterpretation.model_validate(payload)
    except ValidationError as exc:
        raise OpenAIInterpreterError(f"LLM structured output validation failed: {exc}") from exc


def interpret_document_with_local_rules(base_text: str) -> LLMDocumentInterpretation:
    """
    Fallback interpreter used when OpenAI is unavailable.
    It keeps extraction conservative and avoids inventing values.
    """
    text = base_text.strip()
    if not text:
        return LLMDocumentInterpretation(
            document_type="unknown",
            summary="No readable text was available for interpretation.",
            extracted_data={},
            warnings=["Local fallback could not interpret empty text."],
            needs_clarification=True,
            clarifying_questions=[
                "Can you upload a readable version of the document?",
                "Can you provide the key document fields manually?",
            ],
        )

    document_type = _classify_academic_or_unknown(text)
    extracted_data = _extract_basic_fields(text)
    missing_fields = _missing_academic_fields(extracted_data)
    needs_clarification = document_type == "unknown" or len(missing_fields) > 0

    clarifying_questions: list[str] = []
    if needs_clarification:
        field_prompts = {
            "title": "What is the exact document title?",
            "authors": "Who are the authors listed in the document?",
            "institution": "Which institution issued this document?",
            "document_date": "What is the official date shown in the document?",
        }
        for field in missing_fields:
            question = field_prompts.get(field, f"Can you provide '{field}'?")
            if question not in clarifying_questions:
                clarifying_questions.append(question)
        if document_type == "unknown":
            clarifying_questions.append("Can you confirm if this is an academic document?")
        while len(clarifying_questions) < 2:
            fallback = "Can you provide more context to validate this document?"
            if fallback not in clarifying_questions:
                clarifying_questions.append(fallback)
            else:
                clarifying_questions.append("Can you upload a higher-quality file?")

    summary = (
        "Local fallback interpretation completed with conservative extraction."
        if not needs_clarification
        else "Local fallback interpretation detected missing or ambiguous information."
    )
    warnings = ["Used local fallback interpreter because OpenAI was unavailable."]

    return LLMDocumentInterpretation(
        document_type=document_type,
        summary=summary,
        extracted_data=extracted_data,
        warnings=warnings,
        needs_clarification=needs_clarification,
        clarifying_questions=clarifying_questions[:5],
    )


def _parse_json_payload(raw_content: str) -> dict:
    raw_content = raw_content.strip()
    if not raw_content:
        raise OpenAIInterpreterError("LLM returned an empty response.")

    try:
        return json.loads(raw_content)
    except json.JSONDecodeError:
        # Fallback when model wraps JSON in extra text or markdown fences.
        candidate = _extract_first_json_object(raw_content)
        if not candidate:
            raise OpenAIInterpreterError("LLM response is not valid JSON.")
        try:
            return json.loads(candidate)
        except json.JSONDecodeError as exc:
            raise OpenAIInterpreterError(f"LLM JSON parsing failed: {exc}") from exc


def _extract_first_json_object(text: str) -> str | None:
    match = re.search(r"\{.*\}", text, flags=re.DOTALL)
    if match:
        return match.group(0)
    return None


def _classify_academic_or_unknown(text: str) -> str:
    text_lower = text.lower()
    keywords = [
        "title",
        "author",
        "authors",
        "student",
        "institution",
        "university",
        "course",
        "professor",
        "grade",
        "semester",
        "transcript",
        "syllabus",
        "facultad",
    ]
    score = sum(1 for keyword in keywords if keyword in text_lower)
    return "academic_document" if score >= 3 else "unknown"


def _extract_basic_fields(text: str) -> dict:
    data: dict = {}

    title = _extract_label_value(text, ["title", "titulo"])
    if title:
        data["title"] = title

    authors = _extract_label_value(text, ["authors", "author", "autor", "autores", "student"])
    if authors:
        data["authors"] = _split_people(authors)

    institution = _extract_label_value(text, ["institution", "university", "universidad", "facultad"])
    if institution:
        data["institution"] = institution

    date = _extract_label_value(text, ["date", "fecha", "document date"])
    if date:
        data["document_date"] = date

    return data


def _extract_label_value(text: str, labels: list[str]) -> str | None:
    labels_group = "|".join(re.escape(label) for label in labels)
    match = re.search(rf"(?:{labels_group})\s*[:\-]\s*(.+)", text, flags=re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return None


def _split_people(raw: str) -> list[str]:
    parts = re.split(r",|;| and | y ", raw, flags=re.IGNORECASE)
    return [part.strip() for part in parts if part.strip()]


def _missing_academic_fields(extracted_data: dict) -> list[str]:
    required = ["title", "authors", "institution", "document_date"]
    missing = []
    for field in required:
        value = extracted_data.get(field)
        if value is None:
            missing.append(field)
            continue
        if isinstance(value, str) and not value.strip():
            missing.append(field)
            continue
        if isinstance(value, list) and len(value) == 0:
            missing.append(field)
    return missing


def _read_timeout_seconds(env_name: str, default: float) -> float:
    raw = os.getenv(env_name)
    if raw is None:
        return default
    try:
        parsed = float(raw)
        if parsed <= 0:
            return default
        return parsed
    except ValueError:
        return default


def _looks_like_placeholder_key(api_key: str) -> bool:
    lowered = api_key.lower()
    placeholders = {
        "your_openai_api_key_here",
        "your_openai_key_here",
        "sk-your-key",
        "sk-xxxx",
        "sk-test",
    }
    return lowered in placeholders
