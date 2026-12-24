from alembic import context

from app.db import Base, engine

with engine.begin() as conn:
    context.configure(
        connection=conn, target_metadata=Base.metadata, render_as_batch=True
    )
    context.run_migrations()
