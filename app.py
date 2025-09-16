"""
Snowflake Intelligence Monitor
A Streamlit app for monitoring Snowflake Intelligence usage by admins.

This app connects to Snowflake and analyzes data from the cortex_analyst_requests_v view
to provide insights into how users are utilizing Snowflake Intelligence features.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np
from datetime import datetime, timedelta
import json
import re

# Import logging and tracing modules
from logging_config import logger, setup_event_table, get_log_messages_query, get_trace_messages_query, trace_function_wrapper, add_custom_trace_event, set_span_attribute, TELEMETRY_AVAILABLE

# Page configuration
st.set_page_config(
    page_title="Snowflake Intelligence Monitor",
    page_icon="❄️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .kpi-value {
        font-size: 2rem;
        font-weight: bold;
        color: #1f77b4;
    }
    .kpi-label {
        font-size: 0.9rem;
        color: #666;
        margin-top: 0.5rem;
    }
</style>
""", unsafe_allow_html=True)

@st.cache_data(ttl=300)  # Cache data for 5 minutes
def load_snowflake_data(start_date, end_date):
    """
    Load data from Snowflake cortex_analyst_requests_v view.
    
    Args:
        start_date (datetime): Start date for data filtering
        end_date (datetime): End date for data filtering
    
    Returns:
        pandas.DataFrame: Filtered data from Snowflake with columns:
            - TIMESTAMP: When the question was asked
            - TABLES_REFERENCED: List of strings containing referenced table names
            - USER_NAME: Username of the person asking the question
            - LATEST_QUESTION: The actual question text
            - SEMANTIC_MODEL_NAME: Name of the semantic model used to answer the question
    """
    try:
        # For Streamlit in Snowflake, use snowpark
        try:
            from snowflake.snowpark import Session
            from snowflake.snowpark.context import get_active_session
            
            # Try to get active session (Streamlit in Snowflake)
            session = get_active_session()
            
            # Set up event table for logging and tracing
            if session:
                logger.info("Setting up event table for logging and tracing")
                setup_event_table(session)
                set_span_attribute("environment", "streamlit_in_snowflake")
            
        except ImportError:
            # For local development, use snowflake-connector-python
            import snowflake.connector
            import os
            
            logger.info("Using local Snowflake connection")
            set_span_attribute("environment", "local_development")
            
            # Get connection parameters from environment variables
            conn = snowflake.connector.connect(
                user=os.getenv('SNOWFLAKE_USER'),
                password=os.getenv('SNOWFLAKE_PASSWORD'),
                account=os.getenv('SNOWFLAKE_ACCOUNT'),
                warehouse=os.getenv('SNOWFLAKE_WAREHOUSE', 'COMPUTE_WH'),
                database=os.getenv('SNOWFLAKE_DATABASE'),
                schema=os.getenv('SNOWFLAKE_SCHEMA')
            )
            
            # Convert to pandas DataFrame
            query = f"""
            SELECT 
                TIMESTAMP,
                TABLES_REFERENCED,
                USER_NAME,
                LATEST_QUESTION,
                SEMANTIC_MODEL_NAME
            FROM snowflake.local.cortex_analyst_requests_v
            WHERE source IS NOT NULL and source like '%agent_request_id%'
                AND timestamp >= '{start_date.strftime('%Y-%m-%d %H:%M:%S')}'
                AND timestamp <= '{end_date.strftime('%Y-%m-%d %H:%M:%S')}'
            ORDER BY timestamp DESC
            """
            
            df = pd.read_sql(query, conn)
            conn.close()
            return df
        
        # For Streamlit in Snowflake
        query = f"""
        SELECT 
            TIMESTAMP,
            TABLES_REFERENCED,
            USER_NAME,
            LATEST_QUESTION,
            SEMANTIC_MODEL_NAME
        FROM snowflake.local.cortex_analyst_requests_v
        WHERE source IS NOT NULL and source like '%agent_request_id%'
            AND timestamp >= '{start_date.strftime('%Y-%m-%d %H:%M:%S')}'
            AND timestamp <= '{end_date.strftime('%Y-%m-%d %H:%M:%S')}'
        ORDER BY timestamp DESC
        """
        
        df = session.sql(query).collect()
        df = pd.DataFrame(df)
        
        # Convert timestamp column to datetime
        if 'TIMESTAMP' in df.columns:
            df['TIMESTAMP'] = pd.to_datetime(df['TIMESTAMP'])
        
        return df
        
    except Exception as e:
        error_msg = f"Error loading data from Snowflake: {str(e)}"
        logger.error(error_msg)
        add_custom_trace_event("data_load_error", {"error": str(e), "start_date": str(start_date), "end_date": str(end_date)})
        st.error(error_msg)
        # Return empty DataFrame with correct structure for demo purposes
        return pd.DataFrame({
            'TIMESTAMP': [],
            'TABLES_REFERENCED': [],
            'USER_NAME': [],
            'LATEST_QUESTION': [],
            'SEMANTIC_MODEL_NAME': []
        })

def parse_tables_referenced(tables_str):
    """
    Parse the tables_referenced column to extract table names.
    
    Args:
        tables_str (str): String containing table references (could be list, JSON, or plain text)
    
    Returns:
        list: List of table names
    """
    if pd.isna(tables_str) or tables_str is None:
        return []
    
    # Convert to string if it's not already
    tables_str = str(tables_str)
    
    try:
        # First, try to parse as JSON (in case it's a JSON array of strings)
        tables_data = json.loads(tables_str)
        if isinstance(tables_data, list):
            # If it's a list, extract the strings directly
            return [str(table) for table in tables_data if table]
        elif isinstance(tables_data, dict):
            # If it's a dict, try to extract table_name key
            return [tables_data.get('table_name', '')] if tables_data.get('table_name') else []
        else:
            return []
    except (json.JSONDecodeError, TypeError):
        # If not valid JSON, try to parse as a Python list string
        try:
            # Handle cases like "['DB.SCHEMA.TABLE1', 'DB.SCHEMA.TABLE2']"
            if tables_str.startswith('[') and tables_str.endswith(']'):
                # Remove brackets and split by comma
                content = tables_str[1:-1]
                # Split by comma and clean up quotes and whitespace
                tables = [table.strip().strip("'\"") for table in content.split(',') if table.strip()]
                return [table for table in tables if table]
        except:
            pass
        
        # If all else fails, try to extract table names using regex
        # Look for patterns like DB.SCHEMA.TABLE
        table_pattern = r'([A-Z_][A-Z0-9_]*\.[A-Z_][A-Z0-9_]*\.[A-Z_][A-Z0-9_]*)'
        matches = re.findall(table_pattern, tables_str)
        return list(set(matches))

def calculate_kpis(df):
    """
    Calculate key performance indicators from the data.
    
    Args:
        df (pandas.DataFrame): Input data
    
    Returns:
        dict: Dictionary containing KPI values
    """
    if df.empty:
        logger.warning("No data available for KPI calculation")
        return {
            'total_questions': 0,
            'unique_users': 0,
            'avg_questions_per_user': 0,
            'questions_per_day': 0,
            'most_active_user': 'N/A',
            'most_active_user_count': 0
        }
    
    # Basic KPIs
    total_questions = len(df)
    unique_users = df['USER_NAME'].nunique()
    avg_questions_per_user = total_questions / unique_users if unique_users > 0 else 0
    
    # Questions per day
    df['date'] = df['TIMESTAMP'].dt.date
    daily_questions = df.groupby('date').size()
    questions_per_day = daily_questions.mean() if not daily_questions.empty else 0
    
    # Most active user
    user_counts = df['USER_NAME'].value_counts()
    most_active_user = user_counts.index[0] if not user_counts.empty else 'N/A'
    most_active_user_count = user_counts.iloc[0] if not user_counts.empty else 0
    
    kpis = {
        'total_questions': total_questions,
        'unique_users': unique_users,
        'avg_questions_per_user': round(avg_questions_per_user, 2),
        'questions_per_day': round(questions_per_day, 2),
        'most_active_user': most_active_user,
        'most_active_user_count': most_active_user_count
    }
    
    logger.info("KPIs calculated successfully")
    return kpis

def create_landing_page(df, kpis):
    """
    Create the landing page with KPIs and overview charts.
    
    Args:
        df (pandas.DataFrame): Input data
        kpis (dict): KPI values
    """
    st.markdown('<h1 class="main-header">❄️ Snowflake Intelligence Monitor</h1>', unsafe_allow_html=True)
    
    # Date range info
    if not df.empty:
        date_range = f"Data from {df['TIMESTAMP'].min().strftime('%Y-%m-%d')} to {df['TIMESTAMP'].max().strftime('%Y-%m-%d')}"
        st.info(f"📅 {date_range}")
    
    # KPI Cards
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="kpi-value">{kpis['total_questions']:,}</div>
            <div class="kpi-label">Total Questions</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="kpi-value">{kpis['unique_users']:,}</div>
            <div class="kpi-label">Unique Users</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="kpi-value">{kpis['avg_questions_per_user']}</div>
            <div class="kpi-label">Avg Questions per User</div>
        </div>
        """, unsafe_allow_html=True)
    
    col4, col5, col6 = st.columns(3)
    
    with col4:
        st.markdown(f"""
        <div class="metric-card">
            <div class="kpi-value">{kpis['questions_per_day']}</div>
            <div class="kpi-label">Questions per Day</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col5:
        st.markdown(f"""
        <div class="metric-card">
            <div class="kpi-value">{kpis['most_active_user']}</div>
            <div class="kpi-label">Most Active User</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col6:
        st.markdown(f"""
        <div class="metric-card">
            <div class="kpi-value">{kpis['most_active_user_count']}</div>
            <div class="kpi-label">Questions by Top User</div>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Charts
    if not df.empty:
        # Questions over time
        st.subheader("📈 Questions Over Time")
        df['date'] = df['TIMESTAMP'].dt.date
        daily_questions = df.groupby('date').size().reset_index(name='questions')
        
        fig = px.line(daily_questions, x='date', y='questions', 
                     title='Daily Questions Trend',
                     labels={'date': 'Date', 'questions': 'Number of Questions'})
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
        
        # Top users
        st.subheader("👥 Top Users by Question Count")
        user_counts = df['USER_NAME'].value_counts().head(10)
        
        fig = px.bar(x=user_counts.values, y=user_counts.index, orientation='h',
                    title='Top 10 Users by Questions Asked',
                    labels={'x': 'Number of Questions', 'y': 'User Name'})
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
        
        # Hourly distribution
        st.subheader("🕐 Hourly Distribution of Questions")
        df['hour'] = df['TIMESTAMP'].dt.hour
        hourly_counts = df['hour'].value_counts().sort_index()
        
        fig = px.bar(x=hourly_counts.index, y=hourly_counts.values,
                    title='Questions by Hour of Day',
                    labels={'x': 'Hour of Day', 'y': 'Number of Questions'})
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("No data available for the selected time range.")

def create_user_activity_page(df):
    """
    Create the user activity breakdown page.
    
    Args:
        df (pandas.DataFrame): Input data
    """
    st.markdown('<h1 class="main-header">👥 User Activity Analysis</h1>', unsafe_allow_html=True)
    
    if df.empty:
        st.warning("No data available for the selected time range.")
        return
    
    # User activity metrics
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📊 User Activity Summary")
        
        # User engagement metrics
        user_stats = df.groupby('USER_NAME').agg({
            'TIMESTAMP': ['count', 'min', 'max']
        }).round(2)
        user_stats.columns = ['Total Questions', 'First Question', 'Last Question']
        user_stats['Days Active'] = (user_stats['Last Question'] - user_stats['First Question']).dt.days + 1
        user_stats['Questions per Day'] = user_stats['Total Questions'] / user_stats['Days Active']
        
        st.dataframe(user_stats.sort_values('Total Questions', ascending=False))
    
    with col2:
        st.subheader("🎯 User Engagement Distribution")
        
        # Questions per user distribution
        questions_per_user = df['USER_NAME'].value_counts()
        
        fig = px.histogram(x=questions_per_user.values, nbins=20,
                          title='Distribution of Questions per User',
                          labels={'x': 'Number of Questions', 'y': 'Number of Users'})
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # User trends over time
    st.subheader("📈 User Activity Trends")
    
    # Daily active users
    df['date'] = df['TIMESTAMP'].dt.date
    daily_active_users = df.groupby('date')['USER_NAME'].nunique().reset_index(name='active_users')
    
    fig = px.line(daily_active_users, x='date', y='active_users',
                  title='Daily Active Users',
                  labels={'date': 'Date', 'active_users': 'Number of Active Users'})
    fig.update_layout(height=400)
    st.plotly_chart(fig, use_container_width=True)
    
    # User activity heatmap
    st.subheader("🔥 User Activity Heatmap")
    
    # Create user-date matrix
    user_date_matrix = df.groupby(['USER_NAME', 'date']).size().unstack(fill_value=0)
    
    fig = px.imshow(user_date_matrix, 
                    title='User Activity Heatmap (Questions per Day)',
                    labels=dict(x="Date", y="User", color="Questions"),
                    aspect="auto")
    fig.update_layout(height=500)
    st.plotly_chart(fig, use_container_width=True)

def create_table_usage_page(df):
    """
    Create the table usage analysis page.
    
    Args:
        df (pandas.DataFrame): Input data
    """
    st.markdown('<h1 class="main-header">📊 Table Usage Analysis</h1>', unsafe_allow_html=True)
    
    if df.empty:
        st.warning("No data available for the selected time range.")
        return
    
    # Parse tables_referenced column
    st.subheader("🔍 Processing Table References...")
    
    # Extract table names from tables_referenced column
    all_tables = []
    for tables_str in df['TABLES_REFERENCED']:
        tables = parse_tables_referenced(tables_str)
        all_tables.extend(tables)
    
    if not all_tables:
        st.warning("No table references found in the data.")
        return
    
    # Create table usage DataFrame
    table_counts = pd.Series(all_tables).value_counts()
    table_df = pd.DataFrame({
        'table_name': table_counts.index,
        'usage_count': table_counts.values
    })
    
    # Most referenced tables
    st.subheader("🏆 Most Referenced Tables")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Top tables bar chart
        top_tables = table_df.head(15)
        fig = px.bar(top_tables, x='usage_count', y='table_name', orientation='h',
                    title='Top 15 Most Referenced Tables',
                    labels={'usage_count': 'Number of References', 'table_name': 'Table Name'})
        fig.update_layout(height=500)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Table usage statistics
        st.subheader("📈 Table Usage Statistics")
        
        stats_data = {
            'Metric': ['Total Tables Referenced', 'Average References per Table', 
                      'Median References per Table', 'Most Referenced Table'],
            'Value': [
                len(table_df),
                round(table_df['usage_count'].mean(), 2),
                round(table_df['usage_count'].median(), 2),
                f"{table_df.iloc[0]['table_name']} ({table_df.iloc[0]['usage_count']} refs)"
            ]
        }
        
        stats_df = pd.DataFrame(stats_data)
        st.dataframe(stats_df, use_container_width=True)
    
    # Table usage over time
    st.subheader("📅 Table Usage Trends")
    
    # Create time series data for top tables
    top_table_names = table_df.head(10)['table_name'].tolist()
    
    # Initialize time series data
    df['date'] = df['TIMESTAMP'].dt.date
    time_series_data = []
    
    for date in df['date'].unique():
        daily_data = df[df['date'] == date]
        daily_tables = []
        
        for tables_str in daily_data['TABLES_REFERENCED']:
            tables = parse_tables_referenced(tables_str)
            daily_tables.extend(tables)
        
        daily_counts = pd.Series(daily_tables).value_counts()
        
        for table in top_table_names:
            count = daily_counts.get(table, 0)
            time_series_data.append({
                'date': date,
                'table_name': table,
                'usage_count': count
            })
    
    time_series_df = pd.DataFrame(time_series_data)
    
    if not time_series_df.empty:
        fig = px.line(time_series_df, x='date', y='usage_count', color='table_name',
                      title='Top Tables Usage Over Time',
                      labels={'date': 'Date', 'usage_count': 'Number of References', 'table_name': 'Table'})
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # Database and schema breakdown
    st.subheader("🗂️ Database and Schema Breakdown")
    
    # Parse database and schema from table names
    db_schema_data = []
    for table_name in all_tables:
        parts = table_name.split('.')
        if len(parts) >= 3:
            db_schema_data.append({
                'database': parts[0],
                'schema': parts[1],
                'table': '.'.join(parts[2:])
            })
    
    if db_schema_data:
        db_schema_df = pd.DataFrame(db_schema_data)
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Database usage
            db_counts = db_schema_df['database'].value_counts()
            fig = px.pie(values=db_counts.values, names=db_counts.index,
                        title='Usage by Database')
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Schema usage
            schema_counts = db_schema_df['schema'].value_counts().head(10)
            fig = px.bar(x=schema_counts.values, y=schema_counts.index, orientation='h',
                        title='Top 10 Schemas by Usage',
                        labels={'x': 'Number of References', 'y': 'Schema'})
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)

def create_question_analysis_page(df):
    """
    Create the question analysis page.
    
    Args:
        df (pandas.DataFrame): Input data
    """
    st.markdown('<h1 class="main-header">❓ Question Analysis</h1>', unsafe_allow_html=True)
    
    if df.empty:
        st.warning("No data available for the selected time range.")
        return

    # Define common business keywords to look for
    business_keywords = [
        'revenue', 'sales', 'profit', 'loss', 'customer', 'product', 'order', 'transaction', 'date',
        'month', 'year', 'quarter', 'daily', 'weekly', 'monthly', 'trend', 'growth', 'decline',
        'top', 'bottom', 'highest', 'lowest', 'average', 'total', 'percentage', 'ratio', 'comparison'
    ]

    # Most common business keywords
    st.subheader("📊 Most Common Business Keywords")
    
    # Extract all words from questions
    all_words = []
    for question in df['LATEST_QUESTION']:
        if pd.notna(question):
            words = str(question).lower().split()
            all_words.extend(words)
    
    if all_words:
        # Count word frequencies
        from collections import Counter
        word_counts = Counter(all_words)
        
        # Filter for business keywords only
        business_word_counts = {word: count for word, count in word_counts.items() 
                              if word.lower() in business_keywords}
        
        if business_word_counts:
            # Get top 15 most common business keywords
            top_business_words = dict(sorted(business_word_counts.items(), key=lambda x: x[1], reverse=True)[:15])
            
            fig = px.bar(x=list(top_business_words.values()), y=list(top_business_words.keys()), orientation='h',
                        title='Most Common Business Keywords',
                        labels={'x': 'Frequency', 'y': 'Keyword'})
            fig.update_layout(height=400)
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No business keywords found in the questions.")
    else:
        st.info("No questions available for keyword analysis.")

    # Business keyword analysis
    st.subheader("🔍 Business Keyword Analysis")
    
    # Function to count keywords in a question
    def count_keywords(question, keyword_list):
        if pd.isna(question):
            return 0
        question_lower = str(question).lower()
        return sum(1 for keyword in keyword_list if keyword.lower() in question_lower)
    
    # Add keyword counts to dataframe
    df['business_keyword_count'] = df['LATEST_QUESTION'].apply(lambda x: count_keywords(x, business_keywords))
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Business keyword distribution
        fig = px.histogram(df, x='business_keyword_count', nbins=20,
                          title='Distribution of Business Keywords per Question',
                          labels={'business_keyword_count': 'Number of Business Keywords', 'y': 'Number of Questions'})
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Business keyword statistics
        stats_data = {
            'Metric': ['Average Business Keywords', 'Median Business Keywords',
                      'Questions with 0 Keywords', 'Questions with 1+ Keywords',
                      'Most Common Keywords'],
            'Value': [
                round(df['business_keyword_count'].mean(), 2),
                round(df['business_keyword_count'].median(), 2),
                f"{len(df[df['business_keyword_count'] == 0])} ({len(df[df['business_keyword_count'] == 0]) / len(df) * 100:.1f}%)",
                f"{len(df[df['business_keyword_count'] > 0])} ({len(df[df['business_keyword_count'] > 0]) / len(df) * 100:.1f}%)",
                "See chart below"
            ]
        }
        
        stats_df = pd.DataFrame(stats_data)
        st.dataframe(stats_df, use_container_width=True)
    
    # Sample questions
    st.subheader("📝 Most Recent Questions")
    
    # Show the most recent questions
    recent_questions = df.sort_values('TIMESTAMP', ascending=False)[['TIMESTAMP', 'LATEST_QUESTION', 'USER_NAME']].head(10)
    
    for i, row in recent_questions.iterrows():
        timestamp = row['TIMESTAMP'].strftime('%Y-%m-%d %H:%M:%S')
        st.markdown(f"**{timestamp}** - *{row['USER_NAME']}*")
        st.markdown(f"**{row['LATEST_QUESTION']}**")
        st.markdown("---")

def create_semantic_model_page(df):
    """
    Create the semantic model analysis page.
    
    Args:
        df (pandas.DataFrame): Input data
    """
    st.markdown('<h1 class="main-header">🧠 Semantic Model Analysis</h1>', unsafe_allow_html=True)
    
    if df.empty:
        st.warning("No data available for the selected time range.")
        return
    
    # Check if SEMANTIC_MODEL_NAME column exists and has data
    if 'SEMANTIC_MODEL_NAME' not in df.columns or df['SEMANTIC_MODEL_NAME'].isna().all():
        st.warning("No semantic model data available in the selected time range.")
        return
    
    # Filter out null semantic model names
    semantic_df = df[df['SEMANTIC_MODEL_NAME'].notna()].copy()
    
    if semantic_df.empty:
        st.warning("No semantic model data available after filtering.")
        return
    
    # Overview metrics
    st.subheader("📊 Semantic Model Overview")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        total_models = semantic_df['SEMANTIC_MODEL_NAME'].nunique()
        st.metric("Total Models Used", total_models)
    
    with col2:
        total_questions_with_models = len(semantic_df)
        st.metric("Questions with Models", total_questions_with_models)
    
    with col3:
        coverage_percentage = (len(semantic_df) / len(df)) * 100
        st.metric("Model Coverage", f"{coverage_percentage:.1f}%")
    
    with col4:
        most_used_model = semantic_df['SEMANTIC_MODEL_NAME'].mode().iloc[0] if not semantic_df['SEMANTIC_MODEL_NAME'].mode().empty else "N/A"
        st.metric("Most Used Model", most_used_model)
    
    st.markdown("---")
    
    # Most used semantic models
    st.subheader("🏆 Most Used Semantic Models")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Top models by usage count
        model_counts = semantic_df['SEMANTIC_MODEL_NAME'].value_counts()
        
        fig = px.bar(x=model_counts.values, y=model_counts.index, orientation='h',
                    title='Top Semantic Models by Usage',
                    labels={'x': 'Number of Questions', 'y': 'Semantic Model'})
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Pie chart of model distribution
        fig = px.pie(values=model_counts.values, names=model_counts.index,
                    title='Semantic Model Distribution')
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # Semantic model usage over time
    st.subheader("📈 Semantic Model Usage Trends")
    
    # Daily usage by model
    semantic_df['date'] = semantic_df['TIMESTAMP'].dt.date
    daily_model_usage = semantic_df.groupby(['date', 'SEMANTIC_MODEL_NAME']).size().reset_index(name='questions')
    
    # Get top 5 models for the trend chart
    top_models = model_counts.head(5).index.tolist()
    daily_top_models = daily_model_usage[daily_model_usage['SEMANTIC_MODEL_NAME'].isin(top_models)]
    
    if not daily_top_models.empty:
        fig = px.line(daily_top_models, x='date', y='questions', color='SEMANTIC_MODEL_NAME',
                      title='Daily Usage of Top Semantic Models',
                      labels={'date': 'Date', 'questions': 'Number of Questions', 'SEMANTIC_MODEL_NAME': 'Semantic Model'})
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # User behavior with semantic models
    st.subheader("👥 User Behavior with Semantic Models")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Users per model
        users_per_model = semantic_df.groupby('SEMANTIC_MODEL_NAME')['USER_NAME'].nunique().sort_values(ascending=False)
        
        fig = px.bar(x=users_per_model.index, y=users_per_model.values,
                    title='Number of Users per Semantic Model',
                    labels={'x': 'Semantic Model', 'y': 'Number of Users'})
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Average questions per user per model
        model_user_stats = semantic_df.groupby('SEMANTIC_MODEL_NAME').agg({
            'USER_NAME': ['count', 'nunique']
        }).round(2)
        
        # Flatten column names
        model_user_stats.columns = ['total_questions', 'unique_users']
        model_user_stats = model_user_stats.reset_index()
        
        # Calculate average questions per user
        model_user_stats['avg_questions_per_user'] = model_user_stats['total_questions'] / model_user_stats['unique_users']
        
        fig = px.bar(x=model_user_stats['SEMANTIC_MODEL_NAME'], y=model_user_stats['avg_questions_per_user'],
                    title='Average Questions per User per Model',
                    labels={'x': 'Semantic Model', 'y': 'Average Questions per User'})
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    

    
    # Most common keywords by model
    st.subheader("📊 Most Common Keywords by Model")
    
    selected_model_for_keywords = st.selectbox(
        "Select a semantic model to analyze keywords:",
        semantic_df['SEMANTIC_MODEL_NAME'].unique(),
        key="keyword_model_selector"
    )
    
    if selected_model_for_keywords:
        model_questions = semantic_df[semantic_df['SEMANTIC_MODEL_NAME'] == selected_model_for_keywords]['LATEST_QUESTION']
        
        # Extract all words from questions for this model
        all_words = []
        for question in model_questions:
            if pd.notna(question):
                words = str(question).lower().split()
                all_words.extend(words)
        
        if all_words:
            # Count word frequencies
            from collections import Counter
            word_counts = Counter(all_words)
            
            # Filter out common stop words and short words
            stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'can', 'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we', 'they', 'me', 'him', 'her', 'us', 'them', 'my', 'your', 'his', 'her', 'its', 'our', 'their', 'mine', 'yours', 'his', 'hers', 'ours', 'theirs', 'what', 'when', 'where', 'why', 'how', 'which', 'who', 'whom', 'whose'}
            
            # Filter out stop words and words shorter than 3 characters
            filtered_words = {word: count for word, count in word_counts.items() 
                            if word not in stop_words and len(word) >= 3 and not word.isdigit()}
            
            # Get top 15 most common words
            top_words = dict(sorted(filtered_words.items(), key=lambda x: x[1], reverse=True)[:15])
            
            if top_words:
                fig = px.bar(x=list(top_words.values()), y=list(top_words.keys()), orientation='h',
                            title=f'Most Common Keywords for {selected_model_for_keywords}',
                            labels={'x': 'Frequency', 'y': 'Keyword'})
                fig.update_layout(height=400)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No significant keywords found for this model.")
        else:
            st.info("No questions available for keyword analysis.")
    
    # Hourly usage patterns by model
    st.subheader("🕐 Hourly Usage Patterns by Model")
    
    semantic_df['hour'] = semantic_df['TIMESTAMP'].dt.hour
    
    # Get top 3 models for hourly analysis
    top_3_models = model_counts.head(3).index.tolist()
    hourly_model_data = semantic_df[semantic_df['SEMANTIC_MODEL_NAME'].isin(top_3_models)]
    
    if not hourly_model_data.empty:
        hourly_model_usage = hourly_model_data.groupby(['hour', 'SEMANTIC_MODEL_NAME']).size().reset_index(name='questions')
        
        fig = px.line(hourly_model_usage, x='hour', y='questions', color='SEMANTIC_MODEL_NAME',
                      title='Hourly Usage Patterns by Top Models',
                      labels={'hour': 'Hour of Day', 'questions': 'Number of Questions', 'SEMANTIC_MODEL_NAME': 'Semantic Model'})
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # Detailed model statistics
    st.subheader("📋 Detailed Model Statistics")
    
    model_stats = semantic_df.groupby('SEMANTIC_MODEL_NAME').agg({
        'USER_NAME': ['count', 'nunique'],
        'TIMESTAMP': ['min', 'max']
    }).round(2)
    
    model_stats.columns = ['Total Questions', 'Unique Users', 'First Used', 'Last Used']
    
    st.dataframe(model_stats, use_container_width=True)
    
    # Sample questions by model
    st.subheader("📝 Sample Questions by Model")
    
    selected_model = st.selectbox(
        "Select a semantic model to view sample questions:",
        semantic_df['SEMANTIC_MODEL_NAME'].unique()
    )
    
    if selected_model:
        sample_questions = semantic_df[semantic_df['SEMANTIC_MODEL_NAME'] == selected_model]['LATEST_QUESTION'].head(10)
        
        st.markdown(f"**Sample questions for {selected_model}:**")
        for i, question in enumerate(sample_questions, 1):
            st.markdown(f"**{i}.** {question}")
            st.markdown("---")

def create_time_trends_page(df):
    """
    Create the time-based trends page.
    
    Args:
        df (pandas.DataFrame): Input data
    """
    st.markdown('<h1 class="main-header">⏰ Time-Based Trends</h1>', unsafe_allow_html=True)
    
    if df.empty:
        st.warning("No data available for the selected time range.")
        return
    
    # Extract time components
    df['date'] = df['TIMESTAMP'].dt.date
    df['hour'] = df['TIMESTAMP'].dt.hour
    df['day_of_week'] = df['TIMESTAMP'].dt.day_name()
    df['month'] = df['TIMESTAMP'].dt.month
    df['week'] = df['TIMESTAMP'].dt.isocalendar().week
    
    # Hourly patterns
    st.subheader("🕐 Hourly Patterns")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Questions by hour
        hourly_counts = df['hour'].value_counts().sort_index()
        fig = px.bar(x=hourly_counts.index, y=hourly_counts.values,
                    title='Questions by Hour of Day',
                    labels={'x': 'Hour of Day', 'y': 'Number of Questions'})
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Heatmap of hour vs day of week
        hourly_dow = df.groupby(['hour', 'day_of_week']).size().unstack(fill_value=0)
        
        fig = px.imshow(hourly_dow, 
                        title='Questions by Hour and Day of Week',
                        labels=dict(x="Day of Week", y="Hour", color="Questions"),
                        aspect="auto")
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # Daily patterns
    st.subheader("📅 Daily Patterns")
    
    col1, col2 = st.columns(2)
    
    with col1:
        # Questions by day of week
        dow_counts = df['day_of_week'].value_counts()
        dow_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        dow_counts = dow_counts.reindex(dow_order)
        
        fig = px.bar(x=dow_counts.index, y=dow_counts.values,
                    title='Questions by Day of Week',
                    labels={'x': 'Day of Week', 'y': 'Number of Questions'})
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        # Daily trend
        daily_counts = df.groupby('date').size().reset_index(name='questions')
        fig = px.line(daily_counts, x='date', y='questions',
                      title='Daily Questions Trend',
                      labels={'date': 'Date', 'questions': 'Number of Questions'})
        fig.update_layout(height=400)
        st.plotly_chart(fig, use_container_width=True)
    
    # Weekly patterns
    st.subheader("📊 Weekly Patterns")
    
    # Questions by week
    weekly_counts = df.groupby('week').size().reset_index(name='questions')
    fig = px.bar(weekly_counts, x='week', y='questions',
                 title='Questions by Week',
                 labels={'week': 'Week Number', 'questions': 'Number of Questions'})
    fig.update_layout(height=400)
    st.plotly_chart(fig, use_container_width=True)
    
    # Peak usage times
    st.subheader("🚀 Peak Usage Analysis")
    
    # Find peak hours
    peak_hour = hourly_counts.idxmax()
    peak_hour_count = hourly_counts.max()
    
    # Find peak day
    peak_day = dow_counts.idxmax()
    peak_day_count = dow_counts.max()
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.metric("Peak Hour", f"{peak_hour}:00", f"{peak_hour_count} questions")
    
    with col2:
        st.metric("Peak Day", peak_day, f"{peak_day_count} questions")
    
    # Time-based user activity
    st.subheader("👥 User Activity by Time")
    
    # Average users per hour
    hourly_users = df.groupby('hour')['USER_NAME'].nunique()
    fig = px.line(x=hourly_users.index, y=hourly_users.values,
                  title='Average Unique Users by Hour',
                  labels={'x': 'Hour of Day', 'y': 'Number of Unique Users'})
    fig.update_layout(height=400)
    st.plotly_chart(fig, use_container_width=True)

def create_logs_and_traces_page(session):
    """
    Create the logs and traces page for monitoring application activity.
    
    Args:
        session: Snowflake session object
    """
    st.markdown('<h1 class="main-header">📊 Logs and Traces</h1>', unsafe_allow_html=True)
    
    st.markdown("""
    This page shows logs and traces from the Snowflake Intelligence Monitor application.
    Use this to monitor application performance, debug issues, and track user activity.
    """)
    
    # Test logging and tracing
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("📝 Test Logging"):
            logger.info("Logging an info message through Streamlit App.")
            logger.warning("Logging a warning message through Streamlit App.")
            st.success("✅ Test log messages sent!")
    
    with col2:
        if st.button("🔍 Test Tracing"):
            add_custom_trace_event("tracing_some_data", {
                "function_name": "test_function",
                "execution_time": 1.5,
                "test_type": "manual_test"
            })
            st.success("✅ Test trace event sent!")
    
    st.markdown("---")
    
    # Display logs
    st.subheader("📋 Application Logs")
    
    try:
        log_query = get_log_messages_query()
        log_df = session.sql(log_query).collect()
        log_df = pd.DataFrame(log_df)
        
        if not log_df.empty:
            st.dataframe(log_df, use_container_width=True)
        else:
            st.info("No log messages found. Try clicking 'Test Logging' to generate some logs.")
            
    except Exception as e:
        st.error(f"Error retrieving logs: {e}")
    
    # Display traces
    st.subheader("🔍 Application Traces")
    
    try:
        trace_query = get_trace_messages_query()
        trace_df = session.sql(trace_query).collect()
        trace_df = pd.DataFrame(trace_df)
        
        if not trace_df.empty:
            st.dataframe(trace_df, use_container_width=True)
        else:
            st.info("No trace messages found. Try clicking 'Test Tracing' to generate some traces.")
            
    except Exception as e:
        st.error(f"Error retrieving traces: {e}")
    
    # Performance metrics
    st.subheader("📈 Performance Metrics")
    
    try:
        # Get function execution times from traces
        performance_query = """
        SELECT
            RECORD_ATTRIBUTES:"function_name"::VARCHAR AS FUNCTION_NAME,
            RECORD_ATTRIBUTES:"execution_time"::FLOAT AS EXECUTION_TIME,
            RECORD_ATTRIBUTES:"status"::VARCHAR AS STATUS,
            TIMESTAMP
        FROM
            SI_MONITOR.LOGGING_AND_TRACING.MONITOR_EVENTS
        WHERE
            RECORD:"name"::VARCHAR = 'tracing_some_data'
            AND RECORD_ATTRIBUTES:"execution_time" IS NOT NULL
        ORDER BY
            TIMESTAMP DESC
        LIMIT 50;
        """
        
        perf_df = session.sql(performance_query).collect()
        perf_df = pd.DataFrame(perf_df)
        
        if not perf_df.empty:
            # Show performance summary
            col1, col2, col3 = st.columns(3)
            
            with col1:
                avg_time = perf_df['EXECUTION_TIME'].mean()
                st.metric("Average Execution Time", f"{avg_time:.2f}s")
            
            with col2:
                max_time = perf_df['EXECUTION_TIME'].max()
                st.metric("Max Execution Time", f"{max_time:.2f}s")
            
            with col3:
                success_rate = (perf_df['STATUS'] == 'success').mean() * 100
                st.metric("Success Rate", f"{success_rate:.1f}%")
            
            # Performance chart
            fig = px.scatter(perf_df, x='TIMESTAMP', y='EXECUTION_TIME', 
                           color='FUNCTION_NAME', title='Function Execution Times')
            st.plotly_chart(fig, use_container_width=True)
            
        else:
            st.info("No performance data available yet.")
            
    except Exception as e:
        st.error(f"Error retrieving performance metrics: {e}")

def create_documentation_page():
    """
    Create the documentation page with usage instructions.
    """
    st.markdown('<h1 class="main-header">📚 Documentation</h1>', unsafe_allow_html=True)
    
    st.markdown("""
    ## Welcome to Snowflake Intelligence Monitor
    
    This application helps Snowflake administrators monitor and analyze the usage of Snowflake Intelligence features across their organization.
    
    ### 🎯 Purpose
    
    The app analyzes data from the `snowflake.local.cortex_analyst_requests_v` view to provide insights into:
    - How many users are asking questions to Snowflake Intelligence
    - Which tables are most frequently referenced
    - Usage patterns over time
    - Question complexity and patterns
    
    ### 📊 Pages Overview
    
    #### 🏠 Landing Page
    - **High-level KPIs**: Total questions, unique users, average questions per user
    - **Quick trends**: Daily question trends and top users
    - **Hourly distribution**: When users are most active
    
    #### 👥 User Activity Analysis
    - **User engagement metrics**: Questions per user, activity duration
    - **User trends**: Daily active users and activity patterns
    - **Activity heatmap**: Visual representation of user activity over time
    
    #### 📊 Table Usage Analysis
    - **Most referenced tables**: Which tables are used most in questions
    - **Usage trends**: How table usage changes over time
    - **Database/schema breakdown**: Usage patterns by database and schema
    
    #### ❓ Question Analysis
    - **Question complexity**: Length and word count analysis
    - **Question patterns**: How question complexity changes over time
    - **Sample questions**: Examples from different complexity categories
    
    #### ⏰ Time-Based Trends
    - **Hourly patterns**: When users are most active during the day
    - **Daily/weekly patterns**: Usage patterns by day of week and week
    - **Peak usage analysis**: Identification of peak usage times
    
    #### 📊 Logs and Traces
    - **Application logs**: View log messages and error tracking
    - **Performance traces**: Monitor function execution times and performance
    - **Debugging tools**: Test logging and tracing functionality
    
    ### 🔧 How to Use
    
    1. **Select Time Range**: Use the sidebar to choose your desired time period
    2. **Navigate Pages**: Use the navigation menu to explore different aspects of the data
    3. **Refresh Data**: Click the refresh button to get the latest data
    4. **Interact with Charts**: Hover over charts for detailed information
    
    ### 📈 Key Metrics Explained
    
    - **Total Questions**: Number of questions asked to Snowflake Intelligence
    - **Unique Users**: Number of distinct users asking questions
    - **Average Questions per User**: Total questions divided by unique users
    - **Questions per Day**: Average daily question volume
    - **Most Active User**: User with the highest question count
    
    ### 🔍 Data Source
    
    The app queries the `snowflake.local.cortex_analyst_requests_v` view and filters for rows where `response_metadata` is not null, indicating natural language questions to Snowflake Intelligence.
    
    **Relevant columns:**
    - `TIMESTAMP`: When the question was asked
    - `TABLES_REFERENCED`: List of strings containing table names used in the underlying SQL
    - `USER_NAME`: Username of the person asking the question
    - `LATEST_QUESTION`: The actual question text
    - `SEMANTIC_MODEL_NAME`: Name of the semantic model used to answer the question
    
    ### 🚀 Tips for Administrators
    
    1. **Monitor Usage Trends**: Use the time-based trends to understand when users are most active
    2. **Identify Power Users**: Look at user activity to identify who's using the feature most
    3. **Table Usage Insights**: Understand which tables are most frequently queried
    4. **Question Complexity**: Monitor if questions are getting more complex over time
    5. **Peak Usage Planning**: Use peak usage data for capacity planning
    
    ### 🔄 Data Refresh
    
    - Data automatically refreshes when you load the app
    - Use the refresh button in the sidebar for manual updates
    - Data is cached for 5 minutes to improve performance
    
    ### 🛠️ Technical Notes
    
    - Built for Streamlit in Snowflake
    - Compatible with local development using environment variables
    - Uses Plotly for interactive visualizations
    - Responsive design for different screen sizes
    - **Logging and Tracing**: Integrated with Snowflake's event table system for monitoring and debugging
    
    ### 📞 Support
    
    For technical support or questions about this application, please contact your Snowflake administrator or the development team.
    """)

def main():
    """
    Main function to run the Streamlit app.
    """
    # Sidebar for navigation and controls
    st.sidebar.title("❄️ Snowflake Intelligence Monitor")
    
    # Time range selection
    st.sidebar.subheader("📅 Time Range")
    
    # Default to last 7 days
    end_date = datetime.now()
    start_date = end_date - timedelta(days=7)
    
    # Date range picker
    col1, col2 = st.sidebar.columns(2)
    with col1:
        start_date = st.date_input("Start Date", value=start_date.date())
    with col2:
        end_date = st.date_input("End Date", value=end_date.date())
    
    # Convert to datetime for query
    start_datetime = datetime.combine(start_date, datetime.min.time())
    end_datetime = datetime.combine(end_date, datetime.max.time())
    
    # Refresh button
    if st.sidebar.button("🔄 Refresh Data"):
        st.cache_data.clear()
        st.rerun()
    
    st.sidebar.markdown("---")
    
    # Navigation
    st.sidebar.subheader("📋 Navigation")
    page = st.sidebar.selectbox(
        "Select a page:",
        ["🏠 Landing Page", "👥 User Activity", "📊 Table Usage", "❓ Question Analysis", "⏰ Time Trends", "🧠 Semantic Models", "📊 Logs and Traces", "📚 Documentation"]
    )
    
    # Load data
    with st.spinner("Loading data from Snowflake..."):
        # Wrap the function with tracing
        traced_load_data = trace_function_wrapper(load_snowflake_data, "load_snowflake_data")
        df = traced_load_data(start_datetime, end_datetime)
        logger.info(f"Loaded {len(df)} records from Snowflake")
    
    # Calculate KPIs
    traced_calculate_kpis = trace_function_wrapper(calculate_kpis, "calculate_kpis")
    kpis = traced_calculate_kpis(df)
    add_custom_trace_event("kpis_calculated", {"total_questions": kpis['total_questions'], "unique_users": kpis['unique_users']})
    
    # Display selected page
    if page == "🏠 Landing Page":
        create_landing_page(df, kpis)
    elif page == "👥 User Activity":
        create_user_activity_page(df)
    elif page == "📊 Table Usage":
        create_table_usage_page(df)
    elif page == "❓ Question Analysis":
        create_question_analysis_page(df)
    elif page == "⏰ Time Trends":
        create_time_trends_page(df)
    elif page == "🧠 Semantic Models":
        create_semantic_model_page(df)
    elif page == "📊 Logs and Traces":
        # Get session for logs and traces page
        try:
            from snowflake.snowpark.context import get_active_session
            session = get_active_session()
            if session:
                create_logs_and_traces_page(session)
            else:
                st.error("Unable to get Snowflake session for logs and traces page")
        except ImportError:
            st.error("Logs and traces page requires Streamlit in Snowflake environment")
    elif page == "📚 Documentation":
        create_documentation_page()
    
    # Footer
    st.sidebar.markdown("---")
    st.sidebar.markdown("""
    <div style='text-align: center; color: #666; font-size: 0.8rem;'>
        Snowflake Intelligence Monitor<br>
        Built with Streamlit ❄️
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()
