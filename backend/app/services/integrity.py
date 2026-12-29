from datetime import datetime, timezone
from typing import Any, Dict, List

from app.models.report import Report

VALID_HAZARDS = {"oil_spill", "flooding", "storm_surge", "tsunami"}
TRUSTED_SOURCES = {"manual", "news", "sms", "live", "twitter", "reddit"}


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def run_integrity_checks(reports: List[Report]) -> Dict[str, Any]:
    """Evaluate report data quality and return a 0-100 summary."""
    total = len(reports)
    now = datetime.now(timezone.utc)

    missing_location = 0
    invalid_coords = 0
    bad_title = 0
    unknown_hazard = 0
    future_timestamps = 0
    untrusted_sources = 0
    duplicates = 0
    seen_title_days: set[tuple[str, str]] = set()
    flagged: List[Dict[str, Any]] = []
    rejected_ids: set[int] = set()

    for report in reports:
        issues: List[str] = []
        if report.lat is None or report.lng is None:
            missing_location += 1
            issues.append("Missing coordinates")
        elif not (-90.0 <= report.lat <= 90.0 and -180.0 <= report.lng <= 180.0):
            invalid_coords += 1
            rejected_ids.add(report.id)
            issues.append("Coordinates out of range")

        if not report.title or not (3 <= len(report.title.strip()) <= 255):
            bad_title += 1
            rejected_ids.add(report.id)
            issues.append("Title length invalid")

        if report.hazard_type not in VALID_HAZARDS:
            unknown_hazard += 1
            rejected_ids.add(report.id)
            issues.append("Unrecognised hazard type")

        created = _ensure_utc(report.created_at)
        if created > now:
            future_timestamps += 1
            rejected_ids.add(report.id)
            issues.append("Timestamp in future")

        if report.source not in TRUSTED_SOURCES:
            untrusted_sources += 1
            rejected_ids.add(report.id)
            issues.append("Untrusted source")

        day_key = (report.title.strip().lower(), created.strftime("%Y-%m-%d"))
        if day_key in seen_title_days:
            duplicates += 1
            issues.append("Duplicate post on same day")
        else:
            seen_title_days.add(day_key)

        if issues:
            flagged.append(
                {
                    "id": report.id,
                    "title": report.title,
                    "issue": ", ".join(issues),
                    "source": report.source,
                    "found": created.strftime("%Y-%m-%d"),
                    "action": "Quarantine" if report.id in rejected_ids else "Review",
                }
            )

    rejected = len(rejected_ids)
    valid = max(0, total - len({f["id"] for f in flagged}))
    checks = [
        {"name": "Coordinates within range", "passed": invalid_coords == 0, "issues": invalid_coords},
        {"name": "Title has at least 3 characters", "passed": bad_title == 0, "issues": bad_title},
        {"name": "Hazard type recognised", "passed": unknown_hazard == 0, "issues": unknown_hazard},
        {"name": "No duplicate posts on the same day", "passed": duplicates == 0, "issues": duplicates},
        {"name": "Timestamp not in the future", "passed": future_timestamps == 0, "issues": future_timestamps},
        {"name": "Source trusted", "passed": untrusted_sources == 0, "issues": untrusted_sources},
    ]
    quality_score = 100 if total == 0 else max(0, min(100, round(100 - ((missing_location * 3 + duplicates * 8 + rejected * 15) / total) * 4)))

    return {
        "quality_score": quality_score,
        "total": total,
        "valid": valid,
        "missing_location": missing_location,
        "duplicates": duplicates,
        "rejected": rejected,
        "checks": checks,
        "flagged": flagged[:20],
    }
