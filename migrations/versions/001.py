import sqlalchemy as sa
from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.create_table(
        "organizations",
        sa.Column("name", sa.String(), nullable=True),
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("created", sa.Float(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_organizations_created"), "organizations", ["created"], unique=False
    )
    op.create_table(
        "users",
        sa.Column("name", sa.String(), nullable=True),
        sa.Column("password", sa.String(), nullable=True),
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("created", sa.Float(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_index(op.f("ix_users_created"), "users", ["created"], unique=False)
    op.create_table(
        "audit",
        sa.Column("user", sa.String(), nullable=False),
        sa.Column("org", sa.String(), nullable=False),
        sa.Column("action", sa.String(), nullable=True),
        sa.Column("target", sa.String(), nullable=True),
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("created", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(["org"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_audit_created"), "audit", ["created"], unique=False)
    op.create_index(op.f("ix_audit_org"), "audit", ["org"], unique=False)
    op.create_index(op.f("ix_audit_user"), "audit", ["user"], unique=False)
    op.create_table(
        "clones",
        sa.Column("org", sa.String(), nullable=False),
        sa.Column("owner", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=True),
        sa.Column("profile", sa.JSON(), nullable=True),
        sa.Column("config", sa.JSON(), nullable=True),
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("created", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(["org"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["owner"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_clones_created"), "clones", ["created"], unique=False)
    op.create_index(op.f("ix_clones_org"), "clones", ["org"], unique=False)
    op.create_index(op.f("ix_clones_owner"), "clones", ["owner"], unique=False)
    op.create_table(
        "memberships",
        sa.Column("user", sa.String(), nullable=False),
        sa.Column("org", sa.String(), nullable=False),
        sa.Column("access", sa.String(), nullable=True),
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("created", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(["org"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("org", "user"),
    )
    op.create_index(
        op.f("ix_memberships_created"), "memberships", ["created"], unique=False
    )
    op.create_index(op.f("ix_memberships_org"), "memberships", ["org"], unique=False)
    op.create_index(op.f("ix_memberships_user"), "memberships", ["user"], unique=False)
    op.create_table(
        "sessions",
        sa.Column("user", sa.String(), nullable=False),
        sa.Column("digest", sa.String(), nullable=True),
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("created", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(["user"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("digest"),
    )
    op.create_index(op.f("ix_sessions_created"), "sessions", ["created"], unique=False)
    op.create_index(op.f("ix_sessions_user"), "sessions", ["user"], unique=False)
    op.create_table(
        "decisions",
        sa.Column("title", sa.String(), nullable=True),
        sa.Column("data", sa.JSON(), nullable=True),
        sa.Column("outcome", sa.Text(), nullable=True),
        sa.Column("clone", sa.String(), nullable=False),
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("created", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(["clone"], ["clones.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_decisions_clone"), "decisions", ["clone"], unique=False)
    op.create_index(
        op.f("ix_decisions_created"), "decisions", ["created"], unique=False
    )
    op.create_table(
        "documents",
        sa.Column("name", sa.String(), nullable=True),
        sa.Column("hash", sa.String(), nullable=True),
        sa.Column("version", sa.Integer(), nullable=True),
        sa.Column("pages", sa.JSON(), nullable=True),
        sa.Column("clone", sa.String(), nullable=False),
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("created", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(["clone"], ["clones.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("clone", "hash"),
    )
    op.create_index(op.f("ix_documents_clone"), "documents", ["clone"], unique=False)
    op.create_index(
        op.f("ix_documents_created"), "documents", ["created"], unique=False
    )
    op.create_table(
        "memories",
        sa.Column("user", sa.String(), nullable=False),
        sa.Column("text", sa.Text(), nullable=True),
        sa.Column("kind", sa.String(), nullable=True),
        sa.Column("status", sa.String(), nullable=True),
        sa.Column("source", sa.String(), nullable=True),
        sa.Column("importance", sa.Float(), nullable=True),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("accessed", sa.Float(), nullable=True),
        sa.Column("expires", sa.Float(), nullable=True),
        sa.Column("vector", sa.JSON(), nullable=True),
        sa.Column("clone", sa.String(), nullable=False),
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("created", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(["clone"], ["clones.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("clone", "text"),
    )
    op.create_index(op.f("ix_memories_clone"), "memories", ["clone"], unique=False)
    op.create_index(op.f("ix_memories_created"), "memories", ["created"], unique=False)
    op.create_index(op.f("ix_memories_user"), "memories", ["user"], unique=False)
    op.create_table(
        "roles",
        sa.Column("name", sa.String(), nullable=True),
        sa.Column("config", sa.JSON(), nullable=True),
        sa.Column("clone", sa.String(), nullable=False),
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("created", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(["clone"], ["clones.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_roles_clone"), "roles", ["clone"], unique=False)
    op.create_index(op.f("ix_roles_created"), "roles", ["created"], unique=False)
    op.create_table(
        "usage",
        sa.Column("data", sa.JSON(), nullable=True),
        sa.Column("clone", sa.String(), nullable=False),
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("created", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(["clone"], ["clones.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_usage_clone"), "usage", ["clone"], unique=False)
    op.create_index(op.f("ix_usage_created"), "usage", ["created"], unique=False)
    op.create_table(
        "versions",
        sa.Column("target", sa.String(), nullable=True),
        sa.Column("user", sa.String(), nullable=False),
        sa.Column("data", sa.JSON(), nullable=True),
        sa.Column("clone", sa.String(), nullable=False),
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("created", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(["clone"], ["clones.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_versions_clone"), "versions", ["clone"], unique=False)
    op.create_index(op.f("ix_versions_created"), "versions", ["created"], unique=False)
    op.create_index(op.f("ix_versions_target"), "versions", ["target"], unique=False)
    op.create_index(op.f("ix_versions_user"), "versions", ["user"], unique=False)
    op.create_table(
        "chunks",
        sa.Column("document", sa.String(), nullable=False),
        sa.Column("page", sa.Integer(), nullable=True),
        sa.Column("text", sa.Text(), nullable=True),
        sa.Column("vector", sa.JSON(), nullable=True),
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("created", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(["document"], ["documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_chunks_created"), "chunks", ["created"], unique=False)
    op.create_index(op.f("ix_chunks_document"), "chunks", ["document"], unique=False)
    op.create_table(
        "conversations",
        sa.Column("role", sa.String(), nullable=False),
        sa.Column("user", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=True),
        sa.Column("clone", sa.String(), nullable=False),
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("created", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(["clone"], ["clones.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["role"], ["roles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_conversations_clone"), "conversations", ["clone"], unique=False
    )
    op.create_index(
        op.f("ix_conversations_created"), "conversations", ["created"], unique=False
    )
    op.create_index(
        op.f("ix_conversations_role"), "conversations", ["role"], unique=False
    )
    op.create_index(
        op.f("ix_conversations_user"), "conversations", ["user"], unique=False
    )
    op.create_table(
        "messages",
        sa.Column("conversation", sa.String(), nullable=False),
        sa.Column("speaker", sa.String(), nullable=True),
        sa.Column("text", sa.Text(), nullable=True),
        sa.Column("sources", sa.JSON(), nullable=True),
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("created", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(
            ["conversation"], ["conversations.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_messages_conversation"), "messages", ["conversation"], unique=False
    )
    op.create_index(op.f("ix_messages_created"), "messages", ["created"], unique=False)
    op.create_table(
        "feedback",
        sa.Column("user", sa.String(), nullable=False),
        sa.Column("message", sa.String(), nullable=False),
        sa.Column("rating", sa.String(), nullable=True),
        sa.Column("correction", sa.Text(), nullable=True),
        sa.Column("clone", sa.String(), nullable=False),
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("created", sa.Float(), nullable=True),
        sa.ForeignKeyConstraint(["clone"], ["clones.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["message"], ["messages.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_feedback_clone"), "feedback", ["clone"], unique=False)
    op.create_index(op.f("ix_feedback_created"), "feedback", ["created"], unique=False)
    op.create_index(op.f("ix_feedback_message"), "feedback", ["message"], unique=False)
    op.create_index(op.f("ix_feedback_user"), "feedback", ["user"], unique=False)


def downgrade():
    op.drop_index(op.f("ix_feedback_user"), table_name="feedback")
    op.drop_index(op.f("ix_feedback_message"), table_name="feedback")
    op.drop_index(op.f("ix_feedback_created"), table_name="feedback")
    op.drop_index(op.f("ix_feedback_clone"), table_name="feedback")
    op.drop_table("feedback")
    op.drop_index(op.f("ix_messages_created"), table_name="messages")
    op.drop_index(op.f("ix_messages_conversation"), table_name="messages")
    op.drop_table("messages")
    op.drop_index(op.f("ix_conversations_user"), table_name="conversations")
    op.drop_index(op.f("ix_conversations_role"), table_name="conversations")
    op.drop_index(op.f("ix_conversations_created"), table_name="conversations")
    op.drop_index(op.f("ix_conversations_clone"), table_name="conversations")
    op.drop_table("conversations")
    op.drop_index(op.f("ix_chunks_document"), table_name="chunks")
    op.drop_index(op.f("ix_chunks_created"), table_name="chunks")
    op.drop_table("chunks")
    op.drop_index(op.f("ix_versions_user"), table_name="versions")
    op.drop_index(op.f("ix_versions_target"), table_name="versions")
    op.drop_index(op.f("ix_versions_created"), table_name="versions")
    op.drop_index(op.f("ix_versions_clone"), table_name="versions")
    op.drop_table("versions")
    op.drop_index(op.f("ix_usage_created"), table_name="usage")
    op.drop_index(op.f("ix_usage_clone"), table_name="usage")
    op.drop_table("usage")
    op.drop_index(op.f("ix_roles_created"), table_name="roles")
    op.drop_index(op.f("ix_roles_clone"), table_name="roles")
    op.drop_table("roles")
    op.drop_index(op.f("ix_memories_user"), table_name="memories")
    op.drop_index(op.f("ix_memories_created"), table_name="memories")
    op.drop_index(op.f("ix_memories_clone"), table_name="memories")
    op.drop_table("memories")
    op.drop_index(op.f("ix_documents_created"), table_name="documents")
    op.drop_index(op.f("ix_documents_clone"), table_name="documents")
    op.drop_table("documents")
    op.drop_index(op.f("ix_decisions_created"), table_name="decisions")
    op.drop_index(op.f("ix_decisions_clone"), table_name="decisions")
    op.drop_table("decisions")
    op.drop_index(op.f("ix_sessions_user"), table_name="sessions")
    op.drop_index(op.f("ix_sessions_created"), table_name="sessions")
    op.drop_table("sessions")
    op.drop_index(op.f("ix_memberships_user"), table_name="memberships")
    op.drop_index(op.f("ix_memberships_org"), table_name="memberships")
    op.drop_index(op.f("ix_memberships_created"), table_name="memberships")
    op.drop_table("memberships")
    op.drop_index(op.f("ix_clones_owner"), table_name="clones")
    op.drop_index(op.f("ix_clones_org"), table_name="clones")
    op.drop_index(op.f("ix_clones_created"), table_name="clones")
    op.drop_table("clones")
    op.drop_index(op.f("ix_audit_user"), table_name="audit")
    op.drop_index(op.f("ix_audit_org"), table_name="audit")
    op.drop_index(op.f("ix_audit_created"), table_name="audit")
    op.drop_table("audit")
    op.drop_index(op.f("ix_users_created"), table_name="users")
    op.drop_table("users")
    op.drop_index(op.f("ix_organizations_created"), table_name="organizations")
    op.drop_table("organizations")
