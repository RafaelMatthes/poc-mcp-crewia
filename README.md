# CrewAI POC

FastAPI API with a CrewAI flow for ticket triage through MCP.

The flow receives a ticket ID, queries ticket data from the MCP server, drafts a Level 1 support response when the ticket is not closed, reviews that response, and suggests the next ticket status.

## Requirements

- Python 3.12
- uv
- MCP server available at `http://0.0.0.0:8000/mcp`, or another URL configured by environment variable
- LLM credentials/model configured for CrewAI, for example `OPENAI_API_KEY`

## Run

Install dependencies:

```bash
uv sync
```

Start the API:

```bash
uv run python3 src.main.py
```

The API starts at:

```text
http://127.0.0.1:8080
```

## Environment Variables

- `MCP_SERVER_URL`: MCP server URL. Default: `http://0.0.0.0:8000/mcp`.
- `MCP_TICKET_TOOL`: exact MCP tool name used to query tickets. Optional.
- `OPENAI_API_KEY`: key used by CrewAI's default LLM.

The MCP client tries common tool names such as `query_ticket`, `fetch_ticket`, and `get_ticket`. To avoid ambiguity, set `MCP_TICKET_TOOL` when you know the exact tool name.

## Health Check

```bash
curl http://127.0.0.1:8080/health
```

Response:

```json
{
  "status": "ok"
}
```

## Start Triage

The triage route starts processing in the background and immediately returns a `job_id`.

```bash
curl -X POST http://127.0.0.1:8080/tickets/123/triage
```

Expected response:

```json
{
  "job_id": "8040f95f-7c9c-4492-b49f-44e8d0b6542e",
  "ticket_id": "123",
  "status": "processing",
  "detail": "Triage started in the background."
}
```

## Check Result

Use the `job_id` returned by the `POST` request to check the triage status:

```bash
curl http://127.0.0.1:8080/triage-jobs/8040f95f-7c9c-4492-b49f-44e8d0b6542e
```

While processing:

```json
{
  "job_id": "8040f95f-7c9c-4492-b49f-44e8d0b6542e",
  "ticket_id": "123",
  "status": "processing",
  "result": null,
  "error": null
}
```

When completed:

```json
{
  "job_id": "8040f95f-7c9c-4492-b49f-44e8d0b6542e",
  "ticket_id": "123",
  "status": "completed",
  "result": {
    "ticket_id": "123",
    "ticket": {},
    "created_response": "message for the requester",
    "suggested_status": "waiting_for_information",
    "review": "reason for the recommendation"
  },
  "error": null
}
```

If the job fails:

```json
{
  "job_id": "8040f95f-7c9c-4492-b49f-44e8d0b6542e",
  "ticket_id": "123",
  "status": "failed",
  "result": null,
  "error": "error message"
}
```

## Notes

Jobs are stored in memory inside the FastAPI process. If the application restarts, pending and completed job results are lost.
