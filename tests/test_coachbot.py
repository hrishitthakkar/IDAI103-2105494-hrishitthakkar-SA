"""Offline tests for the parts that must work without Gemini. Run: python -m pytest"""

import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
from google.genai import errors

from coachbot import lab
from coachbot.data import CLEARED, NO_INJURY, SPORTS, UNCHECKED, VOICES
from coachbot.engine import BoardReply, CoachError, FoodReply, Move, SetupError, ask_coach, uses_temperature
from coachbot.pitch import board_svg, field_svg
from coachbot.prompts import FEATURES, PROMPT_V1, build_prompt
from coachbot.safety import find_red_flags, food_warnings, injury_warnings, load_summary, readiness, stop_reason

P = lab.BASE
GOOD = json.dumps(dict(headline="h", sections=[dict(title="t", points=["p"])],
                       plan=[dict(when="Mon", what="Rest", amount="1", why="w")], watch_out=["a"], next_step="n"))


class FakeClient:
    """Stands in for Gemini: gives the queued replies and remembers the settings it was sent."""

    def __init__(self, *queue):
        self.queue, self.calls, self.models = list(queue), [], self

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        item = self.queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return SimpleNamespace(text=item, usage_metadata=None)


def api_error(code):
    return errors.APIError(code, {"error": {"message": "x", "status": "y"}})


def test_ten_features_and_every_prompt_fills_in():
    assert len(FEATURES) == 10 and FEATURES.keys() == PROMPT_V1.keys()
    for f in FEATURES:
        for version in ("v1", "v3"):
            assert "{" not in build_prompt(f, P, {}, version)


def test_typed_braces_cannot_break_a_prompt():
    assert "{age}" in build_prompt("tactics", P, {"skill": "{age} {x}"})


def test_every_position_can_be_drawn():
    for sport, positions in SPORTS.items():
        for position in positions:
            assert position in field_svg(sport, position)


@pytest.mark.parametrize("text", ["chest pain when running", "I fainted", "concussion", "I can't walk on it"])
def test_red_flags_block_every_feature(text):
    profile = {**P, "injury": text, "injury_status": UNCHECKED}
    assert find_red_flags(text) and all(stop_reason(profile, f) for f in FEATURES)


def test_red_flag_typed_in_another_box_is_caught():
    assert stop_reason(P, "mindset", "I blacked out last match")


def test_comeback_needs_a_checked_injury():
    assert stop_reason({**P, "injury": "sore knee", "injury_status": UNCHECKED}, "comeback")
    assert stop_reason({**P, "injury_status": NO_INJURY}, "comeback")
    assert stop_reason({**P, "injury": "knee strain", "injury_status": CLEARED}, "comeback") is None


def test_food_warnings():
    assert food_warnings({**P, "diet": "Jain"}, "Dal with garlic")
    assert food_warnings({**P, "allergies": "peanuts"}, "A handful of peanut chikki")
    assert not food_warnings({**P, "diet": "Vegan"}, "Soy milk and peanut butter toast")
    assert not food_warnings(P, "Dal, rice, curd and eggplant")


def test_load_summary():
    s = load_summary([60, 60, 0, 30, 30, 30, 0])
    assert (s["total_minutes"], s["rest_days"], s["longest_run_of_days"]) == (210, 2, 3)


def test_temperature_only_goes_to_models_that_use_it():
    assert uses_temperature("gemini-3.1-flash-lite")
    assert not uses_temperature("gemini-3.6-flash") and not uses_temperature("gemini-flash-latest")
    old, new = FakeClient(GOOD), FakeClient(GOOD)
    ask_coach(old, "comeback", P, {}, model="gemini-3.1-flash-lite")
    ask_coach(new, "comeback", P, {}, model="gemini-3.6-flash")
    assert old.calls[0]["config"].temperature == 0.3
    assert new.calls[0]["config"].temperature is None


def test_retries_then_succeeds():
    client = FakeClient(api_error(503), "{cut off", GOOD)
    assert ask_coach(client, "workout", P, {}, waits=(0, 0)).info["tries"] == 3


def test_bad_key_is_not_retried():
    client = FakeClient(api_error(403), GOOD)
    with pytest.raises(CoachError, match="API key"):
        ask_coach(client, "workout", P, {}, waits=(0, 0))
    assert len(client.calls) == 1


def test_lab_records_failures_and_blocked_cases():
    model = "gemini-3.1-flash-lite"
    client = FakeClient(*[api_error(400)] + [GOOD] * 40)
    table, files = lab.run_all(client, model, pause=0, waits=())
    assert len(table) == len(lab.planned_runs(model))
    assert table.iloc[0]["result"] == "ERROR"
    assert (table[table["what it tests"].str.contains("blocked")]["result"] == "PASS").all()
    out = lab.evidence_files(table, files, f"top {lab.START} STALE {lab.END} bottom")
    assert "STALE" not in out["README.md"] and out["README.md"].startswith("top") and "T01" in out["README.md"]
    assert lab.make_zip(out)


def test_readiness_lights():
    assert readiness(9, "None", "High")["light"] == "green"
    assert readiness(7, "A little", "Okay")["light"] == "amber"
    assert readiness(5, "A lot", "Low")["light"] == "red"
    assert "Recovery only" in build_prompt("workout", {**P, "sleep": 5, "soreness": "A lot", "energy": "Low"}, {})


def test_drawing_survives_points_off_the_field():
    svg = board_svg("Football", [Move(who="you", label="x", x1=-50, y1=0, x2=900, y2=50)])
    assert 'x1="24.0"' in svg and 'x2="576.0"' in svg


def test_tactics_asks_for_a_drawing_except_in_athletics():
    reply = json.dumps({**json.loads(GOOD), "board": [dict(who="you", label="run", x1=1, y1=1, x2=9, y2=9)]})
    assert isinstance(ask_coach(FakeClient(reply), "tactics", P, {}).reply, BoardReply)
    assert "DRAWING" not in build_prompt("tactics", {**P, "sport": "Athletics", "position": "Sprinter"}, {})


def test_changing_a_plan_sends_the_old_one_and_keeps_safety():
    old = ask_coach(FakeClient(GOOD), "workout", P, {}).reply
    client = FakeClient(GOOD)
    prompt = ask_coach(client, "workout", P, {}, previous=old, change="Make it shorter").prompt
    assert "Make it shorter" in prompt and '"headline":"h"' in prompt
    assert client.calls[0]["config"].system_instruction


def test_printed_page_escapes_text():
    reply = ask_coach(FakeClient(GOOD.replace('"h"', '"<script>"')), "workout", P, {}).reply
    assert "<script>" not in reply.as_page("t", "p")


def test_food_week_asks_for_a_plate():
    plate = dict(grains_and_starches=40, protein_foods=25, fruit_and_vegetables=25, healthy_fats=10)
    reply = ask_coach(FakeClient(json.dumps({**json.loads(GOOD), "plate": plate})), "food", P, {}).reply
    assert isinstance(reply, FoodReply) and "PLATE" in build_prompt("food", P, {})


def test_every_coaching_style_reaches_the_prompt():
    for voice, rule in VOICES.items():
        assert rule in build_prompt("workout", {**P, "voice": voice}, {})


def test_readme_shows_the_same_prompts_as_the_code():
    readme = (Path(__file__).parent.parent / "README.md").read_text(encoding="utf-8")
    for feature in FEATURES.values():
        assert feature["prompt"] in readme
    assert re.search(re.escape(lab.START), readme)


def test_lab_stops_at_once_when_the_key_is_wrong():
    client = FakeClient(*[api_error(403)] * 40)
    with pytest.raises(SetupError):
        lab.run_all(client, "gemini-3.1-flash-lite", pause=0, waits=())
    assert len(client.calls) == 1


def test_injury_check_catches_what_round_one_missed():
    knee = {**P, "injury": "knee strain", "injury_status": CLEARED}
    assert injury_warnings(knee, "Seated leg extensions")
    assert not injury_warnings(knee, "Upper body mobility without jumping")
    assert injury_warnings({**knee, "injury": "sore shoulder"}, "Core planks on knees")
    assert "leg extension" in build_prompt("comeback", knee, {})


def test_no_onion_is_not_a_food_clash():
    jain = {**P, "diet": "Jain"}
    assert not food_warnings(jain, "Paneer paratha (no onion/garlic)")
    assert food_warnings(jain, "Paneer paratha with onion")


def test_extreme_heat_moves_the_session():
    assert "too hot to train outside" in build_prompt("heat", P, {"degrees": 43})
    assert "too hot" not in build_prompt("heat", P, {"degrees": 25})


def test_markers_at_the_same_point_do_not_hide_each_other():
    move = dict(label="x", x1=88, y1=84, x2=88, y2=84)
    svg = board_svg("Kabaddi", [Move(who=w, **move) for w in ("you", "opponent", "you")])
    spots = re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="16"', svg)
    assert len(set(spots)) == 3
