import logging
from sqlalchemy import text, inspect

logger = logging.getLogger("serviceconnect.migrations")


def ensure_schema_updates(engine):
    """
    Safely adds new columns to existing PostgreSQL or SQLite tables
    without dropping tables or deleting existing records.
    """
    inspector = inspect(engine)
    existing_tables = inspector.get_table_names()
    dialect = engine.dialect.name  # 'postgresql' or 'sqlite'

    json_type = "JSONB" if dialect == "postgresql" else "TEXT"

    migrations = {
        "providers": [
            ("category_details", f"{json_type} DEFAULT '{{}}'"),
            ("portfolio_images", f"{json_type} DEFAULT '[]'"),
            ("offers_multi_day", "BOOLEAN NOT NULL DEFAULT FALSE" if dialect == "postgresql" else "BOOLEAN NOT NULL DEFAULT 0"),
            ("offers_outstation", "BOOLEAN NOT NULL DEFAULT FALSE" if dialect == "postgresql" else "BOOLEAN NOT NULL DEFAULT 0"),
        ],
        "service_requests": [
            ("subcategory", "VARCHAR(150)"),
            ("start_date", "DATE"),
            ("end_date", "DATE"),
            ("total_days", "INTEGER NOT NULL DEFAULT 1"),
            ("request_details", f"{json_type} DEFAULT '{{}}'"),
        ],
        "bookings": [
            ("subcategory", "VARCHAR(150)"),
            ("start_date", "DATE"),
            ("end_date", "DATE"),
            ("total_days", "INTEGER NOT NULL DEFAULT 1"),
            ("booking_details", f"{json_type} DEFAULT '{{}}'"),
        ],
    }

    with engine.begin() as conn:
        for table_name, columns in migrations.items():
            if table_name not in existing_tables:
                continue
            current_cols = {col["name"] for col in inspector.get_columns(table_name)}
            for col_name, col_def in columns:
                if col_name not in current_cols:
                    stmt = f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_def}"
                    logger.info(f"Applying non-destructive schema migration: {stmt}")
                    conn.execute(text(stmt))
