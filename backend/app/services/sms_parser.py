import re

KEYWORD_MAP = {
    "FLOOD": ("flooding", 3, "processed"),
    "OIL": ("oil_spill", 4, "alerted"),
    "SURGE": ("storm_surge", 4, "pending"),
    "TSUNAMI": ("tsunami", 5, "urgent"),
    "HELP": ("flooding", 4, "urgent"),
}


def mask_phone(raw_phone: str) -> str:
    """Mask sender phone keeping only the last 4 digits visible."""
    digits = re.sub(r"\D", "", raw_phone or "")
    last4 = digits[-4:] if len(digits) >= 4 else digits.zfill(4)
    return f"+1 •••• {last4}"


def parse_sms_body(body: str) -> dict:
    """Parse an inbound SMS like 'FLOOD Harbour Rd high water'."""
    cleaned = (body or "").strip()[:300]
    if not cleaned:
        return {
            "raw_text": "",
            "keyword": None,
            "hazard_type": None,
            "severity": 1,
            "status": "pending",
            "title": "Empty SMS",
            "location_hint": None,
        }

    tokens = cleaned.split()
    first = tokens[0].upper().strip(":,.-!")
    rest = " ".join(tokens[1:]).strip() if len(tokens) > 1 else cleaned

    if first in KEYWORD_MAP:
        hazard_type, severity, status = KEYWORD_MAP[first]
        return {
            "raw_text": cleaned,
            "keyword": first,
            "hazard_type": hazard_type,
            "severity": severity,
            "status": status,
            "title": f"SMS {first}: {rest}"[:120],
            "location_hint": rest[:120] if rest else None,
        }

    upper = cleaned.upper()
    for kw, (hazard_type, severity, status) in KEYWORD_MAP.items():
        if re.search(rf"\b{kw}\b", upper):
            return {
                "raw_text": cleaned,
                "keyword": kw,
                "hazard_type": hazard_type,
                "severity": severity,
                "status": "pending",
                "title": f"SMS {kw}: {cleaned}"[:120],
                "location_hint": None,
            }

    return {
        "raw_text": cleaned,
        "keyword": None,
        "hazard_type": None,
        "severity": 1,
        "status": "pending",
        "title": "Unclassified SMS",
        "location_hint": None,
    }
