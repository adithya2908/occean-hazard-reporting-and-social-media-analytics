from datetime import datetime, timezone
import logging
from typing import Any, Dict
import xml.etree.ElementTree as ET

import httpx
from sqlalchemy.orm import Session

from app.models.live_event import LiveEvent

logger = logging.getLogger("ocean_hazard.live_feeds")

USGS_URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/significant_month.geojson"
GDACS_URL = "https://www.gdacs.org/xml/rss.xml"


def map_usgs_magnitude_to_severity(magnitude: float | None) -> int:
    if magnitude is None:
        return 2
    if magnitude >= 7.0:
        return 5
    if magnitude >= 6.0:
        return 4
    if magnitude >= 5.0:
        return 3
    return 2


def _parse_usgs(payload: Dict[str, Any]) -> list[Dict[str, Any]]:
    items: list[Dict[str, Any]] = []
    for feat in payload.get("features", []):
        props = feat.get("properties") or {}
        coords = (feat.get("geometry") or {}).get("coordinates") or []
        if len(coords) < 2:
            continue
        lng, lat = float(coords[0]), float(coords[1])
        if not (-90 <= lat <= 90 and -180 <= lng <= 180):
            continue
        mag = float(props["mag"]) if props.get("mag") is not None else None
        ts_ms = props.get("time")
        issued = (
            datetime.fromtimestamp(ts_ms / 1000.0, tz=timezone.utc)
            if ts_ms is not None
            else datetime.now(timezone.utc)
        )
        items.append(
            {
                "external_id": f"usgs:{feat.get('id', props.get('code', ''))}",
                "source": "usgs",
                "event_type": "earthquake",
                "title": str(props.get("title") or "USGS Earthquake")[:255],
                "lat": lat,
                "lng": lng,
                "magnitude": mag,
                "severity": map_usgs_magnitude_to_severity(mag),
                "issued_at": issued,
            }
        )
    return items


def _parse_gdacs(xml_text: str) -> list[Dict[str, Any]]:
    items: list[Dict[str, Any]] = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return items
    ns = {"geo": "http://www.w3.org/2003/01/geo/wgs84_pos#", "gdacs": "http://www.gdacs.org"}
    for entry in root.findall("./channel/item")[:20]:
        guid = entry.findtext("guid") or entry.findtext("link")
        lat_t = entry.findtext("geo:lat", namespaces=ns)
        lng_t = entry.findtext("geo:long", namespaces=ns)
        if not guid or not lat_t or not lng_t:
            continue
        try:
            lat, lng = float(lat_t), float(lng_t)
        except ValueError:
            continue
        if not (-90 <= lat <= 90 and -180 <= lng <= 180):
            continue
        alert_lvl = (entry.findtext("gdacs:alertlevel", namespaces=ns) or "green").lower()
        sev = 5 if alert_lvl == "red" else (4 if alert_lvl == "orange" else 3)
        ev_type = (entry.findtext("gdacs:eventtype", namespaces=ns) or "hazard").lower()
        items.append(
            {
                "external_id": f"gdacs:{guid}",
                "source": "gdacs",
                "event_type": ev_type[:64],
                "title": (entry.findtext("title") or "GDACS Alert")[:255],
                "lat": lat,
                "lng": lng,
                "magnitude": None,
                "severity": sev,
                "issued_at": datetime.now(timezone.utc),
            }
        )
    return items


async def refresh_live_events(db: Session) -> Dict[str, Any]:
    """Fetch USGS and GDACS feeds and store unseen events without crashing on failure."""
    inserted = 0
    offline = False
    errors: list[str] = []
    collected: list[Dict[str, Any]] = []

    async with httpx.AsyncClient(timeout=10.0) as client:
        for name, url, parser, is_json in [
            ("USGS", USGS_URL, _parse_usgs, True),
            ("GDACS", GDACS_URL, _parse_gdacs, False),
        ]:
            try:
                resp = await client.get(url)
                resp.raise_for_status()
                collected.extend(parser(resp.json() if is_json else resp.text))
            except Exception as exc:
                offline = True
                errors.append(f"{name}: {exc}")
                logger.warning("%s feed unavailable: %s", name, exc)

    existing_ids = {r[0] for r in db.query(LiveEvent.external_id).all()}
    now = datetime.now(timezone.utc)
    for item in collected:
        if item["external_id"] in existing_ids:
            continue
        db.add(LiveEvent(**item, fetched_at=now))
        existing_ids.add(item["external_id"])
        inserted += 1

    if inserted:
        db.commit()
    return {"inserted": inserted, "offline": offline, "errors": errors}
