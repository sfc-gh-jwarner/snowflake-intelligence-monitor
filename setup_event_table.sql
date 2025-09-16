-- Setup script for Snowflake Intelligence Monitor Event Table
-- This script creates the necessary database, schema, and event table for logging and tracing

-- Create database if it doesn't exist
CREATE DATABASE IF NOT EXISTS SI_MONITOR;

-- Create schema for logging and tracing
CREATE SCHEMA IF NOT EXISTS SI_MONITOR.LOGGING_AND_TRACING;

-- Create schema for application
CREATE SCHEMA IF NOT EXISTS SI_MONITOR.APP;

-- Create event table for logging and tracing
CREATE EVENT TABLE IF NOT EXISTS SI_MONITOR.LOGGING_AND_TRACING.MONITOR_EVENTS;

-- Set log level for the database (INFO level captures info, warning, and error messages)
ALTER DATABASE SI_MONITOR SET LOG_LEVEL = INFO;

-- Set trace level for the database (ON_EVENT captures all trace events)
ALTER DATABASE SI_MONITOR SET TRACE_LEVEL = ON_EVENT;

-- Grant necessary permissions (adjust as needed for your environment)
GRANT USAGE ON DATABASE SI_MONITOR TO ROLE PUBLIC;
GRANT USAGE ON SCHEMA SI_MONITOR.LOGGING_AND_TRACING TO ROLE PUBLIC;
GRANT SELECT ON SI_MONITOR.LOGGING_AND_TRACING.MONITOR_EVENTS TO ROLE PUBLIC;

-- Verify the setup
SELECT 
    'Event Table Setup Complete' as status,
    CURRENT_TIMESTAMP() as setup_time,
    CURRENT_USER() as setup_user;

-- Show current event table configuration
SHOW PARAMETERS LIKE 'EVENT_TABLE' IN ACCOUNT;
