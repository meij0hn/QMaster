"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-08-08

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ------------------------------------------------------------------
    # backoffice: RBAC
    # ------------------------------------------------------------------
    op.create_table(
        "m_user_portal",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("created_by", sa.String(50), server_default=sa.text("'SYSTEM'"), nullable=False),
        sa.Column("created_date", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("modified_by", sa.String(50), nullable=True),
        sa.Column("modified_date", sa.DateTime(), nullable=True),
        sa.Column("username", sa.String(50), nullable=False),
        sa.Column("password", sa.String(60), nullable=True),
        sa.Column("email", sa.String(100), nullable=True),
        sa.Column("modified_username_date", sa.DateTime(), nullable=True),
        sa.Column("modified_username_success_count", sa.BigInteger(), nullable=True),
        sa.Column("modified_username_failed_count", sa.BigInteger(), nullable=True),
        sa.Column("success_login_last_date", sa.DateTime(), nullable=True),
        sa.Column("failed_login_last_date", sa.DateTime(), nullable=True),
        sa.Column("failed_login_attempt", sa.BigInteger(), nullable=True),
        sa.Column("token", sa.String(100), nullable=True),
        sa.Column("refresh_token", sa.String(100), nullable=True),
        sa.Column("expire_refresh_token", sa.BigInteger(), nullable=True),
        sa.Column("branch_code", sa.String(50), nullable=True),
        sa.Column("user_status", sa.String(50), nullable=True),
        sa.Column("first_login", sa.BigInteger(), nullable=True),
        sa.Column("modified_reason", sa.String(100), nullable=True),
        sa.Column("deleted_date", sa.DateTime(), nullable=True),
        sa.Column("user_type", sa.String(100), nullable=True),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), nullable=True),
        sa.Column("fullname", sa.String(), nullable=True),
        sa.Column("identification_number", sa.String(), nullable=True),
        sa.Column("phone_number", sa.String(), nullable=True),
        sa.Column("is_waiting_approval", sa.Boolean(), nullable=True),
        sa.Column("identification_type", sa.String(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=True),
        sa.Column("gender", sa.String(10), nullable=True),
        sa.Column("last_change_password", sa.DateTime(), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id", name="m_user_portal_pk"),
    )
    op.create_index(
        "idx_m_user_portal_email_is_deleted",
        "m_user_portal",
        [sa.text("lower(email)"), "is_deleted"],
    )
    op.create_index("idx_m_user_portal_refresh_token", "m_user_portal", ["refresh_token"])
    op.create_index(
        "idx_m_user_portal_username_is_deleted",
        "m_user_portal",
        [sa.text("lower(username)"), "is_deleted"],
    )
    op.create_index(
        "idx_m_user_portal_username_user_portal_type_is_deleted",
        "m_user_portal",
        [sa.text("lower(username)"), "user_type", "is_deleted"],
    )

    op.create_table(
        "m_role",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("created_by", sa.String(100), server_default=sa.text("'SYSTEM'"), nullable=False),
        sa.Column("created_date", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("description", sa.String(255), nullable=True),
        sa.Column("name", sa.String(30), nullable=False),
        sa.Column("modified_by", sa.String(100), nullable=True),
        sa.Column("modified_date", sa.DateTime(), nullable=True),
        sa.Column("user_type", sa.String(100), nullable=True),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=True),
        sa.Column("is_waiting_approval", sa.Boolean(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="m_role_pk"),
    )
    op.create_index("idx_m_role_name_is_deleted", "m_role", ["name", "is_deleted"])

    op.create_table(
        "m_user_role",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=True),
        sa.Column("role_id", sa.BigInteger(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="m_user_role_pk"),
    )
    op.create_index("idx_user_role_role_id", "m_user_role", ["role_id"])
    op.create_index("idx_user_role_user_id", "m_user_role", ["user_id"])
    op.create_index("idx_user_role_user_id_role_id", "m_user_role", ["user_id", "role_id"])

    op.create_table(
        "m_privilege",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("parent_id", sa.BigInteger(), nullable=True),
        sa.Column("created_by", sa.String(100), server_default=sa.text("'SYSTEM'"), nullable=False),
        sa.Column("created_date", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("modified_by", sa.String(100), nullable=True),
        sa.Column("modified_date", sa.DateTime(), nullable=True),
        sa.Column("name", sa.String(100), nullable=True),
        sa.Column("route_name", sa.String(100), nullable=True),
        sa.Column("method", sa.String(100), nullable=True),
        sa.Column("endpoint", sa.String(100), nullable=True),
        sa.Column("user_type", sa.String(100), nullable=True),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), nullable=True),
        sa.Column("order", sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="m_privilege_pk"),
    )
    op.create_index("idx_m_privilege_endpoint_user_portal_type", "m_privilege", ["endpoint", "user_type"])
    op.create_index("idx_m_privilege_is_deleted", "m_privilege", ["is_deleted"])
    op.create_index("idx_m_privilege_is_deleted_user_portal_type", "m_privilege", ["is_deleted", "user_type"])
    op.create_index(
        "idx_m_privilege_is_deleted_user_portal_type_parent_id_order",
        "m_privilege",
        ["is_deleted", "user_type", "parent_id", "order"],
    )
    op.create_index(
        "idx_m_privilege_route_name_parent_id_user_portal_type_is_delete",
        "m_privilege",
        ["route_name", "parent_id", "user_type", "is_deleted"],
    )

    op.create_table(
        "m_role_privilege",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("privilege_id", sa.BigInteger(), nullable=False),
        sa.Column("role_id", sa.BigInteger(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="m_role_privilege_pk"),
    )
    op.create_index("idx_m_role_privilege_role_id", "m_role_privilege", ["role_id"])

    op.create_table(
        "t_password_history",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("value", sa.String(60), nullable=False),
        sa.Column("created_by", sa.String(50), nullable=False),
        sa.Column("created_date", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id", name="t_password_history_pk"),
    )

    # ------------------------------------------------------------------
    # settings: branch & queue settings
    # ------------------------------------------------------------------
    op.create_table(
        "m_branch",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("created_by", sa.String(50), server_default=sa.text("'SYSTEM'"), nullable=False),
        sa.Column("created_date", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("modified_by", sa.String(50), nullable=True),
        sa.Column("modified_date", sa.DateTime(), nullable=True),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), nullable=True),
        sa.Column("branch_code", sa.String(50), nullable=False),
        sa.Column("branch_name", sa.String(100), nullable=False),
        sa.Column("address", sa.String(255), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="m_branch_pk"),
        sa.UniqueConstraint("branch_code", name="m_branch_branch_code_key"),
    )
    op.create_index("idx_m_branch_branch_code_is_deleted", "m_branch", ["branch_code", "is_deleted"])

    op.create_table(
        "m_queue_settings",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("created_by", sa.String(50), server_default=sa.text("'SYSTEM'"), nullable=False),
        sa.Column("created_date", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("modified_by", sa.String(50), nullable=True),
        sa.Column("modified_date", sa.DateTime(), nullable=True),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), nullable=True),
        sa.Column("branch_code", sa.String(50), nullable=False),
        sa.Column("show_title", sa.String(255), nullable=True),
        sa.Column("logo_path", sa.String(255), nullable=True),
        sa.Column("queue_prefix", sa.String(10), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="m_queue_settings_pk"),
    )
    op.create_index(
        "idx_m_queue_settings_branch_code_is_deleted",
        "m_queue_settings",
        ["branch_code", "is_deleted"],
    )

    # ------------------------------------------------------------------
    # queues: transaksi antrian
    # ------------------------------------------------------------------
    op.create_table(
        "t_queues",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("created_by", sa.String(50), server_default=sa.text("'SYSTEM'"), nullable=False),
        sa.Column("created_date", sa.DateTime(), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("modified_by", sa.String(50), nullable=True),
        sa.Column("modified_date", sa.DateTime(), nullable=True),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), nullable=True),
        sa.Column("queue_number", sa.String(20), nullable=False),
        sa.Column("queue_date", sa.Date(), nullable=False),
        sa.Column("branch_code", sa.String(50), nullable=False),
        sa.Column("ticket_code", sa.String(100), nullable=False),
        sa.Column("status", sa.String(20), server_default=sa.text("'WAITING'"), nullable=False),
        sa.Column("called_date", sa.DateTime(), nullable=True),
        sa.Column("called_by", sa.String(50), nullable=True),
        sa.Column("confirmed_date", sa.DateTime(), nullable=True),
        sa.Column("counter_number", sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="t_queues_pk"),
        sa.UniqueConstraint("ticket_code", name="t_queues_ticket_code_key"),
    )
    op.create_index(
        "idx_t_queues_queue_date_branch_code_status_is_deleted",
        "t_queues",
        ["queue_date", "branch_code", "status", "is_deleted"],
    )
    op.create_index("idx_t_queues_ticket_code", "t_queues", ["ticket_code"])


def downgrade() -> None:
    op.drop_table("t_queues")
    op.drop_table("m_queue_settings")
    op.drop_table("m_branch")
    op.drop_table("t_password_history")
    op.drop_table("m_role_privilege")
    op.drop_table("m_privilege")
    op.drop_table("m_user_role")
    op.drop_table("m_role")
    op.drop_table("m_user_portal")
