"""Create or upgrade the Tier 2 PostgreSQL schema. Run before the API starts."""

from __future__ import annotations

import os
from pathlib import Path

from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

from alembic import command
from infrapulse.stores.base import Base

ALEMBIC_INI = Path(__file__).resolve().parents[3] / "alembic.ini"
FIRST_REVISION = "0001_initial_oltp"


def migrate(dsn: str) -> None:
    """Apply every migration. Databases made before migrations ran are brought to the first revision, rows intact."""
    engine = create_engine(dsn)
    try:
        tables = set(inspect(engine).get_table_names())
        adopt = "alembic_version" not in tables and bool(tables & set(Base.metadata.tables))
        if adopt:
            with engine.begin() as conn:
                # Those databases were built on first use, so some tables, the vector column, or its index can be missing
                conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                Base.metadata.create_all(conn)
                conn.execute(text("ALTER TABLE project_embeddings ADD COLUMN IF NOT EXISTS embedding_vec vector(128)"))
                conn.execute(
                    text(
                        "CREATE INDEX IF NOT EXISTS ix_project_embeddings_vec_hnsw "
                        "ON project_embeddings USING hnsw (embedding_vec vector_cosine_ops)"
                    )
                )
    finally:
        engine.dispose()

    config = Config(str(ALEMBIC_INI))
    config.set_main_option("script_location", str(ALEMBIC_INI.parent / "alembic"))
    config.attributes["url"] = dsn
    if adopt:
        command.stamp(config, FIRST_REVISION)
    command.upgrade(config, "head")


if __name__ == "__main__":
    postgres_dsn = os.getenv("INFRAPULSE_POSTGRES_DSN", "").strip()
    if postgres_dsn:
        migrate(postgres_dsn)
