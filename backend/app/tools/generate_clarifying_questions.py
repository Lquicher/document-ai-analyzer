def generate_clarifying_questions(
    document_type: str,
    missing_fields: list[str],
    ambiguous_fields: list[str] | None = None,
    consistency_issues: list[str] | None = None,
    warnings: list[str] | None = None,
) -> list[str]:
    """
    Tool 3:
    Generate user clarification questions when data is incomplete.
    """
    by_field = {
        "title": "What is the exact title shown in the document?",
        "authors": "Who are the authors listed in the document?",
        "institution": "Which institution issued this document?",
        "document_date": "What is the official date shown in the document?",
        "patient_name": "What is the patient name written in the document?",
        "provider": "Who is the provider or doctor listed in the document?",
        "subject": "What is the subject stated in this support document?",
        "requester": "Who submitted the support request?",
        "result_date": "What is the result date in the report?",
        "test_name": "What is the test name shown in the report?",
        "readable_content": "Can you upload a clearer file so the text can be read?",
        "academic_document_evidence": "Can you confirm this is an academic document and share the key academic identifiers?",
    }

    ambiguous_fields = ambiguous_fields or []
    consistency_issues = consistency_issues or []
    warnings = warnings or []

    questions: list[str] = []
    for field in missing_fields + ambiguous_fields:
        question = by_field.get(field, f"Can you provide the value for '{field}'?")
        if question not in questions:
            questions.append(question)

    if consistency_issues:
        consistency_question = "Can you confirm which extracted values are the authoritative ones?"
        if consistency_question not in questions:
            questions.append(consistency_question)

    if warnings:
        warning_question = "Can you confirm whether the extracted values are correct?"
        if warning_question not in questions:
            questions.append(warning_question)

    context_fallback = {
        "academic_document": "Is this document a transcript, report, syllabus, or another academic file?",
        "support_document": "Which department should process this support request?",
        "medical_document": "Is this document associated with a diagnosis or treatment?",
        "lab_result": "Does the report include reference ranges for the tests?",
    }.get(document_type, "Can you provide additional context to review this document?")

    if context_fallback not in questions:
        questions.append(context_fallback)

    # Requirement: if needs_clarification=true, we must return at least 2 questions.
    while len(questions) < 2:
        fallback = "Can you share a better quality version of the file?"
        if fallback not in questions:
            questions.append(fallback)
        else:
            questions.append("Do you want to provide the missing data manually?")

    return questions[:5]
