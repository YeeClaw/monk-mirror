"""Parsing of saved Canvas quiz results pages ("Save Page As → Web Page, Complete")."""

import logging
import re
from dataclasses import dataclass
from pathlib import Path

from bs4 import BeautifulSoup, Tag

log = logging.getLogger("monk")

HANDLED_TYPES = {"multiple_choice_question", "true_false_question"}
UNKNOWN_BACK = "UNKNOWN — review manually"


@dataclass
class Card:
    front: str
    back: str

    @property
    def flagged(self) -> bool:
        return self.back == UNKNOWN_BACK


def clean(text: str) -> str:
    """Collapse whitespace and strip tabs/newlines so text is TSV-safe."""
    return re.sub(r"\s+", " ", text).strip()


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def answer_text(answer: Tag) -> str:
    # Only look inside div.select_answer — each answer also carries hidden template
    # blocks that duplicate the text.
    for selector in ("div.select_answer .answer_text", "div.select_answer .answer_html"):
        el = answer.select_one(selector)
        if el is not None:
            text = clean(el.get_text(" ", strip=True))
            if text:
                return text
    return ""


def parse_points(question: Tag) -> tuple[float, float] | None:
    """Return (earned, possible) from the question's score line, if present."""
    points_el = question.select_one("div.user_points")
    if points_el is None:
        return None
    nums = re.findall(r"(\d+(?:\.\d+)?)", points_el.get_text())
    if len(nums) < 2:
        return None
    return float(nums[0]), float(nums[1])


def parse_quiz(path: Path) -> tuple[str, list[Card]]:
    """Parse one saved quiz page; return (title, cards).

    Canvas suppresses correct-answer markers on these pages, so the selected answer
    is only trusted as correct when the question scored full points; otherwise the
    card back is UNKNOWN_BACK.
    """
    with path.open(encoding="utf-8") as f:
        soup = BeautifulSoup(f, "lxml")

    title = clean(soup.title.get_text()) if soup.title else path.stem
    cards: list[Card] = []

    for i, q in enumerate(soup.select("div.display_question"), 1):
        qtype_el = q.select_one("span.question_type")
        qtype = qtype_el.get_text(strip=True) if qtype_el else "unknown"

        text_el = q.select_one("div.question_text")
        qtext = clean(text_el.get_text(" ", strip=True)) if text_el else ""
        if not qtext:
            log.warning("skipping question %d: it has no question text", i)
            continue

        if qtype not in HANDLED_TYPES:
            log.warning("skipping question %d: unhandled question type '%s'", i, qtype)
            continue

        options: list[str] = []
        selected: list[str] = []
        for a in q.select("div.answers div.answer"):
            opt = answer_text(a)
            if not opt:
                continue
            options.append(opt)
            if "selected_answer" in a.get_attribute_list("class"):
                selected.append(opt)

        if len(selected) != 1:
            log.warning("skipping question %d: expected exactly 1 selected answer, found %d",
                        i, len(selected))
            continue

        points = parse_points(q)
        if points is None:
            log.warning("flagging question %d for review: no score found", i)
            back = UNKNOWN_BACK
        elif points[0] < points[1]:
            earned, possible = points
            log.warning("flagging question %d for review: it scored %g/%g, "
                        "so the selected answer is not the correct one",
                        i, earned, possible)
            back = UNKNOWN_BACK
        else:
            back = selected[0]

        front = qtext + "<br><br>" + "".join(f"• {o}<br>" for o in options)
        cards.append(Card(front=front, back=back))

    return title, cards
