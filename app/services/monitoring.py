from __future__ import annotations

from threading import Lock
from time import perf_counter
from typing import Dict


class MetricsStore:
    def __init__(self) -> None:
        self._lock = Lock()
        self._requests_total = 0
        self._errors_total = 0
        self._score_compute_total = 0
        self._score_compute_time_total_ms = 0.0

    def inc_request(self) -> None:
        with self._lock:
            self._requests_total += 1

    def inc_error(self) -> None:
        with self._lock:
            self._errors_total += 1

    def observe_score_compute(self, duration_ms: float) -> None:
        with self._lock:
            self._score_compute_total += 1
            self._score_compute_time_total_ms += max(0.0, duration_ms)

    def snapshot(self) -> Dict[str, float]:
        with self._lock:
            avg = 0.0
            if self._score_compute_total > 0:
                avg = self._score_compute_time_total_ms / self._score_compute_total
            return {
                "requests_total": self._requests_total,
                "errors_total": self._errors_total,
                "score_compute_total": self._score_compute_total,
                "score_compute_avg_ms": round(avg, 3),
            }


metrics_store = MetricsStore()


class ScoreComputeTimer:
    def __init__(self) -> None:
        self._start = 0.0

    def __enter__(self) -> "ScoreComputeTimer":
        self._start = perf_counter()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        elapsed_ms = (perf_counter() - self._start) * 1000.0
        metrics_store.observe_score_compute(elapsed_ms)
