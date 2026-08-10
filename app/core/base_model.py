from datetime import datetime
from typing import Optional

import sqlalchemy as sa
from sqlmodel import Field, SQLModel

# BIGSERIAL di PostgreSQL; INTEGER di SQLite agar autoincrement jalan saat testing
BigIntPK = sa.BigInteger().with_variant(sa.Integer(), "sqlite")


class AuditBase(SQLModel):
    """Kolom audit standar mengikuti referensi backoffice.

    created_by/modified_by default varchar(50); tabel yang memakai varchar(100)
    (m_role, m_privilege) meng-override field-nya sendiri.
    """

    created_by: str = Field(
        default="SYSTEM",
        sa_type=sa.String(50),
        nullable=False,
        sa_column_kwargs={"server_default": sa.text("'SYSTEM'")},
    )
    created_date: datetime = Field(
        default_factory=datetime.now,
        nullable=False,
        sa_column_kwargs={"server_default": sa.text("CURRENT_TIMESTAMP")},
    )
    modified_by: Optional[str] = Field(default=None, sa_type=sa.String(50))
    modified_date: Optional[datetime] = Field(default=None)
    is_deleted: Optional[bool] = Field(
        default=False,
        sa_column_kwargs={"server_default": sa.text("false")},
    )
