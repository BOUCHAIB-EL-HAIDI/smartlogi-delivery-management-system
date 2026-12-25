"""add utilisateurs table

Revision ID: 0002_add_utilisateurs
Revises: 0001_initial_schema
Create Date: 2026-12-24
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0002_add_utilisateurs"
down_revision: str | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "utilisateurs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("mot_de_passe_hash", sa.String(length=255), nullable=False),
        sa.Column("role", sa.String(length=30), nullable=False),
        sa.Column("actif", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "date_creation",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column("id_client_expediteur", sa.Integer(), nullable=True),
        sa.Column("id_livreur", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["id_client_expediteur"], ["clients_expediteurs.id"]
        ),
        sa.ForeignKeyConstraint(["id_livreur"], ["livreurs.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("id_client_expediteur"),
        sa.UniqueConstraint("id_livreur"),
    )
    op.create_index(op.f("ix_utilisateurs_id"), "utilisateurs", ["id"], unique=False)
    op.create_index(
        op.f("ix_utilisateurs_email"), "utilisateurs", ["email"], unique=True
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_utilisateurs_email"), table_name="utilisateurs")
    op.drop_index(op.f("ix_utilisateurs_id"), table_name="utilisateurs")
    op.drop_table("utilisateurs")
