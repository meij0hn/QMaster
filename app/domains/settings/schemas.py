from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class QueueSettingsUpdate(BaseModel):
    branch_code: str = Field(max_length=50)
    show_title: Optional[str] = Field(default=None, max_length=255)
    logo_path: Optional[str] = Field(default=None, max_length=255)
    queue_prefix: Optional[str] = Field(default=None, max_length=10)
    is_active: Optional[bool] = None


class QueueSettingsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    branch_code: str
    show_title: Optional[str] = None
    logo_path: Optional[str] = None
    queue_prefix: Optional[str] = None
    is_active: Optional[bool] = None
