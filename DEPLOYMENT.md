# Deployment Guide

This guide provides step-by-step instructions for deploying the Snowflake Intelligence Monitor application in different environments.

## 🚀 Streamlit in Snowflake Deployment

### Prerequisites
- Snowflake account with Streamlit in Snowflake enabled
- Access to the `snowflake.local.cortex_analyst_requests_v` view
- Appropriate permissions to create and run Streamlit apps

### Steps

1. **Access Streamlit in Snowflake**
   - Log into your Snowflake account
   - Navigate to the Streamlit in Snowflake interface
   - Create a new Streamlit app

2. **Upload Application Files**
   - Copy the contents of `app.py` into the Streamlit editor
   - Save the application

3. **Configure Environment**
   - The app will automatically detect it's running in Streamlit in Snowflake
   - No additional configuration needed for connection

4. **Deploy and Test**
   - Deploy the application
   - Test the connection and data access
   - Verify all pages are working correctly

### Benefits of Streamlit in Snowflake
- **Native Integration**: Direct access to Snowflake data without external connections
- **Security**: Runs within Snowflake's secure environment
- **Performance**: Optimized for Snowflake data access
- **Scalability**: Leverages Snowflake's compute resources

## 💻 Local Development Deployment

### Prerequisites
- Python 3.8 or higher
- Snowflake account with access to the required view
- Network access to Snowflake

### Steps

1. **Clone or Download the Application**
   ```bash
   git clone <repository-url>
   cd snowflake-intelligence-monitor
   ```

2. **Run Setup Script**
   ```bash
   python setup.py
   ```
   This will:
   - Check Python version
   - Install dependencies
   - Create `.env` file template
   - Validate the environment

3. **Configure Environment Variables**
   Edit the `.env` file with your Snowflake credentials:
   ```bash
   SNOWFLAKE_USER=your_username
   SNOWFLAKE_PASSWORD=your_password
   SNOWFLAKE_ACCOUNT=your_account_identifier
   SNOWFLAKE_WAREHOUSE=COMPUTE_WH
   SNOWFLAKE_DATABASE=your_database_name
   SNOWFLAKE_SCHEMA=your_schema_name
   ```

4. **Test Connection**
   ```bash
   python test_connection.py
   ```

5. **Run the Application**
   ```bash
   streamlit run app.py
   ```

6. **Access the Application**
   - Open your browser to `http://localhost:8501`
   - The application should load with the landing page

## ☁️ Cloud Deployment Options

### AWS Deployment

#### Using AWS App Runner
1. **Create Dockerfile**
   ```dockerfile
   FROM python:3.9-slim
   
   WORKDIR /app
   COPY requirements.txt .
   RUN pip install -r requirements.txt
   
   COPY . .
   
   EXPOSE 8501
   
   CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
   ```

2. **Deploy to AWS App Runner**
   - Create a new App Runner service
   - Connect to your source code repository
   - Configure environment variables for Snowflake connection
   - Deploy the service

#### Using AWS ECS
1. **Create ECS Task Definition**
   - Use the same Dockerfile as above
   - Configure environment variables
   - Set up load balancer if needed

2. **Deploy to ECS**
   - Create ECS cluster
   - Deploy the task definition
   - Configure auto-scaling as needed

### Azure Deployment

#### Using Azure App Service
1. **Create App Service**
   - Choose Python runtime
   - Configure environment variables
   - Deploy the application

2. **Configure Application Settings**
   - Add Snowflake connection variables
   - Set up custom domain if needed

#### Using Azure Container Instances
1. **Build and Push Docker Image**
   ```bash
   docker build -t snowflake-monitor .
   docker tag snowflake-monitor your-registry.azurecr.io/snowflake-monitor
   docker push your-registry.azurecr.io/snowflake-monitor
   ```

2. **Deploy to Container Instances**
   - Create container instance
   - Configure environment variables
   - Expose port 8501

### Google Cloud Deployment

#### Using Google Cloud Run
1. **Build and Deploy**
   ```bash
   gcloud builds submit --tag gcr.io/PROJECT_ID/snowflake-monitor
   gcloud run deploy snowflake-monitor --image gcr.io/PROJECT_ID/snowflake-monitor --platform managed
   ```

2. **Configure Environment Variables**
   - Set Snowflake connection variables
   - Configure memory and CPU limits

## 🔧 Production Considerations

### Security
- **Environment Variables**: Store sensitive credentials in environment variables or secret management systems
- **Network Security**: Use VPC and firewall rules to restrict access
- **Authentication**: Implement user authentication if needed
- **HTTPS**: Always use HTTPS in production

### Performance
- **Caching**: The app includes 5-minute data caching by default
- **Connection Pooling**: Consider implementing connection pooling for high-traffic scenarios
- **Load Balancing**: Use load balancers for multiple instances
- **Monitoring**: Set up application monitoring and alerting

### Scalability
- **Auto-scaling**: Configure auto-scaling based on CPU/memory usage
- **Database Optimization**: Monitor Snowflake query performance
- **CDN**: Use CDN for static assets if applicable

### Monitoring and Logging
- **Application Logs**: Set up centralized logging
- **Error Tracking**: Implement error tracking and alerting
- **Performance Monitoring**: Monitor response times and resource usage
- **User Analytics**: Track application usage patterns

## 🔍 Troubleshooting Deployment

### Common Issues

**Connection Errors**
- Verify Snowflake credentials and permissions
- Check network connectivity and firewall rules
- Ensure the required view is accessible

**Performance Issues**
- Monitor Snowflake warehouse usage
- Check application resource limits
- Optimize queries and caching

**Deployment Failures**
- Check build logs for dependency issues
- Verify environment variable configuration
- Test locally before deploying

### Debug Mode
Enable debug logging by adding to `app.py`:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## 📊 Environment-Specific Configurations

### Development
- Use local environment variables
- Enable debug logging
- Use smaller data sets for testing

### Staging
- Use staging Snowflake environment
- Test with production-like data volumes
- Validate all features before production

### Production
- Use production Snowflake environment
- Implement proper monitoring and alerting
- Set up backup and disaster recovery procedures

## 🔄 Continuous Deployment

### GitHub Actions Example
```yaml
name: Deploy to Production

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v2
    
    - name: Deploy to Cloud Run
      run: |
        gcloud builds submit --tag gcr.io/${{ secrets.PROJECT_ID }}/snowflake-monitor
        gcloud run deploy snowflake-monitor --image gcr.io/${{ secrets.PROJECT_ID }}/snowflake-monitor
```

### Azure DevOps Example
```yaml
trigger:
- main

pool:
  vmImage: 'ubuntu-latest'

steps:
- task: Docker@2
  inputs:
    containerRegistry: 'Azure Container Registry'
    repository: 'snowflake-monitor'
    command: 'buildAndPush'
    Dockerfile: '**/Dockerfile'
```

## 📞 Support

For deployment issues:
1. Check the troubleshooting section
2. Review application logs
3. Test connection using `test_connection.py`
4. Contact your Snowflake administrator
5. Open an issue in the project repository

---

**Happy Deploying! 🚀**
