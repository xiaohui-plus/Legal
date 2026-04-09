#!/bin/bash
# 在8001端口启动法律AI服务器
# 使用方法: chmod +x start_server_8001.sh && ./start_server_8001.sh

echo "========================================"
echo "法律AI服务器启动脚本"
echo "========================================"
echo ""

# 设置环境变量
export SERVER_PORT=8001
export PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK=True

echo "[1/3] 检查Python环境..."
if ! command -v python &> /dev/null; then
    echo "错误: 未找到Python，请先安装Python"
    exit 1
fi
python --version

echo ""
echo "[2/3] 检查配置文件..."
if [ ! -f "config.yaml" ]; then
    echo "错误: 未找到config.yaml配置文件"
    exit 1
fi

if [ ! -f ".env" ]; then
    echo "警告: 未找到.env文件，请确保环境变量已正确配置"
fi

echo ""
echo "[3/3] 启动服务器..."
echo "服务地址: http://localhost:8001"
echo "API文档: http://localhost:8001/docs"
echo "健康检查: http://localhost:8001/health"
echo ""
echo "按 Ctrl+C 停止服务器"
echo "========================================"
echo ""

# 启动服务器
python api/main.py
