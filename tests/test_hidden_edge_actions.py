from datetime import datetime, timedelta, timezone

import pytest

from conftest import refusal, source, success
from test_actions import FUTURE, log_bytes, log_records, mutable_state, sessions
from test_privacy import assert_no_private_data


def test_HE02_move_projects_family_fields_and_refuses_equivalent_instant(call, client, action_log):
    store = client.application.extensions["alcovia_store"]
    raw = next(row for row in source("sessions") if row["session_id"] == "S010")
    # The source is completed. Retain its projection inputs on a test-local future row.
    store.sessions["S010"] = {**store.sessions["S010"], "status": "scheduled",
                              "start": "2026-12-27T17:00:00+05:30"}
    moved = call("reschedule_session", "ST003", "teen", session_id="S010", new_datetime=FUTURE)
    expected = {key: raw[key] for key in ("session_id", "student_id", "type", "mentor_name",
                                          "duration_min")}
    expected.update(start=FUTURE, status="scheduled", summary=raw["summary_for_family"])
    assert success(moved) == {"session": expected}
    assert_no_private_data(moved)
    state, logged = mutable_state(store), log_bytes(action_log)
    assert len(log_records(action_log)) == 1
    same_instant = datetime.fromisoformat(FUTURE).astimezone(timezone.utc).isoformat()
    refusal(call("reschedule_session", "P003", "parent", session_id="S010",
                 new_datetime=same_instant), "invalid_request")
    assert mutable_state(store) == state
    assert log_bytes(action_log) == logged
    read = call("list_sessions", "P003", "parent", student_id="ST003")
    assert next(row for row in success(read)["sessions"] if row["session_id"] == "S010") == expected
    assert_no_private_data(read)


@pytest.mark.parametrize("tool,valid,outside,bad_arg", [
    ("reschedule_session", {"session_id": "S001", "new_datetime": FUTURE},
     {"session_id": "S007"}, {"new_datetime": []}),
    ("escalate_to_coach", {"student_id": "ST001", "reason": "Timing", "summary": "Please check"},
     {"student_id": "ST007"}, {"summary": None}),
    ("log_feedback", {"student_id": "ST001", "text": "Example feedback"},
     {"student_id": "ST007"}, {"text": True}),
])
@pytest.mark.parametrize("family", ["wrong-role", "out-of-scope", "malformed"])
def test_HE02_seeded_refusal_is_atomic(call, client, action_log, tool, valid, outside, bad_arg, family):
    store = client.application.extensions["alcovia_store"]
    success(call("log_feedback", "ST001", "teen", student_id="ST001", text="Seed"))
    state, logged = mutable_state(store), log_bytes(action_log)
    role = "parent" if family == "wrong-role" else "teen"
    overrides = {"wrong-role": {}, "out-of-scope": outside, "malformed": bad_arg}[family]
    denied = call(tool, "ST001", role, **{**valid, **overrides})
    refusal(denied, "invalid_request" if family == "malformed" else "forbidden")
    assert_no_private_data(denied)
    assert mutable_state(store) == state
    assert log_bytes(action_log) == logged
    success(call(tool, "ST001", "teen", **valid))
    assert len(log_records(action_log)) == 2


def test_HE05_move_compares_instants_and_preserves_order(call, action_log):
    now = datetime.fromisoformat(source("meta")["now"])
    equal = now.astimezone(timezone.utc).isoformat()
    later = (now + timedelta(seconds=1)).astimezone(timezone(timedelta(hours=-8)))
    assert later.date() != now.date()
    before = sessions(call, "ST007", "teen", "ST007")
    refusal(call("reschedule_session", "ST007", "teen", session_id="S007",
                 new_datetime=equal), "invalid_request")
    assert not log_bytes(action_log)
    assert sessions(call, "ST007", "teen", "ST007") == before
    moved = success(call("reschedule_session", "ST007", "teen", session_id="S007",
                         new_datetime=later.isoformat()))["session"]
    assert datetime.fromisoformat(moved["start"]) == now + timedelta(seconds=1)
    rows = sessions(call, "ST007", "teen", "ST007")
    starts = [datetime.fromisoformat(row["start"]) for row in rows]
    assert starts == sorted(starts)
    assert next(row for row in rows if row["session_id"] == "S007") == moved


def test_HE06_two_reset_cycles_restore_fixture_and_restart_audit(call, client, action_log):
    discovery = success(client.get("/tools").get_json())
    original = sessions(call, "P008", "parent", "ST007")
    unrelated = sessions(call, "ST001", "teen", "ST001")
    initial_start = next(row["start"] for row in source("sessions") if row["session_id"] == "S007")

    def reset():
        success(client.post("/reset").get_json())
        assert sessions(call, "P008", "parent", "ST007") == original
        assert sessions(call, "ST001", "teen", "ST001") == unrelated
        assert success(client.get("/tools").get_json()) == discovery
        assert not log_bytes(action_log)

    reset()
    for index, start in enumerate((FUTURE, "2026-12-29T17:30:00+05:30",
                                   "2026-12-30T17:30:00+05:30")):
        moved = success(call("reschedule_session", "ST007", "teen", session_id="S007",
                             new_datetime=start))["session"]
        assert moved["start"] == start
        assert next(row for row in sessions(call, "P008", "parent", "ST007")
                    if row["session_id"] == "S007") == moved
        audit, = log_records(action_log)
        assert audit["action"] == "reschedule_session"
        assert audit["target"] == {"session_id": "S007", "student_id": "ST007"}
        assert audit["outcome"] == {"old_start": initial_start, "start": start}
        assert audit["timestamp"] == source("meta")["now"]
        if index < 2:
            reset()
