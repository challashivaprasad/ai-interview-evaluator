"""add question type and mcq fields

Revision ID: a2934076fde9
Revises: 7dbc09f2f697
Create Date: 2026-09-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a2934076fde9"
down_revision: Union[str, Sequence[str], None] = "7dbc09f2f697"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add question_type with a temporary server default.
    # Existing questions will be treated as descriptive questions.
    op.add_column(
        "question_answers",
        sa.Column(
            "question_type",
            sa.String(length=30),
            nullable=False,
            server_default="descriptive",
        ),
    )

    # MCQ options.
    op.add_column(
        "question_answers",
        sa.Column(
            "options",
            sa.JSON(),
            nullable=True,
        ),
    )

    # Correct answer for MCQ questions.
    op.add_column(
        "question_answers",
        sa.Column(
            "correct_answer",
            sa.String(length=500),
            nullable=True,
        ),
    )

    # Remove the server default after existing rows have been populated.
    op.alter_column(
        "question_answers",
        "question_type",
        server_default=None,
    )


def downgrade() -> None:
    op.drop_column(
        "question_answers",
        "correct_answer",
    )

    op.drop_column(
        "question_answers",
        "options",
    )

    op.drop_column(
        "question_answers",
        "question_type",
    )