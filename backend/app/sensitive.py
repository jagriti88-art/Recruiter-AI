"""Conservative filters for explicit protected-characteristic references."""
import re

SENSITIVE = re.compile(
    r"\b(gender|male|female|man|woman|men|women|sex|race|racial|ethnicity|ethnic|"
    r"religion|religious|caste|disability|disabled|age|aged|born|married|marital|"
    r"pregnant|pregnancy|sexual|orientation|nationality|citizenship|veteran)\b", re.I)


def contains_sensitive(text):
    return bool(SENSITIVE.search(text))


def remove_sensitive_sentences(text):
    return "\n".join(part for part in re.split(r"[\n.!?;]+", text)
                     if part.strip() and not contains_sensitive(part))
