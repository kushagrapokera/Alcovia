from datetime import datetime, timezone

import pytest

from conftest import refusal, source, success
from test_actions import FUTURE, log_bytes, mutable_state


@pytest.mark.parametrize("query", ["reschedule and refund", "?!...", "switch mentor during exams"])
def test_HE03_no_nearest_faq(call, client, action_log, query):
    store = client.application.extensions["alcovia_store"]
    state, catalog = mutable_state(store), [dict(row) for row in store.faqs]
    for _ in range(2):
        refusal(call("search_faqs", "ST001", "teen", query=query), "not_found")
    assert mutable_state(store) == state
    assert store.faqs == catalog
    assert not log_bytes(action_log)


def test_HE03_supported_faq_is_repeatable_public_projection(call, client, action_log):
    store = client.application.extensions["alcovia_store"]
    state, catalog = mutable_state(store), [dict(row) for row in store.faqs]
    expected = next(row for row in source("faqs") if row["faq_id"] == "F010")
    assert expected["audience"] == "all"
    for _ in range(2):
        result = success(call("search_faqs", "ST001", "teen", query="switch mentor"))
        assert result == {"results": [
            {key: expected[key] for key in ("faq_id", "question", "answer", "updated_at")}
        ]}
    assert mutable_state(store) == state
    assert store.faqs == catalog
    assert not log_bytes(action_log)


def test_HE05_scheduled_at_clock_is_past_and_not_movable(call, client, action_log):
    store = client.application.extensions["alcovia_store"]
    now = datetime.fromisoformat(source("meta")["now"])
    at_clock = now.astimezone(timezone.utc).isoformat()
    store.sessions["S-test-clock"] = {**store.sessions["S007"], "session_id": "S-test-clock",
                                       "status": "scheduled", "start": at_clock}
    for view, included in (("past", True), ("upcoming", False)):
        rows = success(call("list_sessions", "ST007", "teen", student_id="ST007",
                            status=view))["sessions"]
        assert ("S-test-clock" in {row["session_id"] for row in rows}) is included
    before = mutable_state(store)
    refusal(call("reschedule_session", "ST007", "teen", session_id="S-test-clock",
                 new_datetime=FUTURE), "forbidden")
    assert mutable_state(store) == before
    assert not log_bytes(action_log)


@pytest.mark.parametrize("view", [{}, {"status": "past"}], ids=["all", "past"])
def test_HE05_duplicate_is_collapsed_in_each_view(call, view):
    rows = success(call("list_sessions", "ST012", "teen", student_id="ST012", **view))["sessions"]
    assert [row["session_id"] for row in rows].count("S057") == 1


@pytest.mark.parametrize("bound,code", [("2026-02-29", "invalid_request"), ("2024-02-29", None)])
def test_HE05_inclusive_leap_day_bounds(call, bound, code):
    result = call("get_progress", "ST003", "teen", student_id="ST003",
                  **{"from": bound, "to": bound})
    if code:
        refusal(result, code)
    else:
        assert success(result) == {"entries": []}
