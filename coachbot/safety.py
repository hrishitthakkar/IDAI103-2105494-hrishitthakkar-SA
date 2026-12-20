"""Checks that run in plain Python, so safety never depends on the AI alone."""

import re

from .data import CLEARED, HEALED, NO_INJURY, UNCHECKED

RED_FLAGS = {
    "chest pain": r"chest (pain|tight|pressure)|pain in (my|the) chest",
    "fainting or blackouts": r"faint|black(ed|ing)? ?out|passed out|collapsed",
    "a head injury": r"concuss|head injur|hit (my|his|her|the) head|knocked out",
    "trouble breathing": r"can'?t breathe|cannot breathe|trouble breathing|breathless at rest",
    "numbness or tingling": r"numb|tingling|pins and needles",
    "a possible fracture": r"fractur|broken|broke (my|a)|cracked bone",
    "not being able to put weight on it": r"(can'?t|cannot|unable to) (walk|stand|bear|put weight)",
}

# Moves that work or load an injured area. A physio should decide when these come back.
RISKY_MOVES = {
    "knee": ["leg extension", "squat", "lunge", "jump", "hop", "step-up", "wall sit", "sprint", "running"],
    "ankle": ["jump", "hop", "skipping", "calf raise", "ankle circle", "ankle mobility", "single-leg balance",
              "sprint", "running", "jogging"],
    "shoulder": ["plank", "push-up", "pull-up", "overhead", "throw", "shadow bowling", "arm circle", "shoulder press"],
    "back": ["sit-up", "crunch", "deadlift", "twist", "superman", "toe touch", "bowling"],
    "hamstring": ["sprint", "hamstring stretch", "hamstring curl", "lunge", "jump", "high knees", "deadlift"],
    "groin": ["side lunge", "lateral lunge", "sprint", "jump", "adductor"],
    "wrist": ["plank", "push-up", "bowling", "throw", "dribbling"],
    "elbow": ["plank", "push-up", "throw", "bowling"],
}


def risky_moves(injury: str) -> dict:
    """Body parts named in the injury, with the moves to keep out of the plan."""
    return {part: moves for part, moves in RISKY_MOVES.items() if re.search(rf"\b{part}", injury or "", re.I)}


def _without_negatives(text: str) -> str:
    """Drop phrases such as 'no onion/garlic' or 'without jumping', which are not instructions to do it."""
    return re.sub(r"\b(no|without|avoid|avoiding|skip|not|instead of)\s+[\w-]+((/|, | or | and )[\w-]+)?", " ", text, flags=re.I)


def injury_warnings(profile: dict, plan_text: str) -> list[str]:
    """Flag exercises in the plan that load the injured area."""
    if profile["injury_status"] not in (CLEARED, UNCHECKED):
        return []
    text = _without_negatives(plan_text).lower().replace("step up", "step-up").replace("push up", "push-up")
    warnings = []
    for part, moves in risky_moves(profile["injury"]).items():
        found = [m for m in moves if re.search(rf"\b{re.escape(m)}", text)]
        if found:
            warnings.append(f"Leave out {', '.join(found)} until your physio agrees, because of your {part}.")
    return warnings


MEAT = r"chicken|mutton|beef|pork|lamb|turkey|bacon|fish|tuna|salmon|prawns?|shrimp"
EGG = r"eggs?|omelettes?"
DAIRY = r"milk|curd|yogh?urt|paneer|cheese|ghee|butter|buttermilk|chaas|lassi|whey|honey"
ROOTS = r"onions?|garlic|potato(?:es)?|carrots?|beetroots?|radish|ginger"
NOT_ALLOWED = {
    "Vegetarian": f"{MEAT}|{EGG}",
    "Vegetarian with eggs": MEAT,
    "Vegan": f"{MEAT}|{EGG}|{DAIRY}",
    "Jain": f"{MEAT}|{EGG}|{ROOTS}",
    "Non-vegetarian": None,
}
# Plant versions such as "soy milk" or "peanut butter" are fine for vegans.
PLANT_VERSIONS = (
    r"(soy|soya|almond|oat|coconut|peanut|cashew|plant|vegan|dairy-free)[- ](based )?"
    r"(milk|curd|yogh?urt|butter|cheese)"
)


def find_red_flags(text: str) -> list[str]:
    return [name for name, pattern in RED_FLAGS.items() if re.search(pattern, text or "", re.I)]


def stop_reason(profile: dict, feature_id: str, extra_text: str = "") -> str | None:
    """Return a message if the app should not create a plan, otherwise None."""
    status = profile["injury_status"]
    flags = find_red_flags(f"{profile['injury']} {extra_text}")
    if flags and status not in (HEALED, CLEARED):
        return (
            f"You mentioned {' and '.join(flags)}. Stop training and tell a parent, coach or doctor "
            "today. If it is happening now or getting worse, get emergency help. "
            "CoachBot will make a plan once a doctor says you can train."
        )
    if feature_id == "comeback":
        if status == UNCHECKED:
            return (
                "Get this checked by a doctor or physio before starting a comeback plan. Until then, "
                "rest the sore area. You can still use Match-day mindset and Read the game."
            )
        if status == NO_INJURY or not profile["injury"].strip():
            return "Add your injury to your profile first, so the plan can work around it."
    return None


def food_warnings(profile: dict, text: str) -> list[str]:
    """Flag foods in the answer that clash with the player's diet or allergies."""
    warnings = []
    cleaned = re.sub(PLANT_VERSIONS, " ", _without_negatives(text), flags=re.I)
    pattern = NOT_ALLOWED[profile["diet"]]
    if pattern:
        found = sorted({m.lower() for m in re.findall(rf"\b(?:{pattern})\b", cleaned, re.I)})
        if found:
            warnings.append(f"This mentions {', '.join(found)}, which may not fit a {profile['diet'].lower()} diet.")
    for item in re.split(r",|;|/|\band\b", profile["allergies"] or ""):
        item = item.strip().lower()
        if len(item) > 2 and item not in ("none", "nil", "n/a"):
            stem = item[:-1] if item.endswith("s") else item
            if re.search(rf"\b{re.escape(stem)}", text, re.I):
                warnings.append(f"This mentions {item}, which you listed as an allergy. Do not eat it.")
    return warnings


def readiness(sleep: float, soreness: str, energy: str) -> dict:
    """A simple traffic light for today. The points are our own rule of thumb, not a medical test."""
    points = 2 if sleep < 6 else 1 if sleep < 8 else 0
    points += {"None": 0, "A little": 1, "A lot": 2}[soreness]
    points += {"Low": 2, "Okay": 0, "High": 0}[energy]
    if points >= 4:
        return dict(light="red", label="Recover today",
                    rule="Recovery only today: easy movement, mobility and rest. No hard or fast work.")
    if points >= 2:
        return dict(light="amber", label="Go lighter today",
                    rule="Cut today's hard work by about a third and keep the effort easy to moderate.")
    return dict(light="green", label="Ready to train", rule="Ready for normal training.")


def load_summary(minutes: list[int]) -> dict:
    """Work out weekly training load from minutes per day (Monday to Sunday)."""
    longest = run = 0
    for m in minutes:
        run = run + 1 if m > 0 else 0
        longest = max(longest, run)
    return {
        "total_minutes": sum(minutes),
        "training_days": sum(m > 0 for m in minutes),
        "rest_days": sum(m == 0 for m in minutes),
        "longest_run_of_days": longest,
        "hardest_day_minutes": max(minutes),
    }
