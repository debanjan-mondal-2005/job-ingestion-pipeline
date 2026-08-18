from dataclasses import dataclass
from typing import Protocol


@dataclass
class FetchResult:
    success: bool
    jobs: list[dict]
    error: str | None = None
    retryable: bool = False


class SourceAdapter(Protocol):
    def fetch_jobs(self) -> FetchResult:
        ...