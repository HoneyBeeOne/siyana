import re


def normalize_phone_number(value: str) -> str:
    """Normalize common Egyptian local and international phone formats."""
    digits = re.sub(r"\D", "", value or "")
    if digits.startswith("0020"):
        digits = digits[4:]
    elif digits.startswith("20") and len(digits) == 12:
        digits = digits[2:]
    if digits.startswith("0") and len(digits) == 11:
        digits = digits[1:]
    return digits
