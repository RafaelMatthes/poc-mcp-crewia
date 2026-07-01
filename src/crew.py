import json
from typing import Any

from crewai import Agent, Crew, Process, Task

from .config import settings
from .mcp_client import TicketMCPClient
from .models import TicketTriageResult
from .tools import QueryTicketMCPTool


def run_ticket_triage(ticket_id: str) -> TicketTriageResult:
    tool = QueryTicketMCPTool(
        TicketMCPClient(
            server_url=settings.mcp_server_url,
            ticket_tool=settings.mcp_ticket_tool,
        )
    )

    ticket_consultant = Agent(
        role="MCP ticket consultant",
        goal="Retrieve the real ticket data and identify its current status.",
        backstory=(
            "You work with the ticketing system integration. Your responsibility is to use MCP "
            "to retrieve reliable data before any response is created for the requester."
        ),
        tools=[tool],
        verbose=True,
    )

    level_one_specialist = Agent(
        role="Level 1 support specialist",
        goal="Create a clear, polite, and actionable response for tickets that are still open.",
        backstory=(
            "You work in first-level support. When details are missing, you ask for precise "
            "information; when the issue allows it, you suggest simple diagnostic or resolution steps."
        ),
        verbose=True,
    )

    response_reviewer = Agent(
        role="Support response reviewer",
        goal="Evaluate whether the drafted response handles the next ticket step and suggest the correct status.",
        backstory=(
            "You review support responses before they are sent, ensuring clarity, safety, and the "
            "correct operational follow-up for the ticket."
        ),
        verbose=True,
    )

    ticket_lookup = Task(
        description=(
            "Query ticket ID {ticket_id} using the MCP tool. "
            "Return only JSON with all recovered ticket data."
        ),
        expected_output="JSON with the ticket data recovered through MCP.",
        agent=ticket_consultant,
    )

    support_response = Task(
        description=(
            "Based on the recovered ticket, check its status. "
            "If the status is closed, state that no new operational response will be created. "
            "If the status is not closed, create a Level 1 response for the requester, asking for "
            "missing information or suggesting possible initial solutions. "
            "Return only JSON with the keys ticket and created_response."
        ),
        expected_output="JSON with the keys ticket and created_response.",
        agent=level_one_specialist,
        context=[ticket_lookup],
    )

    final_review = Task(
        description=(
            "Review the Level 1 response and the ticket. Suggest the next ticket status. "
            "Use statuses such as closed, waiting_for_information, in_level_1_support, or escalate_to_level_2. "
            "Return only valid JSON with the keys ticket, created_response, suggested_status, and review."
        ),
        expected_output="Valid JSON with ticket, created_response, suggested_status, and review.",
        agent=response_reviewer,
        context=[ticket_lookup, support_response],
    )

    crew = Crew(
        agents=[ticket_consultant, level_one_specialist, response_reviewer],
        tasks=[ticket_lookup, support_response, final_review],
        process=Process.sequential,
        verbose=True,
    )

    output = crew.kickoff(inputs={"ticket_id": ticket_id})
    payload = _extract_json(output)
    return TicketTriageResult.model_validate(payload)


def _extract_json(output: Any) -> dict[str, Any]:
    if hasattr(output, "json_dict") and output.json_dict:
        return output.json_dict

    raw = getattr(output, "raw", output)
    if isinstance(raw, dict):
        return raw

    text = str(raw).strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text.removeprefix("json").strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError(f"The crew did not return valid JSON: {text}") from exc
