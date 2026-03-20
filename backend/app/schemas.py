from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

StatusLiteral = Literal["success", "needs_review", "error"]
DocumentTypeLiteral = Literal[
    "lab_result",
    "academic_document",
    "medical_document",
    "support_document",
    "other",
    "unknown",
]


class ToolTraceEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool: str
    reason: str
    success: bool


class AnalyzeResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: StatusLiteral
    document_type: DocumentTypeLiteral
    summary: str
    extracted_data: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    needs_clarification: bool = False
    clarifying_questions: list[str] = Field(default_factory=list)
    tool_trace: list[ToolTraceEntry] = Field(default_factory=list)


class LLMDocumentInterpretation(BaseModel):
    """
    Structured output expected from the LLM service.
    This is compatible with the final contract fields (except status/tool_trace).
    """

    model_config = ConfigDict(extra="forbid")

    document_type: DocumentTypeLiteral
    summary: str
    extracted_data: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    needs_clarification: bool = False
    clarifying_questions: list[str] = Field(default_factory=list)


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    service: str
