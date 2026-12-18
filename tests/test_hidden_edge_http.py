import json

import pytest

from conftest import refusal, success
from test_actions import log_bytes, mutable_state
from test_privacy import assert_no_private_data


BODY = {"caller_id": "ST001", "role": "teen", "args": {}}


@pytest.mark.parametrize("raw,media", [
    pytest.param({"role": "teen", "args": {}}, "application/json", id="missing-caller"),
    pytest.param({"caller_id": "ST001", "args": {}}, "application/json", id="missing-role"),
    pytest.param({"caller_id": "ST001", "role": "teen"}, "application/json", id="missing-args"),
    pytest.param({**BODY, "extra": None}, "application/json", id="extra"),
    pytest.param(None, "application/json", id="null"),
    pytest.param(True, "application/json", id="boolean"),
    pytest.param("text", "application/json", id="string"),
    pytest.param(7, "application/json", id="number"),
    pytest.param(BODY, "text/plain", id="wrong-media"),
])
def test_HE04_envelope_validation(client, raw, media):
    response = client.post("/tools/list_students", data=json.dumps(raw), content_type=media)
    assert response.is_json
    refusal(response.get_json(), "invalid_request")


@pytest.mark.parametrize("tool,args", [
    ("list_students", {"name": "\u2003"}),
    ("get_roadmap", {"student_id": None}),
    ("list_sessions", {"student_id": "ST001", "status": False}),
    ("get_progress", {"student_id": "ST001", "to": []}),
    ("search_faqs", {"query": {}}),
    ("reschedule_session", {"session_id": [], "new_datetime": "2026-12-28T17:30:00+05:30"}),
    ("escalate_to_coach", {"student_id": "ST001", "reason": "\u00a0", "summary": "Example"}),
    ("log_feedback", {"student_id": "ST001", "text": None}),
])
def test_HE04_arguments_must_be_nonblank_strings(call, tool, args):
    refusal(call(tool, "ST001", "teen", **args), "invalid_request")


@pytest.mark.parametrize("actor,role,code", [
    ("ST001", "teen", "invalid_request"), ("P004", "parent", "needs_clarification"),
])
@pytest.mark.parametrize("tool,args", [
    ("get_roadmap", {}), ("list_sessions", {"status": "past"}),
    ("get_progress", {"to": "2026-12-21"}),
    ("escalate_to_coach", {"reason": "timing", "summary": "Example"}),
    ("log_feedback", {"text": "Example"}),
])
def test_HE04_dispatch_policy_requires_explicit_student(call, actor, role, code, tool, args):
    refusal(call(tool, actor, role, **args), code)


def test_HE04_routing_errors_preserve_seeded_state_and_discovery(call, client, action_log):
    discovery = client.get("/tools").get_json()
    names = [item["name"] for item in success(discovery)["tools"]]
    assert len(names) == len(set(names)) == 8
    assert_no_private_data(discovery)
    success(call("log_feedback", "ST001", "teen", student_id="ST001", text="Seed"))
    store = client.application.extensions["alcovia_store"]
    before, logged = mutable_state(store), log_bytes(action_log)
    for method, path, code in (
        ("POST", "/tools/unknown", "not_found"),
        ("GET", "/unknown", "not_found"),
        ("POST", "/tools", "invalid_request"),
        ("GET", "/tools/list_students", "invalid_request"),
        ("GET", "/reset", "invalid_request"),
    ):
        response = client.open(path, method=method, json=BODY if method == "POST" else None)
        assert response.is_json
        refusal(response.get_json(), code)
        assert mutable_state(store) == before
        assert log_bytes(action_log) == logged
    assert client.get("/tools").get_json() == discovery
