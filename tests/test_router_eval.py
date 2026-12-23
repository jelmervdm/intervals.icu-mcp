"""Offline semantic router Recall@K evaluation for intervals.icu-mcp."""

import os

import pytest

from intervals_mcp.server import mcp

GOLDEN_QUERIES = [
    ("get athlete FTP and heart rate zones", "get_athlete_profile"),
    ("list my cycling activities from last month", "list_activities"),
    ("get detailed metrics for a single activity", "get_activity"),
    ("delete an accidentally uploaded activity", "delete_activity"),
    ("add a comment message to a workout activity", "add_activity_message"),
    ("show my upcoming calendar events and planned races", "list_events"),
    ("schedule a new workout event on the training calendar", "create_event"),
    ("check my resting heart rate, HRV, and sleep wellness data", "list_wellness"),
    ("log today's body weight and sleep score", "update_wellness"),
    ("list structured workouts in my workout library", "list_workouts"),
]

TOP_K = 5
MIN_RECALL = 0.90


@pytest.mark.asyncio
async def test_router_recall_at_k():
    """Verify semantic tool routing surfaces expected tools within top-K results."""
    pytest.importorskip("fastembed")
    from intervals_mcp.router import ToolRouter

    try:
        router = ToolRouter()
    except Exception as exc:
        if os.environ.get("CI") or os.environ.get("REQUIRE_ROUTER_EVAL"):
            raise
        pytest.skip(f"FastEmbed model unavailable offline: {exc}")

    tools = await mcp.list_tools()
    router.index([(t.name, (t.description or t.name)[:200]) for t in tools])

    hits = 0
    misses = []
    for query, expected in GOLDEN_QUERIES:
        results = router.search(query, top_k=TOP_K)
        if expected in results:
            hits += 1
        else:
            misses.append((query, expected, results))

    recall = hits / len(GOLDEN_QUERIES)
    assert recall >= MIN_RECALL, (
        f"Router Recall@{TOP_K} = {recall:.0%} ({hits}/{len(GOLDEN_QUERIES)}) "
        f"< {MIN_RECALL:.0%}; misses: {misses}"
    )
