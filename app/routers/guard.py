"""Guard-facing endpoints used by the Flutter mobile app."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.errors import AppError
from app.models import (
    Checkpoint,
    Guard,
    Route,
    RouteType,
    TimeWindow,
    TourAssignment,
    TourScan,
)
from app.schemas import (
    CheckpointStatus,
    FCMTokenRequest,
    GuardRouteResponse,
    TimeWindowInfo,
)

router = APIRouter(prefix="/guard", tags=["guard"])


@router.get("/route", response_model=GuardRouteResponse)
async def get_guard_route(
    guard_id: int = Query(...),
    date: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Get the guard's route assignment for a specific date.

    Returns checkpoints with status (pending/done/missed) and completion info.
    """
    from datetime import date as date_type

    target_date = date_type.fromisoformat(date)
    now_utc = datetime.now(timezone.utc)

    # Find assignment for this guard on this date
    result = await db.execute(
        select(TourAssignment).where(
            TourAssignment.guard_id == guard_id,
            TourAssignment.assigned_date == target_date,
        )
    )
    assignment = result.scalar_one_or_none()
    if not assignment:
        raise AppError(
            code="ASSIGNMENT_NOT_FOUND",
            message=f"No assignment found for guard {guard_id} on {date}",
            status_code=404,
        )

    # Get route
    result = await db.execute(select(Route).where(Route.id == assignment.route_id))
    route = result.scalar_one()

    # Get checkpoints for route
    result = await db.execute(
        select(Checkpoint)
        .where(Checkpoint.route_id == route.id)
        .order_by(Checkpoint.order_index)
    )
    checkpoints = result.scalars().all()

    # Get successful scans for this assignment
    result = await db.execute(
        select(TourScan).where(
            TourScan.assignment_id == assignment.id,
            TourScan.success == True,  # noqa: E712
        )
    )
    scans = result.scalars().all()
    scanned_checkpoint_ids = {s.checkpoint_id for s in scans}

    # Build checkpoint statuses
    checkpoint_statuses = []
    for cp in checkpoints:
        # Get time window
        result = await db.execute(
            select(TimeWindow).where(TimeWindow.checkpoint_id == cp.id)
        )
        tw = result.scalar_one_or_none()
        tw_info = None
        if tw:
            tw_info = TimeWindowInfo(
                start_time=tw.start_time.strftime("%H:%M"),
                end_time=tw.end_time.strftime("%H:%M"),
            )

        # Determine status
        if cp.id in scanned_checkpoint_ids:
            status = "done"
        elif (
            route.route_type == RouteType.timed
            and tw
            and now_utc.time() > tw.end_time
        ):
            status = "missed"
        else:
            status = "pending"

        checkpoint_statuses.append(
            CheckpointStatus(
                id=cp.id,
                name=cp.name,
                order_index=cp.order_index,
                status=status,
                time_window=tw_info,
            )
        )

    # Calculate completion
    total = len(checkpoints)
    done_count = len(scanned_checkpoint_ids)
    completion_pct = round((done_count / total) * 100, 1) if total > 0 else 0.0

    return GuardRouteResponse(
        assignment_id=assignment.id,
        route_name=route.name,
        route_type=route.route_type.value,
        shift_start=assignment.shift_start.strftime("%H:%M"),
        shift_end=assignment.shift_end.strftime("%H:%M"),
        expected_minutes_total=route.expected_minutes_total,
        checkpoints=checkpoint_statuses,
        completion_percentage=completion_pct,
        is_complete=assignment.is_complete,
    )


@router.post("/fcm-token")
async def register_fcm_token(data: FCMTokenRequest, db: AsyncSession = Depends(get_db)):
    """Register or update FCM token for a guard."""
    result = await db.execute(select(Guard).where(Guard.id == data.guard_id))
    guard = result.scalar_one_or_none()
    if not guard:
        raise AppError(
            code="GUARD_NOT_FOUND",
            message=f"Guard {data.guard_id} not found",
            status_code=404,
        )

    guard.fcm_token = data.fcm_token
    await db.flush()
    return {"success": True, "guard_id": guard.id}
