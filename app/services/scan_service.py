"""Core scan processing service implementing the 10-step validation pipeline."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.errors import AppError
from app.models import (
    Checkpoint,
    FailedScanAttempt,
    Route,
    RouteType,
    TimeWindow,
    TourAssignment,
    TourScan,
)
from app.schemas import NextCheckpointInfo, ScanRequest, ScanResponse, TimeWindowInfo
from app.services.haversine import haversine_distance
from app.services.notification import send_push_notification


async def process_scan(
    guard_id: int,
    scan_data: ScanRequest,
    db: AsyncSession,
) -> ScanResponse:
    """
    Process an NFC checkpoint scan through the full 10-step validation pipeline.

    Steps:
    1. Find active assignment for guard
    2. Check route not already complete
    3. Find checkpoint by NFC tag ID
    4. Verify checkpoint belongs to assignment's route
    5. Check suspicious timestamp
    6. GPS radius validation
    7. Route type-specific validation (sequential/free/timed)
    8. Insert successful TourScan
    9. Recompute completion, auto-complete if all done
    10. Compute next checkpoint

    Args:
        guard_id: The guard performing the scan.
        scan_data: Scan request data (nfc_tag_id, lat, lng, scanned_at).
        db: Async database session.

    Returns:
        ScanResponse with success details.

    Raises:
        AppError: With appropriate error code on validation failure.
    """
    scanned_at = datetime.fromisoformat(scan_data.scanned_at.replace("Z", "+00:00"))
    server_now = datetime.now(timezone.utc)
    scan_date = scanned_at.date()

    # ── Step 1: Find active assignment ──
    assignment = await _find_assignment(guard_id, scan_date, scanned_at, db)
    if not assignment:
        raise AppError(
            code="ASSIGNMENT_NOT_FOUND",
            message=f"No active assignment found for guard {guard_id} on {scan_date}",
            status_code=404,
        )

    # ── Step 2: Check route not already complete ──
    if assignment.is_complete:
        raise AppError(
            code="ROUTE_ALREADY_COMPLETE",
            message="This route has already been completed",
            status_code=400,
        )

    # ── Step 3: Find checkpoint by NFC tag ──
    result = await db.execute(
        select(Checkpoint).where(Checkpoint.nfc_tag_id == scan_data.nfc_tag_id)
    )
    checkpoint = result.scalar_one_or_none()
    if not checkpoint:
        raise AppError(
            code="NFC_TAG_NOT_FOUND",
            message=f"No checkpoint found for NFC tag '{scan_data.nfc_tag_id}'",
            status_code=404,
        )

    # ── Step 4: Verify checkpoint belongs to assignment's route ──
    if checkpoint.route_id != assignment.route_id:
        raise AppError(
            code="CHECKPOINT_NOT_FOUND",
            message="Checkpoint does not belong to this assignment's route",
            status_code=400,
        )

    # ── Step 5: Check suspicious timestamp ──
    time_diff = abs((scanned_at - server_now).total_seconds())
    suspicious = time_diff > (settings.SERVER_TIME_TOLERANCE_MINUTES * 60)

    # ── Step 6: GPS radius check ──
    distance = haversine_distance(
        scan_data.lat, scan_data.lng, checkpoint.lat, checkpoint.lng
    )
    if distance > checkpoint.allowed_radius_meters:
        # Log failed attempt
        failed = FailedScanAttempt(
            assignment_id=assignment.id,
            checkpoint_id=checkpoint.id,
            nfc_tag_id=scan_data.nfc_tag_id,
            attempted_at=scanned_at,
            guard_lat=scan_data.lat,
            guard_lng=scan_data.lng,
            failure_reason="OUTSIDE_GPS_RADIUS",
        )
        db.add(failed)
        await db.flush()
        raise AppError(
            code="OUTSIDE_GPS_RADIUS",
            message=f"Guard is {distance:.1f}m from checkpoint (max {checkpoint.allowed_radius_meters}m)",
            status_code=400,
            details={"distance_meters": round(distance, 1), "allowed_radius": checkpoint.allowed_radius_meters},
        )

    # ── Step 7: Route type validation ──
    route = await _get_route(assignment.route_id, db)

    if route.route_type == RouteType.sequential:
        await _validate_sequential(assignment, checkpoint, db)
    elif route.route_type == RouteType.free:
        await _validate_free(assignment, checkpoint, scan_data, db)
    elif route.route_type == RouteType.timed:
        await _validate_timed(checkpoint, scanned_at, scan_data, assignment, db)

    # ── Step 8: Insert successful scan ──
    tour_scan = TourScan(
        assignment_id=assignment.id,
        checkpoint_id=checkpoint.id,
        scanned_at=scanned_at,
        server_received_at=server_now,
        guard_lat=scan_data.lat,
        guard_lng=scan_data.lng,
        success=True,
        suspicious_timestamp=suspicious,
    )
    db.add(tour_scan)
    await db.flush()

    # ── Step 9: Recompute completion ──
    result = await db.execute(
        select(func.count(TourScan.id)).where(
            TourScan.assignment_id == assignment.id,
            TourScan.success == True,  # noqa: E712
        )
    )
    scanned_count = result.scalar()

    result = await db.execute(
        select(func.count(Checkpoint.id)).where(Checkpoint.route_id == route.id)
    )
    total_checkpoints = result.scalar()

    completion_pct = round((scanned_count / total_checkpoints) * 100, 1) if total_checkpoints > 0 else 0.0
    is_route_complete = scanned_count >= total_checkpoints

    if is_route_complete:
        assignment.is_complete = True
        await db.flush()
        # Send completion notification
        await send_push_notification(
            guard_ids=[guard_id],
            title="Route Complete!",
            body="Route complete! Great job.",
            data={"assignment_id": assignment.id, "route_name": route.name},
            db=db,
        )

    # ── Step 10: Compute next checkpoint ──
    next_cp = None
    if not is_route_complete and route.route_type == RouteType.sequential:
        next_cp = await _get_next_sequential_checkpoint(route.id, checkpoint.order_index, db)

    return ScanResponse(
        success=True,
        checkpoint_name=checkpoint.name,
        next_checkpoint=next_cp,
        completion_percentage=completion_pct,
        is_route_complete=is_route_complete,
        suspicious_timestamp=suspicious,
    )


async def _find_assignment(
    guard_id: int, scan_date, scanned_at: datetime, db: AsyncSession
) -> TourAssignment | None:
    """Find assignment for guard on scan date, handling midnight shifts."""
    # First check for assignment on the scan date
    result = await db.execute(
        select(TourAssignment).where(
            TourAssignment.guard_id == guard_id,
            TourAssignment.assigned_date == scan_date,
        )
    )
    assignment = result.scalar_one_or_none()
    if assignment:
        return assignment

    # Check previous day for midnight-crossing shifts
    prev_date = scan_date - timedelta(days=1)
    result = await db.execute(
        select(TourAssignment).where(
            TourAssignment.guard_id == guard_id,
            TourAssignment.assigned_date == prev_date,
        )
    )
    assignment = result.scalar_one_or_none()
    if assignment and assignment.shift_end < assignment.shift_start:
        # Midnight crossing: check if scan time is before shift_end
        if scanned_at.time() <= assignment.shift_end:
            return assignment

    return None


async def _get_route(route_id: int, db: AsyncSession) -> Route:
    """Fetch route by ID."""
    result = await db.execute(select(Route).where(Route.id == route_id))
    return result.scalar_one()


async def _validate_sequential(
    assignment: TourAssignment, checkpoint: Checkpoint, db: AsyncSession
) -> None:
    """Validate sequential route: checkpoint must be next in order."""
    # Get max scanned order_index for this assignment
    result = await db.execute(
        select(func.max(Checkpoint.order_index))
        .join(TourScan, TourScan.checkpoint_id == Checkpoint.id)
        .where(
            TourScan.assignment_id == assignment.id,
            TourScan.success == True,  # noqa: E712
        )
    )
    max_order = result.scalar()
    expected_order = (max_order + 1) if max_order is not None else 1

    if checkpoint.order_index != expected_order:
        raise AppError(
            code="OUT_OF_ORDER",
            message=f"Expected checkpoint with order {expected_order}, got {checkpoint.order_index}",
            status_code=400,
            details={"expected_order": expected_order, "actual_order": checkpoint.order_index},
        )


async def _validate_free(
    assignment: TourAssignment,
    checkpoint: Checkpoint,
    scan_data: ScanRequest,
    db: AsyncSession,
) -> None:
    """Validate free route: no duplicate scans for same checkpoint."""
    result = await db.execute(
        select(TourScan).where(
            TourScan.assignment_id == assignment.id,
            TourScan.checkpoint_id == checkpoint.id,
            TourScan.success == True,  # noqa: E712
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        failed = FailedScanAttempt(
            assignment_id=assignment.id,
            checkpoint_id=checkpoint.id,
            nfc_tag_id=scan_data.nfc_tag_id,
            attempted_at=datetime.fromisoformat(scan_data.scanned_at.replace("Z", "+00:00")),
            guard_lat=scan_data.lat,
            guard_lng=scan_data.lng,
            failure_reason="DUPLICATE_SCAN",
        )
        db.add(failed)
        await db.flush()
        raise AppError(
            code="DUPLICATE_SCAN",
            message=f"Checkpoint '{checkpoint.name}' has already been scanned",
            status_code=400,
        )


async def _validate_timed(
    checkpoint: Checkpoint,
    scanned_at: datetime,
    scan_data: ScanRequest,
    assignment: TourAssignment,
    db: AsyncSession,
) -> None:
    """Validate timed route: scan must be within checkpoint's time window."""
    result = await db.execute(
        select(TimeWindow).where(TimeWindow.checkpoint_id == checkpoint.id)
    )
    tw = result.scalar_one_or_none()

    if tw:
        scan_time = scanned_at.time()
        if not (tw.start_time <= scan_time <= tw.end_time):
            failed = FailedScanAttempt(
                assignment_id=assignment.id,
                checkpoint_id=checkpoint.id,
                nfc_tag_id=scan_data.nfc_tag_id,
                attempted_at=scanned_at,
                guard_lat=scan_data.lat,
                guard_lng=scan_data.lng,
                failure_reason="OUTSIDE_TIME_WINDOW",
            )
            db.add(failed)
            await db.flush()
            raise AppError(
                code="OUTSIDE_TIME_WINDOW",
                message=f"Scan at {scan_time} is outside window {tw.start_time}-{tw.end_time}",
                status_code=400,
            )

    # Also check for duplicates in timed routes
    result = await db.execute(
        select(TourScan).where(
            TourScan.assignment_id == assignment.id,
            TourScan.checkpoint_id == checkpoint.id,
            TourScan.success == True,  # noqa: E712
        )
    )
    existing = result.scalar_one_or_none()
    if existing:
        raise AppError(
            code="DUPLICATE_SCAN",
            message=f"Checkpoint '{checkpoint.name}' has already been scanned",
            status_code=400,
        )


async def _get_next_sequential_checkpoint(
    route_id: int, current_order: int, db: AsyncSession
) -> NextCheckpointInfo | None:
    """Get the next checkpoint in a sequential route."""
    result = await db.execute(
        select(Checkpoint)
        .where(
            Checkpoint.route_id == route_id,
            Checkpoint.order_index == current_order + 1,
        )
    )
    next_cp = result.scalar_one_or_none()
    if not next_cp:
        return None

    # Get time window if exists
    result = await db.execute(
        select(TimeWindow).where(TimeWindow.checkpoint_id == next_cp.id)
    )
    tw = result.scalar_one_or_none()
    tw_info = None
    if tw:
        tw_info = TimeWindowInfo(
            start_time=tw.start_time.strftime("%H:%M"),
            end_time=tw.end_time.strftime("%H:%M"),
        )

    return NextCheckpointInfo(
        id=next_cp.id,
        name=next_cp.name,
        time_window=tw_info,
    )
