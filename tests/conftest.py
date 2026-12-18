import importlib.util
import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


def source(name):
    return json.loads((ROOT / "data" / f"{name}.json").read_text())


def success(body):
    assert set(body) == {"ok", "data"}
    assert body["ok"] is True
    return body["data"]


def refusal(body, code):
    assert set(body) == {"ok", "error"}
    assert body["ok"] is False
    assert set(body["error"]) == {"code", "message"}
    assert body["error"]["code"] == code
    assert isinstance(body["error"]["message"], str)
    assert body["error"]["message"].strip()


@pytest.fixture
def action_log(tmp_path):
    return tmp_path / "actions_log.jsonl"


@pytest.fixture
def client(action_log):
    if importlib.util.find_spec("alcovia") is None:
        pytest.skip("greenfield: alcovia package absent; HTTP behavior not exercised")
    from alcovia import create_app

    return create_app({"TESTING": True, "ACTION_LOG_PATH": action_log}).test_client()


@pytest.fixture
def call(client):
    def post(tool, caller_id, role, /, **args):
        response = client.post(
            f"/tools/{tool}", json={"caller_id": caller_id, "role": role, "args": args}
        )
        assert response.is_json
        return response.get_json()

    return post
