from alembic import context
from backend.app.base import Base
from backend.app import models

target_metadata = Base.metadata

if context.is_offline_mode():
    from backend.app.config import DATABASE_URL
    context.configure(url=DATABASE_URL, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    from backend.app.db import engine
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
        with context.begin_transaction():
            context.run_migrations()
