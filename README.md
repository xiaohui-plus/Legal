# 法律AI助手系统

<div align="center">

⚖️ **智能法律咨询与证据分析系统**

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

</div>

---

## 📖 项目概述

法律AI助手是一个基于RAG（检索增强生成）技术的智能法律咨询与证据分析系统。系统通过结合大语言模型与法律知识库，有效减少AI幻觉，提供准确、可靠的法律服务。

### 核心功能

- 🤖 **智能法律咨询** - 24小时在线AI法律问答服务
- 📊 **证据分析舱** - 证据上传、OCR识别、时序分析、效力评估
- 📄 **法律文书生成** - 智能生成各类法律文书，支持合规性检查
- 🔍 **文书智能审查** - 上传现有文书进行合规性检查和优化建议
- 📖 **法律条文查询** - 快速查询法律法规和相关条文
- 👤 **个人中心** - 用户信息管理、案件管理、历史记录

---

## 🛠️ 技术栈

### 前端
- 原生HTML/CSS/JavaScript
- ECharts（数据可视化）
- 响应式设计

### 后端
- Python FastAPI
- SQLAlchemy ORM
- MySQL/SQLite
- ChromaDB（向量数据库）

### AI技术
- 大语言模型（智谱AI、通义千问）
- 文本嵌入模型
- OCR识别（PaddleOCR）
- RAG（检索增强生成）

---

## 🚀 快速开始

### 环境要求

- Python 3.9+
- MySQL 5.7+ 或 SQLite
- 现代浏览器

### 安装步骤

1. **克隆项目**
```bash
git clone https://github.com/xiaohui-plus/Legal.git
cd Legal
```

2. **安装后端依赖**
```bash
cd back/PythonProject2
pip install -r requirements.txt
```

3. **配置环境**
- 复制 `config.yaml.template` 为 `config.yaml`
- 填写配置文件中的API密钥和数据库信息

4. **初始化数据库**
```bash
python api/database.py
```

5. **启动后端服务**
```bash
python api/main.py
```
服务将在 `http://localhost:8001` 启动。

6. **启动前端服务**
```bash
cd ../../front/src
python -m http.server 8080
```
前端将在 `http://localhost:8080` 访问。

---

## 📁 项目结构

```
Legal/
├── back/              # 后端代码
│   └── PythonProject2/
│       ├── api/        # FastAPI应用
│       ├── config/     # 配置文件
│       ├── scripts/    # 数据处理脚本
│       ├── templates/  # 文书模板
│       └── utils/      # 工具函数
├── front/             # 前端代码
│   └── src/
│       ├── components/ # 组件
│       ├── css/        # 样式
│       ├── js/         # JavaScript
│       └── pages/      # HTML页面
├── logs/              # 日志文件
├── README.md          # 项目说明
└── LICENSE            # 许可证
```

---

## ⚙️ 配置说明

### 配置文件

配置文件位于 `back/PythonProject2/config.yaml`，包含以下主要配置：

- **API配置**：AI服务的API密钥和基础URL
- **数据库配置**：MySQL连接信息和向量数据库路径
- **文件路径**：数据处理、文书模板和上传文件的路径
- **服务器配置**：FastAPI服务的主机、端口和CORS设置

### 环境变量

创建 `.env` 文件，设置以下环境变量：

```env
# 智谱AI API Key
ZHIPU_API_KEY=your_zhipu_api_key

# 通义千问API Key
DASHSCOPE_API_KEY=your_qwen_api_key

# 讯飞ASR配置
XFYUN_APPID=your_xfyun_appid
XFYUN_API_KEY=your_xfyun_api_key
XFYUN_API_SECRET=your_xfyun_api_secret

# JWT密钥
JWT_SECRET_KEY=your_secret_key_here
```

---

## 📚 数据处理

### 法律知识库构建

1. **准备法律DOCX文档**
2. **文件转换**：使用 `scripts/batch_convert_laws.py` 将DOCX转换为TXT
3. **文本处理**：使用 `scripts/2_process_laws.py` 解析法律结构
4. **向量化**：使用 `scripts/build_vector_db_from_laws.py` 构建向量数据库

---

## 🧪 测试

### 后端测试
```bash
cd back/PythonProject2
pytest
```

### 前端测试
```bash
cd front
npm test
```

---

## 🚢 部署

### 本地部署
- 按照快速开始步骤启动服务

### 生产部署
- 使用 Docker 和 docker-compose 部署
- 配置 Nginx 作为反向代理
- 设置 HTTPS

---

## 🤝 贡献指南

欢迎提交Issue和Pull Request！

### 开发流程
1. Fork本项目
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启Pull Request

---

## 📄 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

---

## 📞 联系方式

- 项目主页: [https://github.com/xiaohui-plus/Legal](https://github.com/xiaohui-plus/Legal)
- 问题反馈: [https://github.com/xiaohui-plus/Legal/issues](https://github.com/xiaohui-plus/Legal/issues)
- 邮箱: 2193180200@qq.com

---

<div align="center">

**⚖️ 法律AI助手 - 让法律服务更智能、更高效**

Made with ❤️ by Development Team

</div>