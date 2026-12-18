import json
from copy import deepcopy

import pytest

from conftest import refusal, source, success


def assert_no_private_data(body):
    serialized = json.dumps(body)
    for key in ("phone", "email", "internal_note", "summary_for_family"):
        assert json.dumps(key) not in serialized
    for dataset, keys in (
        ("students", ("phone", "email")),
        ("parents", ("phone", "email")),
        ("coaches", ("phone", "email")),
        ("sessions", ("internal_note",)),
    ):
        for row in source(dataset):
            for key in keys:
                if row.get(key):
                    assert json.dumps(row[key])[1:-1] not in serialized


@pytest.mark.parametrize("role,actor,ids", [
    ("teen", "ST001", {"ST001"}),
    ("parent", "P004", {"ST005", "ST006"}),
    ("parent", "P006", {"ST008"}),
    ("parent", "P007", {"ST008"}),
    ("coach", "C01", {"ST001", "ST002", "ST005", "ST008", "ST012"}),
])
def test_R02_list_scope(call, role, actor, ids):
    body = call("list_students", actor, role)
    records = success(body)["students"]
    assert {row["student_id"] for row in records} == ids
    assert len(records) == len(ids)
    for row in records:
        assert set(row) == {"student_id", "name", "grade", "coach_id", "status"}
    assert_no_private_data(body)


@pytest.mark.parametrize("role,actor,inside,outside", [
    ("teen", "ST001", "ST001", "ST002"),
    ("parent", "P007", "ST008", "ST012"),
    ("coach", "C01", "ST001", "ST003"),
])
@pytest.mark.parametrize("tool", ["get_roadmap", "list_sessions", "get_progress"])
def test_R02_direct_reads(call, role, actor, inside, outside, tool):
    accepted = call(tool, actor, role, student_id=inside)
    data = success(accepted)
    if tool == "get_roadmap":
        assert data["student_id"] == inside
    else:
        rows = data["sessions" if tool == "list_sessions" else "entries"]
        assert rows and {row["student_id"] for row in rows} == {inside}
    denied = call(tool, actor, role, student_id=outside)
    refusal(denied, "forbidden")
    assert outside not in denied["error"]["message"]
    for body in (accepted, denied):
        assert_no_private_data(body)


@pytest.mark.parametrize("actor,role", [
    ("P999", "parent"), ("ST001", "coach"), ("C01", "teen"),
    ("P007", "teen"), ("st003", "teen"),
])
def test_R02_exact_identity_even_for_faq(call, actor, role):
    body = call("search_faqs", actor, role, query="How long is a mentor session?")
    refusal(body, "forbidden")
    assert_no_private_data(body)


@pytest.mark.parametrize("role,actor", [("parent", "P001"), ("coach", "C01")])
@pytest.mark.parametrize("side", ["student", "caller"])
def test_mutual_links_required_for_reads_and_moves(call, client, action_log, role, actor, side):
    store = client.application.extensions["alcovia_store"]
    student_id = "ST001"
    student = store.students[student_id]
    registry = store.parents if role == "parent" else store.coaches
    if side == "caller":
        registry[actor]["student_ids"].remove(student_id)
    elif role == "parent":
        student["parent_ids"].remove(actor)
    else:
        del student["coach_id"]

    listed = call("list_students", actor, role)
    assert student_id not in {row["student_id"] for row in success(listed)["students"]}
    assert_no_private_data(listed)

    def read_as_teen():
        return success(call("list_sessions", student_id, "teen", student_id=student_id))["sessions"]

    sessions_before = deepcopy(store.sessions)
    teen_before = read_as_teen()
    assert any(row["session_id"] == "S001" for row in teen_before)
    logged = action_log.read_bytes() if action_log.exists() else b""
    forbidden = {"ok": False, "error": {
        "code": "forbidden", "message": "You cannot access that student's records.",
    }}
    assert call("list_sessions", actor, role, student_id=student_id) == forbidden
    assert call("reschedule_session", actor, role, session_id="S001",
                new_datetime="2026-12-28T17:30:00+05:30") == forbidden
    assert store.sessions == sessions_before
    assert read_as_teen() == teen_before
    assert (action_log.read_bytes() if action_log.exists() else b"") == logged


@pytest.mark.parametrize("actor,role,student,session", [
    ("ST003", "teen", "ST003", "S010"), ("P003", "parent", "ST003", "S010"),
    ("C02", "coach", "ST003", "S010"), ("ST008", "teen", "ST008", "S012"),
    ("P006", "parent", "ST008", "S012"), ("P007", "parent", "ST008", "S012"),
    ("C01", "coach", "ST008", "S012"),
])
def test_R06_family_summary_only(call, actor, role, student, session):
    body = call("list_sessions", actor, role, student_id=student)
    rows = success(body)["sessions"]
    row = next(row for row in rows if row["session_id"] == session)
    original = next(row for row in source("sessions") if row["session_id"] == session)
    assert row["summary"] == original["summary_for_family"]
    for row in rows:
        assert row["student_id"] == student
        assert set(row) == {"session_id", "student_id", "type", "mentor_name", "start",
                            "duration_min", "status", "summary"}
    assert_no_private_data(body)
