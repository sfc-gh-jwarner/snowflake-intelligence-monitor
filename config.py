"""
Configuration settings for the Snowflake Intelligence Monitor application.

This module handles environment variables and provides default configuration
values for both local development and Streamlit in Snowflake environments.
"""

import os
from typing import Optional, Dict, Any

class Config:
    """Configuration class for the Snowflake Intelligence Monitor app."""
    
    # Snowflake Connection Settings
    SNOWFLAKE_USER: Optional[str] = os.getenv('SNOWFLAKE_USER')
    SNOWFLAKE_PASSWORD: Optional[str] = os.getenv('SNOWFLAKE_PASSWORD')
    SNOWFLAKE_ACCOUNT: Optional[str] = os.getenv('SNOWFLAKE_ACCOUNT')
    SNOWFLAKE_WAREHOUSE: str = os.getenv('SNOWFLAKE_WAREHOUSE', 'COMPUTE_WH')
    SNOWFLAKE_DATABASE: Optional[str] = os.getenv('SNOWFLAKE_DATABASE')
    SNOWFLAKE_SCHEMA: Optional[str] = os.getenv('SNOWFLAKE_SCHEMA')
    SNOWFLAKE_ROLE: Optional[str] = os.getenv('SNOWFLAKE_ROLE')
    
    # Application Settings
    DEFAULT_TIME_RANGE_DAYS: int = 7
    CACHE_TTL_SECONDS: int = 300  # 5 minutes
    MAX_ROWS_TO_DISPLAY: int = 1000
    
    # Chart Configuration
    DEFAULT_CHART_HEIGHT: int = 400
    HEATMAP_HEIGHT: int = 500
    SUBPLOT_HEIGHT: int = 600
    
    # Data Processing
    MAX_TABLES_TO_ANALYZE: int = 15
    MAX_USERS_TO_DISPLAY: int = 10
    MAX_SAMPLE_QUESTIONS: int = 10
    
    # Question Analysis
    LENGTH_CATEGORIES = {
        'Very Short': (0, 50),
        'Short': (51, 100),
        'Medium': (101, 200),
        'Long': (201, 500),
        'Very Long': (501, float('inf'))
    }
    
    @classmethod
    def get_snowflake_connection_params(cls) -> Dict[str, Any]:
        """
        Get Snowflake connection parameters for local development.
        
        Returns:
            Dict containing connection parameters
        """
        params = {
            'user': cls.SNOWFLAKE_USER,
            'password': cls.SNOWFLAKE_PASSWORD,
            'account': cls.SNOWFLAKE_ACCOUNT,
            'warehouse': cls.SNOWFLAKE_WAREHOUSE,
        }
        
        if cls.SNOWFLAKE_DATABASE:
            params['database'] = cls.SNOWFLAKE_DATABASE
        if cls.SNOWFLAKE_SCHEMA:
            params['schema'] = cls.SNOWFLAKE_SCHEMA
        if cls.SNOWFLAKE_ROLE:
            params['role'] = cls.SNOWFLAKE_ROLE
            
        return params
    
    @classmethod
    def validate_local_config(cls) -> bool:
        """
        Validate that all required environment variables are set for local development.
        
        Returns:
            True if all required variables are set, False otherwise
        """
        required_vars = [
            'SNOWFLAKE_USER',
            'SNOWFLAKE_PASSWORD', 
            'SNOWFLAKE_ACCOUNT'
        ]
        
        missing_vars = []
        for var in required_vars:
            if not getattr(cls, var):
                missing_vars.append(var)
        
        if missing_vars:
            print(f"Missing required environment variables: {', '.join(missing_vars)}")
            print("Please set these variables for local development.")
            return False
        
        return True
    
    @classmethod
    def is_streamlit_in_snowflake(cls) -> bool:
        """
        Check if running in Streamlit in Snowflake environment.
        
        Returns:
            True if running in Streamlit in Snowflake, False otherwise
        """
        try:
            from snowflake.snowpark.context import get_active_session
            session = get_active_session()
            return session is not None
        except (ImportError, Exception):
            return False

# Global configuration instance
config = Config()
