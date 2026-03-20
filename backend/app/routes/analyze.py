import os

from fastapi import APIRouter, File, UploadFile

from app.schemas import AnalyzeResponse, ToolTraceEntry
from app.services.orchestrator import analyze_document

router = APIRouter()


@router.post("/analyze", response_model=AnalyzeResponse)
async def analyze(file: UploadFile = File(...)) -> AnalyzeResponse:
    if not file.filename:
        return AnalyzeResponse(
            status="error",
            document_type="unknown",
            summary="No file name was provided.",
            extracted_data={},
            warnings=["Upload payload is missing file name."],
            needs_clarification=False,
            clarifying_questions=[],
            tool_trace=[
                ToolTraceEntry(
                    tool="validate_file",
                    reason="Upload request had no file name.",
                    success=False,
                )
            ],
        )

    try:
        file_bytes = await file.read()
        return analyze_document(
            file_name=file.filename,
            file_bytes=file_bytes,
            max_file_size_mb=_env_int("MAX_FILE_SIZE_MB", 10),
            max_text_chars=_env_int("MAX_TEXT_CHARS", 30000),
            enable_ocr=_env_bool("ENABLE_OCR", True),
        )
    except Exception as exc:
        return AnalyzeResponse(
            status="error",
            document_type="unknown",
            summary="Failed to read the uploaded file.",
            extracted_data={},
            warnings=[str(exc)],
            needs_clarification=False,
            clarifying_questions=[],
            tool_trace=[
                ToolTraceEntry(
                    tool="analyze_route",
                    reason="Unexpected error while reading upload payload.",
                    success=False,
                )
            ],
        )


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}
