-- Safe, idempotent PostgreSQL migration for patient_reports
-- Preserves all existing rows; does NOT drop or truncate any table.

BEGIN;

-- 1. Add user_id column if missing (nullable so existing doctor-uploaded appointment reports stay valid)
ALTER TABLE patient_reports
    ADD COLUMN IF NOT EXISTS user_id INTEGER;

-- 2. Ensure appointment_id is nullable (required for user self-uploaded reports without an appointment)
ALTER TABLE patient_reports
    ALTER COLUMN appointment_id DROP NOT NULL;

-- 3. Add foreign key constraint to users(id) if not already present
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM information_schema.table_constraints tc
        JOIN information_schema.key_column_usage kcu
          ON tc.constraint_name = kcu.constraint_name
         AND tc.table_schema = kcu.table_schema
        WHERE tc.constraint_type = 'FOREIGN KEY'
          AND tc.table_name = 'patient_reports'
          AND kcu.column_name = 'user_id'
    ) THEN
        ALTER TABLE patient_reports
            ADD CONSTRAINT fk_patient_reports_user_id
            FOREIGN KEY (user_id) REFERENCES users(id);
    END IF;
END $$;

-- 4. Create index on user_id matching SQLAlchemy model (index=True)
CREATE INDEX IF NOT EXISTS ix_patient_reports_user_id
    ON patient_reports (user_id);

COMMIT;
