from typing import Optional

import sqlalchemy as sa
from sqlmodel import Field

from app.core.base_model import AuditBase, BigIntPK


class Branch(AuditBase, table=True):
    __tablename__ = "m_branch"
    __table_args__ = (
        sa.Index("idx_m_branch_branch_code_is_deleted", "branch_code", "is_deleted"),
    )

    id: Optional[int] = Field(default=None, primary_key=True, sa_type=BigIntPK)
    branch_code: str = Field(sa_type=sa.String(50), nullable=False, unique=True)
    branch_name: str = Field(sa_type=sa.String(100), nullable=False)
    address: Optional[str] = Field(default=None, sa_type=sa.String(255))
    is_active: Optional[bool] = Field(default=None)


class QueueSettings(AuditBase, table=True):
    __tablename__ = "m_queue_settings"
    __table_args__ = (
        sa.Index("idx_m_queue_settings_branch_code_is_deleted", "branch_code", "is_deleted"),
    )

    id: Optional[int] = Field(default=None, primary_key=True, sa_type=BigIntPK)
    branch_code: str = Field(sa_type=sa.String(50), nullable=False)
    show_title: Optional[str] = Field(default=None, sa_type=sa.String(255))
    logo_path: Optional[str] = Field(default=None, sa_type=sa.String(255))
    queue_prefix: Optional[str] = Field(default=None, sa_type=sa.String(10))
    is_active: Optional[bool] = Field(default=None)
