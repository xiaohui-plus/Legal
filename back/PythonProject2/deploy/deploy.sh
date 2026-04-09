#!/bin/bash

# 法律AI系统 - 一键部署脚本
# 适用于Linux服务器

set -e  # 遇到错误立即退出

echo "=========================================="
echo "🚀 法律AI系统 - Docker部署脚本"
echo "=========================================="
echo ""

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 检查Docker是否安装
if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ Docker未安装，请先安装Docker${NC}"
    echo "安装命令: curl -fsSL https://get.docker.com -o get-docker.sh && sudo sh get-docker.sh"
    exit 1
fi

# 检查Docker Compose是否安装
if ! docker compose version &> /dev/null; then
    echo -e "${RED}❌ Docker Compose未安装${NC}"
    exit 1
fi

echo -e "${GREEN}✅ Docker环境检查通过${NC}"
echo ""

# 检查.env文件
if [ ! -f .env ]; then
    echo -e "${YELLOW}⚠️  未找到.env文件，从模板创建...${NC}"
    if [ -f .env.production ]; then
        cp .env.production .env
        echo -e "${YELLOW}📝 请编辑 .env 文件，填入真实的API密钥${NC}"
        echo -e "${YELLOW}   必填项: ZHIPU_API_KEY, JWT_SECRET_KEY${NC}"
        echo ""
        read -p "是否现在编辑.env文件? (y/n) " -n 1 -r
        echo
        if [[ $REPLY =~ ^[Yy]$ ]]; then
            ${EDITOR:-nano} .env
        else
            echo -e "${RED}❌ 请先配置.env文件后再运行此脚本${NC}"
            exit 1
        fi
    else
        echo -e "${RED}❌ 未找到.env.production模板文件${NC}"
        exit 1
    fi
fi

# 验证必填环境变量
source .env
if [ -z "$ZHIPU_API_KEY" ] || [ "$ZHIPU_API_KEY" = "your_zhipu_api_key_here" ]; then
    echo -e "${RED}❌ ZHIPU_API_KEY未配置，请编辑.env文件${NC}"
    exit 1
fi

if [ -z "$JWT_SECRET_KEY" ] || [ "$JWT_SECRET_KEY" = "your_jwt_secret_key_here" ]; then
    echo -e "${RED}❌ JWT_SECRET_KEY未配置，请编辑.env文件${NC}"
    echo "生成命令: python3 -c \"import secrets; print(secrets.token_urlsafe(32))\""
    exit 1
fi

echo -e "${GREEN}✅ 环境变量配置检查通过${NC}"
echo ""

# 创建必要的目录
echo "📁 创建必要的目录..."
mkdir -p data logs uploads outputs cache legal_vector_db scripts/sql
echo -e "${GREEN}✅ 目录创建完成${NC}"
echo ""

# 询问是否备份现有数据
if docker ps -a | grep -q legal-ai-mysql; then
    echo -e "${YELLOW}⚠️  检测到现有MySQL容器${NC}"
    read -p "是否备份现有数据? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "💾 备份数据库..."
        mkdir -p backups
        BACKUP_FILE="backups/backup_$(date +%Y%m%d_%H%M%S).sql"
        docker exec legal-ai-mysql mysqldump -u root -p${MYSQL_PASSWORD:-123456} legal_ai_db > $BACKUP_FILE 2>/dev/null || true
        if [ -f $BACKUP_FILE ]; then
            echo -e "${GREEN}✅ 数据库已备份到: $BACKUP_FILE${NC}"
        fi
    fi
fi

# 停止现有服务
if docker compose ps | grep -q "Up"; then
    echo "⏸️  停止现有服务..."
    docker compose down
    echo -e "${GREEN}✅ 服务已停止${NC}"
fi
echo ""

# 构建镜像
echo "🔨 构建Docker镜像..."
docker compose build
echo -e "${GREEN}✅ 镜像构建完成${NC}"
echo ""

# 启动服务
echo "▶️  启动服务..."
docker compose up -d
echo -e "${GREEN}✅ 服务已启动${NC}"
echo ""

# 等待服务就绪
echo "⏳ 等待服务启动（最多60秒）..."
for i in {1..60}; do
    if curl -s http://localhost:8001/health > /dev/null 2>&1; then
        echo -e "${GREEN}✅ 服务已就绪！${NC}"
        break
    fi
    echo -n "."
    sleep 1
    if [ $i -eq 60 ]; then
        echo ""
        echo -e "${RED}❌ 服务启动超时，请检查日志${NC}"
        echo "查看日志: docker compose logs -f"
        exit 1
    fi
done
echo ""

# 显示服务状态
echo "=========================================="
echo "📊 服务状态"
echo "=========================================="
docker compose ps
echo ""

# 健康检查
echo "=========================================="
echo "🏥 健康检查"
echo "=========================================="
HEALTH_STATUS=$(curl -s http://localhost:8001/health | grep -o '"status":"[^"]*"' | cut -d'"' -f4)
if [ "$HEALTH_STATUS" = "healthy" ]; then
    echo -e "${GREEN}✅ 健康检查通过${NC}"
else
    echo -e "${YELLOW}⚠️  健康检查状态: $HEALTH_STATUS${NC}"
fi
echo ""

# 显示访问信息
echo "=========================================="
echo "🎉 部署完成！"
echo "=========================================="
echo ""
echo "📍 访问地址:"
echo "   - API服务: http://localhost:8001"
echo "   - API文档: http://localhost:8001/docs"
echo "   - ReDoc文档: http://localhost:8001/redoc"
echo "   - 健康检查: http://localhost:8001/health"
echo ""
echo "📊 管理命令:"
echo "   - 查看日志: docker compose logs -f"
echo "   - 查看状态: docker compose ps"
echo "   - 重启服务: docker compose restart"
echo "   - 停止服务: docker compose down"
echo ""
echo "📚 文档:"
echo "   - 部署指南: docs/deployment/Docker部署指南.md"
echo "   - API文档: docs/frontend/"
echo ""
echo -e "${GREEN}✅ 部署成功！${NC}"
