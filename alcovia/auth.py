from dataclasses import dataclass

from .errors import ToolError


ROLES = {"teen", "parent", "coach"}


@dataclass(frozen=True)
class Caller:
    caller_id: str
    role: str
    student_ids: frozenset[str]

    def require_student(self, student_id):
        if student_id not in self.student_ids:
            raise ToolError("forbidden", "You cannot access that student's records.")


def assigned_coach(store, student):
    coach_id = student.get("coach_id")
    coach = store.coaches.get(coach_id)
    if coach and student["student_id"] in coach["student_ids"]:
        return coach_id
    return None


def authorize(store, caller_id, role):
    registry = {"teen": store.students, "parent": store.parents, "coach": store.coaches}
    record = registry[role].get(caller_id)
    if record is None:
        raise ToolError("forbidden", "Caller identity is not authorized for this role.")
    if role == "teen":
        student_ids = {caller_id}
    else:
        student_ids = set()
        for student_id in record["student_ids"]:
            student = store.students.get(student_id)
            if student is None:
                continue
            if role == "parent" and caller_id in student["parent_ids"]:
                student_ids.add(student_id)
            elif role == "coach" and assigned_coach(store, student) == caller_id:
                student_ids.add(student_id)
    return Caller(caller_id, role, frozenset(student_ids))
