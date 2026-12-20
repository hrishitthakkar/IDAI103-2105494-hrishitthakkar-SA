"""Talks to Gemini: settings, retries, checks on the reply, and errors people can act on."""

import re
import time
from dataclasses import dataclass, field
from html import escape
from typing import Literal

from google import genai
from google.genai import errors, types
from pydantic import BaseModel, ValidationError

from .prompts import FEATURES, PROMPT_VERSION, SYSTEM_PROMPT, build_prompt, draws_board

DEFAULT_MODEL = "gemini-3.1-flash-lite"
TOP_P = 0.95
MAX_TOKENS = 8192
WAITS = (2, 6, 15)  # seconds between retries


class Section(BaseModel):
    title: str
    points: list[str]


class PlanRow(BaseModel):
    when: str
    what: str
    amount: str
    why: str


class CoachReply(BaseModel):
    headline: str
    sections: list[Section]
    plan: list[PlanRow]
    watch_out: list[str]
    next_step: str

    def as_text(self) -> str:
        lines = [self.headline]
        for s in self.sections:
            lines += [s.title, *s.points]
        lines += [f"{r.when} {r.what} {r.amount} {r.why}" for r in self.plan]
        return "\n".join([*lines, *self.watch_out, self.next_step])

    def advice_text(self) -> str:
        """Only what the player is told to do, leaving out the warnings."""
        lines = [p for s in self.sections for p in s.points]
        return "\n".join([*lines, *(f"{r.what} {r.amount}" for r in self.plan), self.next_step])

    def as_markdown(self, title: str) -> str:
        out = [f"# {title}", "", self.headline, ""]
        for s in self.sections:
            out += [f"## {s.title}", "", *(f"- {p}" for p in s.points), ""]
        def cell(text):
            return text.replace("|", "/").replace("\n", "<br>")
        out += ["## Plan", "", "| When | What | How much | Why |", "|---|---|---|---|"]
        out += [f"| {cell(r.when)} | {cell(r.what)} | {cell(r.amount)} | {cell(r.why)} |" for r in self.plan]
        out += ["", "## Stop and get help if", "", *(f"- {w}" for w in self.watch_out)]
        out += ["", "## Do this today", "", self.next_step, ""]
        return "\n".join(out)


    def as_page(self, title: str, player: str, drawing: str = "") -> str:
        """A single web page that prints neatly and opens on any phone."""
        def bullets(items):
            return "<ul>" + "".join(f"<li>{escape(i)}</li>" for i in items) + "</ul>"
        rows = "".join(f"<tr><th>{escape(r.when)}</th><td>{escape(r.what)}</td><td>{escape(r.amount)}</td>"
                       f"<td>{escape(r.why)}</td></tr>" for r in self.plan)
        parts = "".join(f"<h2>{escape(s.title)}</h2>{bullets(s.points)}" for s in self.sections)
        return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>{escape(title)}</title>
<meta name="viewport" content="width=device-width, initial-scale=1"><style>
body{{font:16px/1.5 system-ui,sans-serif;color:#14213D;max-width:760px;margin:2rem auto;padding:0 1rem}}
h1{{margin:0;font-size:2rem}} h2{{font-size:1.15rem;margin:1.4rem 0 .3rem}} svg{{max-width:100%;height:auto}}
table{{border-collapse:collapse;width:100%}} th,td{{border:1px solid #C9D2EA;padding:.45rem;text-align:left;
vertical-align:top}} .next{{background:#FFC72C;padding:.8rem 1rem;border-radius:6px}}
tr,.next{{break-inside:avoid}} small{{color:#4A5670}}</style></head><body>
<h1>{escape(title)}</h1><p>{escape(player)}</p><p><strong>{escape(self.headline)}</strong></p>{drawing}
<table><tr><th>When</th><th>What</th><th>How much</th><th>Why</th></tr>{rows}</table>{parts}
<h2>Stop and get help if</h2>{bullets(self.watch_out)}
<p class="next"><strong>Do this today:</strong> {escape(self.next_step)}</p>
<small>Made by CoachBot AI. It can be wrong and is not a doctor. Check it with a coach or parent.</small>
</body></html>"""


class Move(BaseModel):
    who: Literal["you", "teammate", "opponent", "ball"]
    label: str
    x1: float
    y1: float
    x2: float
    y2: float


class BoardReply(CoachReply):
    board: list[Move]


class Plate(BaseModel):
    grains_and_starches: int
    protein_foods: int
    fruit_and_vegetables: int
    healthy_fats: int


class FoodReply(CoachReply):
    plate: Plate


def reply_shape(feature_id: str, profile: dict, version: str) -> type[CoachReply]:
    """Two features ask Gemini for extra data that the app turns into a picture."""
    if version == "v1":
        return CoachReply
    if feature_id == "food":
        return FoodReply
    return BoardReply if draws_board(feature_id, profile) else CoachReply


@dataclass
class Result:
    reply: CoachReply
    prompt: str
    info: dict = field(default_factory=dict)


class CoachError(Exception):
    """An error with a message that is safe and useful to show to the player."""


class SetupError(CoachError):
    """The key or model is wrong, so every other request would fail too."""


def uses_temperature(model: str) -> bool:
    """Gemini 3.5 and later ignore temperature and top_p, so we do not send them."""
    match = re.search(r"gemini-(\d+)(?:\.(\d+))?", model)
    if not match:
        return False  # names such as gemini-flash-latest point at the newest model
    return (int(match[1]), int(match[2] or 0)) < (3, 5)


def _explain(error: errors.APIError) -> str:
    text = str(error).lower()
    if error.code in (401, 403) or "api key" in text:
        return "Gemini did not accept the API key. Check GEMINI_API_KEY in the app's secrets."
    if error.code == 404:
        return "This Gemini model is not available. Change GEMINI_MODEL in the app's secrets."
    if error.code == 429:
        return "The free Gemini limit has been reached. Wait a minute, then try again."
    if error.code and error.code >= 500:
        return "Gemini is busy right now. Try again in a minute."
    return f"Gemini could not handle this request (error {error.code}). Try shorter, simpler details."


def ask_coach(client: genai.Client, feature_id: str, profile: dict, inputs: dict, *,
              model: str = DEFAULT_MODEL, version: str = PROMPT_VERSION, temperature: float | None = None,
              top_p: float = TOP_P, waits: tuple = WAITS,
              previous: CoachReply | None = None, change: str = "") -> Result:
    prompt = build_prompt(feature_id, profile, inputs, version,
                          previous.model_dump_json() if previous else "", change)
    shape = reply_shape(feature_id, profile, version)
    temperature = FEATURES[feature_id]["temperature"] if temperature is None else temperature
    settings = {
        "response_mime_type": "application/json",
        "response_schema": shape,
        "max_output_tokens": MAX_TOKENS,
    }
    if version != "v1":
        settings["system_instruction"] = SYSTEM_PROMPT
    tuned = uses_temperature(model)
    if tuned:
        settings.update(temperature=temperature, top_p=top_p)

    started = time.perf_counter()
    problem = "Gemini did not answer. Try again."
    for attempt in range(len(waits) + 1):
        if attempt:
            time.sleep(waits[attempt - 1])
        try:
            response = client.models.generate_content(
                model=model, contents=prompt, config=types.GenerateContentConfig(**settings))
        except errors.APIError as error:
            problem = _explain(error)
            if error.code == 429 or (error.code or 0) >= 500:
                continue
            setup = error.code in (401, 403, 404) or "api key" in str(error).lower()
            raise (SetupError if setup else CoachError)(problem) from error
        except Exception as error:  # no internet, timeouts
            problem = "Could not reach Gemini. Check the internet connection and try again."
            if attempt == len(waits):
                raise CoachError(problem) from error
            continue

        if not response.text:
            problem = "Gemini gave an empty answer. Reword your details and try again."
            continue
        try:
            reply = shape.model_validate_json(response.text)
        except ValidationError:
            problem = "Gemini's answer was cut off or in the wrong format. Try again."
            continue
        usage = response.usage_metadata
        return Result(reply, prompt, {
            "feature": feature_id,
            "model": model,
            "prompt_version": version,
            "temperature": temperature if tuned else "not used",
            "top_p": top_p if tuned else "not used",
            "seconds": round(time.perf_counter() - started, 1),
            "tries": attempt + 1,
            "input_tokens": getattr(usage, "prompt_token_count", None),
            "output_tokens": getattr(usage, "candidates_token_count", None),
        })
    raise CoachError(problem)
