from datetime import datetime, timezone


def utcnow() -> datetime:
    """当前 UTC 时间（naive），与 SQLite CURRENT_TIMESTAMP 的存储格式保持一致"""
    return datetime.now(timezone.utc).replace(tzinfo=None)
