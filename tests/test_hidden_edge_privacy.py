import json
from collections import Counter

import pytest

from conftest import refusal, source, success
from test_actions import assert_audited, log_bytes, log_records, mutable_state
from test_privacy import assert_no_private_data


def test_HE01_scope_survives_move(call, client, action_log):
    target = "ST008"
    session_id = "S044"
    destination = "2026-12-29T17:30:00+05:30"
    fixture_sessions = {
        row["session_id"]: row for row in source("sessions") if row["student_id"] == target
    }
    expected_ids = Counter(fixture_sessions.keys())
    original_start = fixture_sessions[session_id]["start"]
    store = client.application.extensions["alcovia_store"]
    task = success(call("escalate_to_coach", "P006", "parent", student_id=target,
                        reason="timing", summary="Needs help with scheduling."))["task"]
    feedback = success(call("log_feedback", "P006", "parent", student_id=target,
                            text="The session was helpful."))["feedback"]
    name = next(row["name"] for row in source("students") if row["student_id"] == target)
    raw = next(row for row in source("roadmaps") if row["student_id"] == target)
    expected_roadmap = {
        "student_id": target, "updated_at": raw["updated_at"],
        "goals": [
            {"goal_id": goal["goal_id"], "title": goal["title"], "milestones": [
                {key: item[key] for key in ("milestone_id", "title", "status", "due_date")}
                for item in goal["milestones"]
            ]}
            for goal in raw["goals"]
        ],
    }
    assert any(goal["milestones"] for goal in expected_roadmap["goals"])
    move = None
    for phase in ("before", "after"):
        if phase == "after":
            expected_state = mutable_state(store)
            sessions, tasks, feedback_rows = expected_state
            assert task["task_id"] in tasks
            assert feedback["feedback_id"] in feedback_rows
            assert sessions[session_id]["start"] == original_start
            sessions[session_id]["start"] = destination
            before_bytes = log_bytes(action_log)
            before_count = len(log_records(action_log))
            assert before_bytes and before_count == 2

            reply = call("reschedule_session", "P006", "parent",
                         session_id=session_id, new_datetime=destination)
            assert mutable_state(store) == expected_state
            assert log_bytes(action_log).startswith(before_bytes)
            entries = log_records(action_log)
            assert len(entries) == before_count + 1
            assert_audited(entries[-1], "P006", "parent", "reschedule_session",
                           target={"session_id": session_id, "student_id": target},
                           payload={"new_datetime": destination},
                           outcome={"old_start": original_start, "start": destination})
            move = success(reply)["session"]
            assert move["start"] == destination
            assert_no_private_data(reply)
        for tool, args in (
            ("list_students", {"name": name}),
            *((tool, {"student_id": target})
              for tool in ("get_roadmap", "list_sessions", "get_progress")),
        ):
            def read(actor):
                return call(tool, actor, "parent", **args)

            first = read("P006")
            denied = read("P001")
            second = read("P007")
            assert success(first) == success(second)
            if tool == "list_students":
                assert [row["student_id"] for row in first["data"]["students"]] == [target]
                assert success(denied) == {"students": []}
            else:
                refusal(denied, "forbidden")
            serialized = json.dumps(denied)
            for value in (target, name, "S044", expected_roadmap["goals"][0]["title"]):
                assert value not in serialized
            for body in (first, denied, second):
                assert_no_private_data(body)
            if tool == "get_roadmap":
                assert success(first) == expected_roadmap
            elif tool == "list_sessions":
                expected_start = original_start if phase == "before" else destination
                for body in (first, second):
                    rows = success(body)["sessions"]
                    assert Counter(row["session_id"] for row in rows) == expected_ids
                    assert all(row["student_id"] == target for row in rows)
                    row = next(row for row in rows if row["session_id"] == session_id)
                    assert row["start"] == expected_start
                    if move is not None:
                        assert row == move
            elif tool == "get_progress":
                assert {row["student_id"] for row in success(first)["entries"]} == {target}


@pytest.mark.parametrize("actor,target", [("st003", "ST003"), ("ST003", "st003")])
def test_HE01_exact_request_ids_but_normalized_fixture(call, actor, target):
    refusal(call("get_progress", actor, "teen", student_id=target), "forbidden")
    entries = success(call("get_progress", "ST003", "teen", student_id="ST003"))["entries"]
    assert next(row for row in entries if row["log_id"] == "L010")["student_id"] == "ST003"
