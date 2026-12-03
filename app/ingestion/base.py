from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class IngestionResult:
    source: str
    records_received: int
    records_upserted: int
    metadata: dict[str, Any]
