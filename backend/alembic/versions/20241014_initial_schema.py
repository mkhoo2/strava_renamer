"""initial schema

Revision ID: 20241014_initial_schema
Revises: 
Create Date: 2024-10-14 20:00:00.000000
"""

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "20241014_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "strava_connections",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("strava_athlete_id", sa.BigInteger(), nullable=False),
        sa.Column("access_token_encrypted", sa.Text(), nullable=False),
        sa.Column("refresh_token_encrypted", sa.Text(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("granted_scopes", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("renaming_enabled", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("disconnected_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("strava_athlete_id"),
    )
    op.create_index(op.f("ix_strava_connections_strava_athlete_id"), "strava_connections", ["strava_athlete_id"], unique=False)
    op.create_index(op.f("ix_strava_connections_status"), "strava_connections", ["status"], unique=False)

    op.create_table(
        "oauth_states",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("state_hash", sa.String(length=128), nullable=False),
        sa.Column("browser_session_id", sa.String(length=128), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("consumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("state_hash"),
    )
    op.create_index(op.f("ix_oauth_states_browser_session_id"), "oauth_states", ["browser_session_id"], unique=False)
    op.create_index(op.f("ix_oauth_states_state_hash"), "oauth_states", ["state_hash"], unique=False)

    op.create_table(
        "activity_processing_jobs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("strava_connection_id", sa.String(length=36), nullable=True),
        sa.Column("strava_athlete_id", sa.BigInteger(), nullable=False),
        sa.Column("strava_activity_id", sa.BigInteger(), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("event_metadata", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("attempt_count", sa.Integer(), nullable=False),
        sa.Column("max_attempts", sa.Integer(), nullable=False),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("failure_category", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["strava_connection_id"], ["strava_connections.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("strava_connection_id", "strava_athlete_id", "strava_activity_id", "event_type", name="uq_activity_processing_job"),
    )
    op.create_index(op.f("ix_activity_processing_jobs_status"), "activity_processing_jobs", ["status"], unique=False)
    op.create_index(op.f("ix_activity_processing_jobs_strava_activity_id"), "activity_processing_jobs", ["strava_activity_id"], unique=False)
    op.create_index(op.f("ix_activity_processing_jobs_strava_athlete_id"), "activity_processing_jobs", ["strava_athlete_id"], unique=False)
    op.create_index(op.f("ix_activity_processing_jobs_next_attempt_at"), "activity_processing_jobs", ["next_attempt_at"], unique=False)
    op.create_index(op.f("ix_activity_processing_jobs_strava_connection_id"), "activity_processing_jobs", ["strava_connection_id"], unique=False)

    op.create_table(
        "processed_webhook_events",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("source_event_id", sa.String(length=128), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("athlete_id", sa.BigInteger(), nullable=True),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_event_id", "event_type", name="uq_processed_webhook_event"),
    )
    op.create_index(op.f("ix_processed_webhook_events_athlete_id"), "processed_webhook_events", ["athlete_id"], unique=False)
    op.create_index(op.f("ix_processed_webhook_events_event_type"), "processed_webhook_events", ["event_type"], unique=False)
    op.create_index(op.f("ix_processed_webhook_events_source_event_id"), "processed_webhook_events", ["source_event_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_processed_webhook_events_source_event_id"), table_name="processed_webhook_events")
    op.drop_index(op.f("ix_processed_webhook_events_event_type"), table_name="processed_webhook_events")
    op.drop_index(op.f("ix_processed_webhook_events_athlete_id"), table_name="processed_webhook_events")
    op.drop_table("processed_webhook_events")

    op.drop_index(op.f("ix_activity_processing_jobs_strava_connection_id"), table_name="activity_processing_jobs")
    op.drop_index(op.f("ix_activity_processing_jobs_next_attempt_at"), table_name="activity_processing_jobs")
    op.drop_index(op.f("ix_activity_processing_jobs_strava_athlete_id"), table_name="activity_processing_jobs")
    op.drop_index(op.f("ix_activity_processing_jobs_strava_activity_id"), table_name="activity_processing_jobs")
    op.drop_index(op.f("ix_activity_processing_jobs_status"), table_name="activity_processing_jobs")
    op.drop_table("activity_processing_jobs")

    op.drop_index(op.f("ix_oauth_states_state_hash"), table_name="oauth_states")
    op.drop_index(op.f("ix_oauth_states_browser_session_id"), table_name="oauth_states")
    op.drop_table("oauth_states")

    op.drop_index(op.f("ix_strava_connections_status"), table_name="strava_connections")
    op.drop_index(op.f("ix_strava_connections_strava_athlete_id"), table_name="strava_connections")
    op.drop_table("strava_connections")
