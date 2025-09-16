# Snowflake Intelligence Monitor

A comprehensive Streamlit application designed for Snowflake administrators to monitor and analyze the usage of Snowflake Intelligence features across their organization.

## 🎯 Overview

This application provides detailed insights into how users are utilizing Snowflake Intelligence by analyzing data from the `snowflake.local.cortex_analyst_requests_v` view. It offers multiple pages with different perspectives on usage patterns, user behavior, and system performance.

## ✨ Features

### 📊 Dashboard Pages
- **🏠 Landing Page**: High-level KPIs and overview charts
- **👥 User Activity Analysis**: Detailed user engagement metrics and trends
- **📊 Table Usage Analysis**: Most referenced tables and usage patterns
- **❓ Question Analysis**: Question complexity and patterns over time
- **⏰ Time-Based Trends**: Hourly, daily, and weekly usage patterns
- **🧠 Semantic Models**: Analysis of semantic model usage and performance
- **📊 Logs and Traces**: Application monitoring, performance tracking, and debugging
- **📚 Documentation**: Comprehensive usage guide and technical information

### 🔧 Key Capabilities
- **Real-time Data**: Connects directly to Snowflake for live data
- **Interactive Visualizations**: Built with Plotly for rich, interactive charts
- **Flexible Time Ranges**: Configurable date ranges for analysis
- **Responsive Design**: Works on desktop and mobile devices
- **Data Caching**: Optimized performance with intelligent caching
- **Dual Environment Support**: Works in both Streamlit in Snowflake and local development
- **Logging and Tracing**: Built-in monitoring using Snowflake's event table system

## 🚀 Quick Start

### Prerequisites
- Snowflake account with access to `snowflake.local.cortex_analyst_requests_v` view
- Python 3.8+ (for local development)
- Streamlit in Snowflake environment (for production deployment)

### Installation

1. **Clone or download the project files**
   ```bash
   git clone <repository-url>
   cd snowflake-intelligence-monitor
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables (for local development)**
   ```bash
   export SNOWFLAKE_USER="your_username"
   export SNOWFLAKE_PASSWORD="your_password"
   export SNOWFLAKE_ACCOUNT="your_account"
   export SNOWFLAKE_WAREHOUSE="COMPUTE_WH"
   export SNOWFLAKE_DATABASE="your_database"
   export SNOWFLAKE_SCHEMA="your_schema"
   ```

4. **Set up logging and tracing (optional)**
   ```bash
   # Run the SQL setup script in Snowflake to create event table
   # This is automatically handled when running in Streamlit in Snowflake
   ```

5. **Run the application**
   ```bash
   streamlit run app.py
   ```

## 🏗️ Architecture

### Data Flow
1. **Data Source**: `snowflake.local.cortex_analyst_requests_v` view
2. **Filtering**: Only rows where `response_metadata` is null (natural language questions)
3. **Processing**: Parse and analyze timestamp, user_name, latest_question, and tables_referenced
4. **Visualization**: Generate interactive charts and metrics using Plotly

### Key Components
- **Data Loading**: Intelligent connection handling for both Streamlit in Snowflake and local development
- **KPI Calculation**: Real-time computation of key performance indicators
- **Chart Generation**: Dynamic creation of interactive visualizations
- **Navigation**: Multi-page interface with consistent styling

## 📊 Data Schema

The application analyzes the following columns from the `cortex_analyst_requests_v` view:

| Column | Type | Description |
|--------|------|-------------|
| `TIMESTAMP` | TIMESTAMP | When the question was asked |
| `TABLES_REFERENCED` | VARIANT | List of strings containing referenced table names |
| `USER_NAME` | STRING | Username of the person asking the question |
| `LATEST_QUESTION` | STRING | The actual question text |
| `SEMANTIC_MODEL_NAME` | STRING | Name of the semantic model used to answer the question |

## 🎨 User Interface

### Landing Page
- **KPI Cards**: Total questions, unique users, average questions per user, questions per day, most active user
- **Trend Charts**: Daily questions trend, top users, hourly distribution
- **Date Range Display**: Shows the current data range being analyzed

### User Activity Page
- **User Statistics Table**: Questions per user, activity duration, engagement metrics
- **Activity Distribution**: Histogram of questions per user
- **Daily Active Users**: Line chart showing user activity over time
- **Activity Heatmap**: Visual representation of user activity patterns

### Table Usage Page
- **Most Referenced Tables**: Bar chart of top 15 tables
- **Usage Statistics**: Summary metrics for table usage
- **Usage Trends**: Time series of table usage over time
- **Database/Schema Breakdown**: Pie charts and bar charts by database and schema

### Question Analysis Page
- **Business Keyword Analysis**: Distribution and analysis of business keywords in questions
- **Keyword Statistics**: Average, median, and keyword usage metrics
- **Patterns Over Time**: How business keyword usage changes over time
- **Most Recent Questions**: Latest questions with timestamps and user information

### Time Trends Page
- **Hourly Patterns**: Questions by hour and day-of-week heatmap
- **Daily Patterns**: Questions by day of week and daily trends
- **Weekly Patterns**: Questions by week number
- **Peak Usage Analysis**: Identification of peak usage times

### Semantic Models Page
- **Model Usage Analysis**: Which semantic models are most frequently used
- **User Behavior**: How different users interact with various models
- **Usage Trends**: How model usage changes over time
- **Sample Questions**: Examples from different semantic models

## 🔧 Configuration

### Environment Variables (Local Development)
```bash
SNOWFLAKE_USER=your_username
SNOWFLAKE_PASSWORD=your_password
SNOWFLAKE_ACCOUNT=your_account
SNOWFLAKE_WAREHOUSE=COMPUTE_WH
SNOWFLAKE_DATABASE=your_database
SNOWFLAKE_SCHEMA=your_schema
```

### Customization Options
- **Default Time Range**: Modify the default 7-day period in the `main()` function
- **Cache Duration**: Adjust the `ttl` parameter in `@st.cache_data(ttl=300)`
- **Chart Heights**: Modify `height` parameters in chart configurations
- **Color Schemes**: Update CSS variables in the custom styling section

## 📈 Key Metrics

### Primary KPIs
- **Total Questions**: Number of questions asked to Snowflake Intelligence
- **Unique Users**: Number of distinct users asking questions
- **Average Questions per User**: Total questions divided by unique users
- **Questions per Day**: Average daily question volume
- **Most Active User**: User with the highest question count

### Secondary Metrics
- **Peak Usage Times**: Hour and day with highest activity
- **Table Usage Patterns**: Most frequently referenced tables
- **Question Complexity**: Average question length and word count
- **User Engagement**: Days active and questions per day per user

## 📊 Logging and Tracing

The application includes comprehensive logging and tracing capabilities using Snowflake's built-in event table system. This feature helps monitor application performance, debug issues, and track user activity.

### Features
- **Application Logs**: View log messages using Snowflake's standard logging pattern
- **Performance Traces**: Monitor function execution times using telemetry events
- **Debug Tools**: Test logging and tracing functionality with sample events
- **Real-time Monitoring**: View logs and traces as they occur in the event table

### Setup
1. **Automatic Setup**: When running in Streamlit in Snowflake, the event table is automatically configured
2. **Manual Setup**: For custom deployments, run the `setup_event_table.sql` script in Snowflake
3. **Configuration**: Log levels and trace levels are automatically set to capture relevant information

### Usage
- Navigate to the "📊 Logs and Traces" page in the application
- Use the test buttons to generate sample logs and traces
- View performance metrics and execution times
- Monitor application health and debug issues

### Event Table Schema
The application creates and uses the following event table structure:
- **Database**: `SI_MONITOR`
- **Schema**: `LOGGING_AND_TRACING`
- **Table**: `MONITOR_EVENTS`

## 🛠️ Technical Details

### Dependencies
- **streamlit**: Web application framework
- **pandas**: Data manipulation and analysis
- **plotly**: Interactive visualizations
- **numpy**: Numerical computing
- **snowflake-connector-python**: Snowflake connection (local development)
- **snowflake-telemetry-python**: Telemetry and tracing support

### Performance Optimizations
- **Data Caching**: 5-minute cache for query results
- **Lazy Loading**: Charts only render when needed
- **Efficient Queries**: Optimized SQL with proper filtering
- **Memory Management**: Streaming data processing for large datasets
- **Function Tracing**: Performance monitoring with execution time tracking

### Error Handling
- **Connection Failures**: Graceful fallback with error messages
- **Data Validation**: Checks for empty datasets and missing columns
- **User Feedback**: Clear error messages and loading indicators
- **Logging and Tracing**: Comprehensive error tracking and debugging capabilities

## 🚀 Deployment

### Streamlit in Snowflake
1. Upload the `app.py` file to your Streamlit in Snowflake environment
2. Ensure the required packages are available in the Snowflake anaconda channel
3. Deploy the application through the Streamlit in Snowflake interface

### Local Development
1. Set up environment variables for Snowflake connection
2. Install dependencies: `pip install -r requirements.txt`
3. Run: `streamlit run app.py`
4. Access at: `http://localhost:8501`

### Production Considerations
- **Security**: Use role-based access control for Snowflake connections
- **Performance**: Monitor query performance and optimize as needed
- **Scalability**: Consider data volume and user load
- **Monitoring**: Set up alerts for application health and data quality

## 🔍 Troubleshooting

### Common Issues

**Connection Errors**
- Verify Snowflake credentials and permissions
- Check network connectivity
- Ensure the `cortex_analyst_requests_v` view is accessible

**No Data Displayed**
- Verify the date range includes data
- Check if `response_metadata` is null in the source data
- Ensure proper permissions on the view

**Performance Issues**
- Reduce the date range for large datasets
- Check Snowflake warehouse size and scaling
- Monitor query execution time

**Chart Rendering Issues**
- Clear browser cache
- Check for JavaScript errors in browser console
- Verify Plotly version compatibility

### Debug Mode
Enable debug logging by adding:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## 📚 Additional Resources

- [Streamlit Documentation](https://docs.streamlit.io/)
- [Snowflake Documentation](https://docs.snowflake.com/)
- [Plotly Documentation](https://plotly.com/python/)
- [Snowflake Intelligence Documentation](https://docs.snowflake.com/en/user-guide/snowflake-intelligence)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 📞 Support

For technical support or questions about this application:
- Check the documentation page within the app
- Review the troubleshooting section
- Contact your Snowflake administrator
- Open an issue in the project repository

---

**Built with ❄️ Snowflake and Streamlit**
