from datetime import datetime
from typing import Optional

import sqlalchemy as sa
from sqlmodel import Field, SQLModel

from app.core.base_model import AuditBase, BigIntPK


class UserPortal(AuditBase, table=True):
    __tablename__ = "m_user_portal"
    __table_args__ = (
        sa.Index("idx_m_user_portal_email_is_deleted", sa.text("lower(email)"), "is_deleted"),
        sa.Index("idx_m_user_portal_refresh_token", "refresh_token"),
        sa.Index("idx_m_user_portal_username_is_deleted", sa.text("lower(username)"), "is_deleted"),
        sa.Index(
            "idx_m_user_portal_username_user_portal_type_is_deleted",
            sa.text("lower(username)"),
            "user_type",
            "is_deleted",
        ),
    )

    id: Optional[int] = Field(default=None, primary_key=True, sa_type=BigIntPK)
    username: str = Field(sa_type=sa.String(50), nullable=False)
    password: Optional[str] = Field(default=None, sa_type=sa.String(60))
    email: Optional[str] = Field(default=None, sa_type=sa.String(100))
    modified_username_date: Optional[datetime] = Field(default=None)
    modified_username_success_count: Optional[int] = Field(default=None, sa_type=sa.BigInteger)
    modified_username_failed_count: Optional[int] = Field(default=None, sa_type=sa.BigInteger)
    success_login_last_date: Optional[datetime] = Field(default=None)
    failed_login_last_date: Optional[datetime] = Field(default=None)
    failed_login_attempt: Optional[int] = Field(default=None, sa_type=sa.BigInteger)
    token: Optional[str] = Field(default=None, sa_type=sa.String(100))
    refresh_token: Optional[str] = Field(default=None, sa_type=sa.String(100))
    expire_refresh_token: Optional[int] = Field(default=None, sa_type=sa.BigInteger)
    branch_code: Optional[str] = Field(default=None, sa_type=sa.String(50))
    user_status: Optional[str] = Field(default=None, sa_type=sa.String(50))
    first_login: Optional[int] = Field(default=None, sa_type=sa.BigInteger)
    modified_reason: Optional[str] = Field(default=None, sa_type=sa.String(100))
    deleted_date: Optional[datetime] = Field(default=None)
    user_type: Optional[str] = Field(default=None, sa_type=sa.String(100))
    fullname: Optional[str] = Field(default=None, sa_type=sa.String)
    identification_number: Optional[str] = Field(default=None, sa_type=sa.String)
    phone_number: Optional[str] = Field(default=None, sa_type=sa.String)
    is_waiting_approval: Optional[bool] = Field(default=None)
    identification_type: Optional[str] = Field(default=None, sa_type=sa.String)
    is_active: Optional[bool] = Field(default=None)
    gender: Optional[str] = Field(default=None, sa_type=sa.String(10))
    last_change_password: datetime = Field(
        default_factory=datetime.now,
        nullable=False,
        sa_column_kwargs={"server_default": sa.text("now()")},
    )


class Role(AuditBase, table=True):
    __tablename__ = "m_role"
    __table_args__ = (
        sa.Index("idx_m_role_name_is_deleted", "name", "is_deleted"),
    )

    id: Optional[int] = Field(default=None, primary_key=True, sa_type=BigIntPK)
    created_by: str = Field(
        default="SYSTEM",
        sa_type=sa.String(100),
        nullable=False,
        sa_column_kwargs={"server_default": sa.text("'SYSTEM'")},
    )
    modified_by: Optional[str] = Field(default=None, sa_type=sa.String(100))
    description: Optional[str] = Field(default=None, sa_type=sa.String(255))
    name: str = Field(sa_type=sa.String(30), nullable=False)
    user_type: Optional[str] = Field(default=None, sa_type=sa.String(100))
    is_active: Optional[bool] = Field(default=None)
    is_waiting_approval: Optional[bool] = Field(default=None)


class UserRole(SQLModel, table=True):
    __tablename__ = "m_user_role"
    __table_args__ = (
        sa.Index("idx_user_role_role_id", "role_id"),
        sa.Index("idx_user_role_user_id", "user_id"),
        sa.Index("idx_user_role_user_id_role_id", "user_id", "role_id"),
    )

    id: Optional[int] = Field(default=None, primary_key=True, sa_type=BigIntPK)
    user_id: Optional[int] = Field(default=None, sa_type=sa.BigInteger)
    role_id: Optional[int] = Field(default=None, sa_type=sa.BigInteger)


class Privilege(AuditBase, table=True):
    __tablename__ = "m_privilege"
    __table_args__ = (
        sa.Index("idx_m_privilege_endpoint_user_portal_type", "endpoint", "user_type"),
        sa.Index("idx_m_privilege_is_deleted", "is_deleted"),
        sa.Index("idx_m_privilege_is_deleted_user_portal_type", "is_deleted", "user_type"),
        sa.Index(
            "idx_m_privilege_is_deleted_user_portal_type_parent_id_order",
            "is_deleted",
            "user_type",
            "parent_id",
            "order",
        ),
        sa.Index(
            "idx_m_privilege_route_name_parent_id_user_portal_type_is_delete",
            "route_name",
            "parent_id",
            "user_type",
            "is_deleted",
        ),
    )

    id: Optional[int] = Field(default=None, primary_key=True, sa_type=BigIntPK)
    parent_id: Optional[int] = Field(default=None, sa_type=sa.BigInteger)
    created_by: str = Field(
        default="SYSTEM",
        sa_type=sa.String(100),
        nullable=False,
        sa_column_kwargs={"server_default": sa.text("'SYSTEM'")},
    )
    modified_by: Optional[str] = Field(default=None, sa_type=sa.String(100))
    name: Optional[str] = Field(default=None, sa_type=sa.String(100))
    route_name: Optional[str] = Field(default=None, sa_type=sa.String(100))
    method: Optional[str] = Field(default=None, sa_type=sa.String(100))
    endpoint: Optional[str] = Field(default=None, sa_type=sa.String(100))
    user_type: Optional[str] = Field(default=None, sa_type=sa.String(100))
    order: Optional[int] = Field(default=None, sa_type=sa.Integer)


class RolePrivilege(SQLModel, table=True):
    __tablename__ = "m_role_privilege"
    __table_args__ = (
        sa.Index("idx_m_role_privilege_role_id", "role_id"),
    )

    id: Optional[int] = Field(default=None, primary_key=True, sa_type=BigIntPK)
    privilege_id: int = Field(sa_type=sa.BigInteger, nullable=False)
    role_id: int = Field(sa_type=sa.BigInteger, nullable=False)


class PasswordHistory(SQLModel, table=True):
    __tablename__ = "t_password_history"

    id: Optional[int] = Field(default=None, primary_key=True, sa_type=BigIntPK)
    user_id: int = Field(sa_type=sa.BigInteger, nullable=False)
    value: str = Field(sa_type=sa.String(60), nullable=False)
    created_by: str = Field(sa_type=sa.String(50), nullable=False)
    created_date: datetime = Field(
        default_factory=datetime.now,
        nullable=False,
        sa_column_kwargs={"server_default": sa.text("CURRENT_TIMESTAMP")},
    )
