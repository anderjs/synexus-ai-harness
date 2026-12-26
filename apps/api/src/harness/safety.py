import re


def redact(text: str) -> str:
    text = re.sub(
        r"-----BEGIN [^-]*PRIVATE KEY-----.*?(?:-----END [^-]*PRIVATE KEY-----|$)",
        "[REDACTED]",
        text,
        flags=re.DOTALL,
    )
    return re.sub(
        r"(?i)(?:bearer\s+|(?:password|token|secret|api[_-]?key)[\"']?\s*[:=]\s*[\"']?|sk-|ghp_|github_pat_)\S+",
        "[REDACTED]",
        text,
    ).replace("\x1b", "")
