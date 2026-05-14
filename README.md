# TagTour

A complete guard tour management system with NFC checkpoint scanning, GPS tracking, real-time maps, and performance rankings.

## Tech Stack

- **Backend**: FastAPI + SQLAlchemy (async)
- **Database**: SQLite (dev/test), PostgreSQL (production)
- **Push Notifications**: Firebase Cloud Messaging
- **Testing**: pytest + httpx AsyncClient

## Quick Start

```bash
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment config
cp .env.example .env

# Run tests
pytest tests/ -v

# Start development server
uvicorn app.main:app --reload
```

## API Endpoints

### Admin
| Method | Path | Description |
|--------|------|-------------|
| POST | `/admin/clients` | Create client |
| POST | `/admin/guards` | Create guard |
| POST | `/admin/routes` | Create route |
| POST | `/admin/checkpoints` | Create checkpoint |
| POST | `/admin/time-windows` | Create time window |
| POST | `/admin/assign` | Assign guard to route |
| POST | `/admin/scoring-config` | Set scoring weights |
| GET | `/admin/clients` | List all clients |
| GET | `/admin/guards?client_id=X` | List guards |
| GET | `/admin/routes?client_id=X` | List routes |
| GET | `/admin/assignments?date=&client_id=` | List assignments |
| POST | `/admin/notifications/send` | Send push notification |
| GET | `/admin/notifications?guard_id=X` | List notifications |

### Guard (Flutter App)
| Method | Path | Description |
|--------|------|-------------|
| GET | `/guard/route?guard_id=X&date=YYYY-MM-DD` | Get route with checkpoint statuses |
| POST | `/guard/fcm-token` | Register FCM token |

### Scan
| Method | Path | Description |
|--------|------|-------------|
| POST | `/scan?guard_id=X` | Process NFC checkpoint scan |

### Reports
| Method | Path | Description |
|--------|------|-------------|
| GET | `/reports/leaderboard?client_id=X&date=YYYY-MM-DD` | Guard rankings |
| GET | `/reports/guard/{guard_id}?date=YYYY-MM-DD` | Guard report with deviations |
| GET | `/reports/guard-history/{guard_id}?start=&end=` | Guard history |
| GET | `/reports/export/csv?client_id=X&date=YYYY-MM-DD` | CSV export |
| GET | `/reports/export/gpx?assignment_id=X` | GPX track export |
| GET | `/reports/export/kml?assignment_id=X` | KML placemark export |

### WebSocket
| Protocol | Path | Description |
|----------|------|-------------|
| WS | `/ws/live?client_id=X` | Real-time scan updates |

## CI/CD

GitHub Actions runs on every push to `main`/`develop`:
1. **Lint** — `ruff check`
2. **Test** — All 24 pytest test cases

## Project Structure

```
app/
├── main.py              # FastAPI app entry point
├── config.py            # Environment settings
├── database.py          # Async SQLAlchemy engine
├── models.py            # 11 database models
├── schemas.py           # Pydantic request/response schemas
├── errors.py            # Standardized error handling
├── services/
│   ├── haversine.py     # GPS distance calculation
│   ├── shift_utils.py   # Midnight-crossing shift logic
│   ├── scoring.py       # Guard performance scoring
│   ├── notification.py  # FCM push notifications
│   └── scan_service.py  # 10-step scan validation pipeline
└── routers/
    ├── admin.py         # Admin CRUD endpoints
    ├── guard.py         # Guard-facing endpoints
    ├── scan.py          # Scan processing endpoint
    ├── reports.py       # Reports and data exports
    └── websocket.py     # Real-time WebSocket
```
