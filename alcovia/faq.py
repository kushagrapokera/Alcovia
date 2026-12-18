import re

from .errors import ToolError


FILLER = set(
    "a an the what how is are do does can could i my we our you me please tell about"
    " of for to on in and there if".split()
)
SYNONYMS = {
    "program": "programme", "sessions": "session", "mentors": "mentor",
    "payments": "payment", "refunds": "refund", "rescheduling": "reschedule",
    "students": "student", "missed": "misses", "miss": "misses",
    "reports": "report", "parents": "parent", "workshops": "workshop",
}

# Narrow paraphrases for this catalog. Generic overlap (e.g. “coach” or
# “discount”) is insufficient, and extra unsupported qualifiers are not ignored.
TOPICS = {
    "F004": ("session duration", "mentor session duration", "length of mentor session"),
    "F005": ("misses session",),
    "F006": ("contact coach", "reach coach"),
    "F008": ("download app",),
    "F009": ("workshop schedule", "when workshop"),
    "F010": ("change mentor", "switch mentor"),
    "F011": ("pause programme",),
    "F014": ("payment methods", "ways to pay"),
    "F016": ("winter break dates",),
    "F017": (
        "reschedule", "move session", "change session time",
        "how much notice do I need to reschedule a session",
    ),
    "F018": ("refund", "get refund"),
}


def words(text):
    return re.findall(r"\w+", text.casefold())


def topic(text):
    return {SYNONYMS.get(word, word) for word in words(text) if word not in FILLER}


def search(rows, query):
    latest = {}
    for row in rows:
        if row["audience"] != "all":
            continue
        question = tuple(words(row["question"]))
        if question not in latest or row["updated_at"] > latest[question]["updated_at"]:
            latest[question] = row

    query_words = tuple(words(query))
    query_topic = topic(query)
    matches = []
    for question, row in latest.items():
        if question == query_words:
            rank = 0
        elif query_topic and query_topic == topic(row["question"]):
            rank = 1
        elif query_topic and any(query_topic == topic(alias)
                                 for alias in TOPICS.get(row["faq_id"], ())):
            rank = 2
        else:
            continue
        matches.append((rank, row["faq_id"], row))
    if not matches:
        raise ToolError("not_found", "No public FAQ answers that question.")
    return [
        {key: row[key] for key in ("faq_id", "question", "answer", "updated_at")}
        for _, _, row in sorted(matches, key=lambda match: match[:2])
    ]
