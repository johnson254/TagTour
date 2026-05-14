"""Test fixtures and helpers for the Guard Tour System test suite."""


import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.errors import AppError
from app.main import app

# In-memory SQLite for tests — StaticPool ensures all sessions share the same database
TEST_DATABASE_URL = "sqlite+aiosqlite://"

engine = create_async_engine(
    TEST_DATABASE_URL,
    echo=False,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def override_get_db():
    """Override the get_db dependency for tests."""
    async with TestSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except AppError:
            # Commit to persist FailedScanAttempt records before re-raising
            await session.commit()
            raise
        except Exception:
            await session.rollback()
            raise


app.dependency_overrides[get_db] = override_get_db


@pytest_asyncio.fixture(autouse=True)
async def setup_database():
    """Create all tables before each test, drop after."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client():
    """Async HTTP test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def db_session():
    """Direct database session for test assertions."""
    async with TestSessionLocal() as session:
        yield session


# ──────────────────────────────────────────────
# Helper functions for common test setup
# ──────────────────────────────────────────────

async def create_client(client, name="Test Client"):
    """Create a client via API and return response JSON."""
    resp = await client.post("/admin/clients", json={"name": name})
    assert resp.status_code == 200
    return resp.json()


async def create_guard(client, name="Test Guard", client_id=1):
    """Create a guard via API."""
    resp = await client.post("/admin/guards", json={"name": name, "client_id": client_id})
    assert resp.status_code == 200
    return resp.json()


async def create_route(client, name="Test Route", route_type="sequential",
                       client_id=1, expected_minutes=60):
    """Create a route via API."""
    resp = await client.post("/admin/routes", json={
        "name": name,
        "route_type": route_type,
        "client_id": client_id,
        "expected_minutes_total": expected_minutes,
    })
    assert resp.status_code == 200
    return resp.json()


async def create_checkpoint(client, name="CP1", nfc_tag_id="NFC001",
                            lat=0.0, lng=0.0, order_index=1,
                            route_id=1, allowed_radius=10.0):
    """Create a checkpoint via API."""
    resp = await client.post("/admin/checkpoints", json={
        "name": name,
        "nfc_tag_id": nfc_tag_id,
        "lat": lat,
        "lng": lng,
        "order_index": order_index,
        "route_id": route_id,
        "allowed_radius_meters": allowed_radius,
    })
    assert resp.status_code == 200
    return resp.json()


async def create_time_window(client, checkpoint_id, start_time="08:00", end_time="09:00"):
    """Create a time window via API."""
    resp = await client.post("/admin/time-windows", json={
        "checkpoint_id": checkpoint_id,
        "start_time": start_time,
        "end_time": end_time,
    })
    assert resp.status_code == 200
    return resp.json()


async def create_assignment(client, guard_id=1, route_id=1,
                            assigned_date="2025-01-15",
                            shift_start="08:00", shift_end="16:00"):
    """Create an assignment via API."""
    resp = await client.post("/admin/assign", json={
        "guard_id": guard_id,
        "route_id": route_id,
        "assigned_date": assigned_date,
        "shift_start": shift_start,
        "shift_end": shift_end,
    })
    assert resp.status_code == 200
    return resp.json()


async def setup_sequential_route(client, num_checkpoints=3):
    """Create a full sequential route setup: client → guard → route → checkpoints → assignment."""
    cl = await create_client(client)
    guard = await create_guard(client, client_id=cl["id"])
    route = await create_route(client, route_type="sequential", client_id=cl["id"])
    cps = []
    for i in range(1, num_checkpoints + 1):
        cp = await create_checkpoint(
            client,
            name=f"Checkpoint {i}",
            nfc_tag_id=f"NFC{i:03d}",
            lat=0.0, lng=0.0,
            order_index=i,
            route_id=route["id"],
        )
        cps.append(cp)
    assign = await create_assignment(
        client, guard_id=guard["id"], route_id=route["id"]
    )
    return {"client": cl, "guard": guard, "route": route, "checkpoints": cps, "assignment": assign}


async def do_scan(client, guard_id, nfc_tag_id, lat=0.0, lng=0.0,
                  scanned_at="2025-01-15T10:00:00Z"):
    """Perform a scan via API."""
    resp = await client.post(
        f"/scan?guard_id={guard_id}",
        json={"nfc_tag_id": nfc_tag_id, "lat": lat, "lng": lng, "scanned_at": scanned_at},
    )
    return resp
