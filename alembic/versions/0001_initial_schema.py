"""initial schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-18 15:20:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create initial SmartLogi tables."""
    op.create_table(
        "clients_expediteurs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nom", sa.String(length=100), nullable=False),
        sa.Column("prenom", sa.String(length=100), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("telephone", sa.String(length=30), nullable=False),
        sa.Column("adresse", sa.String(length=255), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_clients_expediteurs_email"), "clients_expediteurs", ["email"], unique=True)
    op.create_index(op.f("ix_clients_expediteurs_id"), "clients_expediteurs", ["id"], unique=False)

    op.create_table(
        "destinataires",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nom", sa.String(length=100), nullable=False),
        sa.Column("prenom", sa.String(length=100), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("telephone", sa.String(length=30), nullable=False),
        sa.Column("adresse", sa.String(length=255), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_destinataires_email"), "destinataires", ["email"], unique=True)
    op.create_index(op.f("ix_destinataires_id"), "destinataires", ["id"], unique=False)

    op.create_table(
        "zones",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nom", sa.String(length=100), nullable=False),
        sa.Column("code_postal", sa.String(length=20), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_zones_code_postal"), "zones", ["code_postal"], unique=True)
    op.create_index(op.f("ix_zones_id"), "zones", ["id"], unique=False)

    op.create_table(
        "livreurs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nom", sa.String(length=100), nullable=False),
        sa.Column("prenom", sa.String(length=100), nullable=False),
        sa.Column("telephone", sa.String(length=30), nullable=False),
        sa.Column("vehicule", sa.String(length=100), nullable=False),
        sa.Column("id_zone", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["id_zone"], ["zones.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_livreurs_id"), "livreurs", ["id"], unique=False)

    op.create_table(
        "colis",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("tracking_number", sa.String(length=50), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("poids", sa.Float(), nullable=False),
        sa.Column("statut", sa.String(length=50), nullable=False),
        sa.Column("priorite", sa.String(length=50), nullable=False),
        sa.Column("ville_destination", sa.String(length=100), nullable=False),
        sa.Column("preuve_livraison", sa.Text(), nullable=True),
        sa.Column("id_livreur", sa.Integer(), nullable=True),
        sa.Column("id_client_expediteur", sa.Integer(), nullable=False),
        sa.Column("id_destinataire", sa.Integer(), nullable=False),
        sa.Column("id_zone", sa.Integer(), nullable=False),
        sa.Column(
            "date_creation",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["id_client_expediteur"], ["clients_expediteurs.id"]),
        sa.ForeignKeyConstraint(["id_destinataire"], ["destinataires.id"]),
        sa.ForeignKeyConstraint(["id_livreur"], ["livreurs.id"]),
        sa.ForeignKeyConstraint(["id_zone"], ["zones.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_colis_id"), "colis", ["id"], unique=False)
    op.create_index(op.f("ix_colis_tracking_number"), "colis", ["tracking_number"], unique=True)

    op.create_table(
        "historique_livraisons",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("id_colis", sa.Integer(), nullable=False),
        sa.Column("statut", sa.String(length=50), nullable=False),
        sa.Column(
            "date_changement",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("commentaire", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["id_colis"], ["colis.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_historique_livraisons_id"), "historique_livraisons", ["id"], unique=False)


def downgrade() -> None:
    """Drop initial SmartLogi tables."""
    op.drop_index(op.f("ix_historique_livraisons_id"), table_name="historique_livraisons")
    op.drop_table("historique_livraisons")

    op.drop_index(op.f("ix_colis_tracking_number"), table_name="colis")
    op.drop_index(op.f("ix_colis_id"), table_name="colis")
    op.drop_table("colis")

    op.drop_index(op.f("ix_livreurs_id"), table_name="livreurs")
    op.drop_table("livreurs")

    op.drop_index(op.f("ix_zones_id"), table_name="zones")
    op.drop_index(op.f("ix_zones_code_postal"), table_name="zones")
    op.drop_table("zones")

    op.drop_index(op.f("ix_destinataires_id"), table_name="destinataires")
    op.drop_index(op.f("ix_destinataires_email"), table_name="destinataires")
    op.drop_table("destinataires")

    op.drop_index(op.f("ix_clients_expediteurs_id"), table_name="clients_expediteurs")
    op.drop_index(op.f("ix_clients_expediteurs_email"), table_name="clients_expediteurs")
    op.drop_table("clients_expediteurs")
