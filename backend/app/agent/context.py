from dataclasses import dataclass

from sqlalchemy.orm import Session


@dataclass
class AgentRuntimeContext:
    """Trusted, request-scoped state. Never populated by model tool arguments."""

    user_id: int
    db: Session
    vehicle_id: int | None = None
    latitude: float | None = None
    longitude: float | None = None
    accuracy: float | None = None
    manual_city: str | None = None
    report: bool = False
