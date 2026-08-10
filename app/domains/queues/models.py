from datetime import date, datetime
from typing import Optional

import sqlalchemy as sa
from sqlmodel import Field

from app.core.base_model import AuditBase, BigIntPK


class Queue(AuditBase, table=True):
    __tablename__ = "t_queues"
    __table_args__ = (
        sa.Index(
            "idx_t_queues_queue_date_branch_code_status_is_deleted",
            "queue_date",
            "branch_code",
            "status",
            "is_deleted",
        ),
        sa.Index("idx_t_queues_ticket_code", "ticket_code"),
    )

    id: Optional[int] = Field(default=None, primary_key=True, sa_type=BigIntPK)
    queue_number: str = Field(sa_type=sa.String(20), nullable=False)
    queue_date: date = Field(nullable=False)
    branch_code: str = Field(sa_type=sa.String(50), nullable=False)
    ticket_code: str = Field(sa_type=sa.String(100), nullable=False, unique=True)
    status: str = Field(
        default="WAITING",
        sa_type=sa.String(20),
        nullable=False,
        sa_column_kwargs={"server_default": sa.text("'WAITING'")},
    )
    called_date: Optional[datetime] = Field(default=None)
    called_by: Optional[str] = Field(default=None, sa_type=sa.String(50))
    confirmed_date: Optional[datetime] = Field(default=None)
    counter_number: Optional[int] = Field(default=None, sa_type=sa.Integer)
