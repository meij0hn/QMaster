from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class TicketPrintRequest(BaseModel):
    branch_code: str = Field(max_length=50)


class QueueResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    queue_number: str
    queue_date: date
    branch_code: str
    status: str
    called_date: Optional[datetime] = None
    called_by: Optional[str] = None
    confirmed_date: Optional[datetime] = None
    counter_number: Optional[int] = None


class TicketResponse(QueueResponse):
    ticket_code: str
    qr_code_base64: str = ""
    show_title: Optional[str] = None
    logo_path: Optional[str] = None


class CallRequest(BaseModel):
    counter_number: int = Field(ge=1)


class DisplayResponse(BaseModel):
    branch_code: str
    show_title: Optional[str] = None
    logo_path: Optional[str] = None
    current: Optional[QueueResponse] = None
    waiting: list[QueueResponse] = []
    last_called: list[QueueResponse] = []
