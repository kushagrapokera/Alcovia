import json
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime
from pathlib import Path

import pytest

from conftest import refusal, source, success
from test_privacy import assert_no_private_data


FUTURE = "2026-12-28T17:30:00+05:30"


def log_bytes(path):
    return path.read_bytes() if path.exists() else b""


def log_records(path):
    records = [json.loads(line) for line in path.read_text().splitlines()]
    assert all(isinstance(row, dict) for row in records)
    return records


def assert_audited(entry, actor, role, action, *, target, payload, outcome):
    assert entry == {
        "timestamp": source("meta")["now"],
        "actor": {"caller_id": actor, "role": role},
        "action": action,
        "target": target,
        "payload": payload,
        "outcome": outcome,
    }


def mutable_state(store):
    return deepcopy((store.sessions, store.tasks, store.feedback))


def post_action(client, tool, actor, role, **args):
    return client.post(f"/tools/{tool}", json={"caller_id": actor, "role": role, "args": args})


def assert_storage_error(response):
    assert response.status_code == 500
    assert response.get_json() == {
        "ok": False,
        "error": {"code": "invalid_request", "message": "Action storage is unavailable."},
    }


def sessions(call, actor, role, student):
    return success(call("list_sessions", actor, role, student_id=student))["sessions"]


@pytest.mark.parametrize("actor,role,inside,outside,allowed_session,blocked_session", [
    ("ST001", "teen", "ST001", "ST002", "S001", "S006"),
    ("P001", "parent", "ST001", "ST014", "S001", "S005"),
    ("C01", "coach", "ST001", "ST003", "S001", "S010"),
])
@pytest.mark.parametrize("tool", ["reschedule_session", "escalate_to_coach", "log_feedback"])
def test_R02_action_scope(call, action_log, actor, role, inside, outside,
                          allowed_session, blocked_session, tool):
    if tool == "reschedule_session":
        allowed = {"session_id": allowed_session, "new_datetime": FUTURE}
        blocked = {**allowed, "session_id": blocked_session}
    elif tool == "escalate_to_coach":
        allowed = {"student_id": inside, "reason": "timing", "summary": "Needs help"}
        blocked = {**allowed, "student_id": outside}
    else:
        allowed = {"student_id": inside, "text": "The session was helpful."}
        blocked = {**allowed, "student_id": outside}
    before = log_bytes(action_log)
    denied = call(tool, actor, role, **blocked)
    refusal(denied, "forbidden")
    assert log_bytes(action_log) == before
    assert not any(target in denied["error"]["message"] for target in (outside, blocked_session))
    assert_no_private_data(denied)
    accepted = call(tool, actor, role, **allowed)
    result = success(accepted)
    record, keys = {
        "reschedule_session": ("session", {"session_id", "student_id", "type", "mentor_name",
                                           "start", "duration_min", "status", "summary"}),
        "escalate_to_coach": ("task", {"task_id", "student_id", "coach_id", "reason"}),
        "log_feedback": ("feedback", {"feedback_id", "student_id"}),
    }[tool]
    assert set(result) == {record}
    assert set(result[record]) == keys
    assert result[record]["student_id"] == inside
    assert len(log_records(action_log)) == 1
    assert_no_private_data(accepted)


@pytest.mark.parametrize("student,session,new,code", [
    ("ST002", "S006", FUTURE, "forbidden"),
    ("ST010", "S008", FUTURE, "forbidden"),
    ("ST004", "S009", FUTURE, "forbidden"),
    ("ST007", "S007", "2026-12-21T10:00:00+05:30", "invalid_request"),
    ("ST007", "S007", "2026-12-21T09:59:59+05:30", "invalid_request"),
    ("ST007", "S007", "2026-12-21T11:30:00+05:30", "invalid_request"),
    ("ST007", "S007", "2026-12-28T17:30:00", "needs_clarification"),
    ("ST007", "S007", "not-a-date", "invalid_request"),
])
def test_R09_refused_moves_leave_state_and_log(call, action_log, student, session, new, code):
    before = sessions(call, student, "teen", student)
    logged = log_bytes(action_log)
    refusal(call("reschedule_session", student, "teen", session_id=session, new_datetime=new),
            code)
    assert sessions(call, student, "teen", student) == before
    assert log_bytes(action_log) == logged


@pytest.mark.parametrize("times", [
    pytest.param(["2026-12-21T10:01:00+05:30"], id="short-notice"),
    pytest.param([f"2026-12-{day}T17:30:00+05:30" for day in range(24, 28)], id="fourth-move"),
    pytest.param(["2026-12-31T17:30:00+05:30"], id="winter-break"),
    pytest.param(["2026-12-29T18:00:00+05:30"], id="student-overlap-S040"),
    pytest.param(["2027-01-05T17:30:00+05:30"], id="mentor-overlap-S016"),
])
def test_R09_relaxed_policy(call, action_log, times):
    for new in times:
        row = success(call("reschedule_session", "ST007", "teen", session_id="S007",
                           new_datetime=new))["session"]
        assert row["session_id"] == "S007"
        assert datetime.fromisoformat(row["start"]) == datetime.fromisoformat(new)
    assert len(log_records(action_log)) == len(times)


@pytest.mark.parametrize("tool,args", [
    ("escalate_to_coach", {"reason": " ", "summary": "Help"}),
    ("escalate_to_coach", {"reason": "timing", "summary": "\n"}),
    ("escalate_to_coach", {"reason": "timing", "summary": "Help", "coach_id": "C01"}),
    ("log_feedback", {"text": " \n"}),
    ("reschedule_session", {"session_id": "S001", "new_datetime": FUTURE}),
])
def test_R03_action_validation(call, action_log, tool, args):
    before = log_bytes(action_log)
    # A student_id on a session action is an unexpected authority override.
    refusal(call(tool, "ST001", "teen", student_id="ST001", **args), "invalid_request")
    assert log_bytes(action_log) == before


def test_R12_sample_actions_audit_visibility_and_reset(call, client, action_log):
    store = client.application.extensions["alcovia_store"]
    before = sessions(call, "P014", "parent", "ST014")
    old_start = store.sessions["S005"]["start"]
    actions = source("sample_calls")[-3:]
    outcomes = []
    for sample in actions:
        request = sample["request"]
        outcomes.append(success(call(sample["tool"], request["caller_id"], request["role"],
                                     **request["args"])))
    rows = sessions(call, "ST014", "teen", "ST014")
    assert next(row for row in rows if row["session_id"] == "S005") == outcomes[0]["session"]
    starts = [datetime.fromisoformat(row["start"]) for row in rows]
    assert starts == sorted(starts)
    entries = log_records(action_log)
    assert len(entries) == 3
    assert_audited(entries[0], "P014", "parent", "reschedule_session",
                   target={"session_id": "S005", "student_id": "ST014"},
                   payload={"new_datetime": actions[0]["request"]["args"]["new_datetime"]},
                   outcome={"old_start": old_start, "start": outcomes[0]["session"]["start"]})
    escalate = actions[1]["request"]["args"]
    task_id = outcomes[1]["task"]["task_id"]
    feedback_id = outcomes[2]["feedback"]["feedback_id"]
    text = actions[2]["request"]["args"]["text"]
    assert_audited(entries[1], "P009", "parent", "escalate_to_coach",
                   target={"student_id": "ST009", "coach_id": "C02"},
                   payload={"reason": escalate["reason"], "summary": escalate["summary"]},
                   outcome={"task_id": task_id})
    assert_audited(entries[2], "ST010", "teen", "log_feedback",
                   target={"student_id": "ST010"}, payload={"text": text},
                   outcome={"feedback_id": feedback_id})
    assert store.tasks == {task_id: {**escalate, "task_id": task_id, "coach_id": "C02"}}
    assert store.feedback == {
        feedback_id: {"feedback_id": feedback_id, "student_id": "ST010", "text": text},
    }
    for _ in range(2):
        success(client.post("/reset").get_json())
        assert sessions(call, "P014", "parent", "ST014") == before
        assert not log_bytes(action_log)
        assert store.tasks == store.feedback == {}


def test_R10_R11_repeated_actions_are_distinct_and_literal(call, client, action_log):
    store = client.application.extensions["alcovia_store"]
    text = "The workshop was too fast.\nI could not finish the exercise."
    feedback_ids = []
    task_ids = []
    for _ in range(2):
        feedback = success(call("log_feedback", "ST010", "teen", student_id="ST010",
                                text=text))["feedback"]
        task = success(call("escalate_to_coach", "P009", "parent", student_id="ST009",
                            reason="timing", summary=text))["task"]
        assert task["coach_id"] == "C02"
        feedback_ids.append(feedback["feedback_id"])
        task_ids.append(task["task_id"])
    assert len(set(feedback_ids)) == len(set(task_ids)) == 2
    assert store.tasks == {
        key: {"task_id": key, "student_id": "ST009", "coach_id": "C02",
              "reason": "timing", "summary": text}
        for key in task_ids
    }
    assert store.feedback == {
        key: {"feedback_id": key, "student_id": "ST010", "text": text}
        for key in feedback_ids
    }
    entries = log_records(action_log)
    assert len(entries) == 4
    for entry, key in zip(entries[::2], feedback_ids):
        assert_audited(entry, "ST010", "teen", "log_feedback",
                       target={"student_id": "ST010"}, payload={"text": text},
                       outcome={"feedback_id": key})
    for entry, key in zip(entries[1::2], task_ids):
        assert_audited(entry, "P009", "parent", "escalate_to_coach",
                       target={"student_id": "ST009", "coach_id": "C02"},
                       payload={"reason": "timing", "summary": text}, outcome={"task_id": key})


@pytest.mark.parametrize("side", ["student", "coach"])
def test_escalation_without_mutual_coach_assignment_is_refused(call, client, action_log, side):
    store = client.application.extensions["alcovia_store"]
    if side == "student":
        del store.students["ST009"]["coach_id"]
    else:
        store.coaches["C02"]["student_ids"].remove("ST009")

    before = mutable_state(store)
    logged = log_bytes(action_log)
    assert call("escalate_to_coach", "ST009", "teen", student_id="ST009",
                reason="timing", summary="Needs help") == {
        "ok": False,
        "error": {"code": "not_found",
                  "message": "No assigned coach is available for the selected student."},
    }
    assert mutable_state(store) == before
    assert log_bytes(action_log) == logged


@pytest.mark.parametrize("tool,actor,role,args", [
    pytest.param("reschedule_session", "P014", "parent",
                 {"session_id": "S005", "new_datetime": FUTURE}, id="reschedule"),
    pytest.param("escalate_to_coach", "P009", "parent",
                 {"student_id": "ST009", "reason": "timing", "summary": "Needs help"},
                 id="escalation"),
    pytest.param("log_feedback", "ST010", "teen",
                 {"student_id": "ST010", "text": "Helpful session."}, id="feedback"),
])
def test_R12_append_failure_does_not_publish(call, client, action_log, tool, actor, role, args):
    store = client.application.extensions["alcovia_store"]
    before = mutable_state(store)
    visible = sessions(call, "P014", "parent", "ST014")
    if action_log.exists():
        assert not action_log.read_bytes()
        action_log.unlink()
    action_log.mkdir()  # A directory cannot be opened for append, even when privileged.
    assert_storage_error(post_action(client, tool, actor, role, **args))
    assert mutable_state(store) == before
    assert sessions(call, "P014", "parent", "ST014") == visible
    assert list(action_log.iterdir()) == []


def test_R12_short_append_restores_seeded_audit_bytes(call, client, action_log, monkeypatch):
    store = client.application.extensions["alcovia_store"]
    success(call("log_feedback", "ST010", "teen", student_id="ST010", text="Seed entry."))
    seeded = action_log.read_bytes()
    assert seeded.endswith(b"\n")
    assert len(log_records(action_log)) == 1
    before = mutable_state(store)
    real_open = Path.open
    short_writes = []

    class ShortWriter:
        def __init__(self, log):
            self.log = log

        def write(self, line):
            count = self.log.write(line[:len(line) // 2])
            short_writes.append((count, len(line)))
            return count

        def __getattr__(self, name):
            return getattr(self.log, name)

    @contextmanager
    def open_short(path, *args, **kwargs):
        with real_open(path, *args, **kwargs) as log:
            yield ShortWriter(log)

    def open_log(path, mode="r", *args, **kwargs):
        if path == action_log and mode == "ab":
            return open_short(path, mode, *args, **kwargs)
        return real_open(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", open_log)
    assert_storage_error(post_action(client, "log_feedback", "ST010", "teen",
                                     student_id="ST010", text="Must not be published."))
    [(written, requested)] = short_writes
    assert 0 < written < requested
    assert mutable_state(store) == before
    assert action_log.read_bytes() == seeded
