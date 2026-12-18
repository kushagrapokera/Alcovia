import json
from copy import deepcopy
from datetime import date, datetime
from pathlib import Path
from threading import RLock


ROOT = Path(__file__).resolve().parents[1]


def index(rows, key):
    result = {}
    for row in rows:
        result.setdefault(row[key], row)
    return result


def source_date(value):
    if "/" in value:
        return datetime.strptime(value, "%d/%m/%Y").date()
    return date.fromisoformat(value)


class Store:
    def __init__(self, action_log_path):
        self.lock = RLock()
        self.action_log_path = Path(action_log_path)

        def load(name):
            with (ROOT / "data" / f"{name}.json").open(encoding="utf-8") as source:
                return json.load(source)

        self.now_text = load("meta")["now"]
        self.now = datetime.fromisoformat(self.now_text)
        self.students = index(load("students"), "student_id")
        for student in self.students.values():
            student["name"] = student["name"].strip()
        self.parents = index(load("parents"), "parent_id")
        self.coaches = index(load("coaches"), "coach_id")
        self.roadmaps = index(load("roadmaps"), "student_id")
        self.faqs = load("faqs")
        self.progress = load("progress_logs")
        for row in self.progress:
            row["student_id"] = row["student_id"].upper()
            row["date"] = source_date(row["date"])
        self.progress.sort(key=lambda row: row["date"])
        self._initial_sessions = index(load("sessions"), "session_id")
        self.sessions = deepcopy(self._initial_sessions)
        self.tasks = {}
        self.feedback = {}

    def reset(self):
        with self.lock:
            sessions = deepcopy(self._initial_sessions)
            self.action_log_path.unlink(missing_ok=True)
            self.sessions = sessions
            self.tasks.clear()
            self.feedback.clear()

    def append_action(self, actor, action, target, payload, outcome):
        """Append before publishing state; caller holds the transaction lock."""
        entry = {
            "timestamp": self.now_text,
            "actor": {"caller_id": actor.caller_id, "role": actor.role},
            "action": action,
            "target": target,
            "payload": payload,
            "outcome": outcome,
        }
        line = (json.dumps(entry) + "\n").encode("utf-8")
        with self.action_log_path.open("ab", buffering=0) as log:
            end = log.tell()
            try:
                if log.write(line) != len(line):
                    raise OSError("Incomplete audit write")
            except OSError:
                log.truncate(end)
                raise
