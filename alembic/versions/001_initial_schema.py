"""Révision Alembic : matérialise ``Base.metadata`` (users / bank_accounts / transactions).

À privilégier en tout début ; les révisions ultérieures devront passer par ``op.alter_*`` explicites
plutôt que ``create_all`` sur un schéma partiellement évolutif.
"""

from alembic import op

from app.database import Base

revision = "001_initial_schema"
down_revision = None


def upgrade() -> None:
    """Crée synchroniquement les tables reflétées par les modèles SQLAlchemy."""
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    """Supprime toutes les tables gérées par ``Base.metadata`` (destructif)."""
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)