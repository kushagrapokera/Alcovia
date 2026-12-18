import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import Callable
from uuid import uuid4

from . import faq
from .auth import assigned_coach
from .errors import ToolError


def project(row, *fields):
    return {field: row[field] for field in fields}


def list_students(store, caller, args):
    name = args.get("name", "").strip().casefold()
    return {"students": [
        project(row, "student_id", "name", "grade", "coach_id", "status")
        for student_id, row in store.students.items()
        if student_id in caller.student_ids and name in row["name"].casefold()
    ]}


def get_roadmap(store, caller, args):
    student_id = args["student_id"]
    row = store.roadmaps.get(student_id)
    if row is None:
        raise ToolError("not_found", "No roadmap exists for the selected student.")
    return {
        **project(row, "student_id", "updated_at"),
        "goals": [
            {
                **project(goal, "goal_id", "title"),
                "milestones": [
                    project(item, "milestone_id", "title", "status", "due_date")
                    for item in goal["milestones"]
                ],
            }
            for goal in row["goals"]
        ],
    }


def session_view(row):
    summary = row.get("summary_for_family")
    return {
        **project(row, "session_id", "student_id", "type", "mentor_name", "start",
                  "duration_min", "status"),
        "summary": summary if summary and summary.strip() else None,
    }


def list_sessions(store, caller, args):
    rows = []
    for row in store.sessions.values():
        if row["student_id"] != args["student_id"]:
            continue
        start = datetime.fromisoformat(row["start"])
        if args.get("status") == "upcoming" and (start <= store.now or row["status"] != "scheduled"):
            continue
        if args.get("status") == "past" and start > store.now:
            continue
        rows.append((start, row))
    return {"sessions": [session_view(row) for _, row in sorted(rows, key=lambda item: item[0])]}


def date_bound(args, key):
    if key not in args:
        return None
    value = args[key]
    try:
        if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
            return date.fromisoformat(value)
    except ValueError:
        pass
    raise ToolError("invalid_request", "Use valid dates in YYYY-MM-DD format.")


def get_progress(store, caller, args):
    lower, upper = date_bound(args, "from"), date_bound(args, "to")
    if lower and upper and lower > upper:
        raise ToolError("invalid_request", "The from date must not be after the to date.")
    return {"entries": [
        {**project(row, "log_id", "student_id", "text"), "date": row["date"].isoformat()}
        for row in store.progress
        if row["student_id"] == args["student_id"]
        and (lower is None or row["date"] >= lower)
        and (upper is None or row["date"] <= upper)
    ]}


def search_faqs(store, caller, args):
    return {"results": faq.search(store.faqs, args["query"])}


TIMESTAMP = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}"
    r"(?::[0-9]{2}(?:\.[0-9]{1,6})?)?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])?"
)


def proposed_start(value):
    try:
        if TIMESTAMP.fullmatch(value):
            start = datetime.fromisoformat(value)
            if start.tzinfo is None:
                raise ToolError("needs_clarification", "Provide the time zone offset or Z.")
            return start
    except ValueError:
        pass
    raise ToolError("invalid_request", "Provide a valid ISO date and time.")


def reschedule_session(store, caller, args):
    session_id = args["session_id"]
    row = store.sessions.get(session_id)
    if row is None:
        raise ToolError("not_found", "Session not found.")
    caller.require_student(row["student_id"])
    original = datetime.fromisoformat(row["start"])
    if row["status"] != "scheduled" or original <= store.now:
        raise ToolError("forbidden", "Only future scheduled sessions may be moved.")
    new = proposed_start(args["new_datetime"])
    if new <= store.now or new == original:
        raise ToolError("invalid_request", "Choose a different time strictly in the future.")
    updated = {**row, "start": args["new_datetime"]}
    store.append_action(
        caller, "reschedule_session", project(row, "session_id", "student_id"),
        {"new_datetime": updated["start"]}, {"old_start": row["start"], "start": updated["start"]},
    )
    store.sessions[session_id] = updated
    return {"session": session_view(updated)}


def escalate_to_coach(store, caller, args):
    student_id = args["student_id"]
    coach_id = assigned_coach(store, store.students[student_id])
    if coach_id is None:
        raise ToolError("not_found", "No assigned coach is available for the selected student.")
    task_id = f"task_{uuid4().hex}"
    task = {**args, "task_id": task_id, "coach_id": coach_id}
    store.append_action(
        caller, "escalate_to_coach", {"student_id": student_id, "coach_id": coach_id},
        project(task, "reason", "summary"), {"task_id": task_id},
    )
    store.tasks[task_id] = task
    return {"task": project(task, "task_id", "student_id", "coach_id", "reason")}


def log_feedback(store, caller, args):
    student_id = args["student_id"]
    feedback_id = f"feedback_{uuid4().hex}"
    store.append_action(
        caller, "log_feedback", {"student_id": student_id}, {"text": args["text"]},
        {"feedback_id": feedback_id},
    )
    store.feedback[feedback_id] = {**args, "feedback_id": feedback_id}
    return {"feedback": {"feedback_id": feedback_id, "student_id": student_id}}


@dataclass(frozen=True)
class Tool:
    handler: Callable
    description: str
    required: tuple[str, ...] = ()
    optional: tuple[str, ...] = ()


FIELDS = {
    "student_id": {"description": "Exact authorized ID returned by list_students."},
    "name": {"description": "Optional case-insensitive name substring."},
    "status": {"enum": ["upcoming", "past"]},
    "from": {"format": "date", "description": "Inclusive earliest date, YYYY-MM-DD."},
    "to": {"format": "date", "description": "Inclusive latest date, YYYY-MM-DD."},
    "query": {"description": "A question about one public programme policy or topic."},
    "session_id": {"description": "Exact session ID returned by list_sessions."},
    "new_datetime": {"format": "date-time", "description": "ISO date-time with numeric offset or Z."},
    "reason": {"description": "Short reason for coach follow-up."},
    "summary": {"description": "Context for the assigned coach."},
    "text": {"description": "Feedback or complaint to record verbatim."},
}

TOOLS = {
    "list_students": Tool(
        list_students, "Find student IDs in your own scope (self, linked children or assigned "
        "students). Optionally filter by name; ask the caller to choose if several match.",
        optional=("name",),
    ),
    "get_roadmap": Tool(
        get_roadmap, "Read goals and milestones for an exact student_id from list_students. "
        "If no roadmap exists, say so rather than substituting another student's roadmap.",
        ("student_id",),
    ),
    "list_sessions": Tool(
        list_sessions, "Read family-visible sessions for an exact in-scope student_id. "
        "Upcoming is future and scheduled; past includes starts at or before the service clock. "
        "Omit status for all sessions. Use the returned ID to select a session for a move.",
        ("student_id",), ("status",),
    ),
    "get_progress": Tool(
        get_progress, "Read dated progress for an exact in-scope student_id. Optionally specify "
        "inclusive from/to dates in YYYY-MM-DD order. Empty results mean no entries matched.",
        ("student_id",), ("from", "to"),
    ),
    "search_faqs": Tool(
        search_faqs, "Look up a public programme FAQ using a specific query. If not found, "
        "ask for a clearer topic or say no public answer is available; do not guess.",
        ("query",),
    ),
    "reschedule_session": Tool(
        reschedule_session, "Move an in-scope future scheduled session by its exact session_id "
        "to a different future instant. Supply an ISO new_datetime with offset or Z; ask for "
        "the offset if missing. A successful move is stored and audited; no notification is sent.",
        ("session_id", "new_datetime"),
    ),
    "escalate_to_coach": Tool(
        escalate_to_coach, "Store and audit a task for an in-scope student's assigned coach with "
        "nonblank reason and summary. No message is sent. If no coach is assigned, report that "
        "the task could not be created.",
        ("student_id", "reason", "summary"),
    ),
    "log_feedback": Tool(
        log_feedback, "Store and audit nonblank feedback text verbatim for an in-scope student_id. "
        "Each success creates a new record; no message is sent.",
        ("student_id", "text"),
    ),
}


# An unanchored search for a character outside Python's str.strip() whitespace
# set. Explicit Unicode escapes keep the class portable to ECMAScript.
NONBLANK_PATTERN = (
    r"[^\u0009-\u000D\u001C-\u0020\u0085\u00A0\u1680\u2000-\u200A"
    r"\u2028\u2029\u202F\u205F\u3000]"
)


def discovery():
    return [
        {
            "name": name,
            "description": tool.description,
            "parameters": {
                "type": "object",
                "properties": {
                    field: {
                        "type": "string", "minLength": 1, "pattern": NONBLANK_PATTERN,
                        **FIELDS[field],
                    }
                    for field in tool.required + tool.optional
                },
                "required": list(tool.required),
                "additionalProperties": False,
            },
        }
        for name, tool in TOOLS.items()
    ]


def dispatch(store, caller, name, args):
    tool = TOOLS.get(name)
    if tool is None:
        raise ToolError("not_found", "Tool not found. Use GET /tools to discover available tools.")
    if args.keys() - set(tool.required + tool.optional):
        raise ToolError("invalid_request", "Unexpected arguments. Refer to GET /tools.")
    for key, value in args.items():
        if not isinstance(value, str) or not value.strip():
            raise ToolError("invalid_request", "Arguments must be nonblank strings.")
        choices = FIELDS[key].get("enum")
        if choices and value not in choices:
            raise ToolError("invalid_request", "Choose upcoming or past for status.")
    missing = set(tool.required) - args.keys()
    if missing == {"student_id"} and len(caller.student_ids) > 1:
        raise ToolError("needs_clarification", "Choose a student ID from list_students.")
    if missing:
        raise ToolError("invalid_request", "Provide all required arguments listed in GET /tools.")
    if "student_id" in args:
        caller.require_student(args["student_id"])
    return tool.handler(store, caller, args)
