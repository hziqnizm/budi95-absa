"""The aspect and sentiment classes of the study, in the order the model uses."""

ASPECTS = ["Adequacy", "Eligibility", "General", "Government Trust", "Usage Process"]
SENTIMENTS = ["Negative", "Neutral", "Positive"]

ASPECT_COLORS = {
    "Adequacy": "#3B82F6",
    "Eligibility": "#8B5CF6",
    "General": "#F59E0B",
    "Government Trust": "#EC4899",
    "Usage Process": "#10B981",
}

ASPECT_DEFINITIONS = {
    "Eligibility": "who qualifies for the subsidy",
    "Adequacy": "whether the subsidy amount is sufficient",
    "Usage Process": "how to register and use the subsidy",
    "General": "overall views on the programme",
    "Government Trust": (
        "trust or distrust toward the government, its leadership, or "
        "political actors in connection with the program, including "
        "references to elections, political parties, and reversals of "
        "official statements"
    ),
}


def with_known_aspects(found):
    """The study aspects first, then any other aspect stored by an older analysis."""
    return ASPECTS + sorted(set(found) - set(ASPECTS))
