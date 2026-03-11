#!/bin/bash

# 开启严格模式：任何命令失败即退出
set -e

# 检查参数
if [ "$#" -ne 2 ]; then
    echo "Usage: $0 <directory_to_zip> <function_name>"
    echo "Example: $0 ./my_lambda_code my_lambda_function_name"
    exit 1
fi

# 使用绝对路径处理输入
TARGET_DIR=$(realpath "$1")
FUNCTION_NAME=$2

# 将 ZIP 文件放在 /tmp 下，确保拥有写权限且不污染项目目录
ZIP_FILE_PATH="/tmp/${FUNCTION_NAME}_$(date +%s).zip"

# 检查目标目录是否存在
if [ ! -d "$TARGET_DIR" ]; then
    echo "Error: Directory '$TARGET_DIR' does not exist."
    exit 1
fi

echo "========================================"
echo " 📦 Packaging code from: $TARGET_DIR"
echo " 📂 Temporary zip file: $ZIP_FILE_PATH"
echo " 🚀 Lambda function:    $FUNCTION_NAME"
echo "========================================"

# 进入目录并打包
# 使用子 shell (cd ...) 避免影响当前脚本的工作目录
(
    cd "$TARGET_DIR"
    echo "Compressing files..."
    zip -r9 "$ZIP_FILE_PATH" . > /dev/null
)

# 确保 ZIP 文件确实生成了
if [ ! -f "$ZIP_FILE_PATH" ]; then
    echo "❌ Error: Failed to create zip file."
    exit 1
fi

# 清除代理环境变量（防止企业环境下 AWS CLI 连不上）
export http_proxy="" https_proxy="" HTTP_PROXY="" HTTPS_PROXY="" all_proxy="" ALL_PROXY=""

echo "Checking Lambda function status..."

# 检查函数是否存在
# 这里暂时关闭 set -e 以便手动处理错误码
set +e
GET_OUTPUT=$(aws lambda get-function --function-name "$FUNCTION_NAME" 2>&1)
GET_EXIT_CODE=$?
set -e

if [ $GET_EXIT_CODE -eq 0 ]; then
    echo "✅ Status: Function EXISTS. Updating code..."
    
    aws lambda update-function-code \
        --function-name "$FUNCTION_NAME" \
        --zip-file "fileb://${ZIP_FILE_PATH}" \
        --no-cli-pager | grep -E "FunctionName|LastModified|State"

elif echo "$GET_OUTPUT" | grep -q 'ResourceNotFoundException'; then
    echo "ℹ️ Status: Function DOES NOT EXIST. Creating..."
    
    # 注意：如果角色是刚创建的，可能需要几秒钟同步，这里直接尝试创建
    aws lambda create-function \
        --function-name "$FUNCTION_NAME" \
        --runtime python3.10 \
        --role arn:aws:iam::504710517055:role/service-role/myLambdaFunction-role-1gsy8x5b \
        --handler lambda.handler \
        --zip-file "fileb://${ZIP_FILE_PATH}" \
        --timeout 30 \
        --memory-size 128 \
        --no-cli-pager | grep -E "FunctionName|LastModified|State"
else
    echo "❌ Error: AWS CLI check failed!"
    echo "$GET_OUTPUT"
    rm -f "$ZIP_FILE_PATH"
    exit 1
fi

# 清理临时文件
rm -f "$ZIP_FILE_PATH"

echo "========================================"
echo " 🎉 Deployment Successfully Finished!"
echo "========================================"