"""SQLAlchemy models for the Guard Tour System."""

import enum
from datetime import date, datetime, time

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Time,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class RouteType(str, enum.Enum):
    """Type of guard tour route."""
    sequential = "sequential"
    free = "free"
    timed = "timed"


class Client(Base):
    """Client organization that owns guards and routes."""
    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)

    guards: Mapped[list["Guard"]] = relationship(back_populates="client", lazy="selectin")
    routes: Mapped[list["Route"]] = relationship(back_populates="client", lazy="selectin")
    scoring_config: Mapped["ScoringConfig | None"] = relationship(back_populates="client", lazy="selectin")


class Guard(Base):
    """Security guard who performs tour patrols."""
    __tablename__ = "guards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    client_id: Mapped[int] = mapped_column(Integer, ForeignKey("clients.id"), nullable=False)
    fcm_token: Mapped[str | None] = mapped_column(String(512), nullable=True)

    client: Mapped["Client"] = relationship(back_populates="guards", lazy="selectin")
    assignments: Mapped[list["TourAssignment"]] = relationship(back_populates="guard", lazy="selectin")
    notifications: Mapped[list["GuardNotification"]] = relationship(back_populates="guard", lazy="selectin")


class Route(Base):
    """A patrol route consisting of ordered checkpoints."""
    __tablename__ = "routes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    route_type: Mapped[RouteType] = mapped_column(Enum(RouteType), nullable=False)
    client_id: Mapped[int] = mapped_column(Integer, ForeignKey("clients.id"), nullable=False)
    expected_minutes_total: Mapped[int] = mapped_column(Integer, nullable=False, default=60)

    client: Mapped["Client"] = relationship(back_populates="routes", lazy="selectin")
    checkpoints: Mapped[list["Checkpoint"]] = relationship(
        back_populates="route", lazy="selectin", order_by="Checkpoint.order_index"
    )
    assignments: Mapped[list["TourAssignment"]] = relationship(back_populates="route", lazy="selectin")


class Checkpoint(Base):
    """A physical checkpoint with an NFC tag at a specific GPS location."""
    __tablename__ = "checkpoints"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    nfc_tag_id: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    lat: Mapped[float] = mapped_column(Float, nullable=False)
    lng: Mapped[float] = mapped_column(Float, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    route_id: Mapped[int] = mapped_column(Integer, ForeignKey("routes.id"), nullable=False)
    allowed_radius_meters: Mapped[float] = mapped_column(Float, nullable=False, default=10.0)

    route: Mapped["Route"] = relationship(back_populates="checkpoints", lazy="selectin")
    time_window: Mapped["TimeWindow | None"] = relationship(back_populates="checkpoint", lazy="selectin", uselist=False)
    scans: Mapped[list["TourScan"]] = relationship(back_populates="checkpoint", lazy="selectin")


class TimeWindow(Base):
    """Time window during which a checkpoint must be scanned (for timed routes)."""
    __tablename__ = "time_windows"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    checkpoint_id: Mapped[int] = mapped_column(Integer, ForeignKey("checkpoints.id"), unique=True, nullable=False)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)

    checkpoint: Mapped["Checkpoint"] = relationship(back_populates="time_window", lazy="selectin")


class TourAssignment(Base):
    """Assignment of a guard to a route on a specific date."""
    __tablename__ = "tour_assignments"
    __table_args__ = (
        UniqueConstraint("guard_id", "assigned_date", name="uq_guard_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guard_id: Mapped[int] = mapped_column(Integer, ForeignKey("guards.id"), nullable=False)
    route_id: Mapped[int] = mapped_column(Integer, ForeignKey("routes.id"), nullable=False)
    assigned_date: Mapped[date] = mapped_column(Date, nullable=False)
    shift_start: Mapped[time] = mapped_column(Time, nullable=False)
    shift_end: Mapped[time] = mapped_column(Time, nullable=False)
    is_complete: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    guard: Mapped["Guard"] = relationship(back_populates="assignments", lazy="selectin")
    route: Mapped["Route"] = relationship(back_populates="assignments", lazy="selectin")
    scans: Mapped[list["TourScan"]] = relationship(back_populates="assignment", lazy="selectin")
    failed_attempts: Mapped[list["FailedScanAttempt"]] = relationship(back_populates="assignment", lazy="selectin")


class TourScan(Base):
    """Successful or flagged scan of a checkpoint during a tour."""
    __tablename__ = "tour_scans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assignment_id: Mapped[int] = mapped_column(Integer, ForeignKey("tour_assignments.id"), nullable=False)
    checkpoint_id: Mapped[int] = mapped_column(Integer, ForeignKey("checkpoints.id"), nullable=False)
    scanned_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    server_received_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=func.now())
    guard_lat: Mapped[float] = mapped_column(Float, nullable=False)
    guard_lng: Mapped[float] = mapped_column(Float, nullable=False)
    success: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    failure_reason: Mapped[str | None] = mapped_column(String(100), nullable=True)
    suspicious_timestamp: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    assignment: Mapped["TourAssignment"] = relationship(back_populates="scans", lazy="selectin")
    checkpoint: Mapped["Checkpoint"] = relationship(back_populates="scans", lazy="selectin")


class FailedScanAttempt(Base):
    """Log of failed scan attempts (GPS/order failures) for reporting."""
    __tablename__ = "failed_scan_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    assignment_id: Mapped[int] = mapped_column(Integer, ForeignKey("tour_assignments.id"), nullable=False)
    checkpoint_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("checkpoints.id"), nullable=True)
    nfc_tag_id: Mapped[str] = mapped_column(String(255), nullable=False)
    attempted_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    guard_lat: Mapped[float] = mapped_column(Float, nullable=False)
    guard_lng: Mapped[float] = mapped_column(Float, nullable=False)
    failure_reason: Mapped[str] = mapped_column(String(100), nullable=False)

    assignment: Mapped["TourAssignment"] = relationship(back_populates="failed_attempts", lazy="selectin")


class ScoringConfig(Base):
    """Scoring weights configuration per client."""
    __tablename__ = "scoring_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    client_id: Mapped[int] = mapped_column(Integer, ForeignKey("clients.id"), unique=True, nullable=False)
    completion_weight: Mapped[float] = mapped_column(Float, default=0.4, nullable=False)
    on_time_weight: Mapped[float] = mapped_column(Float, default=0.3, nullable=False)
    fidelity_weight: Mapped[float] = mapped_column(Float, default=0.2, nullable=False)
    speed_weight: Mapped[float] = mapped_column(Float, default=0.1, nullable=False)

    client: Mapped["Client"] = relationship(back_populates="scoring_config", lazy="selectin")


class GuardNotification(Base):
    """Push notification sent to a guard."""
    __tablename__ = "guard_notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    guard_id: Mapped[int] = mapped_column(Integer, ForeignKey("guards.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(String(1024), nullable=False)
    data: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    sent_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, default=func.now())
    delivered: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    guard: Mapped["Guard"] = relationship(back_populates="notifications", lazy="selectin")
