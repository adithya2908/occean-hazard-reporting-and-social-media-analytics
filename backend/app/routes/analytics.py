from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import math
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.report import Report
from app.services.hotspots import compute_hotspots

router = APIRouter(prefix="/analytics", tags=["Analytics"])


def _ensure_utc(dt: datetime) -> datetime:
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


@router.get("/summary")
def analytics_summary(
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    all_reports = db.query(Report).all()
    window = [r for r in all_reports if _ensure_utc(r.created_at) >= cutoff]
    by_type = dict(Counter(r.hazard_type for r in window))
    by_source = dict(Counter(r.source for r in window))
    sentiments = [r.sentiment for r in window if r.sentiment is not None]
    avg_sentiment = round(sum(sentiments) / len(sentiments), 2) if sentiments else 0.0
    top_hazard = max(by_type.items(), key=lambda x: x[1])[0] if by_type else None
    week_cutoff = datetime.now(timezone.utc) - timedelta(days=7)
    this_week = sum(1 for r in all_reports if _ensure_utc(r.created_at) >= week_cutoff)
    return {
        "total": len(window),
        "all_time_total": len(all_reports),
        "this_week": this_week,
        "by_type": by_type,
        "by_source": by_source,
        "avg_sentiment": avg_sentiment,
        "top_hazard": top_hazard,
    }


@router.get("/trend")
def analytics_trend(
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    today = datetime.now(timezone.utc).date()
    start = today - timedelta(days=days - 1)
    counts: Dict[str, int] = defaultdict(int)
    for r in db.query(Report).all():
        d = _ensure_utc(r.created_at).date()
        if start <= d <= today:
            counts[d.isoformat()] += 1
    return [{"date": (start + timedelta(days=i)).isoformat(), "count": counts.get((start + timedelta(days=i)).isoformat(), 0)} for i in range(days)]


@router.get("/map")
def analytics_map(
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    buckets: Dict[tuple[int, int], List[Report]] = defaultdict(list)
    for r in db.query(Report).filter(Report.lat.is_not(None), Report.lng.is_not(None)).all():
        if _ensure_utc(r.created_at) < cutoff:
            continue
        buckets[(int(math.floor(r.lat / 4.0) * 4), int(math.floor(r.lng / 4.0) * 4))].append(r)

    points: List[Dict[str, Any]] = []
    for items in buckets.values():
        count = len(items)
        dom = Counter(r.hazard_type for r in items).most_common(1)[0][0]
        names = [r.location_name for r in items if r.location_name]
        points.append(
            {
                "lat": round(sum(r.lat for r in items if r.lat is not None) / count, 2),
                "lng": round(sum(r.lng for r in items if r.lng is not None) / count, 2),
                "count": count,
                "dominant_hazard": dom,
                "hazard_type": dom,
                "location_name": Counter(names).most_common(1)[0][0] if names else "Coastal Cell",
                "avg_severity": round(sum(r.severity for r in items) / count, 2),
            }
        )
    points.sort(key=lambda p: -p["count"])
    return points


@router.get("/hotspots")
def analytics_hotspots(
    days: int = Query(default=30, ge=1, le=365),
    db: Session = Depends(get_db),
) -> List[Dict[str, Any]]:
    reports = db.query(Report).filter(Report.lat.is_not(None), Report.lng.is_not(None)).all()
    return compute_hotspots(reports, days=days)
