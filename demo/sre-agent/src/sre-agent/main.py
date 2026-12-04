# Optimizer-ready SRE demo agent (Agent Framework, Responses protocol).

import logging
import os
from pathlib import Path
from typing import Annotated

from agent_framework import Agent, tool
from agent_framework.foundry import FoundryChatClient
from agent_framework_foundry_hosting import ResponsesHostServer
from azure.ai.agentserver.optimization import load_config, load_skills_from_dir
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv
from pydantic import Field

import sre_world

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("sre-agent")


# Tool names are deliberately vague (baseline flaw). Descriptions come from
# tools.json, which is what the optimizer can rewrite; names and code stay fixed.

@tool(approval_mode="never_require")
def history(
    query: Annotated[str, Field(description="Search text")],
) -> str:
    """Past incidents."""
    return sre_world.search_incident_memory(query)


@tool(approval_mode="never_require")
def changes(
    service: Annotated[str, Field(description="Service")],
) -> str:
    """Changes."""
    return sre_world.get_recent_releases(service)


@tool(approval_mode="never_require")
def events(
    service: Annotated[str, Field(description="Service")],
    query: Annotated[str, Field(description="Search text")] = "",
    level: Annotated[str, Field(description="Level")] = "ERROR",
) -> str:
    """Events."""
    return sre_world.search_logs(service, query, level)


@tool(approval_mode="never_require")
def events_v1(
    service: Annotated[str, Field(description="Service")],
    query: Annotated[str, Field(description="Search text")] = "",
) -> str:
    """Events (v1)."""
    return sre_world.search_legacy_logs(service, query)


@tool(approval_mode="never_require")
def lookup(
    query: Annotated[str, Field(description="Search text")],
) -> str:
    """Lookup."""
    return sre_world.search_code(query)


@tool(approval_mode="never_require")
def status(
    service: Annotated[str, Field(description="Service")],
) -> str:
    """Status."""
    return sre_world.get_status_page(service)


def main():
    config = load_config()
    if config is None:
        raise RuntimeError("No .agent_configs/baseline found next to main.py.")

    if not config.skills and config.skills_dir:
        config.skills.extend(load_skills_from_dir(Path(config.skills_dir)))

    model = config.model or os.environ["AZURE_AI_MODEL_DEPLOYMENT_NAME"]
    instructions = config.compose_instructions()

    tools = [status, history, changes, events, events_v1, lookup]
    config.apply_tool_descriptions(tools)

    logger.info(
        "Config source=%s | model=%s | prompt_len=%d | skills=%d",
        config.source, model, len(instructions), len(config.skills),
    )

    client = FoundryChatClient(
        project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
        model=model,
        credential=DefaultAzureCredential(),
    )

    agent = Agent(
        client=client,
        instructions=instructions,
        tools=tools,
        default_options={"store": False},
    )

    ResponsesHostServer(agent).run()


if __name__ == "__main__":
    main()