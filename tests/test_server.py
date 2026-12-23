"""Unit tests for server setup."""

import json
from unittest.mock import MagicMock, patch

import pytest

from intervals_mcp import server
from intervals_mcp.server import _is_routed_mode, call_routed_tool, mcp, route_tools


@pytest.mark.asyncio
async def test_server_tools_registered():
    registered = await mcp.list_tools()
    tools = [t.name for t in registered]
    assert len(tools) >= 15
    assert "get_athlete_profile" in tools
    assert "list_activities" in tools
    assert "list_events" in tools
    assert "list_wellness" in tools
    assert "list_workouts" in tools

    athlete_tool = next(t for t in registered if t.name == "get_athlete_profile")
    assert athlete_tool.annotations is not None
    wire = athlete_tool.annotations.model_dump(by_alias=True, exclude_none=True)
    assert wire["readOnlyHint"] is True

    delete_tool = next(t for t in registered if t.name == "delete_activity")
    assert delete_tool.annotations is not None
    delete_wire = delete_tool.annotations.model_dump(by_alias=True, exclude_none=True)
    assert delete_wire["destructiveHint"] is True


def test_routed_mode_flag(monkeypatch):
    monkeypatch.setenv("TOOL_ROUTING", "true")
    assert _is_routed_mode() is True

    monkeypatch.setenv("TOOL_ROUTING", "false")
    assert _is_routed_mode() is False


@pytest.mark.asyncio
async def test_routing_disabled(monkeypatch):
    monkeypatch.setenv("TOOL_ROUTING", "false")
    assert "not enabled" in route_tools("get athlete FTP")
    assert "not enabled" in await call_routed_tool("get_athlete_profile")


@pytest.mark.asyncio
@patch("intervals_mcp.tools.athlete.IntervalsClient")
async def test_call_routed_tool_enabled(mock_client_cls, monkeypatch):
    monkeypatch.setenv("TOOL_ROUTING", "true")
    mock_instance = MagicMock()
    mock_instance.get_athlete.return_value = {"id": "0", "name": "Athlete"}
    mock_client_cls.return_value = mock_instance

    monkeypatch.setitem(server._active_tools, "get_athlete_profile", object())
    raw = await call_routed_tool("get_athlete_profile", json.dumps({"athlete_id": "0"}))
    data = json.loads(raw)
    assert data["name"] == "Athlete"
    mock_instance.get_athlete.assert_called_once_with(athlete_id="0")
