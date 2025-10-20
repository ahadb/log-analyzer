import hashlib
import io
import re
import json
import logging
from collections import Counter
from fastapi import UploadFile, HTTPException
from datetime import datetime, timezone, timedelta
from app.core.cache import redis_client

logger = logging.getLogger(__name__)

LOG_PATTERN = re.compile(
    r'(?P<ip>\S+) \S+ \S+ \[(?P<datetime>[^\]]+)\] "(?P<method>\S+) (?P<url>\S+) (?P<protocol>[^"]+)" (?P<status>\d{3}) (?P<bytes>\S+)'
)

DATETIME_FORMAT = "%d/%b/%Y:%H:%M:%S %z"


async def analyze_log_file(
    file: UploadFile,
    start_date: str | None = None,
    end_date: str | None = None,
    status_code: int | None = None,
    ip_address: str | None = None,
) -> dict[str, int | list | dict]:
    """Analyze Apache Common Log Format file and return aggregated statistics.

    This service accepts a log file and optional filters and uses helpers to
    parse the log file, calculate metrics and cache results in Redis.
    """
    try:
        # --- Read and validate upload ---
        content = await file.read()

        if len(content) == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")

        try:
            text_data = content.decode("utf-8")
        except UnicodeDecodeError:
            raise HTTPException(
                status_code=400,
                detail="Invalid file encoding. File must be UTF-8 encoded.",
            )

        # --- Build unique cache key based on file + filters ---
        cache_key = make_cache_key(
            text_data, start_date, end_date, status_code, ip_address
        )

        # --- Attempt to get from cache first ---
        try:
            cached = redis_client.get(cache_key)
            if cached:
                return json.loads(cached)
        except Exception as e:
            logger.warning(f"Redis GET failed, continuing without cache: {e}")

        # --- Analyze logs and compute metrics ---
        stats = parse_and_analyze_logs(
            text_data, start_date, end_date, status_code, ip_address
        )

        # --- Store in cache (1 hr) ---
        try:
            redis_client.setex(cache_key, 3600, json.dumps(stats))
        except Exception as e:
            logger.warning(f"Redis SET failed, continuing without caching: {e}")

        return stats

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in analyze_log_file: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Failed to process log file. Please check file format and try again.",
        )


def make_cache_key(text_data: str, *filters) -> str:
    """Create unique cache key from file hash and filters."""
    file_hash = hashlib.md5(text_data.encode("utf-8")).hexdigest()
    filters_str = "|".join(str(f) for f in filters if f is not None)
    print(f"log_analysis:{file_hash}:{filters_str}")
    return f"log_analysis:{file_hash}:{filters_str}"


def parse_and_analyze_logs(
    text_data: str,
    start_date: str | None,
    end_date: str | None,
    status_code: int | None,
    ip_address: str | None,
) -> dict:
    """Parse log text and compute aggregate statistics."""
    total_requests = 0
    ip_counter = Counter()
    url_counter = Counter()
    status_counter = Counter()
    method_counter = Counter()
    total_bytes = 0

    # --- Parse filters ---
    start_dt = parse_date(start_date)
    end_dt = parse_date(end_date, end=True)

    for line in io.StringIO(text_data):
        match = LOG_PATTERN.match(line)
        if not match:
            continue

        data = match.groupdict()
        log_time = parse_datetime(data["datetime"])
        status = int(data["status"])
        bytes_sent = 0 if data["bytes"] == "-" else int(data["bytes"])

        # --- Apply filters using AND, Skip ---
        if start_dt and log_time < start_dt:
            continue
        if end_dt and log_time > end_dt:
            continue
        if status_code and status != status_code:
            continue
        if ip_address and data["ip"] != ip_address:
            continue

        total_requests += 1
        ip_counter[data["ip"]] += 1
        url_counter[data["url"]] += 1
        status_counter[str(status)] += 1
        method_counter[data["method"]] += 1
        total_bytes += bytes_sent

    if total_requests == 0:
        raise HTTPException(
            status_code=400,
            detail='No valid log entries found. File may be empty or not in Apache Common Log Format (expected format: IP - - [timestamp] "method URL protocol" status bytes).',
        )
    # --- Order response as per spec ---
    return {
        "total_requests": total_requests,
        "unique_ips": len(ip_counter),
        "top_urls": [url for url, _ in url_counter.most_common(5)],
        "status_distribution": dict(status_counter),
        "total_bytes": total_bytes,
        "methods": dict(method_counter),
    }


def parse_datetime(raw: str) -> datetime | None:
    """Convert Apache timestamp to UTC datetime object."""
    try:
        dt = datetime.strptime(raw, DATETIME_FORMAT)
        return dt.astimezone(timezone.utc)  # normalize to UTC
    except Exception:
        return None


def parse_date(date_str: str | None, end: bool = False) -> datetime | None:
    """Parse YYYY-MM-DD date filters, inclusive of full days for end date."""
    if not date_str:
        return None
    try:
        clean_date = date_str.strip()
        dt = datetime.strptime(clean_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        if end:
            dt += timedelta(days=1)
        return dt
    except Exception:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid date format: {date_str}. Use YYYY-MM-DD.",
        )
