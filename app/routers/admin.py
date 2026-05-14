"""Admin endpoints for managing clients, guards, routes, checkpoints, and assignments."""

from datetime import date, datetime, time

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.errors import AppError
from app.models import (
    Checkpoint,
    Client,
    Guard,
    GuardNotification,
    Route,
    RouteType,
    ScoringConfig,
    TimeWindow,
    TourAssignment,
)
from app.schemas import (
    AssignmentCreate,
    AssignmentResponse,
    CheckpointCreate,
    CheckpointResponse,
    ClientCreate,
    ClientResponse,
    GuardCreate,
    GuardResponse,
    NotificationResponse,
    NotificationSendRequest,
    RouteCreate,
    RouteResponse,
    ScoringConfigCreate,
    ScoringConfigResponse,
    TimeWindowCreate,
    TimeWindowResponse,
)
from app.services.notification import send_push_notification

router = APIRouter(prefix="/admin", tags=["admin"])


# ──────────────────────────────────────────────
# Client endpoints
# ──────────────────────────────────────────────

@router.post("/clients", response_model=ClientResponse)
async def create_client(data: ClientCreate, db: AsyncSession = Depends(get_db)):
    """Create a new client organization."""
    client = Client(name=data.name)
    db.add(client)
    await db.flush()
    await db.refresh(client)
    return ClientResponse.model_validate(client)


@router.get("/clients", response_model=list[ClientResponse])
async def list_clients(db: AsyncSession = Depends(get_db)):
    """List all client organizations."""
    result = await db.execute(select(Client))
    clients = result.scalars().all()
    return [ClientResponse.model_validate(c) for c in clients]


# ──────────────────────────────────────────────
# Guard endpoints
# ──────────────────────────────────────────────

@router.post("/guards", response_model=GuardResponse)
async def create_guard(data: GuardCreate, db: AsyncSession = Depends(get_db)):
    """Create a new guard for a client."""
    guard = Guard(name=data.name, client_id=data.client_id)
    db.add(guard)
    await db.flush()
    await db.refresh(guard)
    return GuardResponse.model_validate(guard)


@router.get("/guards", response_model=list[GuardResponse])
async def list_guards(client_id: int = Query(...), db: AsyncSession = Depends(get_db)):
    """List all guards for a specific client."""
    result = await db.execute(select(Guard).where(Guard.client_id == client_id))
    guards = result.scalars().all()
    return [GuardResponse.model_validate(g) for g in guards]


# ──────────────────────────────────────────────
# Route endpoints
# ──────────────────────────────────────────────

@router.post("/routes", response_model=RouteResponse)
async def create_route(data: RouteCreate, db: AsyncSession = Depends(get_db)):
    """Create a new patrol route."""
    route = Route(
        name=data.name,
        route_type=RouteType(data.route_type),
        client_id=data.client_id,
        expected_minutes_total=data.expected_minutes_total,
    )
    db.add(route)
    await db.flush()
    await db.refresh(route)
    return RouteResponse(
        id=route.id,
        name=route.name,
        route_type=route.route_type.value,
        client_id=route.client_id,
        expected_minutes_total=route.expected_minutes_total,
    )


@router.get("/routes", response_model=list[RouteResponse])
async def list_routes(client_id: int = Query(...), db: AsyncSession = Depends(get_db)):
    """List all routes for a specific client."""
    result = await db.execute(select(Route).where(Route.client_id == client_id))
    routes = result.scalars().all()
    return [
        RouteResponse(
            id=r.id,
            name=r.name,
            route_type=r.route_type.value,
            client_id=r.client_id,
            expected_minutes_total=r.expected_minutes_total,
        )
        for r in routes
    ]


# ──────────────────────────────────────────────
# Checkpoint endpoints
# ──────────────────────────────────────────────

@router.post("/checkpoints", response_model=CheckpointResponse)
async def create_checkpoint(data: CheckpointCreate, db: AsyncSession = Depends(get_db)):
    """Create a new checkpoint with NFC tag and GPS coordinates."""
    checkpoint = Checkpoint(
        name=data.name,
        nfc_tag_id=data.nfc_tag_id,
        lat=data.lat,
        lng=data.lng,
        order_index=data.order_index,
        route_id=data.route_id,
        allowed_radius_meters=data.allowed_radius_meters,
    )
    db.add(checkpoint)
    await db.flush()
    await db.refresh(checkpoint)
    return CheckpointResponse.model_validate(checkpoint)


# ──────────────────────────────────────────────
# Time Window endpoints
# ──────────────────────────────────────────────

@router.post("/time-windows", response_model=TimeWindowResponse)
async def create_time_window(data: TimeWindowCreate, db: AsyncSession = Depends(get_db)):
    """Create a time window for a checkpoint (timed routes)."""
    start = time.fromisoformat(data.start_time)
    end = time.fromisoformat(data.end_time)
    tw = TimeWindow(checkpoint_id=data.checkpoint_id, start_time=start, end_time=end)
    db.add(tw)
    await db.flush()
    await db.refresh(tw)
    return TimeWindowResponse(
        id=tw.id,
        checkpoint_id=tw.checkpoint_id,
        start_time=tw.start_time.strftime("%H:%M"),
        end_time=tw.end_time.strftime("%H:%M"),
    )


# ──────────────────────────────────────────────
# Assignment endpoints
# ──────────────────────────────────────────────

@router.post("/assign", response_model=AssignmentResponse)
async def create_assignment(data: AssignmentCreate, db: AsyncSession = Depends(get_db)):
    """Assign a guard to a route on a specific date."""
    # Validate guard and route belong to same client
    result = await db.execute(select(Guard).where(Guard.id == data.guard_id))
    guard = result.scalar_one_or_none()
    if not guard:
        raise AppError(code="GUARD_NOT_FOUND", message="Guard not found", status_code=404)

    result = await db.execute(select(Route).where(Route.id == data.route_id))
    route = result.scalar_one_or_none()
    if not route:
        raise AppError(code="INVALID_PAYLOAD", message="Route not found", status_code=404)

    if guard.client_id != route.client_id:
        raise AppError(
            code="INVALID_PAYLOAD",
            message="Guard and route must belong to the same client",
            status_code=400,
        )

    assigned_date = date.fromisoformat(data.assigned_date)
    shift_start = time.fromisoformat(data.shift_start)
    shift_end = time.fromisoformat(data.shift_end)

    assignment = TourAssignment(
        guard_id=data.guard_id,
        route_id=data.route_id,
        assigned_date=assigned_date,
        shift_start=shift_start,
        shift_end=shift_end,
    )
    db.add(assignment)
    await db.flush()
    await db.refresh(assignment)

    # Send push notification for new assignment
    await send_push_notification(
        guard_ids=[guard.id],
        title="New Tour Assignment",
        body=(
            f"You have been assigned to route {route.name} on {data.assigned_date} "
            f"starting at {data.shift_start}. Tap to view your checkpoints."
        ),
        data={
            "assignment_id": assignment.id,
            "route_id": route.id,
            "assigned_date": data.assigned_date,
            "shift_start": data.shift_start,
        },
        db=db,
    )

    return AssignmentResponse(
        id=assignment.id,
        guard_id=assignment.guard_id,
        route_id=assignment.route_id,
        assigned_date=str(assignment.assigned_date),
        shift_start=assignment.shift_start.strftime("%H:%M"),
        shift_end=assignment.shift_end.strftime("%H:%M"),
        is_complete=assignment.is_complete,
    )


@router.get("/assignments", response_model=list[AssignmentResponse])
async def list_assignments(
    date: str = Query(...),
    client_id: int = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """List all assignments for a client on a specific date."""
    target_date = date  # Already a string YYYY-MM-DD
    if isinstance(target_date, str):
        parsed_date = datetime.strptime(target_date, "%Y-%m-%d").date()
    else:
        parsed_date = target_date

    result = await db.execute(
        select(TourAssignment)
        .join(Guard)
        .where(
            Guard.client_id == client_id,
            TourAssignment.assigned_date == parsed_date,
        )
    )
    assignments = result.scalars().all()
    return [
        AssignmentResponse(
            id=a.id,
            guard_id=a.guard_id,
            route_id=a.route_id,
            assigned_date=str(a.assigned_date),
            shift_start=a.shift_start.strftime("%H:%M"),
            shift_end=a.shift_end.strftime("%H:%M"),
            is_complete=a.is_complete,
        )
        for a in assignments
    ]


# ──────────────────────────────────────────────
# Scoring Config endpoints
# ──────────────────────────────────────────────

@router.post("/scoring-config", response_model=ScoringConfigResponse)
async def set_scoring_config(data: ScoringConfigCreate, db: AsyncSession = Depends(get_db)):
    """Set or update scoring weights for a client."""
    # Upsert: check if config already exists
    result = await db.execute(
        select(ScoringConfig).where(ScoringConfig.client_id == data.client_id)
    )
    config = result.scalar_one_or_none()

    if config:
        config.completion_weight = data.completion_weight
        config.on_time_weight = data.on_time_weight
        config.fidelity_weight = data.fidelity_weight
        config.speed_weight = data.speed_weight
    else:
        config = ScoringConfig(
            client_id=data.client_id,
            completion_weight=data.completion_weight,
            on_time_weight=data.on_time_weight,
            fidelity_weight=data.fidelity_weight,
            speed_weight=data.speed_weight,
        )
        db.add(config)

    await db.flush()
    await db.refresh(config)
    return ScoringConfigResponse.model_validate(config)


# ──────────────────────────────────────────────
# Notification endpoints
# ──────────────────────────────────────────────

@router.post("/notifications/send")
async def send_notification(data: NotificationSendRequest, db: AsyncSession = Depends(get_db)):
    """Send push notification to specified guards."""
    ids = await send_push_notification(
        guard_ids=data.guard_ids,
        title=data.title,
        body=data.body,
        data=data.data,
        db=db,
    )
    return {"success": True, "notification_ids": ids}


@router.get("/notifications", response_model=list[NotificationResponse])
async def list_notifications(guard_id: int = Query(...), db: AsyncSession = Depends(get_db)):
    """List all notifications for a specific guard."""
    result = await db.execute(
        select(GuardNotification)
        .where(GuardNotification.guard_id == guard_id)
        .order_by(GuardNotification.sent_at.desc())
    )
    notifications = result.scalars().all()
    return [
        NotificationResponse(
            id=n.id,
            guard_id=n.guard_id,
            title=n.title,
            body=n.body,
            data=n.data,
            sent_at=n.sent_at.isoformat() if n.sent_at else "",
            delivered=n.delivered,
        )
        for n in notifications
    ]
