"""Guard Tour System test suite — 24 tests covering all API contract endpoints."""

import xml.etree.ElementTree as ET

import pytest

from tests.conftest import (
    create_assignment,
    create_checkpoint,
    create_client,
    create_guard,
    create_route,
    create_time_window,
    do_scan,
    setup_sequential_route,
)


# ── Test 01: Full setup creation ──
@pytest.mark.asyncio
async def test_01_create_full_setup(client):
    setup = await setup_sequential_route(client)
    assert isinstance(setup["client"]["id"], int) and setup["client"]["id"] > 0
    assert isinstance(setup["guard"]["id"], int) and setup["guard"]["id"] > 0
    assert isinstance(setup["route"]["id"], int) and setup["route"]["id"] > 0
    for cp in setup["checkpoints"]:
        assert isinstance(cp["id"], int) and cp["id"] > 0
    assert isinstance(setup["assignment"]["id"], int) and setup["assignment"]["id"] > 0


# ── Test 02: Sequential scan in order ──
@pytest.mark.asyncio
async def test_02_sequential_scan_in_order(client):
    setup = await setup_sequential_route(client)
    gid = setup["guard"]["id"]

    r1 = await do_scan(client, gid, "NFC001", scanned_at="2025-01-15T10:00:00Z")
    assert r1.status_code == 200
    assert abs(r1.json()["completion_percentage"] - 33.3) < 1

    r2 = await do_scan(client, gid, "NFC002", scanned_at="2025-01-15T10:05:00Z")
    assert r2.status_code == 200
    assert abs(r2.json()["completion_percentage"] - 66.7) < 1

    r3 = await do_scan(client, gid, "NFC003", scanned_at="2025-01-15T10:10:00Z")
    assert r3.status_code == 200
    assert r3.json()["is_route_complete"] is True


# ── Test 03: Sequential out of order ──
@pytest.mark.asyncio
async def test_03_sequential_out_of_order(client):
    setup = await setup_sequential_route(client)
    r = await do_scan(client, setup["guard"]["id"], "NFC002")
    assert r.status_code == 400
    assert r.json()["code"] == "OUT_OF_ORDER"


# ── Test 04: Sequential skip ──
@pytest.mark.asyncio
async def test_04_sequential_skip(client):
    setup = await setup_sequential_route(client)
    gid = setup["guard"]["id"]
    await do_scan(client, gid, "NFC001")
    r = await do_scan(client, gid, "NFC003", scanned_at="2025-01-15T10:05:00Z")
    assert r.status_code == 400
    assert r.json()["code"] == "OUT_OF_ORDER"


# ── Test 05: Free route any order ──
@pytest.mark.asyncio
async def test_05_free_route_any_order(client):
    cl = await create_client(client, "FreeClient")
    g = await create_guard(client, "FreeGuard", cl["id"])
    rt = await create_route(client, "Free Route", "free", cl["id"])
    for i in range(1, 4):
        await create_checkpoint(client, f"FCP{i}", f"FNFC{i:03d}", 0.0, 0.0, i, rt["id"])
    await create_assignment(client, g["id"], rt["id"])

    for i in [3, 1, 2]:  # Reverse/random order
        r = await do_scan(client, g["id"], f"FNFC{i:03d}", scanned_at=f"2025-01-15T10:{i:02d}:00Z")
        assert r.status_code == 200


# ── Test 06: Free route duplicate ──
@pytest.mark.asyncio
async def test_06_free_route_duplicate(client):
    cl = await create_client(client, "DupClient")
    g = await create_guard(client, "DupGuard", cl["id"])
    rt = await create_route(client, "Dup Route", "free", cl["id"])
    await create_checkpoint(client, "DCP1", "DNFC001", 0.0, 0.0, 1, rt["id"])
    await create_checkpoint(client, "DCP2", "DNFC002", 0.0, 0.0, 2, rt["id"])
    await create_assignment(client, g["id"], rt["id"])

    r1 = await do_scan(client, g["id"], "DNFC001")
    assert r1.status_code == 200
    r2 = await do_scan(client, g["id"], "DNFC001", scanned_at="2025-01-15T10:05:00Z")
    assert r2.status_code == 400
    assert r2.json()["code"] == "DUPLICATE_SCAN"


# ── Test 07: Timed within window ──
@pytest.mark.asyncio
async def test_07_timed_within_window(client):
    cl = await create_client(client, "TimedClient")
    g = await create_guard(client, "TimedGuard", cl["id"])
    rt = await create_route(client, "Timed Route", "timed", cl["id"])
    cp = await create_checkpoint(client, "TCP1", "TNFC001", 0.0, 0.0, 1, rt["id"])
    await create_time_window(client, cp["id"], "08:00", "09:00")
    await create_assignment(client, g["id"], rt["id"])

    r = await do_scan(client, g["id"], "TNFC001", scanned_at="2025-01-15T08:30:00Z")
    assert r.status_code == 200


# ── Test 08: Timed outside window ──
@pytest.mark.asyncio
async def test_08_timed_outside_window(client):
    cl = await create_client(client, "TimedClient2")
    g = await create_guard(client, "TimedGuard2", cl["id"])
    rt = await create_route(client, "Timed Route2", "timed", cl["id"])
    cp = await create_checkpoint(client, "TCP2", "TNFC002", 0.0, 0.0, 1, rt["id"])
    await create_time_window(client, cp["id"], "08:00", "09:00")
    await create_assignment(client, g["id"], rt["id"])

    r = await do_scan(client, g["id"], "TNFC002", scanned_at="2025-01-15T10:00:00Z")
    assert r.status_code == 400
    assert r.json()["code"] == "OUTSIDE_TIME_WINDOW"


# ── Test 09: GPS within radius ──
@pytest.mark.asyncio
async def test_09_gps_within_radius(client):
    cl = await create_client(client, "GPSClient")
    g = await create_guard(client, "GPSGuard", cl["id"])
    rt = await create_route(client, "GPS Route", "free", cl["id"])
    await create_checkpoint(client, "GCP1", "GNFC001", 0.0, 0.0, 1, rt["id"], 10.0)
    await create_assignment(client, g["id"], rt["id"])

    r = await do_scan(client, g["id"], "GNFC001", lat=0.0000001, lng=0.0)
    assert r.status_code == 200


# ── Test 10: GPS outside radius ──
@pytest.mark.asyncio
async def test_10_gps_outside_radius(client):
    cl = await create_client(client, "GPSClient2")
    g = await create_guard(client, "GPSGuard2", cl["id"])
    rt = await create_route(client, "GPS Route2", "free", cl["id"])
    await create_checkpoint(client, "GCP2", "GNFC002", 0.0, 0.0, 1, rt["id"], 10.0)
    await create_assignment(client, g["id"], rt["id"])

    r = await do_scan(client, g["id"], "GNFC002", lat=0.001, lng=0.0)
    assert r.status_code == 400
    assert r.json()["code"] == "OUTSIDE_GPS_RADIUS"


# ── Test 11: No active assignment ──
@pytest.mark.asyncio
async def test_11_no_active_assignment(client):
    cl = await create_client(client, "NoAssignClient")
    g = await create_guard(client, "NoAssignGuard", cl["id"])
    rt = await create_route(client, "NoAssign Route", "free", cl["id"])
    await create_checkpoint(client, "NACP", "NANFC001", 0.0, 0.0, 1, rt["id"])
    # No assignment created
    r = await do_scan(client, g["id"], "NANFC001")
    assert r.status_code == 404
    assert r.json()["code"] == "ASSIGNMENT_NOT_FOUND"


# ── Test 12: Route already complete ──
@pytest.mark.asyncio
async def test_12_route_already_complete(client):
    cl = await create_client(client, "CompleteClient")
    g = await create_guard(client, "CompleteGuard", cl["id"])
    rt = await create_route(client, "Complete Route", "free", cl["id"])
    await create_checkpoint(client, "CCP1", "CNFC001", 0.0, 0.0, 1, rt["id"])
    await create_assignment(client, g["id"], rt["id"])

    await do_scan(client, g["id"], "CNFC001")
    r = await do_scan(client, g["id"], "CNFC001", scanned_at="2025-01-15T10:05:00Z")
    assert r.status_code == 400
    assert r.json()["code"] == "ROUTE_ALREADY_COMPLETE"


# ── Test 13: Leaderboard client isolation ──
@pytest.mark.asyncio
async def test_13_leaderboard_client_isolation(client):
    # Client 1 with 2 guards
    c1 = await create_client(client, "Client1")
    g1a = await create_guard(client, "Guard1A", c1["id"])
    g1b = await create_guard(client, "Guard1B", c1["id"])
    rt1 = await create_route(client, "Route1", "free", c1["id"])
    await create_checkpoint(client, "C1CP", "C1NFC", 0.0, 0.0, 1, rt1["id"])

    # Client 2 with 2 guards
    c2 = await create_client(client, "Client2")
    g2a = await create_guard(client, "Guard2A", c2["id"])
    g2b = await create_guard(client, "Guard2B", c2["id"])
    rt2 = await create_route(client, "Route2", "free", c2["id"])
    await create_checkpoint(client, "C2CP", "C2NFC", 0.0, 0.0, 1, rt2["id"])

    await create_assignment(client, g1a["id"], rt1["id"])
    await create_assignment(client, g1b["id"], rt1["id"], assigned_date="2025-01-16")

    r = await client.get(f"/reports/leaderboard?client_id={c1['id']}&date=2025-01-15")
    assert r.status_code == 200
    data = r.json()
    guard_ids = [x["guard_id"] for x in data["rankings"]]
    assert g2a["id"] not in guard_ids
    assert g2b["id"] not in guard_ids


# ── Test 14: Score calculation ──
@pytest.mark.asyncio
async def test_14_score_calculation(client):
    cl = await create_client(client, "ScoreClient")
    g = await create_guard(client, "ScoreGuard", cl["id"])
    rt = await create_route(client, "ScoreRoute", "free", cl["id"], expected_minutes=30)
    cps = []
    for i in range(1, 6):  # 5 checkpoints
        cp = await create_checkpoint(client, f"SCP{i}", f"SNFC{i:03d}", 0.0, 0.0, i, rt["id"])
        cps.append(cp)
    await create_assignment(client, g["id"], rt["id"])

    # Scan 4 out of 5 (80% completion), spread over 30 min (speed=30/30=1.0)
    for i in range(1, 5):
        await do_scan(client, g["id"], f"SNFC{i:03d}",
                      scanned_at=f"2025-01-15T10:{(i-1)*10:02d}:00Z")

    r = await client.get(f"/reports/leaderboard?client_id={cl['id']}&date=2025-01-15")
    assert r.status_code == 200
    rankings = r.json()["rankings"]
    assert len(rankings) == 1
    score = rankings[0]["score"]
    # completion=0.8, on_time=1.0, fidelity=1.0, speed=min(1.0, 30/30)=1.0
    # total = 0.8*0.4 + 1.0*0.3 + 1.0*0.2 + 1.0*0.1 = 0.32+0.30+0.20+0.10 = 0.92
    expected = 0.92
    assert abs(score - expected) < 0.02


# ── Test 15: Suspicious timestamp ──
@pytest.mark.asyncio
async def test_15_suspicious_timestamp(client):
    cl = await create_client(client, "SuspClient")
    g = await create_guard(client, "SuspGuard", cl["id"])
    rt = await create_route(client, "SuspRoute", "free", cl["id"])
    await create_checkpoint(client, "SUCP", "SUNFC001", 0.0, 0.0, 1, rt["id"])
    # Use assignment on same date as the suspicious scan so it can be found
    await create_assignment(client, g["id"], rt["id"], assigned_date="2030-01-15")

    # Scan with timestamp far from server_now → suspicious
    r = await do_scan(client, g["id"], "SUNFC001", scanned_at="2030-01-15T10:00:00Z")
    assert r.status_code == 200
    assert r.json()["suspicious_timestamp"] is True


# ── Test 16: CSV export ──
@pytest.mark.asyncio
async def test_16_csv_export(client):
    setup = await setup_sequential_route(client)
    gid = setup["guard"]["id"]
    for i in range(1, 4):
        await do_scan(client, gid, f"NFC{i:03d}", scanned_at=f"2025-01-15T10:{i:02d}:00Z")

    r = await client.get(f"/reports/export/csv?client_id={setup['client']['id']}&date=2025-01-15")
    assert r.status_code == 200
    lines = r.text.strip().replace("\r", "").split("\n")
    header = lines[0]
    assert header == "guard_name,checkpoint_name,scanned_at,lat,lng,status,deviation_reason"
    assert len(lines) == 4  # header + 3 data rows


# ── Test 17: GPX export ──
@pytest.mark.asyncio
async def test_17_gpx_export(client):
    cl = await create_client(client, "GPXClient")
    g = await create_guard(client, "GPXGuard", cl["id"])
    rt = await create_route(client, "GPXRoute", "free", cl["id"])
    await create_checkpoint(client, "GPXCP", "GPXNFC", 1.5, 2.5, 1, rt["id"])
    assign = await create_assignment(client, g["id"], rt["id"])
    await do_scan(client, g["id"], "GPXNFC", lat=1.5, lng=2.5)

    r = await client.get(f"/reports/export/gpx?assignment_id={assign['id']}")
    assert r.status_code == 200
    root = ET.fromstring(r.text)
    # Check for trkpt elements
    ns = {"gpx": "http://www.topografix.com/GPX/1/1"}
    trkpts = root.findall(".//gpx:trkpt", ns)
    if not trkpts:
        trkpts = root.findall(".//{http://www.topografix.com/GPX/1/1}trkpt")
    if not trkpts:
        # Try without namespace
        trkpts = root.findall(".//trkpt")
    assert len(trkpts) >= 1
    assert "lat" in trkpts[0].attrib or "lng" in trkpts[0].attrib


# ── Test 18: Midnight shift ──
@pytest.mark.asyncio
async def test_18_midnight_shift(client):
    cl = await create_client(client, "MidnightClient")
    g = await create_guard(client, "MidnightGuard", cl["id"])
    rt = await create_route(client, "MidnightRoute", "sequential", cl["id"])
    await create_checkpoint(client, "MCP1", "MNFC001", 0.0, 0.0, 1, rt["id"])
    await create_checkpoint(client, "MCP2", "MNFC002", 0.0, 0.0, 2, rt["id"])

    # Shift 22:00 - 06:00 (midnight crossing)
    await create_assignment(client, g["id"], rt["id"],
                           assigned_date="2025-01-15", shift_start="22:00", shift_end="06:00")

    # Scan at 23:30 same day
    r1 = await do_scan(client, g["id"], "MNFC001", scanned_at="2025-01-15T23:30:00Z")
    assert r1.status_code == 200

    # Scan at 05:00 next day
    r2 = await do_scan(client, g["id"], "MNFC002", scanned_at="2025-01-16T05:00:00Z")
    assert r2.status_code == 200


# ── Test 19: Notification on assignment ──
@pytest.mark.asyncio
async def test_19_notification_on_assignment(client):
    cl = await create_client(client, "NotifClient")
    g = await create_guard(client, "NotifGuard", cl["id"])
    rt = await create_route(client, "NotifRoute", "free", cl["id"])
    await create_checkpoint(client, "NOCP", "NONFC001", 0.0, 0.0, 1, rt["id"])

    await create_assignment(client, g["id"], rt["id"])

    # Check notification was created
    r = await client.get(f"/admin/notifications?guard_id={g['id']}")
    assert r.status_code == 200
    notifs = r.json()
    assert len(notifs) >= 1
    assert "New Tour Assignment" in notifs[0]["title"]


# ── Test 20: Notification on route complete ──
@pytest.mark.asyncio
async def test_20_notification_on_route_complete(client):
    cl = await create_client(client, "ComplNotifClient")
    g = await create_guard(client, "ComplNotifGuard", cl["id"])
    rt = await create_route(client, "ComplNotifRoute", "free", cl["id"])
    await create_checkpoint(client, "CNCP", "CNNFC001", 0.0, 0.0, 1, rt["id"])
    await create_assignment(client, g["id"], rt["id"])

    await do_scan(client, g["id"], "CNNFC001")

    r = await client.get(f"/admin/notifications?guard_id={g['id']}")
    notifs = r.json()
    # Should have assignment notif + completion notif
    bodies = [n["body"] for n in notifs]
    assert any("Route complete" in b for b in bodies)


# ── Test 21: FCM token registration ──
@pytest.mark.asyncio
async def test_21_fcm_token_registration(client):
    cl = await create_client(client, "FCMClient")
    g = await create_guard(client, "FCMGuard", cl["id"])

    r = await client.post("/guard/fcm-token", json={
        "guard_id": g["id"], "fcm_token": "test-fcm-token-123"
    })
    assert r.status_code == 200

    # Verify token persisted
    r2 = await client.get(f"/admin/guards?client_id={cl['id']}")
    guards = r2.json()
    guard = next(g2 for g2 in guards if g2["id"] == g["id"])
    assert guard["fcm_token"] == "test-fcm-token-123"


# ── Test 22: Guard route status ──
@pytest.mark.asyncio
async def test_22_guard_route_status(client):
    setup = await setup_sequential_route(client)
    gid = setup["guard"]["id"]

    await do_scan(client, gid, "NFC001")

    r = await client.get(f"/guard/route?guard_id={gid}&date=2025-01-15")
    assert r.status_code == 200
    data = r.json()
    statuses = {cp["name"]: cp["status"] for cp in data["checkpoints"]}
    assert statuses["Checkpoint 1"] == "done"
    assert statuses["Checkpoint 2"] == "pending"
    assert statuses["Checkpoint 3"] == "pending"


# ── Test 23: Missed checkpoint status ──
@pytest.mark.asyncio
async def test_23_missed_checkpoint_status(client):
    cl = await create_client(client, "MissedClient")
    g = await create_guard(client, "MissedGuard", cl["id"])
    rt = await create_route(client, "MissedRoute", "timed", cl["id"])
    cp = await create_checkpoint(client, "MissCP", "MISSNFC", 0.0, 0.0, 1, rt["id"])
    # Window already passed (00:01 - 00:02)
    await create_time_window(client, cp["id"], "00:01", "00:02")
    await create_assignment(client, g["id"], rt["id"])

    r = await client.get(f"/guard/route?guard_id={g['id']}&date=2025-01-15")
    assert r.status_code == 200
    data = r.json()
    assert data["checkpoints"][0]["status"] == "missed"


# ── Test 24: Deviations in report ──
@pytest.mark.asyncio
async def test_24_deviations_in_report(client):
    cl = await create_client(client, "DevClient")
    g = await create_guard(client, "DevGuard", cl["id"])
    rt = await create_route(client, "DevRoute", "free", cl["id"])
    await create_checkpoint(client, "DevCP", "DEVNFC", 0.0, 0.0, 1, rt["id"], 10.0)
    await create_assignment(client, g["id"], rt["id"])

    # Attempt scan outside GPS radius — should fail and create FailedScanAttempt
    r = await do_scan(client, g["id"], "DEVNFC", lat=0.001, lng=0.0)
    assert r.status_code == 400
    assert r.json()["code"] == "OUTSIDE_GPS_RADIUS"

    # Check deviations in report
    r2 = await client.get(f"/reports/guard/{g['id']}?date=2025-01-15")
    assert r2.status_code == 200
    data = r2.json()
    assert len(data["deviations"]) >= 1
    assert data["deviations"][0]["reason"] == "OUTSIDE_GPS_RADIUS"
