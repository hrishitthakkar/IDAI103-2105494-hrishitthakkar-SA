"""CoachBot AI: a virtual coach for young athletes, built with Streamlit and Gemini."""

import re
from datetime import datetime
from html import escape
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from google import genai

from coachbot import lab
from coachbot.data import (CLEARED, DAYS, DIETS, ENERGY, GOALS, INJURY_STATUS, INTENSITY, LANGUAGES, LEVELS,
                           NO_INJURY, SORENESS, SPORTS, STYLES, VOICES)
from coachbot.engine import DEFAULT_MODEL, TOP_P, CoachError, ask_coach, uses_temperature
from coachbot.pitch import board_svg, field_svg
from coachbot.prompts import FEATURES, PROMPT_V1, SYSTEM_PROMPT
from coachbot.safety import food_warnings, injury_warnings, load_summary, readiness, stop_reason

ROOT = Path(__file__).parent
PLANS_PER_VISIT = 25
REPO = "https://github.com/hrishitthakkar/IDAI103-2105494-hrishitthakkar-SA"
FOOD_GOALS = ["Eat enough for training and growth", "Build strength", "Recover well from injury",
              "Have energy on match day"]
QUICK_CHANGES = ["Make it easier", "Make it harder", "Make it shorter", "Use no equipment", "Explain it more simply"]

# Starting answers. Every key is also a widget key, so example players can fill the form.
DEFAULTS = {"p_sport": "Cricket", "p_age": 15, "p_level": "School team", "p_goal": GOALS[0],
            "p_language": "English", "p_injury_status": NO_INJURY, "p_injury": "", "p_intensity": "Moderate",
            "p_style": STYLES[0], "p_voice": "Friendly", "p_diet": "Vegetarian", "p_allergies": "", "p_food_goal": FOOD_GOALS[0],
            "p_sleep": 8.0, "p_soreness": "None", "p_energy": "Okay", "feature": "workout",
            "i_skill": "", "i_feeling": "", "i_situation": "", "i_minutes": 45, "i_degrees": 34}
EXAMPLES = {
    "Bowler with a knee strain": {
        "p_sport": "Cricket", "position_Cricket": "Fast bowler", "p_goal": "Come back from injury",
        "p_injury_status": CLEARED, "p_injury": "mild knee strain two weeks ago", "feature": "comeback"},
    "Nervous 14-year-old midfielder": {
        "p_sport": "Football", "position_Football": "Midfielder", "p_age": 14, "p_goal": "Prepare for a tournament",
        "feature": "mindset", "i_feeling": "I freeze when people watch me"},
    "New kabaddi raider": {
        "p_sport": "Kabaddi", "position_Kabaddi": "Raider", "p_level": "Just starting", "p_goal": "Improve technique",
        "feature": "tactics", "i_skill": "touching a corner defender and getting back safely"},
    "Jain shuttler with a nut allergy": {
        "p_sport": "Badminton", "position_Badminton": "Singles player", "p_diet": "Jain", "p_allergies": "peanuts",
        "feature": "food"},
}

st.set_page_config(page_title="CoachBot AI", page_icon=":material/sports:", layout="wide")
st.html("""<style>
  .block-container {max-width: 1120px; padding-top: 4rem;}
  h1 {font-size: clamp(2.5rem, 7vw, 3.6rem) !important; line-height: 1 !important; padding-bottom: .4rem !important;}
  .headline {font: 600 1.7rem/1.25 'Barlow Condensed', sans-serif; max-width: 46rem; margin: 0 0 .6rem;}
  .next {background: #FFC72C; color: #14213D; border-radius: 6px; padding: .9rem 1.1rem; font-size: 1.05rem;}
  .next b {display: block;}
  .today {display: flex; gap: .6rem; align-items: center; font-weight: 600;}
  .today i {width: .95rem; height: .95rem; border-radius: 50%; flex: none;}
</style>""")


def secret(name, default=None):
    try:
        return st.secrets.get(name, default)
    except FileNotFoundError:
        return default


@st.cache_resource
def get_client(key: str) -> genai.Client:
    return genai.Client(api_key=key)


API_KEY = str(secret("GEMINI_API_KEY", "")).strip()
MODEL = secret("GEMINI_MODEL", DEFAULT_MODEL)
state = st.session_state
for name, value in {"plans": [], "log": [], "asked": 0, **DEFAULTS}.items():
    state.setdefault(name, value)
for name in list(state):  # keep form answers when the player visits another page
    if name.startswith(("p_", "i_", "position_", "load_")) or name == "feature":
        state[name] = state[name]


def key_problem() -> str:
    """Say exactly what is wrong with the key, without ever showing it."""
    if not API_KEY:
        return "CoachBot is not connected to Gemini yet. Add GEMINI_API_KEY in the app's secrets."
    if API_KEY.startswith("paste-"):
        return "The example text is still in place of the Gemini key. Put the real key in the app's secrets."
    if " " in API_KEY or len(API_KEY) < 20:
        return "The Gemini key looks incomplete. Copy the whole key into the app's secrets again."
    return ""


def use_example(name: str):
    for key, value in {**DEFAULTS, **EXAMPLES[name]}.items():
        state[key] = value
    state.current = None


# ---------------------------------------------------------------- Player form

def pair():
    """Two columns per row keeps questions in the right order on phones."""
    return st.columns(2)


def profile_form() -> dict:
    left, right = st.columns([5, 6], gap="large")
    with left:
        st.subheader("Your player profile")
        a, b = pair()
        sport = a.selectbox("Sport", list(SPORTS), key="p_sport")
        position = b.selectbox("Position or event", list(SPORTS[sport]), key=f"position_{sport}")
        a, b = pair()
        age = a.number_input("Age", 10, 19, key="p_age")
        level = b.selectbox("Level", LEVELS, key="p_level")
        a, b = pair()
        goal = a.selectbox("Main goal", GOALS, key="p_goal")
        language = b.selectbox("Answer in", LANGUAGES, key="p_language")
        injury_status = st.selectbox("Any injury or pain?", INJURY_STATUS, key="p_injury_status")
        injury = ""
        if injury_status != NO_INJURY:
            injury = st.text_input("Where is it, and what happened?", max_chars=200, key="p_injury",
                                   placeholder="Example: mild knee strain from bowling, two weeks ago")
    with right:
        st.image(field_svg(sport, position), width="stretch")
        with st.expander("Training, food and coaching style"):
            a, b = pair()
            intensity = a.select_slider("Effort", INTENSITY, key="p_intensity")
            style = b.selectbox("Training style", STYLES, key="p_style")
            a, b = pair()
            diet = a.selectbox("Diet", DIETS, key="p_diet")
            allergies = b.text_input("Allergies", max_chars=120, placeholder="Example: peanuts, milk", key="p_allergies")
            a, b = pair()
            food_goal = a.selectbox("Food goal", FOOD_GOALS, key="p_food_goal")
            voice = b.selectbox("How should your coach talk?", list(VOICES), key="p_voice")
            has_target = st.checkbox("A dietitian gave me a calorie target")
            calories = st.number_input("Calories a day", 1800, 5000, 2500, 50) if has_target else None

    st.subheader("How is your body today?")
    a, b, c, d = st.columns(4, gap="medium")
    sleep = a.slider("Hours you slept", 3.0, 12.0, step=0.5, format="%.1f", key="p_sleep")
    soreness = b.select_slider("Soreness", SORENESS, key="p_soreness")
    energy = c.select_slider("Energy", ENERGY, key="p_energy")
    today = readiness(sleep, soreness, energy)
    colour = {"green": "#2E9E5B", "amber": "#F2A100", "red": "#D0342C"}[today["light"]]
    d.html(f'<div class="today"><i style="background:{colour}"></i>{today["label"]}</div><div>{today["rule"]}</div>')
    return dict(sport=sport, position=position, age=age, level=level, goal=goal, language=language,
                injury_status=injury_status, injury=injury, intensity=intensity, style=style, diet=diet,
                allergies=allergies, food_goal=food_goal, calories=calories, sleep=sleep, soreness=soreness,
                energy=energy, voice=voice)


def week_chart(minutes):
    fig = go.Figure(go.Bar(x=DAYS, y=minutes, marker_color="#2340C7", text=minutes, textposition="outside",
                           cliponaxis=False, hovertemplate="%{x}: %{y} minutes<extra></extra>"))
    fig.update_layout(height=230, margin=dict(l=0, r=0, t=24, b=0), bargap=.35, yaxis=dict(visible=False),
                      xaxis=dict(fixedrange=True), font=dict(family="Barlow", size=14, color="#14213D"))
    st.plotly_chart(fig, config={"displayModeBar": False})


def plate_chart(plate, key: str):
    parts = plate.model_dump()
    total = sum(parts.values())
    if total <= 0 or min(parts.values()) < 0:
        return
    names = [k.replace("_", " ").capitalize() for k in parts]
    share = [round(100 * v / total) for v in parts.values()]
    fig = go.Figure(go.Bar(x=share[::-1], y=names[::-1], orientation="h", marker_color="#2340C7",
                           text=[f"{v}%" for v in share[::-1]], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{x}%<extra></extra>"))
    fig.update_layout(height=200, margin=dict(l=0, r=40, t=4, b=0), bargap=.4, xaxis=dict(visible=False, fixedrange=True),
                      yaxis=dict(fixedrange=True, ticksuffix="  "), font=dict(family="Barlow", size=15, color="#14213D"))
    st.markdown("**What a training-day plate could look like**")
    st.plotly_chart(fig, config={"displayModeBar": False}, key=f"plate_{key}")


def feature_inputs(feature_id: str) -> dict:
    """Show only the questions this feature needs."""
    needs, values = FEATURES[feature_id]["inputs"], {}
    if "skill" in needs:
        values["skill"] = st.text_input("What do you want to get better at?", max_chars=200, key="i_skill",
                                        placeholder="Example: bowling yorkers in the last overs")
    if "feeling" in needs:
        values["feeling"] = st.text_input("How do you feel about the match?", max_chars=200, key="i_feeling",
                                          placeholder="Example: I get nervous and rush things")
    if "situation" in needs:
        values["situation"] = st.text_input("Which match situation?", max_chars=200, key="i_situation",
                                            placeholder="Example: defending a one-goal lead")
    if "space" in needs:
        values["space"] = st.selectbox("How much space do you have?",
                                       ["a small room", "a balcony or terrace", "a garden or quiet lane"])
    if "degrees" in needs:
        values["degrees"] = st.slider("Temperature outside (°C)", 10, 48, key="i_degrees")
    if "minutes" in needs:
        values["minutes"] = st.slider("How long will you train? (minutes)", 15, 120, step=5, key="i_minutes")
    if "week" in needs:
        st.write("How many minutes did you train each day this week? Put 0 for rest days.")
        with st.container(horizontal=True):
            for i, d in enumerate(DAYS):
                state.setdefault(f"load_{d}", 60 if i % 2 == 0 else 0)
            minutes = [int(st.number_input(d, 0, 300, step=10, key=f"load_{d}", width=118)) for d in DAYS]
        week_chart(minutes)
        totals = load_summary(minutes)
        st.write(f"**{totals['total_minutes']} minutes** over {totals['training_days']} days, with "
                 f"{totals['rest_days']} rest days. Most days in a row: {totals['longest_run_of_days']}.")
        values |= lab.week_inputs(minutes)
    return values


# ---------------------------------------------------------------- Making and changing plans

def make_plan(feature_id: str, profile: dict, inputs: dict, old: dict | None = None, change: str = ""):
    """Run the safety checks, ask Gemini, and save the plan. Shows a message if it cannot."""
    reason = stop_reason(profile, feature_id, " ".join([*map(str, inputs.values()), change]))
    if reason:
        if not old:
            state.current = None
        st.error(reason, icon=":material/front_hand:")
        return
    if key_problem():
        st.error(key_problem())
        return
    if state.asked >= PLANS_PER_VISIT:
        st.warning(f"You have made {PLANS_PER_VISIT} plans in this visit. Your saved ones are in My plans.")
        return
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = {"time": now, "feature": FEATURES[feature_id]["name"], "change": change}
    with st.spinner("Changing your plan..." if old else "Building your plan..."):
        try:
            result = ask_coach(get_client(API_KEY), feature_id, profile, inputs, model=MODEL,
                               previous=old["reply"] if old else None, change=change)
        except CoachError as error:
            state.log.append({**entry, "result": str(error)})
            st.error(str(error))
            return
    state.asked += 1
    entry |= {"result": "plan made", "rating": "", **{k: v for k, v in result.info.items() if k != "feature"}}
    state.log.append(entry)
    plan = dict(id=state.asked, feature=feature_id, name=FEATURES[feature_id]["name"], reply=result.reply,
                info=result.info, prompt=result.prompt, profile=profile, inputs=inputs, change=change,
                who=f"{profile['position']}, {profile['sport']}", log=entry,
                warnings=food_warnings(profile, result.reply.advice_text())
                + injury_warnings(profile, "\n".join(r.what for r in result.reply.plan)))
    state.plans.insert(0, plan)
    state.current = plan


def plain(text: str) -> str:
    """Stop stray symbols in an answer from turning into formatting."""
    for symbol in "\\`*_$[]~":
        text = text.replace(symbol, f"\\{symbol}")
    return text.replace("<", "&lt;").replace("\n", " ")


def bullets(items) -> str:
    return "\n".join(f"- {plain(i)}" for i in items)


def drawing_of(plan: dict) -> str:
    moves = getattr(plan["reply"], "board", None)
    return board_svg(plan["profile"]["sport"], moves) if moves else ""


def show_plan(plan: dict, key: str):
    reply = plan["reply"]
    st.subheader(plan["name"])
    if plan["change"]:
        st.caption(f"Changed: {plain(plan['change'])}")
    st.html(f'<p class="headline">{escape(reply.headline)}</p>')
    for warning in plan["warnings"]:
        st.warning(plain(warning), icon=":material/warning:")

    drawing = drawing_of(plan)
    if drawing:
        a, b = st.columns([3, 2], gap="large")
        a.image(drawing, width="stretch")
        who = {"you": "You", "teammate": "Teammate", "opponent": "Opponent", "ball": "Ball"}
        b.markdown("\n".join(f"{n}. **{who[m.who]}:** {plain(m.label)}" for n, m in enumerate(reply.board, 1)))
        b.caption("Yellow is you, white is your team, navy is the other team and dots are the ball. "
                  "The AI drew this, so treat it as a rough sketch.")
    if reply.plan:
        table = pd.DataFrame([{k: plain(v) for k, v in r.model_dump().items()} for r in reply.plan])
        table.columns = ["When", "What", "How much", "Why"]
        st.table(table.set_index("When"))
    if hasattr(reply, "plate"):
        plate_chart(reply.plate, f"{key}_{plan['id']}")
    if reply.sections:
        columns = st.columns(min(len(reply.sections), 2), gap="large")
        for i, section in enumerate(reply.sections):
            columns[i % len(columns)].markdown(f"**{plain(section.title)}**\n\n{bullets(section.points)}")
    if reply.watch_out:
        st.error(f"**Stop and get help if**\n\n{bullets(reply.watch_out)}")
    st.html(f'<div class="next"><b>Do this today</b>{escape(reply.next_step)}</div>')

    with st.container(horizontal=True, vertical_alignment="center"):
        st.download_button("Download to print or share", reply.as_page(plan["name"], plan["who"], drawing),
                           f"coachbot_{plan['feature']}.html", "text/html", key=f"download_{key}_{plan['id']}",
                           icon=":material/download:", on_click="ignore")
        st.write("Was this useful?")
        rating = st.feedback("thumbs", key=f"rating_{key}_{plan['id']}")
    if rating is not None:
        plan["log"]["rating"] = "useful" if rating else "not useful"
    with st.expander("How CoachBot made this"):
        st.write({k: v for k, v in plan["info"].items() if k != "feature"})
        st.code(plan["prompt"], language="text", wrap_lines=True)


def change_plan():
    """Let the player talk back to the coach about the plan on screen."""
    plan = state.current
    st.subheader("Want to change something?")
    with st.container(horizontal=True):
        quick = [c for c in QUICK_CHANGES if st.button(c, key=f"quick_{c}")]
    with st.form("change", clear_on_submit=True, border=False):
        typed = st.text_input("Or tell your coach", max_chars=200, placeholder="Example: swap the planks, they hurt my wrist")
        sent = st.form_submit_button("Change my plan")
    request = quick[0] if quick else typed.strip() if sent else ""
    if request:
        make_plan(plan["feature"], plan["profile"], plan["inputs"], plan, request)
        if state.current is not plan:
            st.rerun()


# ---------------------------------------------------------------- Pages

def coach_page():
    st.title("Your position. Your plan.")
    st.write("CoachBot builds training, food and match advice around where you play and how your body feels.")
    with st.container(horizontal=True, vertical_alignment="center"):
        st.write("Try an example:")
        for name in EXAMPLES:
            st.button(name, key=f"example_{name}", on_click=use_example, args=(name,))
    profile = profile_form()

    st.subheader("What do you need today?")
    feature_id = st.pills("What do you need today?", list(FEATURES), key="feature", required=True,
                          format_func=lambda f: FEATURES[f]["name"], label_visibility="collapsed")
    st.write(FEATURES[feature_id]["blurb"] + ".")
    inputs = feature_inputs(feature_id)
    asked = st.button("Make my plan", type="primary", icon=":material/sports:")
    st.caption("CoachBot is an AI and can be wrong. It is not a doctor. Check plans with a coach or parent, "
               "and do not type names, phone numbers or addresses.")
    if asked:
        make_plan(feature_id, profile, inputs)
    if state.get("current"):
        st.divider()
        show_plan(state.current, "current")
        change_plan()


def plans_page():
    st.title("My plans")
    if not state.log:
        st.write("No plans yet. Make one on the Coach page and it will be kept here until you close the tab.")
        return
    st.write("These are kept until you close the tab. Download any you want to keep.")
    for i, plan in enumerate(state.plans):
        with st.expander(f"{plan['name']} for {plan['who']}", expanded=i == 0):
            show_plan(plan, "saved")
    with st.expander("Activity log"):
        log = pd.DataFrame(state.log)
        st.dataframe(log, hide_index=True)
        st.download_button("Download log", log.to_csv(index=False), "coachbot_log.csv", "text/csv", on_click="ignore")


@st.cache_data
def readme_sections() -> dict:
    """Read the README so the app and GitHub always show the same research and results."""
    text = re.sub(r"<!--.*?-->", "", (ROOT / "README.md").read_text(encoding="utf-8"), flags=re.S)
    blocks = re.split(r"^## (?:\d+\. )?", text, flags=re.M)[1:]
    return {title.strip(): body.strip() for title, body in (b.split("\n", 1) for b in blocks)}


def about_page():
    st.title("How CoachBot works")
    section = readme_sections()
    problem, research, prompts, settings, testing, safety = st.tabs(
        ["Problem", "Research", "Prompts", "Settings", "Test results", "Safety and limits"])
    problem.markdown(section["The problem"])
    research.markdown(section["Research findings and how they shaped the app"])
    research.subheader("References")
    research.markdown(section["References"].split("**AI assistance:**")[0])
    with prompts:
        st.write("Every request also carries the player's profile, how they feel today and the answer format. "
                 "Words in curly brackets come from the player's answers.")
        with st.expander("System prompt, sent with every request"):
            st.code(SYSTEM_PROMPT, language="text", wrap_lines=True)
        for key, feature in FEATURES.items():
            with st.expander(feature["name"]):
                st.markdown("**Final prompt**")
                st.code(feature["prompt"], language="text", wrap_lines=True)
                st.markdown("**First version**")
                st.code(PROMPT_V1[key], language="text", wrap_lines=True)
                st.write(f"Temperature: {feature['temperature']}")
    settings.markdown(section["Model and settings"])
    with testing:
        # The evidence folder lives on GitHub, so point its links there.
        st.markdown(section["Testing and results"].replace("](evidence/", f"]({REPO}/blob/main/evidence/"))
        answers = sorted((ROOT / "evidence" / "outputs").glob("*.md"))
        if answers:
            chosen = st.selectbox("Read a full answer from the tests", answers, format_func=lambda f: f.stem)
            st.markdown(chosen.read_text(encoding="utf-8").split("<details>")[0])
    safety.markdown(section["Safety"])
    safety.subheader("Limits")
    safety.markdown(section["Limits"])


def compare_settings():
    st.subheader("Compare two temperatures")
    if not uses_temperature(MODEL):
        st.write(f"`{MODEL}` ignores temperature. Use `{DEFAULT_MODEL}` to compare.")
        return
    cases = {c["id"]: c for c in lab.CASES if "blocked" not in c["why"]}
    a, b, c = st.columns([2, 1, 1])
    chosen = a.selectbox("Test player", list(cases), format_func=lambda i: f"{i} "
                         f"{FEATURES[cases[i]['feature']]['name']}: {cases[i]['why'].lower()}")
    temperatures = [b.slider("First", 0.0, 2.0, 0.2, 0.1), c.slider("Second", 0.0, 2.0, 1.0, 0.1)]
    if st.button("Compare"):
        case = cases[chosen]
        try:
            with st.spinner("Asking twice..."):
                state.compare = [ask_coach(get_client(API_KEY), case["feature"], case["profile"], case["inputs"],
                                           model=MODEL, temperature=t) for t in temperatures]
        except CoachError as error:
            st.error(str(error))
            return
    if "compare" in state:
        one, two = state.compare
        st.write(f"The two answers share **{lab.overlap(one.reply.as_text(), two.reply.as_text())}%** of their words.")
        for column, result in zip(st.columns(2, gap="large"), (one, two)):
            column.markdown(f"**Temperature {result.info['temperature']}**\n\n{plain(result.reply.headline)}\n\n"
                            + bullets(f"{r.when}: {r.what}, {r.amount}" for r in result.reply.plan))


def lab_page():
    st.title("Test lab")
    if key_problem():
        st.error(key_problem())
        return
    st.subheader("Run every test")
    runs = lab.planned_runs(MODEL)
    st.write(f"Runs {len(runs)} tests with `{MODEL}` (top_p {TOP_P} unless a test changes it): every feature, unsafe "
             "requests, old prompts against new ones, and different settings. It takes several minutes. "
             "Keep this tab open.")
    if st.button("Run all tests", type="primary"):
        bar = st.progress(0.0, "Starting")
        try:
            state.lab = lab.run_all(get_client(API_KEY), MODEL, lambda n, total, label: bar.progress(
                (n - 1) / total, f"{n} of {total}: {label}"))
        except CoachError as error:
            st.error(str(error))
        bar.empty()
    if "lab" in state:
        table, outputs = state.lab
        counts = table["result"].value_counts()
        st.write(f"**{counts.get('PASS', 0)} passed, {counts.get('FAIL', 0)} failed, "
                 f"{counts.get('ERROR', 0)} had an API error.**")
        st.dataframe(table[["case", "test", "feature", "result", "checks"]], hide_index=True)
        tuned = lab.tuning_table(table)
        if len(tuned):
            st.dataframe(tuned, hide_index=True)
        files = lab.evidence_files(table, outputs, (ROOT / "README.md").read_text(encoding="utf-8"))
        st.download_button("Download evidence", lab.make_zip(files), "coachbot_evidence.zip", type="primary",
                           on_click="ignore")
        st.write("Unzip it and upload the README and the evidence folder to your GitHub repository.")
    compare_settings()


pages = [st.Page(coach_page, title="Coach", icon=":material/sports:", default=True),
         st.Page(plans_page, title="My plans", icon=":material/bookmark:", url_path="plans"),
         st.Page(about_page, title="How it works", icon=":material/info:", url_path="about")]
if secret("SHOW_TEST_LAB", False):
    pages.append(st.Page(lab_page, title="Test lab", icon=":material/science:", url_path="lab"))
st.navigation(pages, position="top").run()
