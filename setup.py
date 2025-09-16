#!/usr/bin/env python3
"""
Setup script for Snowflake Intelligence Monitor

This script helps users set up the application for local development
by creating necessary configuration files and validating the environment.
"""

import os
import sys
import subprocess
from pathlib import Path

def check_python_version():
    """Check if Python version is compatible."""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required.")
        print(f"Current version: {sys.version}")
        return False
    print(f"✅ Python version: {sys.version.split()[0]}")
    return True

def install_dependencies():
    """Install required dependencies."""
    print("📦 Installing dependencies...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False

def create_env_file():
    """Create .env file with template values."""
    env_file = Path(".env")
    if env_file.exists():
        print("⚠️  .env file already exists. Skipping creation.")
        return True
    
    env_template = """# Snowflake Connection Configuration
# Fill in your actual values below

# Snowflake Account Information
SNOWFLAKE_USER=your_username
SNOWFLAKE_PASSWORD=your_password
SNOWFLAKE_ACCOUNT=your_account_identifier

# Snowflake Warehouse and Database
SNOWFLAKE_WAREHOUSE=COMPUTE_WH
SNOWFLAKE_DATABASE=your_database_name
SNOWFLAKE_SCHEMA=your_schema_name

# Optional: Role and Session Parameters
# SNOWFLAKE_ROLE=your_role
# SNOWFLAKE_SESSION_PARAMETERS={"TIMEZONE": "UTC"}
"""
    
    try:
        with open(env_file, 'w') as f:
            f.write(env_template)
        print("✅ Created .env file with template values")
        print("📝 Please edit .env file with your actual Snowflake credentials")
        return True
    except Exception as e:
        print(f"❌ Failed to create .env file: {e}")
        return False

def validate_environment():
    """Validate that required environment variables are set."""
    print("🔍 Validating environment...")
    
    # Load .env file if it exists
    env_file = Path(".env")
    if env_file.exists():
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    os.environ[key] = value
    
    required_vars = ['SNOWFLAKE_USER', 'SNOWFLAKE_PASSWORD', 'SNOWFLAKE_ACCOUNT']
    missing_vars = []
    
    for var in required_vars:
        if not os.getenv(var) or os.getenv(var) == f'your_{var.lower().replace("snowflake_", "")}':
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ Missing or invalid environment variables: {', '.join(missing_vars)}")
        print("📝 Please update your .env file with actual values")
        return False
    
    print("✅ Environment validation passed")
    return True

def test_streamlit():
    """Test if Streamlit can be imported."""
    print("🧪 Testing Streamlit installation...")
    try:
        import streamlit
        print(f"✅ Streamlit version: {streamlit.__version__}")
        return True
    except ImportError:
        print("❌ Streamlit not found. Please install dependencies first.")
        return False

def show_next_steps():
    """Show next steps for the user."""
    print("\n" + "="*50)
    print("🎉 Setup completed successfully!")
    print("="*50)
    print("\n📋 Next steps:")
    print("1. Edit the .env file with your Snowflake credentials")
    print("2. Run the application: streamlit run app.py")
    print("3. Open your browser to: http://localhost:8501")
    print("\n📚 For more information, see README.md")
    print("\n🚀 Happy monitoring!")

def main():
    """Main setup function."""
    print("❄️ Snowflake Intelligence Monitor Setup")
    print("="*40)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Install dependencies
    if not install_dependencies():
        sys.exit(1)
    
    # Create .env file
    if not create_env_file():
        sys.exit(1)
    
    # Test Streamlit
    if not test_streamlit():
        sys.exit(1)
    
    # Show next steps
    show_next_steps()

if __name__ == "__main__":
    main()
