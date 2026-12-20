"""Draws the player's field and marks their position on it."""

from html import escape

from .data import SPORTS

W, H = 600, 380
LINE = 'fill="none" stroke="#FFFFFF" stroke-width="3"'


def _football():
    return f"""
    <rect x="18" y="18" width="564" height="344" {LINE}/>
    <line x1="300" y1="18" x2="300" y2="362" {LINE}/>
    <circle cx="300" cy="190" r="50" {LINE}/>
    <rect x="18" y="95" width="88" height="190" {LINE}/><rect x="18" y="145" width="34" height="90" {LINE}/>
    <rect x="494" y="95" width="88" height="190" {LINE}/><rect x="548" y="145" width="34" height="90" {LINE}/>"""


def _hockey():
    return f"""
    <rect x="18" y="18" width="564" height="344" {LINE}/>
    <line x1="300" y1="18" x2="300" y2="362" {LINE}/>
    <line x1="159" y1="18" x2="159" y2="362" {LINE} stroke-dasharray="10 8"/>
    <line x1="441" y1="18" x2="441" y2="362" {LINE} stroke-dasharray="10 8"/>
    <path d="M18 80 A110 110 0 0 1 18 300" {LINE}/><path d="M582 80 A110 110 0 0 0 582 300" {LINE}/>"""


def _cricket():
    return f"""
    <ellipse cx="300" cy="190" rx="284" ry="176" {LINE}/>
    <ellipse cx="300" cy="190" rx="160" ry="118" {LINE} stroke-dasharray="10 8"/>
    <rect x="278" y="112" width="44" height="156" fill="#D9BE8C"/>
    <line x1="270" y1="128" x2="330" y2="128" {LINE}/><line x1="270" y1="252" x2="330" y2="252" {LINE}/>"""


def _basketball():
    return f"""
    <rect x="60" y="18" width="480" height="344" {LINE}/>
    <rect x="225" y="18" width="150" height="150" {LINE}/>
    <circle cx="300" cy="168" r="52" {LINE}/><circle cx="300" cy="44" r="11" {LINE}/>
    <path d="M100 18 V80 A204 204 0 0 0 500 80 V18" {LINE}/>"""


def _kabaddi():
    return f"""
    <rect x="30" y="18" width="540" height="344" {LINE}/>
    <line x1="30" y1="52" x2="570" y2="52" stroke="#FFFFFF" stroke-width="6"/>
    <line x1="30" y1="190" x2="570" y2="190" {LINE}/>
    <line x1="30" y1="250" x2="570" y2="250" {LINE} stroke-dasharray="10 8"/>
    <line x1="95" y1="18" x2="95" y2="362" {LINE}/><line x1="505" y1="18" x2="505" y2="362" {LINE}/>"""


def _badminton():
    return f"""
    <rect x="190" y="14" width="220" height="352" {LINE}/>
    <line x1="208" y1="14" x2="208" y2="366" {LINE}/><line x1="392" y1="14" x2="392" y2="366" {LINE}/>
    <line x1="176" y1="190" x2="424" y2="190" stroke="#FFFFFF" stroke-width="6"/>
    <line x1="190" y1="138" x2="410" y2="138" {LINE}/><line x1="190" y1="242" x2="410" y2="242" {LINE}/>
    <line x1="300" y1="14" x2="300" y2="138" {LINE}/><line x1="300" y1="242" x2="300" y2="366" {LINE}/>"""


def _athletics():
    lanes = "".join(
        f'<rect x="{18 + i * 17}" y="{18 + i * 17}" width="{564 - i * 34}" '
        f'height="{344 - i * 34}" rx="{172 - i * 17}" {LINE}/>'
        for i in range(5)
    )
    return f"""<rect x="86" y="86" width="428" height="208" rx="104" fill="#2E7D4F"/>{lanes}
    <rect x="200" y="222" width="130" height="13" fill="#D9BE8C"/>
    <path d="M400 160 L470 128 M400 160 L470 192" {LINE}/>"""


FIELDS = {
    "Football": ("#2E7D4F", _football),
    "Cricket": ("#2E7D4F", _cricket),
    "Hockey": ("#1F6FB2", _hockey),
    "Basketball": ("#B5683A", _basketball),
    "Kabaddi": ("#C2502E", _kabaddi),
    "Badminton": ("#1F7A63", _badminton),
    "Athletics": ("#A8432F", _athletics),
}


MOVE_COLOURS = {"you": "#FFC72C", "teammate": "#FFFFFF", "opponent": "#14213D", "ball": "#FFFFFF"}


def _free_spot(x: float, y: float, taken: list) -> tuple:
    """Move a marker just far enough that its number is not hidden behind another one."""
    for dx, dy in [(0, 0), (-36, 0), (36, 0), (0, -36), (0, 36), (-36, -36), (36, -36), (-36, 36), (36, 36), (-72, 0), (72, 0)]:
        spot = (x + dx, y + dy)
        inside = 18 <= spot[0] <= W - 18 and 18 <= spot[1] <= H - 18
        if inside and all((spot[0] - a) ** 2 + (spot[1] - b) ** 2 >= 34 ** 2 for a, b in taken):
            return spot
    return x, y


def board_svg(sport: str, moves: list) -> str:
    """Draws the AI's movement arrows on the field. Points outside the field are pulled back in."""
    colour, draw = FIELDS[sport]
    heads = "".join(
        f'<marker id="{k}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" '
        f'orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{c}"/></marker>'
        for k, c in MOVE_COLOURS.items())
    shapes, marks, taken = [], [], []
    for n, m in enumerate(moves, 1):
        x1, x2 = (min(max(v, 4), 96) * W / 100 for v in (m.x1, m.x2))
        y1, y2 = (min(max(v, 6), 94) * H / 100 for v in (m.y1, m.y2))
        c = MOVE_COLOURS[m.who]
        x1, y1 = _free_spot(x1, y1, taken)
        taken.append((x1, y1))
        if abs(x1 - x2) + abs(y1 - y2) > 12:
            dash = ' stroke-dasharray="4 8" stroke-linecap="round"' if m.who == "ball" else ""
            shapes.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{c}" stroke-width="5"'
                          f'{dash} marker-end="url(#{m.who})"/>')
        ink = "#FFFFFF" if m.who == "opponent" else "#14213D"
        marks.append(f'<circle cx="{x1}" cy="{y1}" r="{12 if m.who == "ball" else 16}" fill="{c}" stroke="{ink}" '
                     f'stroke-width="2"/><text x="{x1}" y="{y1 + 6}" text-anchor="middle" fill="{ink}" '
                     f'font-family="Barlow, sans-serif" font-size="17" font-weight="700">{n}</text>')
    return (f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}">'
            f'<defs>{heads}</defs><rect width="{W}" height="{H}" rx="8" fill="{colour}"/>'
            f'{draw()}{"".join(shapes)}{"".join(marks)}</svg>')


def field_svg(sport: str, position: str) -> str:
    colour, draw = FIELDS[sport]
    others = "".join(
        f'<circle cx="{x * W / 100}" cy="{y * H / 100}" r="7" fill="#FFFFFF" fill-opacity=".55"/>'
        for name, (x, y) in SPORTS[sport].items()
        if name != position
    )
    px, py = SPORTS[sport][position]
    cx, cy = px * W / 100, py * H / 100
    width = len(position) * 11 + 28
    label_x = min(max(cx - width / 2, 8), W - width - 8)
    label_y = cy + 24 if cy < 315 else cy - 56
    return f"""<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg"
      width="{W}" height="{H}">
      <rect width="{W}" height="{H}" rx="8" fill="{colour}"/>{draw()}{others}
      <circle cx="{cx}" cy="{cy}" r="17" fill="#FFC72C" stroke="#14213D" stroke-width="4"/>
      <rect x="{label_x}" y="{label_y}" width="{width}" height="32" rx="4" fill="#14213D"/>
      <text x="{label_x + width / 2}" y="{label_y + 22}" text-anchor="middle" fill="#FFFFFF"
        font-family="Barlow, sans-serif" font-size="19" font-weight="600">{escape(position)}</text>
    </svg>"""
