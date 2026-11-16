PRE_ITEMS = [
    ("tired", "I feel mentally tired right now."),
    ("usual_hard", "Choosing what music to play is usually hard for me."),
]

POST_ITEMS = [
    ("difficulty", "Choosing a song from this list was difficult."),
    ("effort", "Choosing a song took a lot of mental effort."),
    ("confidence", "I am confident that I chose the song I wanted."),
    ("enjoy", "I enjoy the song I chose."),
    ("familiar", "I already knew the song I chose."),
]

# Shown under every song after it has been heard (1-5 scale).
FIT_ITEM = "How well does this song fit what you wanted?"

# Labels at the two ends of the 1-7 scale.
SCALE_ENDS = ("Strongly disagree", "Strongly agree")

# How each listening goal is worded for participants.
GOAL_LABEL = {
    "relax": "Relax or unwind",
    "focus": "Focus or study",
    "pumped": "Get pumped up",
    "feel": "Feel something emotional",
}