import asyncio
from uuid import uuid4

from fastapi import FastAPI, HTTPException, status

from .crew import run_ticket_triage
from .models import CrewRunResponse, TriageJobResponse, TriageJobStatus


app = FastAPI(title="CrewAI POC", version="0.1.0")
triage_jobs: dict[str, TriageJobStatus] = {}


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post(
    "/tickets/{ticket_id}/triage",
    response_model=TriageJobResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def triage_ticket(ticket_id: str) -> TriageJobResponse:
    job_id = str(uuid4())
    triage_jobs[job_id] = TriageJobStatus(
        job_id=job_id,
        ticket_id=ticket_id,
        status="processing",
    )
    asyncio.create_task(_process_triage_job(job_id, ticket_id))

    return TriageJobResponse(
        job_id=job_id,
        ticket_id=ticket_id,
        status="processing",
        detail="Triage started in the background.",
    )


@app.get("/triage-jobs/{job_id}", response_model=TriageJobStatus)
async def get_triage_job(job_id: str) -> TriageJobStatus:
    job = triage_jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Triage job not found.")
    return job


async def _process_triage_job(job_id: str, ticket_id: str) -> None:
    try:
        result = await asyncio.to_thread(run_ticket_triage, ticket_id)
        triage_jobs[job_id] = TriageJobStatus(
            job_id=job_id,
            ticket_id=ticket_id,
            status="completed",
            result=CrewRunResponse(
                ticket_id=ticket_id,
                **result.model_dump()
            ).to_dict(),
        )
    except Exception as exc:
        triage_jobs[job_id] = TriageJobStatus(
            job_id=job_id,
            ticket_id=ticket_id,
            status="failed",
            error=str(exc),
        )


def main() -> None:
    import uvicorn

    uvicorn.run("src.main:app", host="0.0.0.0", port=8080, reload=True)
