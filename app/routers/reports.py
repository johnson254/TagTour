"""Reports endpoints for leaderboards, guard reports, and data exports."""

import csv
import io
import xml.etree.ElementTree as ET
from datetime import date as date_type, datetime, timezone

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.errors import AppError
from app.models import (
    Checkpoint,
    FailedScanAttempt,
    Guard,
    Route,
    RouteType,
    TimeWindow,
    TourAssignment,
    TourScan,
)
from app.schemas import (
    DeviationEntry,
    GuardHistoryEntry,
    GuardHistoryResponse,
    GuardReportResponse,
    GuardScoreEntry,
    LeaderboardResponse,
)
from app.services.scoring import calculate_score

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/leaderboard", response_model=LeaderboardResponse)
async def get_leaderboard(
    client_id: int = Query(...),
    date: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Get ranked guard scores for a client on a specific date."""
    target_date = date_type.fromisoformat(date)

    # Get guards for this client
    result = await db.execute(select(Guard).where(Guard.client_id == client_id))
    guards = result.scalars().all()

    rankings = []
    for guard in guards:
        # Find assignment for this guard on this date
        result = await db.execute(
            select(TourAssignment).where(
                TourAssignment.guard_id == guard.id,
                TourAssignment.assigned_date == target_date,
            )
        )
        assignment = result.scalar_one_or_none()
        if not assignment:
            continue

        score = await calculate_score(assignment.id, db)
        rankings.append(
            GuardScoreEntry(
                guard_id=guard.id,
                guard_name=guard.name,
                score=score["total"],
                completion_rate=score["completion_rate"],
                on_time_rate=score["on_time_rate"],
                fidelity_rate=score["fidelity_rate"],
                speed_score=score["speed_score"],
            )
        )

    # Sort by score descending
    rankings.sort(key=lambda x: x.score, reverse=True)

    return LeaderboardResponse(client_id=client_id, date=date, rankings=rankings)


@router.get("/guard/{guard_id}", response_model=GuardReportResponse)
async def get_guard_report(
    guard_id: int,
    date: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Get detailed guard report for a specific date, including deviations."""
    target_date = date_type.fromisoformat(date)

    result = await db.execute(select(Guard).where(Guard.id == guard_id))
    guard = result.scalar_one_or_none()
    if not guard:
        raise AppError(code="GUARD_NOT_FOUND", message="Guard not found", status_code=404)

    result = await db.execute(
        select(TourAssignment).where(
            TourAssignment.guard_id == guard_id,
            TourAssignment.assigned_date == target_date,
        )
    )
    assignment = result.scalar_one_or_none()
    if not assignment:
        return GuardReportResponse(
            guard_id=guard_id, guard_name=guard.name, date=date
        )

    score = await calculate_score(assignment.id, db)

    # Build deviations from FailedScanAttempts
    result = await db.execute(
        select(FailedScanAttempt).where(
            FailedScanAttempt.assignment_id == assignment.id
        )
    )
    failed_attempts = result.scalars().all()

    deviations = []
    for fa in failed_attempts:
        cp_name = "Unknown"
        if fa.checkpoint_id:
            result = await db.execute(
                select(Checkpoint).where(Checkpoint.id == fa.checkpoint_id)
            )
            cp = result.scalar_one_or_none()
            if cp:
                cp_name = cp.name

        # Calculate GPS error if checkpoint is known
        gps_error = None
        if fa.checkpoint_id:
            result = await db.execute(
                select(Checkpoint).where(Checkpoint.id == fa.checkpoint_id)
            )
            cp = result.scalar_one_or_none()
            if cp:
                from app.services.haversine import haversine_distance
                gps_error = round(
                    haversine_distance(fa.guard_lat, fa.guard_lng, cp.lat, cp.lng), 1
                )

        deviations.append(
            DeviationEntry(
                checkpoint_name=cp_name,
                reason=fa.failure_reason,
                scanned_at=fa.attempted_at.isoformat() if fa.attempted_at else None,
                gps_error_meters=gps_error,
            )
        )

    # Check for missed timed checkpoints
    result = await db.execute(select(Route).where(Route.id == assignment.route_id))
    route = result.scalar_one()
    if route.route_type == RouteType.timed:
        result = await db.execute(
            select(Checkpoint).where(Checkpoint.route_id == route.id)
        )
        all_cps = result.scalars().all()
        result = await db.execute(
            select(TourScan).where(
                TourScan.assignment_id == assignment.id,
                TourScan.success == True,  # noqa: E712
            )
        )
        scanned_ids = {s.checkpoint_id for s in result.scalars().all()}

        now_utc = datetime.now(timezone.utc)
        for cp in all_cps:
            if cp.id not in scanned_ids:
                result = await db.execute(
                    select(TimeWindow).where(TimeWindow.checkpoint_id == cp.id)
                )
                tw = result.scalar_one_or_none()
                if tw and now_utc.time() > tw.end_time:
                    deviations.append(
                        DeviationEntry(
                            checkpoint_name=cp.name,
                            reason="OUTSIDE_TIME_WINDOW",
                            scanned_at=None,
                            gps_error_meters=None,
                        )
                    )

    return GuardReportResponse(
        guard_id=guard_id,
        guard_name=guard.name,
        date=date,
        assignment_id=assignment.id,
        score=score["total"],
        completion_rate=score["completion_rate"],
        on_time_rate=score["on_time_rate"],
        fidelity_rate=score["fidelity_rate"],
        speed_score=score["speed_score"],
        deviations=deviations,
    )


@router.get("/guard-history/{guard_id}", response_model=GuardHistoryResponse)
async def get_guard_history(
    guard_id: int,
    start: str = Query(...),
    end: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Get guard tour history over a date range."""
    start_date = date_type.fromisoformat(start)
    end_date = date_type.fromisoformat(end)

    result = await db.execute(select(Guard).where(Guard.id == guard_id))
    guard = result.scalar_one_or_none()
    if not guard:
        raise AppError(code="GUARD_NOT_FOUND", message="Guard not found", status_code=404)

    result = await db.execute(
        select(TourAssignment)
        .where(
            TourAssignment.guard_id == guard_id,
            TourAssignment.assigned_date >= start_date,
            TourAssignment.assigned_date <= end_date,
        )
        .order_by(TourAssignment.assigned_date)
    )
    assignments = result.scalars().all()

    entries = []
    for a in assignments:
        result = await db.execute(select(Route).where(Route.id == a.route_id))
        route = result.scalar_one()
        score = await calculate_score(a.id, db)
        entries.append(
            GuardHistoryEntry(
                date=str(a.assigned_date),
                assignment_id=a.id,
                route_name=route.name,
                score=score["total"],
                completion_rate=score["completion_rate"],
                is_complete=a.is_complete,
            )
        )

    return GuardHistoryResponse(
        guard_id=guard_id,
        guard_name=guard.name,
        start=start,
        end=end,
        entries=entries,
    )


@router.get("/export/csv")
async def export_csv(
    client_id: int = Query(...),
    date: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Export tour data as CSV with exact columns from API contract."""
    target_date = date_type.fromisoformat(date)

    # Get all assignments for client on date
    result = await db.execute(
        select(TourAssignment)
        .join(Guard)
        .where(
            Guard.client_id == client_id,
            TourAssignment.assigned_date == target_date,
        )
    )
    assignments = result.scalars().all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "guard_name", "checkpoint_name", "scanned_at",
        "lat", "lng", "status", "deviation_reason"
    ])

    for assignment in assignments:
        result = await db.execute(select(Guard).where(Guard.id == assignment.guard_id))
        guard = result.scalar_one()

        result = await db.execute(
            select(TourScan)
            .where(TourScan.assignment_id == assignment.id, TourScan.success == True)  # noqa: E712
            .order_by(TourScan.scanned_at)
        )
        scans = result.scalars().all()

        for scan in scans:
            result = await db.execute(
                select(Checkpoint).where(Checkpoint.id == scan.checkpoint_id)
            )
            cp = result.scalar_one()
            writer.writerow([
                guard.name,
                cp.name,
                scan.scanned_at.isoformat(),
                scan.guard_lat,
                scan.guard_lng,
                "success",
                "",
            ])

        # Add failed attempts
        result = await db.execute(
            select(FailedScanAttempt).where(
                FailedScanAttempt.assignment_id == assignment.id
            )
        )
        for fa in result.scalars().all():
            cp_name = "Unknown"
            if fa.checkpoint_id:
                result = await db.execute(
                    select(Checkpoint).where(Checkpoint.id == fa.checkpoint_id)
                )
                cp = result.scalar_one_or_none()
                if cp:
                    cp_name = cp.name
            writer.writerow([
                guard.name, cp_name, fa.attempted_at.isoformat(),
                fa.guard_lat, fa.guard_lng, "failed", fa.failure_reason,
            ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=tour_report_{date}.csv"},
    )


@router.get("/export/gpx")
async def export_gpx(
    assignment_id: int = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Export tour as GPX 1.1 track."""
    result = await db.execute(
        select(TourAssignment).where(TourAssignment.id == assignment_id)
    )
    assignment = result.scalar_one_or_none()
    if not assignment:
        raise AppError(
            code="ASSIGNMENT_NOT_FOUND", message="Assignment not found", status_code=404
        )

    result = await db.execute(
        select(TourScan)
        .where(TourScan.assignment_id == assignment_id, TourScan.success == True)  # noqa: E712
        .order_by(TourScan.scanned_at)
    )
    scans = result.scalars().all()

    gpx = ET.Element("gpx", version="1.1", creator="TagTour")
    gpx.set("xmlns", "http://www.topografix.com/GPX/1/1")
    trk = ET.SubElement(gpx, "trk")
    ET.SubElement(trk, "name").text = f"Tour Assignment {assignment_id}"
    trkseg = ET.SubElement(trk, "trkseg")

    for scan in scans:
        trkpt = ET.SubElement(
            trkseg, "trkpt",
            lat=str(scan.guard_lat), lng=str(scan.guard_lng)
        )
        ET.SubElement(trkpt, "time").text = scan.scanned_at.isoformat()
        result = await db.execute(
            select(Checkpoint).where(Checkpoint.id == scan.checkpoint_id)
        )
        cp = result.scalar_one()
        ET.SubElement(trkpt, "name").text = cp.name

    xml_str = ET.tostring(gpx, encoding="unicode", xml_declaration=True)
    return StreamingResponse(
        iter([xml_str]),
        media_type="application/gpx+xml",
        headers={"Content-Disposition": f"attachment; filename=tour_{assignment_id}.gpx"},
    )


@router.get("/export/kml")
async def export_kml(
    assignment_id: int = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Export tour as KML with Placemarks."""
    result = await db.execute(
        select(TourAssignment).where(TourAssignment.id == assignment_id)
    )
    assignment = result.scalar_one_or_none()
    if not assignment:
        raise AppError(
            code="ASSIGNMENT_NOT_FOUND", message="Assignment not found", status_code=404
        )

    result = await db.execute(
        select(TourScan)
        .where(TourScan.assignment_id == assignment_id, TourScan.success == True)  # noqa: E712
        .order_by(TourScan.scanned_at)
    )
    scans = result.scalars().all()

    kml = ET.Element("kml", xmlns="http://www.opengis.net/kml/2.2")
    doc = ET.SubElement(kml, "Document")
    ET.SubElement(doc, "name").text = f"Tour Assignment {assignment_id}"

    for scan in scans:
        result = await db.execute(
            select(Checkpoint).where(Checkpoint.id == scan.checkpoint_id)
        )
        cp = result.scalar_one()

        pm = ET.SubElement(doc, "Placemark")
        ET.SubElement(pm, "name").text = cp.name
        ET.SubElement(pm, "description").text = f"Scanned at {scan.scanned_at.isoformat()}"
        point = ET.SubElement(pm, "Point")
        ET.SubElement(point, "coordinates").text = f"{scan.guard_lng},{scan.guard_lat},0"

    xml_str = ET.tostring(kml, encoding="unicode", xml_declaration=True)
    return StreamingResponse(
        iter([xml_str]),
        media_type="application/vnd.google-earth.kml+xml",
        headers={"Content-Disposition": f"attachment; filename=tour_{assignment_id}.kml"},
    )
