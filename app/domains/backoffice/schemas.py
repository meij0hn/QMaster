from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class RoleBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=8)
    email: Optional[str] = Field(default=None, max_length=100)
    fullname: Optional[str] = None
    phone_number: Optional[str] = None
    gender: Optional[str] = Field(default=None, max_length=10)
    identification_type: Optional[str] = None
    identification_number: Optional[str] = None
    branch_code: Optional[str] = Field(default=None, max_length=50)
    user_type: str = Field(default="BACKOFFICE", max_length=100)
    role_ids: list[int] = []


class UserUpdate(BaseModel):
    email: Optional[str] = Field(default=None, max_length=100)
    fullname: Optional[str] = None
    phone_number: Optional[str] = None
    gender: Optional[str] = Field(default=None, max_length=10)
    identification_type: Optional[str] = None
    identification_number: Optional[str] = None
    branch_code: Optional[str] = Field(default=None, max_length=50)
    is_active: Optional[bool] = None
    modified_reason: Optional[str] = Field(default=None, max_length=100)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: Optional[str] = None
    fullname: Optional[str] = None
    phone_number: Optional[str] = None
    gender: Optional[str] = None
    branch_code: Optional[str] = None
    user_type: Optional[str] = None
    user_status: Optional[str] = None
    is_active: Optional[bool] = None
    first_login: Optional[int] = None
    success_login_last_date: Optional[datetime] = None
    created_date: Optional[datetime] = None


class UserDetailResponse(UserResponse):
    roles: list[RoleBrief] = []


class AssignRolesRequest(BaseModel):
    role_ids: list[int]


class RoleCreate(BaseModel):
    name: str = Field(min_length=3, max_length=30)
    description: Optional[str] = Field(default=None, max_length=255)
    user_type: str = Field(default="BACKOFFICE", max_length=100)
    privilege_ids: list[int] = []


class RoleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str] = None
    user_type: Optional[str] = None
    is_active: Optional[bool] = None


class PrivilegeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    parent_id: Optional[int] = None
    name: Optional[str] = None
    route_name: Optional[str] = None
    method: Optional[str] = None
    endpoint: Optional[str] = None
    order: Optional[int] = None
    children: list["PrivilegeResponse"] = []


class MessageResponse(BaseModel):
    message: str
