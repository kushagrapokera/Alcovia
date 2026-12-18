import json
import os
from collections import Counter

import pytest

from conftest import refusal, success
from test_actions import log_bytes, log_records, mutable_state


pytestmark = pytest.mark.skipif(
    os.environ.get("ALCOVIA_EDGE_PROBES") != "1", reason="opt-in bounded local observations",
)


def observe(request, label, evidence):
    reporter = request.config.pluginmanager.get_plugin("terminalreporter")
    if reporter:
        reporter.write_line(f"{label}: {evidence}")


def test_HE_X1_bounded_serialized_bodies(client, action_log, request):
    store = client.application.extensions["alcovia_store"]
    observations = []
    for tool, field, extra in (("search_faqs", "query", {}),
                               ("log_feedback", "text", {"student_id": "ST001"})):
        for size in (1024, 65536):
            envelope = {"caller_id": "ST001", "role": "teen", "args": {**extra, field: ""}}
            envelope["args"][field] = "x" * (size - len(json.dumps(envelope).encode()))
            wire = json.dumps(envelope).encode()
            assert len(wire) == size
            state, old = mutable_state(store), log_bytes(action_log)
            response = client.post(f"/tools/{tool}", data=wire, content_type="application/json")
            body = response.get_json()
            new = log_bytes(action_log)
            observations.append((tool, size, response.status_code,
                                 list(sorted(body)) if isinstance(body, dict) else type(body).__name__,
                                 body.get("ok") if isinstance(body, dict) else None,
                                 len(new.splitlines()), len(new), old == new))
            observe(request, "HE-X1 (tool, bytes, status, envelope keys, ok, audit lines/bytes, unchanged)",
                    observations[-1])
            assert response.is_json and isinstance(body, dict)
            if body.get("ok") is True:
                result = success(body)
                if tool == "log_feedback":
                    assert new.startswith(old)
                    assert len(new.splitlines()) == len(old.splitlines()) + 1
                    feedback_id = result["feedback"]["feedback_id"]
                    assert log_records(action_log)[-1]["outcome"]["feedback_id"] == feedback_id
                    assert feedback_id in store.feedback
                    continue
            else:
                assert body.get("error", {}).get("code") in {
                    "invalid_request", "not_found", "forbidden", "needs_clarification",
                }
                refusal(body, body["error"]["code"])
            assert mutable_state(store) == state
            assert new == old
    response = client.post("/tools/list_students", json={
        "caller_id": "ST001", "role": "teen", "args": {},
    })
    assert [row["student_id"] for row in success(response.get_json())["students"]] == ["ST001"]
    observe(request, "HE-X1 follow-up", response.status_code)


def test_HE_X2_short_repeat_consistency(client, action_log, request):
    store = client.application.extensions["alcovia_store"]
    statuses, envelopes, feedback_ids = Counter(), Counter(), []
    for _ in range(3):
        for tool, args in (("discovery", None), ("list_students", {}),
                           ("log_feedback", {"student_id": "ST001", "text": "Example"}),
                           ("log_feedback", {"student_id": "ST001", "text": None})):
            state, old = mutable_state(store), log_bytes(action_log)
            response = (client.get("/tools") if args is None else
                        client.post(f"/tools/{tool}", json={"caller_id": "ST001",
                                                            "role": "teen", "args": args}))
            statuses[response.status_code] += 1
            body = response.get_json()
            assert response.is_json and isinstance(body, dict)
            envelopes[tuple(sorted(body))] += 1
            if body.get("ok") is True:
                data = success(body)
                if tool == "log_feedback":
                    assert args["text"] is not None
                    feedback_ids.append(data["feedback"]["feedback_id"])
                    assert len(log_records(action_log)) == len(feedback_ids)
                    continue
            else:
                assert body.get("error", {}).get("code") in {
                    "invalid_request", "not_found", "forbidden", "needs_clarification",
                }
                refusal(body, body["error"]["code"])
            assert log_bytes(action_log) == old
            assert mutable_state(store) == state
    assert len(set(feedback_ids)) == len(feedback_ids)
    assert set(store.feedback) == set(feedback_ids)
    assert [row["outcome"]["feedback_id"] for row in log_records(action_log)] == feedback_ids
    followup = client.get("/tools")
    assert len(success(followup.get_json())["tools"]) == 8
    reset = client.post("/reset")
    success(reset.get_json())
    assert not store.feedback and not log_bytes(action_log)
    observe(request, "HE-X2", {"calls": 14, "loop_statuses": dict(statuses),
                              "loop_envelopes": dict(envelopes), "unique_writes": len(feedback_ids),
                              "followup": followup.status_code, "reset": reset.status_code})
