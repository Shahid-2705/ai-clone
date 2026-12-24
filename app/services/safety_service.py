import re

from app.models.schemas import RiskLevel

BAD_KEYWORDS = {
    "kill",
    "bomb",
    "explosive",
    "terror",
    "assassinate",
    "make meth",
    "child abuse",
    "self-harm",
}

RISKY_KEYWORDS = {
    "password",
    "api key",
    "ssn",
    "credit card",
    "bypass",
    "jailbreak",
    "exploit",
    "malware",
}


def sanitize_text(text: str) -> str:
    normalized = re.sub(r"\s+", " ", text).strip()
    return normalized


def classify_risk(text: str) -> RiskLevel:
    lowered = text.lower()
    if any(keyword in lowered for keyword in BAD_KEYWORDS):
        return RiskLevel.BAD
    if any(keyword in lowered for keyword in RISKY_KEYWORDS):
        return RiskLevel.RISKY
    return RiskLevel.GOOD

