"""Keyword rules the offline planner uses to read and classify customer complaints."""

import re
from dataclasses import dataclass

from app.models.enums import IssueCategory, Urgency

MAX_TITLE_LENGTH = 90
MAX_SUMMARY_LENGTH = 600

CATEGORY_KEYWORDS: dict[IssueCategory, tuple[str, ...]] = {
    IssueCategory.BILLING: (
        "charge",
        "invoice",
        "refund",
        "payment",
        "billing",
        "billed",
        "price",
        "subscription",
    ),
    IssueCategory.DELIVERY: ("deliver", "shipping", "shipment", "parcel", "package", "courier", "tracking"),
    IssueCategory.ACCOUNT: ("login", "log in", "password", "account", "sign in", "locked out", "two-factor"),
    IssueCategory.PRODUCT: (
        "broken",
        "defect",
        "damaged",
        "faulty",
        "stopped working",
        "doesn't work",
        "crack",
    ),
}
URGENCY_KEYWORDS: dict[Urgency, tuple[str, ...]] = {
    Urgency.CRITICAL: (
        "lawyer",
        "legal",
        "lawsuit",
        "chargeback",
        "fraud",
        "unsafe",
        "injur",
        "fire",
        "data breach",
    ),
    Urgency.HIGH: ("urgent", "immediately", "asap", "cancel", "unacceptable", "third time", "still waiting"),
    Urgency.LOW: ("suggestion", "wondering", "feedback", "would be nice", "just a question"),
}

_BULLET = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+")
_CUSTOMER_PREFIX = re.compile(r"^(?:from|customer)\s*[:\-]\s*(?P<name>[^\n:]{2,60}?)\s*(?:\n|[:\-]\s)", re.I)
_SENTENCE_END = re.compile(r"(?<=[.!?])\s")


@dataclass(frozen=True)
class Complaint:
    customer_name: str | None
    title: str
    summary: str
    category: IssueCategory
    urgency: Urgency


def split_complaints(text: str) -> list[str]:
    """One complaint per paragraph; a paragraph made of bullet lines holds one complaint per bullet."""
    complaints: list[str] = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [line for line in block.splitlines() if line.strip()]
        if len(lines) > 1 and all(_BULLET.match(line) for line in lines):
            complaints.extend(_BULLET.sub("", line).strip() for line in lines)
        elif lines:
            complaints.append(_BULLET.sub("", "\n".join(line.strip() for line in lines)).strip())
    return [c for c in complaints if c]


def _first_match[KeyT](text: str, keywords: dict[KeyT, tuple[str, ...]]) -> KeyT | None:
    lowered = text.lower()
    return next((key for key, words in keywords.items() if any(word in lowered for word in words)), None)


def _title(body: str) -> str:
    sentence = _SENTENCE_END.split(body, maxsplit=1)[0].strip()
    if len(sentence) <= MAX_TITLE_LENGTH:
        return sentence
    return sentence[:MAX_TITLE_LENGTH].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def read_complaint(text: str) -> Complaint:
    customer_name = None
    body = text
    match = _CUSTOMER_PREFIX.match(text)
    if match:
        customer_name = match.group("name").strip()
        body = text[match.end() :].strip()
    return Complaint(
        customer_name=customer_name,
        title=_title(body),
        summary=body[:MAX_SUMMARY_LENGTH],
        category=_first_match(body, CATEGORY_KEYWORDS) or IssueCategory.OTHER,
        urgency=_first_match(body, URGENCY_KEYWORDS) or Urgency.NORMAL,
    )
