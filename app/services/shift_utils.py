"""Shift time utilities for handling midnight-crossing shifts."""

from datetime import date, datetime, time, timedelta


def is_within_shift(
    shift_start: time,
    shift_end: time,
    assigned_date: date,
    scan_datetime: datetime,
) -> bool:
    """
    Check if a scan datetime falls within the shift window.

    Handles midnight-crossing shifts: if shift_end < shift_start,
    the shift ends on the next calendar day.

    Args:
        shift_start: Shift start time.
        shift_end: Shift end time.
        assigned_date: The date the shift was assigned.
        scan_datetime: The datetime of the scan (UTC).

    Returns:
        True if the scan falls within the shift window.
    """
    shift_start_dt = datetime.combine(assigned_date, shift_start)

    if shift_end < shift_start:
        # Midnight crossing: shift ends next day
        shift_end_dt = datetime.combine(assigned_date + timedelta(days=1), shift_end)
    else:
        shift_end_dt = datetime.combine(assigned_date, shift_end)

    return shift_start_dt <= scan_datetime <= shift_end_dt


def find_assignment_date_for_scan(
    shift_start: time,
    shift_end: time,
    assigned_date: date,
    scan_datetime: datetime,
) -> bool:
    """
    Check if a scan datetime could belong to an assignment with a midnight-crossing shift.

    For midnight shifts (e.g., 22:00-06:00), a scan at 05:00 on 2025-01-16
    should match an assignment dated 2025-01-15.

    Args:
        shift_start: Shift start time.
        shift_end: Shift end time.
        assigned_date: The date the shift was assigned.
        scan_datetime: The datetime of the scan (UTC).

    Returns:
        True if the scan falls within the shift window.
    """
    return is_within_shift(shift_start, shift_end, assigned_date, scan_datetime)
