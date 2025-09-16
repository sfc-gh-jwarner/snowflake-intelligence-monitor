#!/usr/bin/env python3
"""
Test script for Snowflake Intelligence Monitor

This script tests the connection to Snowflake and validates access to the
required view and data for the application.
"""

import sys
import os
from datetime import datetime, timedelta
from pathlib import Path

# Add current directory to path for imports
sys.path.append(str(Path(__file__).parent))

try:
    from config import config
except ImportError:
    print("❌ Could not import config. Make sure you're in the correct directory.")
    sys.exit(1)

def test_snowflake_connection():
    """Test connection to Snowflake."""
    print("🔌 Testing Snowflake connection...")
    
    try:
        # Try Streamlit in Snowflake first
        try:
            from snowflake.snowpark.context import get_active_session
            session = get_active_session()
            if session:
                print("✅ Connected to Snowflake via Streamlit in Snowflake")
                return session, "streamlit_in_snowflake"
        except ImportError:
            pass
        
        # Try local connection
        import snowflake.connector
        conn_params = config.get_snowflake_connection_params()
        
        # Remove None values
        conn_params = {k: v for k, v in conn_params.items() if v is not None}
        
        conn = snowflake.connector.connect(**conn_params)
        print("✅ Connected to Snowflake via local connector")
        return conn, "local"
        
    except Exception as e:
        print(f"❌ Failed to connect to Snowflake: {e}")
        return None, None

def test_view_access(connection, connection_type):
    """Test access to the cortex_analyst_requests_v view."""
    print("📊 Testing access to cortex_analyst_requests_v view...")
    
    try:
        if connection_type == "streamlit_in_snowflake":
            # Test with Snowpark
            query = """
            SELECT COUNT(*) as total_rows,
                   COUNT(CASE WHEN response_metadata IS NULL THEN 1 END) as null_response_rows
            FROM snowflake.local.cortex_analyst_requests_v
            """
            result = connection.sql(query).collect()
            total_rows = result[0]['TOTAL_ROWS']
            null_response_rows = result[0]['NULL_RESPONSE_ROWS']
            
        else:
            # Test with connector
            cursor = connection.cursor()
            query = """
            SELECT COUNT(*) as total_rows,
                   COUNT(CASE WHEN response_metadata IS NULL THEN 1 END) as null_response_rows
            FROM snowflake.local.cortex_analyst_requests_v
            """
            cursor.execute(query)
            result = cursor.fetchone()
            total_rows = result[0]
            null_response_rows = result[1]
            cursor.close()
        
        print(f"✅ View accessible:")
        print(f"   - Total rows: {total_rows:,}")
        print(f"   - Rows with null response_metadata: {null_response_rows:,}")
        
        if null_response_rows == 0:
            print("⚠️  Warning: No rows with null response_metadata found")
            print("   This means no natural language questions are available")
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to access view: {e}")
        return False

def test_sample_data(connection, connection_type):
    """Test retrieving sample data."""
    print("📋 Testing sample data retrieval...")
    
    try:
        # Get data from last 7 days
        end_date = datetime.now()
        start_date = end_date - timedelta(days=7)
        
        if connection_type == "streamlit_in_snowflake":
            query = f"""
            SELECT timestamp, user_name, latest_question
            FROM snowflake.local.cortex_analyst_requests_v
            WHERE response_metadata IS NULL
                AND timestamp >= '{start_date.strftime('%Y-%m-%d %H:%M:%S')}'
                AND timestamp <= '{end_date.strftime('%Y-%m-%d %H:%M:%S')}'
            ORDER BY timestamp DESC
            LIMIT 5
            """
            result = connection.sql(query).collect()
            
        else:
            cursor = connection.cursor()
            query = f"""
            SELECT timestamp, user_name, latest_question
            FROM snowflake.local.cortex_analyst_requests_v
            WHERE response_metadata IS NULL
                AND timestamp >= '{start_date.strftime('%Y-%m-%d %H:%M:%S')}'
                AND timestamp <= '{end_date.strftime('%Y-%m-%d %H:%M:%S')}'
            ORDER BY timestamp DESC
            LIMIT 5
            """
            cursor.execute(query)
            result = cursor.fetchall()
            cursor.close()
        
        if result:
            print(f"✅ Retrieved {len(result)} sample records")
            print("📝 Sample data:")
            for i, row in enumerate(result[:3], 1):  # Show first 3
                if connection_type == "streamlit_in_snowflake":
                    timestamp = row['TIMESTAMP']
                    user = row['USER_NAME']
                    question = row['LATEST_QUESTION'][:100] + "..." if len(row['LATEST_QUESTION']) > 100 else row['LATEST_QUESTION']
                else:
                    timestamp, user, question = row
                    question = question[:100] + "..." if len(question) > 100 else question
                
                print(f"   {i}. {timestamp} - {user}: {question}")
        else:
            print("⚠️  No sample data found in the last 7 days")
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to retrieve sample data: {e}")
        return False

def test_required_packages():
    """Test that all required packages are available."""
    print("📦 Testing required packages...")
    
    required_packages = [
        'streamlit',
        'pandas', 
        'plotly',
        'numpy',
        'snowflake-telemetry-python'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package}")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n❌ Missing packages: {', '.join(missing_packages)}")
        print("Please install missing packages: pip install -r requirements.txt")
        return False
    
    return True

def main():
    """Main test function."""
    print("🧪 Snowflake Intelligence Monitor - Connection Test")
    print("="*50)
    
    # Test packages
    if not test_required_packages():
        sys.exit(1)
    
    # Test connection
    connection, connection_type = test_snowflake_connection()
    if not connection:
        sys.exit(1)
    
    # Test view access
    if not test_view_access(connection, connection_type):
        sys.exit(1)
    
    # Test sample data
    if not test_sample_data(connection, connection_type):
        sys.exit(1)
    
    # Test logging and tracing setup
    print("🔍 Testing logging and tracing setup...")
    try:
        from logging_config import setup_event_table
        if connection_type == "streamlit_in_snowflake":
            success = setup_event_table(connection)
            if success:
                print("✅ Event table setup successful")
            else:
                print("⚠️ Event table setup failed (this is normal for local development)")
        else:
            print("ℹ️ Event table setup skipped for local development")
    except Exception as e:
        print(f"⚠️ Logging setup test failed: {e}")
    
    # Close connection if local
    if connection_type == "local":
        connection.close()
    
    print("\n" + "="*50)
    print("🎉 All tests passed! Your setup is ready.")
    print("="*50)
    print("\n🚀 You can now run: streamlit run app.py")

if __name__ == "__main__":
    main()
