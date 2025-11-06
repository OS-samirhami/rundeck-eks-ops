#!/bin/bash

set -e  # Exit on any error

# Load creds from Step 1
source "${RD_JOB_TEMP_DIR:-/var/lib/rundeck}/aws_creds.sh"

# Configuration
CLUSTER_NAME="@option.CLUSTER_NAME@"
CLUSTER_REGION="@option.REGION@"
PRINCIPAL_ARN="arn:aws:iam::@option.AWS_ACCOUNT@:role/@option.AWS_ROLE@"

echo "Starting EKS cluster access entry configuration..."

# 1. First, verify the cluster exists
echo "Checking if cluster $CLUSTER_NAME exists in region $CLUSTER_REGION"
if ! aws eks describe-cluster --name "$CLUSTER_NAME" --region "$CLUSTER_REGION" &>/dev/null; then
    echo "ERROR: Cluster $CLUSTER_NAME not found in region $CLUSTER_REGION"
    exit 1
fi

# 2. Get current access config
echo "Current access configuration:"
CURRENT_AUTH_MODE=$(aws eks describe-cluster \
    --name "$CLUSTER_NAME" \
    --region "$CLUSTER_REGION" \
    --query "cluster.accessConfig.authenticationMode" \
    --output text)

echo "Current authentication mode: $CURRENT_AUTH_MODE of the cluster: $CLUSTER_NAME"

# 3. Check if authentication mode supports access entries
if [[ "$CURRENT_AUTH_MODE" == "CONFIG_MAP" ]]; then
    echo "Updating cluster authentication mode to API_AND_CONFIG_MAP to support access entries..."
    aws eks update-cluster-config \
        --name "$CLUSTER_NAME" \
        --region "$CLUSTER_REGION" \
        --access-config authenticationMode=API_AND_CONFIG_MAP
    
    echo "Waiting for cluster update to complete..."
    aws eks wait cluster-active --name "$CLUSTER_NAME" --region "$CLUSTER_REGION"
    echo "Cluster authentication mode updated successfully"
fi

    
# 4. Check existing access entries
echo "Checking existing access entries for cluster $CLUSTER_NAME..."
echo ""

# Check if our specific entry already exists
if aws eks describe-access-entry \
    --cluster-name "$CLUSTER_NAME" \
    --region "$CLUSTER_REGION" \
    --principal-arn "$PRINCIPAL_ARN" &>/dev/null; then
    
    echo "✓ Access entry already exists for $PRINCIPAL_ARN"
    echo "Skipping creation - no changes needed"
    
else
    # Entry doesn't exist, create it
    echo "Access entry does not exist. Creating access entry for $PRINCIPAL_ARN..."
    
    OUTPUT=$(aws eks create-access-entry \
        --cluster-name "$CLUSTER_NAME" \
        --region "$CLUSTER_REGION" \
        --principal-arn "$PRINCIPAL_ARN" \
        --type STANDARD \
        --username rundeck \
        --kubernetes-groups dev:readonly 2>&1)
    
    EXIT_CODE=$?
    
    if [ $EXIT_CODE -eq 0 ]; then
        echo "✓ Access entry created successfully for $PRINCIPAL_ARN"
    else
        echo "ERROR: Failed to create access entry (exit code: $EXIT_CODE)"
        echo "$OUTPUT"
        exit 1
    fi
fi

# 5. List and verify all access entries
echo ""
echo "Verifying access entries for cluster $CLUSTER_NAME..."
echo "----------------------------------------"

ACCESS_ENTRIES=$(aws eks list-access-entries \
    --cluster-name "$CLUSTER_NAME" \
    --region "$CLUSTER_REGION" \
    --output text 2>&1)

if [ $? -eq 0 ]; then
    echo "Current access entries:"
    echo "$ACCESS_ENTRIES"
    echo ""
    
    # Get details of our access entry
    echo "Access entry details for $PRINCIPAL_ARN:"
    aws eks describe-access-entry \
        --cluster-name "$CLUSTER_NAME" \
        --region "$CLUSTER_REGION" \
        --principal-arn "$PRINCIPAL_ARN" \
        --query '{PrincipalArn: accessEntry.principalArn, KubernetesGroups: accessEntry.kubernetesGroups, Type: accessEntry.type, Username: accessEntry.username}' \
        --output table
else
    echo "⚠ Warning: Could not list access entries"
fi

echo ""
echo "EKS access entry configuration completed successfully!"