from alembic import context

import app.models  # noqa: F401  (registra as tabelas na Base)
from app.database.connection import DATABASE_URL, Base, engine

OPTIONS = {
    "target_metadata": Base.metadata,
    # O SQLite quase não tem ALTER TABLE: o modo batch recria a tabela.
    "render_as_batch": True,
}

if context.is_offline_mode():
    context.configure(url=DATABASE_URL, literal_binds=True, **OPTIONS)
    with context.begin_transaction():
        context.run_migrations()
else:
    with engine.connect() as connection:
        context.configure(connection=connection, **OPTIONS)
        with context.begin_transaction():
            context.run_migrations()
