from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone as dt_timezone
from typing import Deque, Dict, List

from django.utils import timezone

from assignment.services.aggregation import aggregate_learning_records


@dataclass
class SummaryRequest:
    user_id: int
    start: datetime
    end: datetime
    granularity: str
    sma_window: int = 3


def ensure_aware(dt: datetime) -> datetime:
    if timezone.is_naive(dt):
        return timezone.make_aware(dt, dt_timezone.utc)
    return dt.astimezone(dt_timezone.utc)


def compute_simple_moving_average(values: List[int], window: int) -> List[float | None]:
    if window <= 0:
        raise ValueError("SMA window must be positive")

    result: List[float | None] = []
    running_total = 0
    window_values: Deque[int] = deque()

    for value in values:
        window_values.append(value)
        running_total += value

        if len(window_values) > window:
            running_total -= window_values.popleft()

        if len(window_values) == window:
            result.append(running_total / window)
        else:
            result.append(None)
    return result


def build_summary(request: SummaryRequest) -> Dict[str, object]:
    start = ensure_aware(request.start)
    end = ensure_aware(request.end)

    buckets = aggregate_learning_records(
        user_id=request.user_id,
        start=start,
        end=end,
        granularity=request.granularity,
    )

    word_counts = [bucket["word_count"] for bucket in buckets]
    study_minutes = [bucket["study_minutes"] for bucket in buckets]

    word_sma = compute_simple_moving_average(word_counts, request.sma_window)
    minutes_sma = compute_simple_moving_average(study_minutes, request.sma_window)

    summary_rows: List[Dict[str, object]] = []
    for bucket, word_avg, minutes_avg in zip(buckets, word_sma, minutes_sma):
        summary_rows.append(
            {
                "bucket_start": bucket["bucket_start"],
                "bucket_end": bucket["bucket_end"],
                "word_count": bucket["word_count"],
                "study_minutes": bucket["study_minutes"],
                "submissions": bucket["submissions"],
                "word_count_sma": word_avg,
                "study_minutes_sma": minutes_avg,
            }
        )

    return {
        "user_id": request.user_id,
        "from": start,
        "to": end,
        "granularity": request.granularity,
        "sma_window": request.sma_window,
        "buckets": summary_rows,
    }
