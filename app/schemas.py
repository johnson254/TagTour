"""Pydantic schemas for request/response validation matching the API contract."""

from typing import Any

from pydantic import BaseModel, Field


# ──────────────────────────────────────────────
# Admin - Request schemas
# ──────────────────────────────────────────────

class ClientCreate(BaseModel):
    name: str


class GuardCreate(BaseModel):
    name: str
    client_id: int


class RouteCreate(BaseModel):
    name: str
    route_type: str = Field(pattern=r"^(sequential|free|timed)$")
    client_id: int
    expected_minutes_total: int = 60


class CheckpointCreate(BaseModel):
    name: str
    nfc_tag_id: str
    lat: float
    lng: float
    order_index: int
    route_id: int
    allowed_radius_meters: float = 10.0


class TimeWindowCreate(BaseModel):
    checkpoint_id: int
    start_time: str  # HH:MM format
    end_time: str    # HH:MM format


class AssignmentCreate(BaseModel):
    guard_id: int
    route_id: int
    assigned_date: str  # YYYY-MM-DD
    shift_start: str    # HH:MM
    shift_end: str      # HH:MM


class ScoringConfigCreate(BaseModel):
    client_id: int
    completion_weight: float = 0.4
    on_time_weight: float = 0.3
    fidelity_weight: float = 0.2
    speed_weight: float = 0.1


# ──────────────────────────────────────────────
# Admin - Response schemas
# ──────────────────────────────────────────────

class ClientResponse(BaseModel):
    id: int
    name: str

    model_config = {"from_attributes": True}


class GuardResponse(BaseModel):
    id: int
    name: str
    client_id: int
    fcm_token: str | None = None

    model_config = {"from_attributes": True}


class RouteResponse(BaseModel):
    id: int
    name: str
    route_type: str
    client_id: int
    expected_minutes_total: int

    model_config = {"from_attributes": True}


class CheckpointResponse(BaseModel):
    id: int
    name: str
    nfc_tag_id: str
    lat: float
    lng: float
    order_index: int
    route_id: int
    allowed_radius_meters: float

    model_config = {"from_attributes": True}


class TimeWindowResponse(BaseModel):
    id: int
    checkpoint_id: int
    start_time: str
    end_time: str

    model_config = {"from_attributes": True}


class AssignmentResponse(BaseModel):
    id: int
    guard_id: int
    route_id: int
    assigned_date: str
    shift_start: str
    shift_end: str
    is_complete: bool

    model_config = {"from_attributes": True}


class ScoringConfigResponse(BaseModel):
    id: int
    client_id: int
    completion_weight: float
    on_time_weight: float
    fidelity_weight: float
    speed_weight: float

    model_config = {"from_attributes": True}


# ──────────────────────────────────────────────
# Guard route response (matches API contract exactly)
# ──────────────────────────────────────────────

class TimeWindowInfo(BaseModel):
    start_time: str
    end_time: str


class CheckpointStatus(BaseModel):
    id: int
    name: str
    order_index: int
    status: str  # "pending" | "done" | "missed"
    time_window: TimeWindowInfo | None = None


class GuardRouteResponse(BaseModel):
    assignment_id: int
    route_name: str
    route_type: str
    shift_start: str
    shift_end: str
    expected_minutes_total: int
    checkpoints: list[CheckpointStatus]
    completion_percentage: float
    is_complete: bool


# ──────────────────────────────────────────────
# Scan
# ──────────────────────────────────────────────

class ScanRequest(BaseModel):
    nfc_tag_id: str
    lat: float
    lng: float
    scanned_at: str  # ISO8601 string


class NextCheckpointInfo(BaseModel):
    id: int
    name: str
    time_window: TimeWindowInfo | None = None


class ScanResponse(BaseModel):
    success: bool = True
    checkpoint_name: str
    next_checkpoint: NextCheckpointInfo | None = None
    completion_percentage: float
    is_route_complete: bool
    suspicious_timestamp: bool


# ──────────────────────────────────────────────
# Notifications
# ──────────────────────────────────────────────

class NotificationSendRequest(BaseModel):
    guard_ids: list[int]
    title: str
    body: str
    data: dict[str, Any] = {}


class NotificationResponse(BaseModel):
    id: int
    guard_id: int
    title: str
    body: str
    data: dict[str, Any] | None = None
    sent_at: str
    delivered: bool

    model_config = {"from_attributes": True}


class FCMTokenRequest(BaseModel):
    guard_id: int
    fcm_token: str


# ──────────────────────────────────────────────
# Reports
# ──────────────────────────────────────────────

class DeviationEntry(BaseModel):
    checkpoint_name: str
    reason: str
    scanned_at: str | None = None
    gps_error_meters: float | None = None


class GuardScoreEntry(BaseModel):
    guard_id: int
    guard_name: str
    score: float
    completion_rate: float
    on_time_rate: float
    fidelity_rate: float
    speed_score: float


class LeaderboardResponse(BaseModel):
    client_id: int
    date: str
    rankings: list[GuardScoreEntry]


class GuardReportResponse(BaseModel):
    guard_id: int
    guard_name: str
    date: str
    assignment_id: int | None = None
    score: float = 0.0
    completion_rate: float = 0.0
    on_time_rate: float = 0.0
    fidelity_rate: float = 0.0
    speed_score: float = 0.0
    deviations: list[DeviationEntry] = []


class GuardHistoryEntry(BaseModel):
    date: str
    assignment_id: int
    route_name: str
    score: float
    completion_rate: float
    is_complete: bool


class GuardHistoryResponse(BaseModel):
    guard_id: int
    guard_name: str
    start: str
    end: str
    entries: list[GuardHistoryEntry]
