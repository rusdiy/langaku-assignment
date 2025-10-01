from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone as dt_timezone
from typing import Dict, Iterable, List

from dateutil.relativedelta import relativedelta
from django.db.models import Count, Sum
from django.db.models.functions import TruncDay, TruncHour, TruncMonth
from django.utils import timezone

from assignment.models import LearningRecord


@dataclass(frozen=True)
class BucketConfig:
    truncator: object
    step: object  # timedelta or relativedelta


GRANULARITY_CONFIG: Dict[str, BucketConfig] = {
    "hour": BucketConfig(TruncHour, timedelta(hours=1)),
    "day": BucketConfig(TruncDay, timedelta(days=1)),
    "month": BucketConfig(TruncMonth, relativedelta(months=1)),
}


def ensure_utc(dt: datetime) -> datetime:
    if timezone.is_naive(dt):
        return timezone.make_aware(dt, dt_timezone.utc)
    return dt.astimezone(dt_timezone.utc)


def floor_to_granularity(dt: datetime, granularity: str) -> datetime:
    if granularity == "hour":
        return dt.replace(minute=0, second=0, microsecond=0)
    if granularity == "day":
        return dt.replace(hour=0, minute=0, second=0, microsecond=0)
    if granularity == "month":
        return dt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    raise ValueError(f"Unsupported granularity '{granularity}'")


def ceil_to_granularity(dt: datetime, granularity: str, step: object) -> datetime:
    floored = floor_to_granularity(dt, granularity)
    if floored == dt:
        return dt
    return floored + step


def iter_bucket_starts(start: datetime, stop: datetime, step: object) -> Iterable[datetime]:
    current = start
    while current < stop:
        yield current
        current = current + step


def aggregate_learning_records(
    *,
    user_id: int,
    start: datetime,
    end: datetime,
    granularity: str,
) -> List[Dict[str, object]]:
    if granularity not in GRANULARITY_CONFIG:
        raise ValueError(f"Unsupported granularity '{granularity}'")

    start_utc = ensure_utc(start)
    end_utc = ensure_utc(end)

    if end_utc <= start_utc:
        raise ValueError("'end' must be after 'start'")

    config = GRANULARITY_CONFIG[granularity]
    truncator = config.truncator

    bucket_start = floor_to_granularity(start_utc, granularity)
    bucket_stop = ceil_to_granularity(end_utc, granularity, config.step)

    qs = (
        LearningRecord.objects.filter(
            user_id=user_id,
            recorded_at__gte=start_utc,
            recorded_at__lt=end_utc,
        )
        .annotate(bucket=truncator("recorded_at", tzinfo=dt_timezone.utc))
        .values("bucket")
        .order_by("bucket")
        .annotate(
            total_word_count=Sum("word_count"),
            total_study_minutes=Sum("study_minutes"),
            submissions=Count("id"),
        )
    )

    aggregated = {row["bucket"]: row for row in qs}

    results: List[Dict[str, object]] = []
    for start_at in iter_bucket_starts(bucket_start, bucket_stop, config.step):
        bucket_end = start_at + config.step
        row = aggregated.get(start_at)
        word_count = row["total_word_count"] if row else 0
        study_minutes = row["total_study_minutes"] if row else 0
        submissions = row["submissions"] if row else 0

        results.append(
            {
                "bucket_start": start_at,
                "bucket_end": bucket_end,
                "word_count": int(word_count),
                "study_minutes": int(study_minutes),
                "submissions": int(submissions),
            }
        )

    return results
