PRE_ITEMS = [
    ("tired", "I feel mentally tired right now."),
    ("usual_hard", "Choosing what music to play is usually hard for me."),
]

POST_ITEMS = [
    ('empathy_needs', 'The system considered what I wanted from my listening experience.'),
    ('empathy_reflect', 'The recommendations reflected my expressed emotional needs.'),
    ('align_experience', 'The recommended songs matched the listening experience I was looking for.'),
    ('align_feeling', 'The recommendations were appropriate for how I wanted to feel.'),
    ('appropriate_pref', 'The recommended songs suited my music preferences.'),
    ('appropriate_goal', 'The recommended songs were relevant to my listening goal.'),
    ('satisfied', 'Overall, I was satisfied with the recommendations.'),
    ('use_again', 'I would use this music recommendation system again.'),
    ('difficulty', 'Choosing a song from this list was difficult.'),
    ('manageable', 'I found the song selection process manageable.'),
    ('effort', 'Choosing a song took a lot of mental effort.'),
    ('confidence', 'I am confident that I chose the song I wanted.'),
    ('enjoy', 'I enjoy the song I chose.'),
    ('familiar', 'I already knew the song I chose.'),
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