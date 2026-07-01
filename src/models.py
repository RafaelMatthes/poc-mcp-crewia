from typing import Any

from pydantic import BaseModel, Field


class TicketTriageResult(BaseModel):
    ticket: Any | dict[str, Any] | None = Field(default_factory=dict)
    created_response: str
    suggested_status: str
    review: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "ticket": self.ticket,
            "created_response": self.created_response,
            "suggested_status": self.suggested_status,
            "review": self.review,
        }


class CrewRunResponse(TicketTriageResult):
    ticket_id: str


class TriageJobResponse(BaseModel):
    job_id: str
    ticket_id: str
    status: str
    detail: str


class TriageJobStatus(BaseModel):
    job_id: str
    ticket_id: str
    status: str
    result: CrewRunResponse | dict | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "ticket_id": self.ticket_id,
            "status": self.status,
            "result": self.result.to_dict() if isinstance(self.result, CrewRunResponse) else self.result,
            "error": self.error,
        }
