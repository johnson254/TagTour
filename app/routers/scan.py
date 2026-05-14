"""Scan endpoint for processing NFC checkpoint scans."""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas import ScanRequest, ScanResponse
from app.services.scan_service import process_scan

router = APIRouter(tags=["scan"])


@router.post("/scan", response_model=ScanResponse)
async def scan_checkpoint(
    scan_data: ScanRequest,
    guard_id: int = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Process an NFC checkpoint scan through the 10-step validation pipeline."""
    return await process_scan(guard_id, scan_data, db)
