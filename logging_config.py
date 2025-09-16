"""
Logging and tracing configuration for Snowflake Intelligence Monitor.

This module provides logging and tracing capabilities using Snowflake's
built-in event table system for Streamlit in Snowflake applications.
"""

import logging
import streamlit as st
from typing import Optional, Dict, Any
from datetime import datetime
import time

# Import snowflake telemetry for tracing
try:
    from snowflake import telemetry
    TELEMETRY_AVAILABLE = True
except ImportError:
    TELEMETRY_AVAILABLE = False
    telemetry = None

# Create logger following Snowflake documentation pattern
logger = logging.getLogger("simple_logger")

def setup_event_table(session) -> bool:
    """
    Set up the event table for logging and tracing.
    
    Args:
        session: Snowflake session object
    
    Returns:
        bool: True if setup was successful, False otherwise
    """
    try:
        # Create event table if it doesn't exist
        create_event_table_sql = """
        CREATE EVENT TABLE IF NOT EXISTS SI_MONITOR.LOGGING_AND_TRACING.MONITOR_EVENTS;
        """
        session.sql(create_event_table_sql).collect()
        
        # Associate event table with account
        alter_account_sql = """
        ALTER ACCOUNT SET EVENT_TABLE = SI_MONITOR.LOGGING_AND_TRACING.MONITOR_EVENTS;
        """
        session.sql(alter_account_sql).collect()
        
        # Set log level for the database
        set_log_level_sql = """
        ALTER DATABASE SI_MONITOR SET LOG_LEVEL = INFO;
        """
        session.sql(set_log_level_sql).collect()
        
        # Set trace level for the database
        set_trace_level_sql = """
        ALTER DATABASE SI_MONITOR SET TRACE_LEVEL = ON_EVENT;
        """
        session.sql(set_trace_level_sql).collect()
        
        return True
        
    except Exception as e:
        st.error(f"Failed to set up event table: {e}")
        return False

def get_log_messages_query() -> str:
    """
    Get SQL query to retrieve log messages from the event table.
    
    Returns:
        str: SQL query string
    """
    return """
    SELECT
        TIMESTAMP,
        RECORD:"severity_text"::VARCHAR AS SEVERITY,
        RESOURCE_ATTRIBUTES:"db.user"::VARCHAR AS USER,
        VALUE::VARCHAR AS MESSAGE,
        SCOPE:"name"::VARCHAR AS LOGGER_NAME
    FROM
        SI_MONITOR.LOGGING_AND_TRACING.MONITOR_EVENTS
    WHERE
        SCOPE:"name" LIKE '%simple_logger%'
    ORDER BY
        TIMESTAMP DESC
    LIMIT 100;
    """

def get_trace_messages_query() -> str:
    """
    Get SQL query to retrieve trace messages from the event table.
    
    Returns:
        str: SQL query string
    """
    return """
    SELECT
        TIMESTAMP,
        RESOURCE_ATTRIBUTES:"db.user"::VARCHAR AS USER,
        RECORD_TYPE,
        RECORD:"name"::VARCHAR AS EVENT_NAME,
        RECORD_ATTRIBUTES,
        VALUE::VARCHAR AS VALUE
    FROM
        SI_MONITOR.LOGGING_AND_TRACING.MONITOR_EVENTS
    WHERE
        RECORD:"name"::VARCHAR = 'tracing_some_data'
        OR RECORD_ATTRIBUTES:"si_monitor.tracing"::VARCHAR = 'begin_span'
    ORDER BY
        TIMESTAMP DESC
    LIMIT 100;
    """

def trace_function_execution(function_name: str, execution_time: float, status: str = "success", error: str = None):
    """
    Add a trace event for function execution following Snowflake documentation pattern.
    
    Args:
        function_name: Name of the function being traced
        execution_time: Execution time in seconds
        status: Status of the function execution
        error: Error message if status is "error"
    """
    if not TELEMETRY_AVAILABLE:
        return
    
    try:
        telemetry.add_event(
            "tracing_some_data",
            {
                "function_name": function_name,
                "execution_time": execution_time,
                "status": status,
                "error": error
            }
        )
    except Exception as e:
        st.error(f"Failed to add trace event: {e}")

def add_custom_trace_event(event_name: str, attributes: Dict[str, Any]):
    """
    Add a custom trace event following Snowflake documentation pattern.
    
    Args:
        event_name: Name of the event
        attributes: Dictionary of attributes for the event
    """
    if not TELEMETRY_AVAILABLE:
        return
    
    try:
        telemetry.add_event(event_name, attributes)
    except Exception as e:
        st.error(f"Failed to add trace event: {e}")

def set_span_attribute(key: str, value: Any):
    """
    Set a span attribute following Snowflake documentation pattern.
    
    Args:
        key: Attribute key
        value: Attribute value
    """
    if not TELEMETRY_AVAILABLE:
        return
    
    try:
        telemetry.set_span_attribute(f"si_monitor.{key}", str(value))
    except Exception as e:
        st.error(f"Failed to set span attribute: {e}")

def trace_function_wrapper(func, function_name: str):
    """
    Wrapper function to trace function execution following Snowflake documentation pattern.
    
    Args:
        func: Function to trace
        function_name: Name of the function
    
    Returns:
        Wrapped function
    """
    def wrapper(*args, **kwargs):
        if not TELEMETRY_AVAILABLE:
            return func(*args, **kwargs)
        
        start_time = time.time()
        try:
            # Execute function
            result = func(*args, **kwargs)
            
            # Calculate execution time
            execution_time = time.time() - start_time
            
            # Add trace event
            trace_function_execution(function_name, execution_time, "success")
            
            return result
            
        except Exception as e:
            # Calculate execution time
            execution_time = time.time() - start_time
            
            # Add trace event with error
            trace_function_execution(function_name, execution_time, "error", str(e))
            raise
    
    return wrapper
