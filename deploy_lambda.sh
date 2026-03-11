#!/bin/bash

if [ -z "$1" ]; then
    echo "Usage: $0 <directory_to_deploy> [function_name]"
    exit 1
fi

# Unset proxy to avoid SSL handshake issues with AWS CLI
unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY all_proxy ALL_PROXY

TARGET_DIR=$(realpath "$1")
BASENAME=$(basename "$TARGET_DIR")
FUNCTION_NAME=${2:-$BASENAME}

# Using /tmp or parent directory to store zip
ZIP_FILE="$(dirname "$TARGET_DIR")/${FUNCTION_NAME}.zip"

# Clean up previous zip file if exists
rm -f "$ZIP_FILE"

echo "Packing $TARGET_DIR to $ZIP_FILE..."

# Go to directory and create zip
cd "$TARGET_DIR" || { echo "Failed to enter directory $TARGET_DIR"; exit 1; }
zip -r9 "$ZIP_FILE" .

echo "Checking if AWS Lambda function $FUNCTION_NAME exists..."

# Check if function exists
if aws lambda get-function --function-name "$FUNCTION_NAME" --no-verify-ssl > /dev/null 2>&1; then
    echo "Function $FUNCTION_NAME exists. Updating function code..."
    aws lambda update-function-code \
        --function-name "$FUNCTION_NAME" \
        --zip-file "fileb://$ZIP_FILE" \
        --no-verify-ssl
else
    echo "Function $FUNCTION_NAME does not exist. Creating..."
    aws lambda create-function \
        --function-name "$FUNCTION_NAME" \
        --runtime python3.10 \
        --role arn:aws:iam::504710517055:role/service-role/myLambdaFunction-role-1gsy8x5b \
        --handler lambda.handler \
        --zip-file "fileb://$ZIP_FILE" \
        --timeout 30 \
        --memory-size 128 \
        --no-verify-ssl
fi

echo "Deployment complete for $FUNCTION_NAME."
