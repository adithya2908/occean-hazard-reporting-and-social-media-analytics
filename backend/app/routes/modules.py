from typing import Any, Dict, List

from fastapi import APIRouter

router = APIRouter(prefix="/modules", tags=["Modules"])

MODULES_CATALOG: List[Dict[str, Any]] = [
    {"name": "Authentication", "description": "JWT auth, bcrypt password hashing, rate limiting, and password reset.", "status": "done", "progress": 100, "features": ["JWT", "bcrypt", "Rate Limit"]},
    {"name": "Reporting API", "description": "Create, filter, and retrieve coastal hazard reports with globe coordinates.", "status": "done", "progress": 100, "features": ["REST API", "Pydantic v2", "Map Feed"]},
    {"name": "Analytics", "description": "Daily trend lines, hazard breakdowns, sentiment tracking, and hotspot cells.", "status": "done", "progress": 100, "features": ["Chart.js", "Trends", "Sentiment"]},
    {"name": "Data Ingestion", "description": "Automated quality scoring for coordinates, duplicates, and trusted sources.", "status": "done", "progress": 95, "features": ["Integrity", "Deduplication", "Audit"]},
    {"name": "NLP Engine", "description": "Keyword triage and urgency scoring for citizen SMS reports.", "status": "partial", "progress": 78, "features": ["Keywords", "Sentiment", "Triage"]},
    {"name": "Geo Intelligence", "description": "5-degree grid clustering and rotating 3D globe hotspot forecasts.", "status": "done", "progress": 95, "features": ["globe.gl", "Leaflet", "5° Grid"]},
    {"name": "Background Workers", "description": "Fault-tolerant lifespan refresh loop for official feeds every 15 minutes.", "status": "done", "progress": 90, "features": ["Lifespan", "Async httpx", "Offline Cache"]},
    {"name": "Warning and Alert System", "description": "Site-wide emergency banner and admin-only broadcast modal.", "status": "done", "progress": 100, "features": ["Banner", "Broadcast", "Auto-Expiry"]},
    {"name": "Live Hazard Feed", "description": "Official USGS, GDACS, and NOAA event ingestion and mapping.", "status": "done", "progress": 92, "features": ["USGS", "GDACS", "NOAA"]},
    {"name": "Offline SMS Reporting", "description": "Low-signal text-message webhook with masked phone numbers.", "status": "partial", "progress": 88, "features": ["Twilio Ready", "Masking", "Auto-Reply"]},
]


@router.get("")
def get_modules() -> List[Dict[str, Any]]:
    return MODULES_CATALOG
