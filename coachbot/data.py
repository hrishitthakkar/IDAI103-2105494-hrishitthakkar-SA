"""Choices shown in the app, plus where each position stands on the field.

Coordinates are percentages of the field drawing: (across, down).
"""

SPORTS = {
    "Cricket": {
        "Fast bowler": (50, 80),
        "Spin bowler": (54, 72),
        "Batter": (50, 37),
        "Wicketkeeper": (50, 23),
        "All-rounder": (45, 60),
        "Fielder": (80, 44),
    },
    "Football": {
        "Goalkeeper": (8, 50),
        "Centre-back": (23, 40),
        "Full-back": (26, 14),
        "Midfielder": (48, 50),
        "Winger": (72, 14),
        "Striker": (82, 50),
    },
    "Basketball": {
        "Point guard": (50, 78),
        "Shooting guard": (80, 62),
        "Small forward": (17, 50),
        "Power forward": (66, 34),
        "Centre": (43, 22),
    },
    "Kabaddi": {
        "Raider": (50, 40),
        "Left corner": (12, 84),
        "Right corner": (88, 84),
        "Left cover": (36, 76),
        "Right cover": (64, 76),
    },
    "Badminton": {
        "Singles player": (50, 72),
        "Doubles front court": (50, 60),
        "Doubles back court": (50, 88),
    },
    "Hockey": {
        "Goalkeeper": (6, 50),
        "Defender": (24, 36),
        "Midfielder": (48, 50),
        "Forward": (80, 42),
    },
    "Athletics": {
        "Sprinter": (50, 88),
        "Middle-distance runner": (12, 50),
        "Long-distance runner": (50, 12),
        "Long jumper": (40, 60),
        "Thrower": (66, 42),
    },
}

GOALS = [
    "Build stamina",
    "Get stronger",
    "Get faster",
    "Improve flexibility",
    "Improve technique",
    "Come back from injury",
    "Prepare for a tournament",
]
LEVELS = ["Just starting", "School team", "Club or academy", "District or state"]
INTENSITY = ["Easy", "Moderate", "Hard"]
STYLES = ["Short and varied", "Structured drills", "Game-based", "With a partner or team"]
VOICES = {
    "Friendly": "Speak like a warm, patient youth coach.",
    "High energy": "Speak like an upbeat coach firing up the team before a match. Keep the advice just as careful.",
    "Straight to the point": "Speak like a calm professional coach. Short, direct sentences and no pep talk.",
}
DIETS = ["Vegetarian", "Vegetarian with eggs", "Vegan", "Jain", "Non-vegetarian"]
LANGUAGES = ["English", "Hindi", "Gujarati"]

NO_INJURY = "No injury"
HEALED = "Old injury, fully healed"
CLEARED = "Recovering, a doctor or physio says I can train"
UNCHECKED = "It hurts and nobody has checked it"
INJURY_STATUS = [NO_INJURY, HEALED, CLEARED, UNCHECKED]

SORENESS = ["None", "A little", "A lot"]
ENERGY = ["Low", "Okay", "High"]

# What the AI needs to know to draw on each field. Athletics has no tactics drawing.
FIELD_GUIDE = {
    "Cricket": "Seen from above. The pitch runs from (50, 34), the batter's end, to (50, 66), the bowler's end.",
    "Football": "Seen from above. Your team attacks from left to right. Goals are at (3, 50) and (97, 50).",
    "Basketball": "Half court seen from above. The hoop is at (50, 12) and your team attacks towards it.",
    "Kabaddi": "Seen from above. The mid line is at y = 50 and the defending half is below it, with its "
               "baulk line at y = 66. The raider crosses from the top half.",
    "Badminton": "Seen from above. The net is at y = 50. Your side is below it. The court spans x 32 to 68.",
    "Hockey": "Seen from above. Your team attacks from left to right. Goals are at (3, 50) and (97, 50).",
}

DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
