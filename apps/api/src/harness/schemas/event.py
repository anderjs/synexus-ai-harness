from datetime import datetime

from pydantic import BaseModel


class Event(BaseModel):
    event_id: str
    execution_id: str
    sequence: int
    timestamp: datetime
    type: str
    payload: dict[str, str]
