import re


RCA_PATTERNS = (
    r"why did kolkata(?:'s)? gmv (?:decline|drop|fall) in week[- ]21",
    r"what caused (?:the )?gmv (?:decline|drop|fall) in kolkata in week[- ]21",
    r"what (?:was|is) the root cause of kolkata(?:'s)? week[- ]21 gmv (?:decline|drop|fall)",
)


CAUSAL_PATTERNS = (
    r"what is the (?:estimated )?incremental roas of boost",
    r"what is boost(?:'s)? (?:estimated )?incremental roas",
    r"what is the (?:estimated )?incremental gmv of boost",
    r"how many incremental orders did boost generate",
    r"what is the (?:estimated )?incremental order count of boost",
)


def normalize_question(question):

    return " ".join(
        question.lower()
        .replace("\u2019", "'")
        .strip()
        .rstrip("?")
        .split()
    )


def detect_local_intent(question):

    if not isinstance(question, str):
        return None

    normalized = normalize_question(question)

    for pattern in RCA_PATTERNS:

        if re.fullmatch(pattern, normalized):
            return "rca"

    for pattern in CAUSAL_PATTERNS:

        if re.fullmatch(pattern, normalized):
            return "causal"

    return None
