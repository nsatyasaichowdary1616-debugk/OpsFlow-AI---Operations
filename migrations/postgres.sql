CREATE INDEX IF NOT EXISTS document_fields ON documents USING gin ((payload::jsonb));
-- next
CREATE OR REPLACE FUNCTION ops_immutable() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'immutable'; END $$;
-- next
CREATE OR REPLACE TRIGGER immutable BEFORE UPDATE OR DELETE ON audit_logs FOR EACH ROW EXECUTE FUNCTION ops_immutable();
