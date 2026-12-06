from typing import Any

from app.agents.tools.base import Tool
from app.agents.tools.notify_team import NotifyTeamTool
from app.agents.tools.support_tools import CreateFollowUpTool, LogIssueTool, SearchIssuesTool

_TOOLS: dict[str, Tool[Any]] = {
    tool.name: tool for tool in (SearchIssuesTool(), LogIssueTool(), CreateFollowUpTool(), NotifyTeamTool())
}


def get_tool(name: str) -> Tool[Any] | None:
    return _TOOLS.get(name)


def all_tools() -> list[Tool[Any]]:
    return list(_TOOLS.values())


def tool_names() -> frozenset[str]:
    return frozenset(_TOOLS)
