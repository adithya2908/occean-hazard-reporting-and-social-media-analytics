from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import math
from typing import Any, Dict, List

from app.models.report import Report


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def compute_hotspots(reports: List[Report], days: int = 30) -> List[Dict[str, Any]]:
    """Group geolocated reports into 5-degree cells and classify status."""
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days)
    midpoint = now - timedelta(days=days / 2)

    buckets: Dict[tuple[int, int], List[Report]] = defaultdict(list)
    for report in reports:
        if report.lat is None or report.lng is None:
            continue
        if _ensure_utc(report.created_at) < cutoff:
            continue
        cell_lat = int(math.floor(report.lat / 5.0) * 5)
        cell_lng = int(math.floor(report.lng / 5.0) * 5)
        buckets[(cell_lat, cell_lng)].append(report)

    results: List[Dict[str, Any]] = []
    for (cell_lat, cell_lng), items in buckets.items():
        count = len(items)
        avg_severity = round(sum(r.severity for r in items) / count, 2)
        dominant_hazard = Counter(r.hazard_type for r in items).most_common(1)[0][0]

        first_half = sum(1 for r in items if _ensure_utc(r.created_at) < midpoint)
        second_half = count - first_half

        if avg_severity >= 4.5 or count >= 10:
            status = "critical"
        elif second_half > first_half:
            status = "rising"
        else:
            status = "stable"

        named = [r.location_name for r in items if r.location_name]
        name = Counter(named).most_common(1)[0][0] if named else f"Sector {cell_lat:+d}°, {cell_lng:+d}°"
        center_lat = round(sum(r.lat for r in items if r.lat is not None) / count, 2)
        center_lng = round(sum(r.lng for r in items if r.lng is not None) / count, 2)

        results.append(
            {
                "name": name,
                "lat": center_lat,
                "lng": center_lng,
                "count": count,
                "hazard_type": dominant_hazard,
                "avg_severity": avg_severity,
                "status": status,
                "trend": "up" if status == "critical" else ("flat" if second_half == first_half else ("up" if second_half > first_half else "down")),
            }
        )

    status_rank = {"critical": 0, "rising": 1, "stable": 2}
    results.sort(key=lambda item: (status_rank[item["status"]], -item["count"], -item["avg_severity"]))
    return results
