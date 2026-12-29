"""Idempotent seed script for Ocean Hazard Analytics.

Seeds:
- 2 demo users (responder@oceanhazard.org admin, officer@oceanhazard.org officer)
- 142 reports over the last 30 days matching the screenshot KPIs & hotspots
- 14 active alerts (including Bay of Bengal tsunami warning)
- 6 official live events (section 4.5)
- 6 SMS messages (including Refs 4821-4818 from section 4.10)

DEMO PASSWORD ONLY: OceanDemo2026
Run from backend/:
    python -m app.utils.seed_data
"""

from datetime import datetime, timedelta, timezone
import random

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models.alert import Alert
from app.models.live_event import LiveEvent
from app.models.report import Report
from app.models.sms_message import SmsMessage
from app.models.user import User

DEMO_PASSWORD = "OceanDemo2026"  # DEMO ONLY — never use in production.


def _add_cluster(
    db,
    admin_id: int | None,
    now: datetime,
    rng: random.Random,
    count: int,
    location_name: str,
    lat: float,
    lng: float,
    hazard_type: str,
    base_severity: int,
    titles: list[str],
    sources: list[str],
    newer_bias: bool = False,
) -> None:
    for i in range(count):
        days_ago = rng.uniform(0.1, 12.0) if newer_bias and i < count * 0.65 else rng.uniform(0.5, 29.0)
        sev = max(1, min(5, base_severity + rng.choice([-1, 0, 0, 1])))
        sent = round(rng.uniform(-0.82, -0.08), 2)
        title = titles[i % len(titles)]
        if i >= len(titles):
            title = f"{title} (#{i + 1})"
        db.add(
            Report(
                source=sources[i % len(sources)],
                title=title,
                body=f"Field update from {location_name} reporting {hazard_type.replace('_', ' ')} conditions (severity {sev}/5).",
                hazard_type=hazard_type,
                severity=sev,
                sentiment=sent,
                lat=round(lat + rng.uniform(-0.6, 0.6), 3),
                lng=round(lng + rng.uniform(-0.6, 0.6), 3),
                location_name=location_name,
                created_by=admin_id,
                created_at=now - timedelta(days=days_ago, hours=rng.randint(0, 22)),
            )
        )


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    now = datetime.now(timezone.utc)
    rng = random.Random(2026)

    try:
        # 1. Users
        admin = None
        if db.query(User).count() == 0:
            admin = User(
                username="ocean_analyst",
                email="responder@oceanhazard.org",
                password_hash=hash_password(DEMO_PASSWORD),
                is_admin=True,
                is_active=True,
            )
            officer = User(
                username="field_officer",
                email="officer@oceanhazard.org",
                password_hash=hash_password(DEMO_PASSWORD),
                is_admin=False,
                is_active=True,
            )
            db.add_all([admin, officer])
            db.flush()
            print("Seeded 2 demo users (ocean_analyst, field_officer).")
        else:
            admin = db.query(User).filter(User.username == "ocean_analyst").first()
            print("Users already seeded — skipping.")

        admin_id = admin.id if admin else None

        # 2. Reports (exactly 142 across last 30 days)
        if db.query(Report).count() == 0:
            # Clusters: 28 + 19 + 15 + 11 + 8 + 14 + 11 + 9 + 12 + 10 + 5(no coords) = 142
            _add_cluster(
                db, admin_id, now, rng, 28, "Bay of Bengal", 14.82, 88.45, "flooding", 4,
                ["High tide flooding across Bay of Bengal coast", "Rescue boats active near coastal embankment", "Seawater encroaching harbour access road"],
                ["news", "manual", "sms", "twitter"], newer_bias=True,
            )
            _add_cluster(
                db, admin_id, now, rng, 19, "Honshu Coast", 38.26, 141.02, "tsunami", 5,
                ["Tsunami advisory siren test near Honshu pier", "Offshore tremor prompts coastal wave watch", "Fishing vessels ordered to clear Honshu harbour"],
                ["live", "news", "manual"], newer_bias=True,
            )
            _add_cluster(
                db, admin_id, now, rng, 15, "Java Trench", -8.12, 108.45, "storm_surge", 4,
                ["Elevated storm surge warning near Java Sea ports", "Breakwater overtopping reported along south Java", "Port tugboats securing barges ahead of surge"],
                ["news", "twitter", "reddit"], newer_bias=True,
            )
            _add_cluster(
                db, admin_id, now, rng, 11, "Arabian Sea", 18.92, 72.10, "oil_spill", 3,
                ["Surface oil sheen observed offshore Arabian Sea", "Containment boom deployed near tanker lane", "Fishermen report thin diesel slick at dawn"],
                ["manual", "news", "sms"],
            )
            _add_cluster(
                db, admin_id, now, rng, 8, "San Francisco Bay", 37.77, -122.42, "flooding", 2,
                ["King tide flooding along Embarcadero curb", "Drainage backflow near SF Bay ferry dock", "Low-lying waterfront parking lot submerged"],
                ["twitter", "manual", "reddit"],
            )
            _add_cluster(
                db, admin_id, now, rng, 14, "Gulf of Mexico", 27.60, -90.20, "oil_spill", 4,
                ["Aerial survey confirms sheen near Gulf shipping lane", "Skimmer vessel dispatched south of platform", "Coast Guard monitoring minor crude leak"],
                ["news", "live", "manual"],
            )
            _add_cluster(
                db, admin_id, now, rng, 11, "North Sea", 54.15, 3.25, "storm_surge", 3,
                ["North Sea storm surge gate raised for high tide", "Strong onshore gale pushes swells onto seawall", "Ferry crossings paused across North Sea route"],
                ["news", "live", "twitter"],
            )
            _add_cluster(
                db, admin_id, now, rng, 9, "Manila Bay", 14.56, 120.98, "flooding", 3,
                ["Manila Bay seawall flooded during evening peak", "Knee-deep water reported on Roxas Boulevard", "Coastal barangay pumps running at full load"],
                ["twitter", "sms", "news"],
            )
            _add_cluster(
                db, admin_id, now, rng, 12, "Cairns Coast", -16.92, 145.77, "flooding", 2,
                ["Residual Coral Sea swell inundates tidal flats", "Cairns esplanade high-water advisory posted", "Harbour boardwalk closed during peak tide"],
                ["news", "manual"],
            )
            _add_cluster(
                db, admin_id, now, rng, 10, "Penang Strait", 5.41, 100.34, "oil_spill", 3,
                ["Tar balls reported near Penang jetty shoreline", "Port authority inspecting bunker fuel hose", "Cleanup crew collecting oily debris at bay"],
                ["manual", "reddit", "news"],
            )
            # 5 reports without coordinates so Data Integrity shows missing_location = 5
            unlocated_titles = [
                "SMS HELP fishing boat stalled in heavy chop",
                "Unlocated harbour seawall overtopping report",
                "Coastal road submerged near outer market lane",
                "Dark sheen reported offshore without GPS tag",
                "Strong swell alert relayed from local radio",
            ]
            for i, title in enumerate(unlocated_titles):
                db.add(
                    Report(
                        source="sms" if i % 2 == 0 else "twitter",
                        title=title,
                        body="Reporter did not transmit GPS coordinates; queued for manual geolocation.",
                        hazard_type=["storm_surge", "flooding", "flooding", "oil_spill", "tsunami"][i],
                        severity=rng.randint(2, 4),
                        sentiment=-0.52,
                        lat=None,
                        lng=None,
                        location_name="Unlocated Sector",
                        created_by=admin_id,
                        created_at=now - timedelta(days=rng.randint(1, 20)),
                    )
                )
            db.flush()
            print("Seeded 142 reports.")
        else:
            print("Reports already seeded — skipping.")

        # 3. Alerts (14 active alerts, top one = Bay of Bengal tsunami warning)
        if db.query(Alert).count() == 0:
            alert_defs = [
                ("Tsunami warning issued for Bay of Bengal", "Move to higher ground away from the shoreline immediately.", "tsunami", 5),
                ("Magnitude 6.1 earthquake, 40 km off Honshu coast", "Coastal residents should watch for rapid tide changes.", "tsunami", 5),
                ("Elevated storm surge along North Sea coast", "Secure boats and avoid low-lying coastal promenades.", "storm_surge", 4),
                ("Surface oil sheen detected near Gulf shipping lane", "Marine crews advised to avoid boom containment zones.", "oil_spill", 4),
                ("High tide coastal flooding across Java Sea ports", "Minor road closures near active harbour piers.", "flooding", 3),
                ("King tide watch — San Francisco Bay", "Expect shallow saltwater pooling on waterfront roads.", "flooding", 3),
                ("Heavy swell advisory — Okinawa western coast", "Small craft should remain in sheltered harbours.", "storm_surge", 3),
                ("Oil sheen cleanup active — Balikpapan anchorage", "Fishing prohibited within 1 km of response vessels.", "oil_spill", 3),
                ("Coastal erosion caution — Kota Kinabalu", "Stay clear of undercut seawall sections.", "storm_surge", 3),
                ("Drainage backflow alert — Penang Weld Quay", "Drive carefully through pooled tidal water.", "flooding", 2),
                ("Offshore wind gust advisory — Arabian Sea", "Moderate seas expected through midnight UTC.", "storm_surge", 2),
                ("Harbour swell notice — Cairns Esplanade", "Boardwalk open with caution during peak tide.", "flooding", 2),
                ("Marine patrol oil inspection — Kochi South Jetty", "Temporary vessel speed limit in effect.", "oil_spill", 2),
                ("Seismic monitoring active — Offshore central Chile", "No immediate tsunami threat; monitoring continues.", "tsunami", 2),
            ]
            for idx, (title, msg, htype, sev) in enumerate(alert_defs):
                db.add(
                    Alert(
                        title=title,
                        message=msg,
                        hazard_type=htype,
                        severity=sev,
                        is_active=True,
                        created_by=admin_id,
                        created_at=now - timedelta(minutes=idx * 7),
                        expires_at=now + timedelta(hours=72),
                    )
                )
            print("Seeded 14 active alerts.")
        else:
            print("Alerts already seeded — skipping.")

        # 4. Live events (exact 6 from section 4.5)
        if db.query(LiveEvent).count() == 0:
            live_defs = [
                ("noaa:bay-of-bengal-tsunami", "noaa", "tsunami", "Tsunami warning issued for Bay of Bengal", 14.82, 88.45, 2.4, 5, 12),
                ("usgs:m61-offshore-honshu", "usgs", "earthquake", "Magnitude 6.1 earthquake, 40 km off the coast", 38.26, 141.02, 6.1, 5, 120),
                ("gdacs:north-sea-surge", "gdacs", "storm_surge", "Elevated storm surge along North Sea coast", 54.15, 3.25, None, 4, 840),
                ("noaa:gulf-oil-sheen", "noaa", "oil_spill", "Surface oil sheen detected near Gulf shipping lane", 27.60, -90.20, None, 3, 1680),
                ("gdacs:java-sea-flood", "gdacs", "flooding", "High tide coastal flooding across Java Sea ports", -6.12, 106.85, None, 3, 2580),
                ("usgs:m54-central-chile", "usgs", "earthquake", "Magnitude 5.4 tremor offshore central Chile", -33.45, -72.10, 5.4, 3, 3600),
            ]
            for ext_id, src, etype, title, lat, lng, mag, sev, sec_ago in live_defs:
                db.add(
                    LiveEvent(
                        external_id=ext_id,
                        source=src,
                        event_type=etype,
                        title=title,
                        lat=lat,
                        lng=lng,
                        magnitude=mag,
                        severity=sev,
                        issued_at=now - timedelta(seconds=sec_ago),
                        fetched_at=now,
                    )
                )
            print("Seeded 6 live events.")
        else:
            print("Live events already seeded — skipping.")

        # 5. SMS messages (6 total, including the exact 4 from section 4.10)
        if db.query(SmsMessage).count() == 0:
            sms_defs = [
                (4821, "+1 •••• 0194", "OIL Beach at Marina, black sheen on water", "oil_spill", "alerted", 2),
                (4820, "+1 •••• 7742", "TSUNAMI East Cove water pulling back fast", "tsunami", "urgent", 9),
                (4819, "+1 •••• 3318", "FLOOD Harbour Rd high water near market", "flooding", "processed", 24),
                (4818, "+1 •••• 5860", "SURGE North Pier waves over seawall", "storm_surge", "pending", 41),
                (4817, "+1 •••• 2241", "FLOOD South jetty steps underwater at dusk", "flooding", "processed", 75),
                (4816, "+1 •••• 9012", "Tide looks higher than normal near ferry dock", None, "pending", 118),
            ]
            for sms_id, phone, text, hazard, status, min_ago in sms_defs:
                db.add(
                    SmsMessage(
                        id=sms_id,
                        phone_masked=phone,
                        raw_text=text,
                        parsed_hazard=hazard,
                        status=status,
                        received_at=now - timedelta(minutes=min_ago),
                    )
                )
            print("Seeded 6 SMS messages.")
        else:
            print("SMS messages already seeded — skipping.")

        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed()
