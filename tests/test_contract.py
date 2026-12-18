import importlib.util
import re
from copy import deepcopy

import pytest

from conftest import ROOT, refusal, source, success


SAMPLES = source("sample_calls")
SCHEMAS = {
    "list_students": (set(), {"name"}),
    "get_roadmap": ({"student_id"}, set()),
    "list_sessions": ({"student_id"}, {"status"}),
    "get_progress": ({"student_id"}, {"from", "to"}),
    "search_faqs": ({"query"}, set()),
    "reschedule_session": ({"session_id", "new_datetime"}, set()),
    "escalate_to_coach": ({"student_id", "reason", "summary"}, set()),
    "log_feedback": ({"student_id", "text"}, set()),
}


def test_R13_package_discoverable():
    assert importlib.util.find_spec("alcovia") is not None


def test_R13_entry_point_exists():
    assert (ROOT / "run.py").is_file()


def test_R01_discovery(client):
    data = success(client.get("/tools").get_json())
    assert set(data) == {"tools"}
    assert len(data["tools"]) == 8
    assert {item["name"] for item in data["tools"]} == set(SCHEMAS)
    for item in data["tools"]:
        assert set(item) == {"name", "description", "parameters"}
        assert isinstance(item["description"], str) and item["description"].strip()
        required, optional = SCHEMAS[item["name"]]
        schema = item["parameters"]
        assert schema["type"] == "object"
        assert schema["additionalProperties"] is False
        assert set(schema.get("required", [])) == required
        assert set(schema["properties"]) == required | optional
        for key, field in schema["properties"].items():
            assert field["type"] == "string"
            assert field["minLength"] == 1
            if key in {"from", "to", "new_datetime"}:
                assert field["format"] == ("date-time" if key == "new_datetime" else "date")
            if key == "status":
                assert set(field["enum"]) == {"upcoming", "past"}
        args = next(s["request"]["args"] for s in SAMPLES if s["tool"] == item["name"])
        assert required <= args.keys() <= required | optional


def test_discovery_string_arguments_are_nonblank(client):
    data = success(client.get("/tools").get_json())
    properties = {item["name"]: item["parameters"]["properties"] for item in data["tools"]}
    patterns = {
        (tool, argument): properties[tool][argument].get("pattern")
        for tool, (required, optional) in SCHEMAS.items()
        for argument in required | optional
    }
    missing_patterns = sorted(
        pair for pair, pattern in patterns.items() if not isinstance(pattern, str) or not pattern
    )
    assert missing_patterns == []

    # An unanchored negated class of BMP Unicode escapes and ranges has the
    # same search behavior in Python and ECMAScript for this whitespace set.
    atom = r"(?:\\u[0-9a-fA-F]{4}| )"
    portable_class = rf"\[\^(?:{atom}(?:-{atom})?)+\]"
    whitespace = "\t\n\v\f\r\x1c\x1d\x1e\x1f \x85\xa0\u1680" + "".join(
        chr(codepoint) for codepoint in range(0x2000, 0x200B)
    ) + "\u2028\u2029\u202f\u205f\u3000"
    for pair, pattern in sorted(patterns.items()):
        assert re.fullmatch(portable_class, pattern), (pair, pattern)
        for value in ("", "   ", " \t\n", *whitespace, whitespace):
            assert re.search(pattern, value) is None, (pair, repr(value))
        for value in ("Ishaan", " \tIshaan\n", "é", "\ufeff"):
            assert re.search(pattern, value) is not None, (pair, repr(value))


def test_list_students_name_dispatch_requires_nonblank_text(call):
    matching = success(call("list_students", "C01", "coach", name="Ishaan"))["students"]
    assert [row["student_id"] for row in matching] == ["ST001"]
    assert call("list_students", "C01", "coach", name=" \t\n") == {
        "ok": False,
        "error": {"code": "invalid_request", "message": "Arguments must be nonblank strings."},
    }


@pytest.mark.parametrize("sample", SAMPLES, ids=lambda sample: sample["tool"])
def test_R01_sample(call, sample):
    request = sample["request"]
    actual = call(sample["tool"], request["caller_id"], request["role"], **request["args"])
    expected = deepcopy(sample["response"])
    data = success(actual)
    for record, key in (("task", "task_id"), ("feedback", "feedback_id")):
        if record in expected["data"]:
            generated = data[record][key]
            assert isinstance(generated, str) and generated.strip()
            expected["data"][record][key] = generated
    if sample["tool"] == "search_faqs":
        assert data["results"][:1] == expected["data"]["results"]
        public = {row["faq_id"]: row for row in source("faqs") if row["audience"] == "all"}
        assert len({row["faq_id"] for row in data["results"]}) == len(data["results"])
        for row in data["results"]:
            assert row == {key: public[row["faq_id"]][key] for key in
                           ("faq_id", "question", "answer", "updated_at")}
        actual = {"ok": True, "data": {**data, "results": data["results"][:1]}}
    assert actual == expected


@pytest.mark.parametrize("raw", [
    "{", "[]", "{}", '{"caller_id":"ST001","role":"teen","args":[]}',
    '{"caller_id":1,"role":"teen","args":{}}',
    '{"caller_id":"ST001","role":"admin","args":{}}',
])
def test_R03_invalid_envelope(client, raw):
    response = client.post("/tools/list_students", data=raw, content_type="application/json")
    refusal(response.get_json(), "invalid_request")


@pytest.mark.parametrize("tool,args,code", [
    ("no_such_tool", {}, "not_found"),
    ("search_faqs", {}, "invalid_request"),
    ("search_faqs", {"query": " \n"}, "invalid_request"),
    ("list_students", {"name": 1}, "invalid_request"),
    ("list_students", {"role": "coach"}, "invalid_request"),
    ("list_sessions", {"student_id": "ST001", "status": "today"}, "invalid_request"),
    ("get_roadmap", {"student_id": "ST999"}, "forbidden"),
    ("reschedule_session", {"session_id": "S999", "new_datetime": "2026-12-29T15:00:00Z"},
     "not_found"),
])
def test_R03_refusals(call, tool, args, code):
    refusal(call(tool, "ST001", "teen", **args), code)
