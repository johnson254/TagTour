"""Guard performance scoring service."""


from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Checkpoint,
    Route,
    RouteType,
    ScoringConfig,
    TimeWindow,
    TourAssignment,
    TourScan,
)


# Default scoring weights
DEFAULT_WEIGHTS = {
    "completion_weight": 0.4,
    "on_time_weight": 0.3,
    "fidelity_weight": 0.2,
    "speed_weight": 0.1,
}


async def calculate_score(assignment_id: int, db: AsyncSession) -> dict:
    """
    Calculate a comprehensive performance score for a guard's tour assignment.

    Score components:
    - completion_rate: successful_scans / total_checkpoints
    - on_time_rate: scans within TimeWindow / total scans (timed routes), else 1.0
    - fidelity_rate: (total - out_of_order) / total (sequential), else 1.0
    - speed_score: min(100, (expected_minutes / actual_minutes) * 100)
    - total: weighted sum of all components

    Args:
        assignment_id: The tour assignment ID.
        db: Async database session.

    Returns:
        Dict with completion_rate, on_time_rate, fidelity_rate, speed_score, total.
    """
    # Fetch assignment with route
    result = await db.execute(
        select(TourAssignment).where(TourAssignment.id == assignment_id)
    )
    assignment = result.scalar_one_or_none()
    if not assignment:
        return _zero_score()

    # Fetch route
    result = await db.execute(select(Route).where(Route.id == assignment.route_id))
    route = result.scalar_one_or_none()
    if not route:
        return _zero_score()

    # Fetch checkpoints for route
    result = await db.execute(
        select(Checkpoint).where(Checkpoint.route_id == route.id).order_by(Checkpoint.order_index)
    )
    checkpoints = result.scalars().all()
    total_checkpoints = len(checkpoints)
    if total_checkpoints == 0:
        return _zero_score()

    # Fetch successful scans for this assignment
    result = await db.execute(
        select(TourScan)
        .where(TourScan.assignment_id == assignment_id, TourScan.success == True)  # noqa: E712
        .order_by(TourScan.scanned_at)
    )
    scans = result.scalars().all()
    successful_scans = len(scans)

    # 1. Completion rate
    completion_rate = successful_scans / total_checkpoints if total_checkpoints > 0 else 0.0

    # 2. On-time rate (only for timed routes)
    on_time_rate = 1.0
    if route.route_type == RouteType.timed and successful_scans > 0:
        on_time_count = 0
        for scan in scans:
            # Get the checkpoint's time window
            result = await db.execute(
                select(TimeWindow).where(TimeWindow.checkpoint_id == scan.checkpoint_id)
            )
            tw = result.scalar_one_or_none()
            if tw:
                scan_time = scan.scanned_at.time()
                if tw.start_time <= scan_time <= tw.end_time:
                    on_time_count += 1
                # If no time window for this checkpoint, count as on-time
            else:
                on_time_count += 1
        on_time_rate = on_time_count / successful_scans

    # 3. Fidelity rate (only for sequential routes)
    fidelity_rate = 1.0
    if route.route_type == RouteType.sequential and successful_scans > 1:
        out_of_order = 0
        scan_checkpoint_ids = [s.checkpoint_id for s in scans]
        # Build checkpoint order map
        cp_order = {cp.id: cp.order_index for cp in checkpoints}
        for i in range(1, len(scan_checkpoint_ids)):
            prev_order = cp_order.get(scan_checkpoint_ids[i - 1], 0)
            curr_order = cp_order.get(scan_checkpoint_ids[i], 0)
            if curr_order <= prev_order:
                out_of_order += 1
        fidelity_rate = (successful_scans - out_of_order) / successful_scans

    # 4. Speed score
    speed_score = 0.0
    if successful_scans >= 2:
        first_scan_time = scans[0].scanned_at
        last_scan_time = scans[-1].scanned_at
        actual_minutes = (last_scan_time - first_scan_time).total_seconds() / 60
        if actual_minutes > 0:
            speed_score = min(1.0, route.expected_minutes_total / actual_minutes)
        else:
            speed_score = 1.0
    elif successful_scans == 1:
        speed_score = 0.5  # Only one scan, partial speed credit

    # Fetch scoring config for client
    result = await db.execute(
        select(ScoringConfig).where(ScoringConfig.client_id == route.client_id)
    )
    config = result.scalar_one_or_none()

    weights = {
        "completion_weight": config.completion_weight if config else DEFAULT_WEIGHTS["completion_weight"],
        "on_time_weight": config.on_time_weight if config else DEFAULT_WEIGHTS["on_time_weight"],
        "fidelity_weight": config.fidelity_weight if config else DEFAULT_WEIGHTS["fidelity_weight"],
        "speed_weight": config.speed_weight if config else DEFAULT_WEIGHTS["speed_weight"],
    }

    total = (
        completion_rate * weights["completion_weight"]
        + on_time_rate * weights["on_time_weight"]
        + fidelity_rate * weights["fidelity_weight"]
        + speed_score * weights["speed_weight"]
    )

    return {
        "completion_rate": round(completion_rate, 4),
        "on_time_rate": round(on_time_rate, 4),
        "fidelity_rate": round(fidelity_rate, 4),
        "speed_score": round(speed_score, 4),
        "total": round(total, 4),
    }


def _zero_score() -> dict:
    """Return a zero-value score dict."""
    return {
        "completion_rate": 0.0,
        "on_time_rate": 0.0,
        "fidelity_rate": 0.0,
        "speed_score": 0.0,
        "total": 0.0,
    }
