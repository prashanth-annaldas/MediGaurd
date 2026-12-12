"""
Safe, non-destructive, idempotent schema synchronization helper.
Ensures existing tables in PostgreSQL (Render) or SQLite have all columns
defined in SQLAlchemy models without dropping or truncating any data.
"""
from sqlalchemy import inspect, text


def sync_schema(engine, base):
    """Add any missing columns/indexes to existing tables safely."""
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    dialect_name = engine.dialect.name

    with engine.begin() as conn:
        for table in base.metadata.sorted_tables:
            if table.name not in existing_tables:
                continue

            existing_cols = {col["name"]: col for col in inspector.get_columns(table.name)}
            existing_indexes = {idx["name"] for idx in inspector.get_indexes(table.name)}

            for col in table.columns:
                if col.name not in existing_cols:
                    col_type = col.type.compile(dialect=engine.dialect)
                    if dialect_name == "postgresql":
                        stmt = f'ALTER TABLE "{table.name}" ADD COLUMN IF NOT EXISTS "{col.name}" {col_type}'
                    else:
                        stmt = f'ALTER TABLE "{table.name}" ADD COLUMN "{col.name}" {col_type}'
                    conn.execute(text(stmt))
                    print(f"Schema sync: added missing column {table.name}.{col.name} ({col_type})")

                # Ensure index exists if column is indexed
                if col.index:
                    idx_name = f"ix_{table.name}_{col.name}"
                    if idx_name not in existing_indexes:
                        if dialect_name == "postgresql":
                            conn.execute(
                                text(f'CREATE INDEX IF NOT EXISTS "{idx_name}" ON "{table.name}" ("{col.name}")')
                            )
                        else:
                            conn.execute(
                                text(f'CREATE INDEX IF NOT EXISTS "{idx_name}" ON "{table.name}" ("{col.name}")')
                            )

            # PostgreSQL-specific safety checks for patient_reports
            if dialect_name == "postgresql" and table.name == "patient_reports":
                # Ensure appointment_id is nullable so user-uploaded reports without an appointment succeed
                appt_col = existing_cols.get("appointment_id")
                if appt_col and not appt_col.get("nullable", True):
                    conn.execute(
                        text('ALTER TABLE "patient_reports" ALTER COLUMN "appointment_id" DROP NOT NULL')
                    )
                    print("Schema sync: made patient_reports.appointment_id nullable")

                # Ensure foreign key constraint on user_id -> users(id) exists
                existing_fks = inspector.get_foreign_keys("patient_reports")
                has_user_fk = any(
                    fk.get("referred_table") == "users" and fk.get("constrained_columns") == ["user_id"]
                    for fk in existing_fks
                )
                if not has_user_fk:
                    conn.execute(
                        text(
                            'ALTER TABLE "patient_reports" '
                            'ADD CONSTRAINT "fk_patient_reports_user_id" '
                            'FOREIGN KEY ("user_id") REFERENCES "users" ("id")'
                        )
                    )
                    print("Schema sync: added FK constraint fk_patient_reports_user_id")
