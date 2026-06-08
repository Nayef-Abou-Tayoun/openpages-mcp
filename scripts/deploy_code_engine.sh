#!/bin/bash
# IBM Code Engine Deployment Script for OpenPages MCP Server

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="${CODE_ENGINE_PROJECT:-openpages-mcp}"
APP_NAME="${CODE_ENGINE_APP:-openpages-mcp-server}"
IMAGE_NAME="${CODE_ENGINE_IMAGE:-us.icr.io/openpages-mcp/mcp-server:latest}"
REGION="${IBM_CLOUD_REGION:-us-south}"
RESOURCE_GROUP="${IBM_CLOUD_RESOURCE_GROUP:-Default}"

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}IBM Code Engine Deployment Script${NC}"
echo -e "${GREEN}OpenPages MCP Server${NC}"
echo -e "${GREEN}========================================${NC}"

# Check if IBM Cloud CLI is installed
if ! command -v ibmcloud &> /dev/null; then
    echo -e "${RED}Error: IBM Cloud CLI is not installed${NC}"
    echo "Install from: https://cloud.ibm.com/docs/cli"
    exit 1
fi

# Check if Code Engine plugin is installed
if ! ibmcloud plugin list | grep -q "code-engine"; then
    echo -e "${YELLOW}Installing Code Engine plugin...${NC}"
    ibmcloud plugin install code-engine -f
fi

# Login check
echo -e "${YELLOW}Checking IBM Cloud login status...${NC}"
if ! ibmcloud target &> /dev/null; then
    echo -e "${YELLOW}Please login to IBM Cloud:${NC}"
    ibmcloud login
fi

# Target region and resource group
echo -e "${YELLOW}Targeting region: $REGION, resource group: $RESOURCE_GROUP${NC}"
ibmcloud target -r "$REGION" -g "$RESOURCE_GROUP"

# Check if project exists, create if not
echo -e "${YELLOW}Checking Code Engine project...${NC}"
if ! ibmcloud ce project get --name "$PROJECT_NAME" &> /dev/null; then
    echo -e "${YELLOW}Creating Code Engine project: $PROJECT_NAME${NC}"
    ibmcloud ce project create --name "$PROJECT_NAME"
else
    echo -e "${GREEN}Project $PROJECT_NAME already exists${NC}"
fi

# Select the project
ibmcloud ce project select --name "$PROJECT_NAME"

# Prompt for OpenPages credentials if not set
if [ -z "$OPENPAGES_BASE_URL" ]; then
    echo -e "${YELLOW}Enter OpenPages Base URL (e.g., http://your-instance.com/openpages/):${NC}"
    read -r OPENPAGES_BASE_URL
fi

if [ -z "$OPENPAGES_USERNAME" ]; then
    echo -e "${YELLOW}Enter OpenPages Username:${NC}"
    read -r OPENPAGES_USERNAME
fi

if [ -z "$OPENPAGES_PASSWORD" ]; then
    echo -e "${YELLOW}Enter OpenPages Password:${NC}"
    read -rs OPENPAGES_PASSWORD
    echo
fi

# Create or update secret
echo -e "${YELLOW}Creating/updating OpenPages credentials secret...${NC}"
if ibmcloud ce secret get --name openpages-credentials &> /dev/null; then
    ibmcloud ce secret update --name openpages-credentials \
        --from-literal OPENPAGES_BASE_URL="$OPENPAGES_BASE_URL" \
        --from-literal OPENPAGES_USERNAME="$OPENPAGES_USERNAME" \
        --from-literal OPENPAGES_PASSWORD="$OPENPAGES_PASSWORD" \
        --from-literal OPENPAGES_AUTHENTICATION_TYPE="basic" \
        --from-literal SSL_VERIFY="false"
else
    ibmcloud ce secret create --name openpages-credentials \
        --from-literal OPENPAGES_BASE_URL="$OPENPAGES_BASE_URL" \
        --from-literal OPENPAGES_USERNAME="$OPENPAGES_USERNAME" \
        --from-literal OPENPAGES_PASSWORD="$OPENPAGES_PASSWORD" \
        --from-literal OPENPAGES_AUTHENTICATION_TYPE="basic" \
        --from-literal SSL_VERIFY="false"
fi

# Build and push image
echo -e "${YELLOW}Do you want to build a new image? (y/n)${NC}"
read -r BUILD_IMAGE

if [ "$BUILD_IMAGE" = "y" ] || [ "$BUILD_IMAGE" = "Y" ]; then
    echo -e "${YELLOW}Building Docker image locally...${NC}"
    docker build -t "$IMAGE_NAME" .
    
    echo -e "${YELLOW}Logging into IBM Cloud Container Registry...${NC}"
    ibmcloud cr login
    
    echo -e "${YELLOW}Pushing image to registry...${NC}"
    docker push "$IMAGE_NAME"
fi

# Deploy or update application
echo -e "${YELLOW}Deploying application...${NC}"
if ibmcloud ce application get --name "$APP_NAME" &> /dev/null; then
    echo -e "${YELLOW}Updating existing application...${NC}"
    ibmcloud ce application update --name "$APP_NAME" \
        --image "$IMAGE_NAME" \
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
else
    echo -e "${YELLOW}Creating new application...${NC}"
    ibmcloud ce application create --name "$APP_NAME" \
        --image "$IMAGE_NAME" \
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
fi

# Get application URL
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Deployment Complete!${NC}"
echo -e "${GREEN}========================================${NC}"

APP_URL=$(ibmcloud ce application get --name "$APP_NAME" --output json | grep -o '"url":"[^"]*"' | cut -d'"' -f4)
echo -e "${GREEN}Application URL: $APP_URL${NC}"

# Test the deployment
echo -e "${YELLOW}Testing health endpoint...${NC}"
if curl -s -f "$APP_URL/health" > /dev/null; then
    echo -e "${GREEN}✓ Health check passed!${NC}"
else
    echo -e "${RED}✗ Health check failed${NC}"
    echo -e "${YELLOW}Check logs with: ibmcloud ce application logs --name $APP_NAME${NC}"
fi

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}Useful Commands:${NC}"
echo -e "${GREEN}========================================${NC}"
echo "View logs:    ibmcloud ce application logs --name $APP_NAME --follow"
echo "Get status:   ibmcloud ce application get --name $APP_NAME"
echo "Update app:   ibmcloud ce application update --name $APP_NAME --image $IMAGE_NAME"
echo "Delete app:   ibmcloud ce application delete --name $APP_NAME"
echo -e "${GREEN}========================================${NC}"

# Made with Bob
