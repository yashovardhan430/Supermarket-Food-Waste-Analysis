\set ON_ERROR_STOP on
BEGIN;
CREATE SCHEMA freshtrack;
SET search_path TO freshtrack;
\ir schema.sql
\copy inventory FROM 'output/clean.csv' CSV HEADER
\ir core.sql
\ir questions.sql
COMMIT;
