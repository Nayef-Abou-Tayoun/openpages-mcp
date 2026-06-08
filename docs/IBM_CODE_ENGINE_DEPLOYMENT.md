# IBM Code Engine Deployment Guide

This guide walks you through deploying the OpenPages MCP Server to IBM Code Engine.

## Prerequisites

1. **IBM Cloud Account** with Code Engine access
2. **IBM Cloud CLI** installed ([Install Guide](https://cloud.ibm.com/docs/cli))
3. **Code Engine CLI Plugin** installed
4. **Docker** (for building and testing locally)
5. **OpenPages Instance** credentials

## Quick Start

### Step 1: Install IBM Cloud CLI and Code Engine Plugin

```bash
# Install IBM Cloud CLI (if not already installed)
curl -fsSL https://clis.cloud.ibm.com/install/linux | sh

# Login to IBM Cloud
ibmcloud login

# Install Code Engine plugin
ibmcloud plugin install code-engine

# Target your region and resource group
ibmcloud target -r us-south -g Default
```

### Step 2: Create Code Engine Project

```bash
# Create a new Code Engine project
ibmcloud ce project create --name openpages-mcp

# Select the project
ibmcloud ce project select --name openpages-mcp
```

### Step 3: Build and Push Container Image

**Option A: Build with IBM Cloud Container Registry**

```bash
# Create a namespace in IBM Cloud Container Registry
ibmcloud cr namespace-add openpages-mcp

# Build and push the image
ibmcloud ce build create --name openpages-mcp-build \
  --source https://github.com/Nayef-Abou-Tayoun/openpages-mcp \
  --context-dir ibm-openpages-mcp-server \
  --image us.icr.io/openpages-mcp/mcp-server:latest \
  --registry-secret icr-secret

# Submit the build
ibmcloud ce buildrun submit --build openpages-mcp-build
```

**Option B: Build Locally and Push**

```bash
# Build the Docker image locally
cd ibm-openpages-mcp-server
docker build -t us.icr.io/openpages-mcp/mcp-server:latest .

# Login to IBM Cloud Container Registry
ibmcloud cr login

# Push the image
docker push us.icr.io/openpages-mcp/mcp-server:latest
```

### Step 4: Create Secrets for OpenPages Credentials

```bash
# Create a secret for OpenPages credentials
ibmcloud ce secret create --name openpages-credentials \
  --from-literal OPENPAGES_BASE_URL="http://your-openpages-instance.com/openpages/" \
  --from-literal OPENPAGES_USERNAME="your-username" \
  --from-literal OPENPAGES_PASSWORD="your-password" \
  --from-literal OPENPAGES_AUTHENTICATION_TYPE="basic" \
  --from-literal SSL_VERIFY="false"
```

### Step 5: Deploy the Application

```bash
# Deploy the MCP server application
ibmcloud ce application create --name openpages-mcp-server \
  --image us.icr.io/openpages-mcp/mcp-server:latest \
  --registry-secret icr-secret \
  --env-from-secret openpages-credentials \
  --env SERVER_MODE=remote \
  --env DEBUG=false \
  --env LOG_LEVEL=INFO \
  --port 8000 \
  --min-scale 1 \
  --max-scale 5 \
  --cpu 1 \
  --memory 2G \
  --request-timeout 300

# Get the application URL
ibmcloud ce application get --name openpages-mcp-server
```

### Step 6: Test the Deployment

```bash
# Get the application URL
APP_URL=$(ibmcloud ce application get --name openpages-mcp-server --output json | jq -r '.status.url')

# Test health endpoint
curl $APP_URL/health

# Test the MCP endpoint
curl -X POST $APP_URL/mcp \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/list",
    "params": {}
  }'
```

## Configuration Options

### Environment Variables

Set these when creating or updating the application:

```bash
ibmcloud ce application update --name openpages-mcp-server \
  --env SERVER_MODE=remote \
  --env DEBUG=false \
  --env LOG_LEVEL=INFO \
  --env LOG_FORMAT=json \
  --env OBSERVABILITY_ENABLED=true \
  --env METRICS_ENABLED=true \
  --env RATE_LIMIT_ENABLED=true \
  --env RATE_LIMIT_REQUESTS_PER_MINUTE=60
```

### Scaling Configuration

```bash
# Update scaling settings
ibmcloud ce application update --name openpages-mcp-server \
  --min-scale 1 \
  --max-scale 10 \
  --cpu 2 \
  --memory 4G \
  --concurrency 100 \
  --request-timeout 300
```

### Custom Domain (Optional)

```bash
# Add a custom domain
ibmcloud ce application update --name openpages-mcp-server \
  --domain openpages-mcp.yourdomain.com
```

## Monitoring and Logs

### View Application Logs

```bash
# View recent logs
ibmcloud ce application logs --name openpages-mcp-server

# Follow logs in real-time
ibmcloud ce application logs --name openpages-mcp-server --follow

# View logs from specific instance
ibmcloud ce application logs --name openpages-mcp-server --instance openpages-mcp-server-00001-deployment-xxx
```

### Monitor Application Status

```bash
# Get application status
ibmcloud ce application get --name openpages-mcp-server

# List all instances
ibmcloud ce application list

# Get detailed metrics
ibmcloud ce application events --name openpages-mcp-server
```

## Updating the Deployment

### Update with New Image

```bash
# Build new image
docker build -t us.icr.io/openpages-mcp/mcp-server:v2 .
docker push us.icr.io/openpages-mcp/mcp-server:v2

# Update application
ibmcloud ce application update --name openpages-mcp-server \
  --image us.icr.io/openpages-mcp/mcp-server:v2
```

### Update Configuration

```bash
# Update environment variables
ibmcloud ce application update --name openpages-mcp-server \
  --env DEBUG=true \
  --env LOG_LEVEL=DEBUG

# Update secrets
ibmcloud ce secret update --name openpages-credentials \
  --from-literal OPENPAGES_PASSWORD="new-password"

# Restart to apply changes
ibmcloud ce application update --name openpages-mcp-server --force
```

## CI/CD Integration

### GitHub Actions Example

Create `.github/workflows/deploy-code-engine.yml`:

```yaml
name: Deploy to IBM Code Engine

on:
  push:
    branches: [main, develop]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Install IBM Cloud CLI
        run: |
          curl -fsSL https://clis.cloud.ibm.com/install/linux | sh
          ibmcloud plugin install code-engine
      
      - name: Login to IBM Cloud
        run: |
          ibmcloud login --apikey ${{ secrets.IBM_CLOUD_API_KEY }} -r us-south -g Default
          ibmcloud ce project select --name openpages-mcp
      
      - name: Build and Deploy
        run: |
          cd ibm-openpages-mcp-server
          ibmcloud ce buildrun submit --build openpages-mcp-build --wait
          ibmcloud ce application update --name openpages-mcp-server \
            --image us.icr.io/openpages-mcp/mcp-server:latest
```

## Troubleshooting

### Application Won't Start

```bash
# Check application events
ibmcloud ce application events --name openpages-mcp-server

# Check logs for errors
ibmcloud ce application logs --name openpages-mcp-server --tail 100

# Verify secrets are set
ibmcloud ce secret get --name openpages-credentials
```

### Connection Issues

```bash
# Test from within Code Engine
ibmcloud ce application exec --name openpages-mcp-server \
  --command "curl -k https://your-openpages-instance.com"

# Check network policies
ibmcloud ce application get --name openpages-mcp-server --output json
```

### Performance Issues

```bash
# Check resource usage
ibmcloud ce application get --name openpages-mcp-server

# Increase resources
ibmcloud ce application update --name openpages-mcp-server \
  --cpu 2 \
  --memory 4G \
  --max-scale 10
```

## Cost Optimization

### Auto-scaling Configuration

```bash
# Scale to zero when idle (saves costs)
ibmcloud ce application update --name openpages-mcp-server \
  --min-scale 0 \
  --max-scale 5 \
  --concurrency-target 80
```

### Resource Right-sizing

```bash
# Start with minimal resources
ibmcloud ce application update --name openpages-mcp-server \
  --cpu 0.5 \
  --memory 1G

# Monitor and adjust based on usage
```

## Security Best Practices

1. **Use Secrets for Credentials**: Never hardcode credentials
2. **Enable SSL/TLS**: Use HTTPS for all connections
3. **Limit Access**: Use IBM Cloud IAM for access control
4. **Regular Updates**: Keep the container image updated
5. **Monitor Logs**: Enable logging and monitoring
6. **Network Policies**: Restrict outbound connections if needed

## Clean Up

```bash
# Delete the application
ibmcloud ce application delete --name openpages-mcp-server

# Delete secrets
ibmcloud ce secret delete --name openpages-credentials

# Delete the project (removes everything)
ibmcloud ce project delete --name openpages-mcp
```

## Additional Resources

- [IBM Code Engine Documentation](https://cloud.ibm.com/docs/codeengine)
- [Code Engine CLI Reference](https://cloud.ibm.com/docs/codeengine?topic=codeengine-cli)
- [Container Registry Documentation](https://cloud.ibm.com/docs/Registry)
- [OpenPages MCP Server Documentation](./README.md)

## Support

For issues specific to:
- **IBM Code Engine**: [IBM Cloud Support](https://cloud.ibm.com/unifiedsupport/supportcenter)
- **OpenPages MCP Server**: [GitHub Issues](https://github.com/Nayef-Abou-Tayoun/openpages-mcp/issues)