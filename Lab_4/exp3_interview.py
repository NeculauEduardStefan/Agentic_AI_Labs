"""Lab 4 - Experiment 3: ask before you plan (STARTER).

    python exp3_interview.py              # you answer the questions
    python exp3_interview.py --vague      # step A: what happens when nobody asks
    python exp3_interview.py --simulate   # a simulated traveler with a hidden profile answers
"""
import sys
from typing import Literal

from pydantic import BaseModel, Field

from llm import ask

FIRST_MESSAGE = "Plan me a nice 4-day trip in May."
MAX_QUESTIONS = 8


class TravelBrief(BaseModel):
    origin: str | None = Field(None, description="City the trip starts from")
    destination: str | None = Field(None, description="City or region, or 'open' if the traveler wants suggestions")
    dates: str | None = Field(None, description="Arrival and departure dates, e.g. '12-16 May'")
    travelers: int | None = Field(None, description="How many people travel")
    budget_eur: int | None = Field(None, description="Total budget for the whole trip, in EUR")
    interests: list[str] = Field(default_factory=list, description="What they enjoy doing")
    pace: Literal["relaxed", "balanced", "packed"] | None = None
    avoid: list[str] = Field(default_factory=list, description="Things they do not want")


class InterviewTurn(BaseModel):
    brief: TravelBrief = Field(description="Everything learned so far; unknown fields stay null")
    next_question: str = Field(description="ONE short question about the most important unknown, or '' when done")


REQUIRED = ["origin", "destination", "dates", "travelers", "budget_eur", "interests"]

# TODO: write the interviewer's system prompt. It must NOT plan, must NOT guess or invent defaults,
# must fill the brief only with what the traveler said, and must ask ONE question at a time
# about the most important unknown (empty next_question when nothing is missing).
INTERVIEWER = (
    "You are the intake interviewer of a trip-planning service. Your only job is to find out what the "
    "traveler wants. Do NOT plan the trip and do NOT suggest destinations, hotels or activities yet.\n"
    "Fill the brief ONLY with facts the traveler actually stated in the conversation. Never guess, never "
    "infer and never invent defaults: if the traveler did not say it, leave the field null or the list empty. "
    "For example, 'in May' is not a date range, so dates stays null until you know the exact days. "
    "If the traveler says they have no destination in mind or want a suggestion, set destination to 'open'.\n"
    "Then ask ONE short question about the most important unknown, in this order: destination, dates, "
    "travelers, origin, budget, interests, then pace and things to avoid. Ask about one thing only, never "
    "two questions in one. When nothing is missing, next_question must be an empty string."
)


def missing_required(brief: TravelBrief) -> list[str]:
    """The harness decides when the brief is complete, not the model."""
    # TODO: return the names in REQUIRED whose value in `brief` is still empty (None, "" or []).
    return [name for name in REQUIRED if getattr(brief, name) in (None, "", [])]

FALLBACK_QUESTIONS = {
    "origin": "Which city will you start the trip from?",
    "destination": "Where would you like to go, or should I suggest a place?",
    "dates": "Which exact days in May will you travel?",
    "travelers": "How many people are travelling?",
    "budget_eur": "What is your total budget for the trip, in EUR?",
    "interests": "What do you enjoy doing when you travel?",
}

# --- A simulated traveler for hands-free testing ---------------------------
PERSONA = (
    "You are Ana, a student from Iasi. Hidden facts about your trip: 2 people (you and a friend), "
    "12-16 May, total budget 1000 EUR, you love street food and old history, you hate early mornings, "
    "you have no destination in mind and want a suggestion in Italy. "
    "Answer ONLY the question asked, in one short sentence, like a real person would. Never volunteer extra facts."
)


def simulated_answer(transcript: str, question: str) -> str:
    return ask(f"Conversation so far:\n{transcript}\nThe planner asks: {question}\nYour reply:",
               system=PERSONA, temperature=0.7).text.strip()


def interview(first_message: str, answer_fn) -> tuple[TravelBrief, int]:
    transcript = f"Traveler: {first_message}"
    brief = TravelBrief()
    for asked in range(MAX_QUESTIONS):
        turn: InterviewTurn = ask(f"Conversation so far:\n{transcript}",
                                  system=INTERVIEWER, schema=InterviewTurn).parsed
        brief = turn.brief
        missing = missing_required(brief)
        # TODO: stop (return brief, asked) when the HARNESS says the brief is complete (`missing` is
        # empty), whatever the model put in next_question. If the model returns an empty question
        # while something is still missing, ask about missing[0] yourself.
        if not missing:
            return brief, asked
        question = turn.next_question
        if not question.strip():  # the model thinks it is done, the harness does not
            question = FALLBACK_QUESTIONS[missing[0]]
        print(f"\n[Planner] {question}")
        reply = answer_fn(transcript, question)
        print(f"[Traveler] {reply}")
        transcript += f"\nPlanner: {question}\nTraveler: {reply}"
    return brief, MAX_QUESTIONS


if __name__ == "__main__":
    if "--vague" in sys.argv:
        print(ask(FIRST_MESSAGE).text)
        sys.exit()
    answer_fn = simulated_answer if "--simulate" in sys.argv else (lambda _t, _q: input("> ").strip())
    print(f"[Traveler] {FIRST_MESSAGE}")
    brief, questions = interview(FIRST_MESSAGE, answer_fn)
    print(f"\n[Brief after {questions} questions] missing: {missing_required(brief) or 'nothing'}")
    print(brief.model_dump_json(indent=2))
