-- PostgreSQL initialization script for Pattern Stack
-- This script runs automatically when the PostgreSQL container starts

-- Create the main application database (if not exists)
SELECT 'CREATE DATABASE pattern_stack'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'pattern_stack')\gexec

-- Connect to the pattern_stack database
\c pattern_stack

-- Create schema for better organization
CREATE SCHEMA IF NOT EXISTS app;
CREATE SCHEMA IF NOT EXISTS audit;

-- Set search path
SET search_path TO app, public;

-- Create some initial tables for demonstration
CREATE TABLE IF NOT EXISTS app.health_check (
    id SERIAL PRIMARY KEY,
    service_name VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL,
    checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insert initial health check record
INSERT INTO app.health_check (service_name, status)
VALUES ('postgresql', 'initialized')
ON CONFLICT DO NOTHING;

-- Create audit schema tables
CREATE TABLE IF NOT EXISTS audit.events (
    id SERIAL PRIMARY KEY,
    event_type VARCHAR(50) NOT NULL,
    entity_type VARCHAR(50),
    entity_id VARCHAR(100),
    user_id VARCHAR(100),
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create index for better query performance
CREATE INDEX IF NOT EXISTS idx_events_created_at ON audit.events(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_events_entity ON audit.events(entity_type, entity_id);

-- Grant permissions (for future use with different users)
GRANT ALL PRIVILEGES ON SCHEMA app TO pattern_stack;
GRANT ALL PRIVILEGES ON SCHEMA audit TO pattern_stack;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA app TO pattern_stack;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA audit TO pattern_stack;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA app TO pattern_stack;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA audit TO pattern_stack;

-- Create a test database for running tests
CREATE DATABASE pattern_stack_test WITH TEMPLATE pattern_stack OWNER pattern_stack;

-- Output initialization complete
SELECT 'Database initialization complete!' as message;
