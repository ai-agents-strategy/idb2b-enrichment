from datetime import datetime, timezone
from typing import Optional

def utc_now() -> datetime:
    """Get current UTC time"""
    return datetime.now(timezone.utc)

def format_datetime(dt: Optional[datetime], format_str: str = "%Y-%m-%d %H:%M:%S") -> Optional[str]:
    """Format datetime to string"""
    if dt is None:
        return None
    return dt.strftime(format_str)

def parse_datetime(dt_str: str, format_str: str = "%Y-%m-%d %H:%M:%S") -> Optional[datetime]:
    """Parse datetime from string"""
    try:
        return datetime.strptime(dt_str, format_str)
    except (ValueError, TypeError):
        return None

def days_ago(days: int) -> datetime:
    """Get datetime N days ago"""
    from datetime import timedelta
    return utc_now() - timedelta(days=days)

def hours_ago(hours: int) -> datetime:
    """Get datetime N hours ago"""
    from datetime import timedelta
    return utc_now() - timedelta(hours=hours)