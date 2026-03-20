import re
from typing import Any

REQUIRED_FIELDS_BY_TYPE: dict[str, list[str]] = {
    "lab_result": ["patient_name", "test_name", "result_date"],
    "academic_document": ["title", "authors", "institution", "document_date"],
    "medical_document": ["patient_name", "provider", "document_date"],
    "support_document": ["subject", "requester", "document_date"],
    "other": [],
    "unknown": [],
}


AMBIGUOUS_TOKENS = {
    "unknown",
    "n/a",
    "na",
    "not provided",
    "not available",
    "undefined",
    "-",
    "--",
    "---",
    "?",
}

DATE_PATTERNS = [
    r"\b\d{4}-\d{2}-\d{2}\b",
    r"\b\d{2}/\d{2}/\d{4}\b",
    r"\b\d{2}-\d{2}-\d{4}\b",
]


def validate_document_fields(document_type: str, extracted_data: dict[str, Any]) -> dict[str, Any]:
    """
    Tool 2:
    Validates required fields and detects empty values, ambiguity, and consistency issues.
    """
    required_fields = REQUIRED_FIELDS_BY_TYPE.get(document_type, [])
    missing_fields: list[str] = []
    empty_fields: list[str] = []
    ambiguous_fields: list[str] = []
    consistency_issues: list[str] = []
    warnings: list[str] = []

    for field in required_fields:
        if field not in extracted_data:
            missing_fields.append(field)
            continue
        value = extracted_data.get(field)
        if _is_empty_value(value):
            empty_fields.append(field)
        elif _is_ambiguous_value(value):
            ambiguous_fields.append(field)

    # Consistency checks for dates and author structure.
    dates_found = extracted_data.get("dates_found")
    if isinstance(dates_found, list) and len(dates_found) > 1:
        consistency_issues.append("Multiple dates were extracted from the document.")

    document_date = extracted_data.get("document_date")
    if isinstance(document_date, str) and document_date.strip():
        if not any(re.search(pattern, document_date) for pattern in DATE_PATTERNS):
            consistency_issues.append("document_date does not match expected formats.")

    authors = extracted_data.get("authors")
    if authors is not None and not isinstance(authors, list):
        consistency_issues.append("authors should be a list of names.")

    if empty_fields:
        warnings.append("Some required fields were present but empty.")
    if ambiguous_fields:
        warnings.append("Some required fields contain ambiguous placeholders.")
    if consistency_issues:
        warnings.extend(consistency_issues)

    is_complete = not missing_fields and not empty_fields and not ambiguous_fields and not consistency_issues
    return {
        "is_complete": is_complete,
        "missing_fields": missing_fields,
        "empty_fields": empty_fields,
        "ambiguous_fields": ambiguous_fields,
        "consistency_issues": consistency_issues,
        "warnings": warnings,
    }


def _is_empty_value(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, list):
        return len(value) == 0
    return False


def _is_ambiguous_value(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in AMBIGUOUS_TOKENS
    if isinstance(value, list):
        lowered = [str(item).strip().lower() for item in value if str(item).strip()]
        return bool(lowered) and all(item in AMBIGUOUS_TOKENS for item in lowered)
    return False
