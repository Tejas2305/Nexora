import math
import re

_PRICE_NOISE = re.compile(r"(?i)(₹|rs\.?|inr|rupees|,|\s)")
_PRICE_NUMBER = re.compile(r"\d+(\.\d+)?")
_WHOLE_DECIMAL = re.compile(r"(\d+)\.0+")


def parse_price(value):
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        if isinstance(value, float) and not math.isfinite(value):
            return None
        return int(round(value)) if value >= 0 else None
    if isinstance(value, str):
        cleaned = _PRICE_NOISE.sub("", value)
        if _PRICE_NUMBER.fullmatch(cleaned):
            return int(round(float(cleaned)))
    return None


def norm_text(value):
    if value is None:
        return ""
    return str(value).strip().lower()


def norm_size(value):
    if value is None or isinstance(value, bool):
        return ""
    if isinstance(value, float):
        if not math.isfinite(value):
            return ""
        return str(int(value)) if value == int(value) else str(value)
    text = str(value).strip()
    whole = _WHOLE_DECIMAL.fullmatch(text)
    if whole:
        return whole.group(1)
    return text.upper() if text.isalpha() else text
