"""add appointment overlap constraint

Revision ID: daa76d4693cd
Revises: 8e9a9a1c9dc9
Create Date: 2026-12-15 16:39:53.782260

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "daa76d4693cd"
down_revision: Union[str, Sequence[str], None] = "8e9a9a1c9dc9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.execute(
    """
        ALTER TABLE appointments
        ADD CONSTRAINT ex_appointments_employee_overlap
        EXCLUDE USING gist (
            employee_id WITH =,
            tstzrange(start_at, end_at, '[)') WITH &&
        );
    """
    )


def downgrade() -> None:
    op.execute(
        "ALTER TABLE appointments DROP CONSTRAINT ex_appointments_employee_overlap;"
    )
    op.execute("DROP EXTENSION IF EXISTS btree_gist")
