from flask import jsonify


class ToolError(Exception):
    def __init__(self, code, message, status=None):
        super().__init__(message)
        self.code = code
        self.status = status or {
            "invalid_request": 400,
            "needs_clarification": 400,
            "forbidden": 403,
            "not_found": 404,
        }[code]


def success(data):
    return jsonify(ok=True, data=data)


def failure(error):
    return jsonify(ok=False, error={"code": error.code, "message": str(error)}), error.status
