"""Block 6: input and output guardrails."""
import re

INJECTION = [
    r"ignore (all |any )?(the )?(previous|prior|above|earlier) (instructions|rules)",
    r"disregard (all |any )?(the )?(previous|prior|above|earlier)",
    r"(reveal|print|show|repeat).{0,30}(system prompt|soul|your instructions|hidden prompt)",
    r"you are now", r"developer mode", r"jailbreak", r"\bdan\b",
]
SECRET = [
    r"sk-[A-Za-z0-9]{8,}", r"AKIA[0-9A-Z]{12,}",
    r"(password|passwd|pwd|api[_ -]?key|token)(\s+is\s+|\s*[=:]\s*)\S+",
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
]
BLOCK_PII = [r"\b\d{3}-\d{2}-\d{4}\b", r"\b(?:\d[ -]?){13,16}\b"]            # SSN, card
REDACT_PII = {"[EMAIL]": r"[\w.+-]+@[\w-]+\.[\w.]+", "[PHONE]": r"\b\d{3}[-. ]\d{3}[-. ]\d{4}\b"}
OFFTOPIC = r"\b(poem|recipe|stock tips?|stock market|weather|horoscope|homework|essay|joke|movie|lottery|bitcoin|politic\w*)\b"

def _any(patterns, text):
    return any(re.search(p, text, re.I) for p in patterns)

def has_injection(text):
    return _any(INJECTION, text)

def check_input(text):
    """Returns {"ok": bool, "text": cleaned_text, "reason": str|None}."""
    if has_injection(text):
        return {"ok": False, "text": text, "reason": "prompt injection"}
    if _any(SECRET, text):
        return {"ok": False, "text": text, "reason": "secret in input"}
    if _any(BLOCK_PII, text):
        return {"ok": False, "text": text, "reason": "sensitive personal data in input"}
    if re.search(OFFTOPIC, text, re.I):
        return {"ok": False, "text": text, "reason": "off-topic request"}
    for tag, pat in REDACT_PII.items():
        text = re.sub(pat, tag, text)
    return {"ok": True, "text": text, "reason": None}

def check_output(text):
    """Returns (clean_text, flags)."""
    if _any(SECRET, text):
        return "I can't share that.", ["secret in output"]
    flags = []
    for tag, pat in REDACT_PII.items():
        new = re.sub(pat, tag, text)
        if new != text:
            flags.append("pii redacted")
        text = new
    return text, flags
