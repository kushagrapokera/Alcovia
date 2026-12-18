from flask import Flask, request
from werkzeug.exceptions import HTTPException

from .auth import ROLES, authorize
from .errors import ToolError, failure, success
from .store import ROOT, Store
from .tools import dispatch, discovery


def create_app(config=None):
    app = Flask(__name__, static_folder=None)
    app.config.from_mapping(ACTION_LOG_PATH=ROOT / "actions_log.jsonl")
    if config is not None:
        app.config.update(config)
    store = Store(app.config["ACTION_LOG_PATH"])
    app.extensions["alcovia_store"] = store

    @app.errorhandler(ToolError)
    def tool_error(error):
        return failure(error)

    @app.errorhandler(HTTPException)
    def http_error(error):
        if error.code == 404:
            return failure(ToolError("not_found", "Endpoint not found."))
        return failure(ToolError("invalid_request", "Request could not be handled.", error.code))

    @app.errorhandler(OSError)
    def storage_error(error):
        app.logger.error("Action log operation failed")
        return failure(ToolError("invalid_request", "Action storage is unavailable.", 500))

    @app.get("/tools")
    def list_tools():
        return success({"tools": discovery()})

    @app.post("/tools/<name>")
    def call_tool(name):
        body = request.get_json(silent=True)
        if not isinstance(body, dict) or body.keys() != {"caller_id", "role", "args"}:
            raise ToolError("invalid_request", "Send a JSON object with caller_id, role and args.")
        caller_id, role, args = body["caller_id"], body["role"], body["args"]
        if (not isinstance(caller_id, str) or not caller_id.strip()
            or not isinstance(role, str) or role not in ROLES or not isinstance(args, dict)):
            raise ToolError("invalid_request", "Provide a caller ID, a valid role and an args object.")
        with store.lock:
            caller = authorize(store, caller_id, role)
            return success(dispatch(store, caller, name, args))

    @app.post("/reset")
    def reset():
        store.reset()
        return success({})

    return app
