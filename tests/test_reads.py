from datetime import datetime

import pytest

from conftest import refusal, success


def test_R04_scoped_casefold_substring(call):
    result = success(call("list_students", "C02", "coach", name="  AARAV  "))
    records = result["students"]
    assert {row["student_id"] for row in records} == {"ST003", "ST011"}
    assert all(row["name"] == row["name"].strip() for row in records)
    assert success(call("list_students", "C01", "coach", name="AARAV")) == {"students": []}


def test_R03_multi_student_omission(call):
    refusal(call("get_roadmap", "P004", "parent"), "needs_clarification")


def test_R05_missing_roadmap(call):
    refusal(call("get_roadmap", "ST015", "teen", student_id="ST015"), "not_found")


@pytest.mark.parametrize("student,session,source_status,upcoming,past", [
    ("ST002", "S006", "scheduled", False, True),
    ("ST007", "S007", "scheduled", True, False),
    ("ST010", "S008", "completed", False, True),
    ("ST004", "S009", "cancelled", False, False),
])
def test_R06_fixed_clock_filters(call, student, session, source_status, upcoming, past):
    for args, included in (({}, True), ({"status": "upcoming"}, upcoming),
                           ({"status": "past"}, past)):
        rows = success(call("list_sessions", student, "teen", student_id=student,
                            **args))["sessions"]
        starts = [datetime.fromisoformat(row["start"]) for row in rows]
        assert starts == sorted(starts)
        assert (session in {row["session_id"] for row in rows}) is included
        if included:
            assert next(row for row in rows if row["session_id"] == session)["status"] == source_status


def test_R06_duplicate_and_null_summary(call):
    records = success(call("list_sessions", "ST012", "teen", student_id="ST012"))["sessions"]
    assert [row["session_id"] for row in records].count("S057") == 1
    records = success(call("list_sessions", "ST009", "teen", student_id="ST009"))["sessions"]
    assert next(row for row in records if row["session_id"] == "S011")["summary"] is None


@pytest.mark.parametrize("bounds,expected", [
    ({}, ["L010", "L009", "L011", "L012"]),
    ({"from": "2026-11-06"}, ["L009", "L011", "L012"]),
    ({"to": "2026-11-06"}, ["L010", "L009"]),
    ({"from": "2026-11-06", "to": "2026-11-07"}, ["L009", "L011"]),
    ({"from": "2027-01-01"}, []),
])
def test_R07_progress_bounds(call, bounds, expected):
    rows = success(call("get_progress", "ST003", "teen", student_id="ST003",
                        **bounds))["entries"]
    assert [row["log_id"] for row in rows] == expected
    assert [row["date"] for row in rows] == sorted(row["date"] for row in rows)
    for row in rows:
        assert set(row) == {"log_id", "student_id", "date", "text"}
        assert row["student_id"] == "ST003"


def test_R07_slash_date_at_inclusive_boundary(call):
    rows = success(call("get_progress", "ST002", "teen", student_id="ST002",
                        **{"from": "2026-12-17", "to": "2026-12-17"}))["entries"]
    assert [(row["log_id"], row["date"]) for row in rows] == [("L006", "2026-12-17")]


@pytest.mark.parametrize("bounds", [
    {"from": "17/12/2026"}, {"to": "2026-02-30"},
    {"from": "2026-12-18", "to": "2026-12-17"},
])
def test_R07_invalid_progress_bounds(call, bounds):
    refusal(call("get_progress", "ST002", "teen", student_id="ST002", **bounds),
            "invalid_request")
