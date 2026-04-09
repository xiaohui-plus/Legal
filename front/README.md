# 法律AI助手 - 智能法律咨询与证据分析系统

<div align="center">

⚖️ **专业的AI法律助手系统**

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-1.0.0-green.svg)](package.json)

</div>

---

## 📖 项目简介

法律AI助手是一个基于人工智能的法律服务平台，提供智能法律咨询、证据分析、文书生成等功能，帮助用户更高效地处理法律事务。

### 核心功能

- 🤖 **智能法律咨询** - 24小时在线AI法律问答服务
- 📊 **证据分析舱** - 证据上传、OCR识别、时序分析、效力评估
- 📄 **法律文书生成** - 智能生成各类法律文书，支持合规性检查
- 🔍 **文书智能审查** - 上传现有文书进行合规性检查和优化建议
- 📖 **法律条文查询** - 快速查询法律法规和相关条文
- 👤 **个人中心** - 用户信息管理、案件管理、历史记录

---

## 🚀 快速开始

### 环境要求

- 现代浏览器（Chrome、Firefox、Edge等）
- 后端服务（Python 3.8+）
- 数据库（MySQL 5.7+ 或 PostgreSQL 12+）

### 前端启动

1. 克隆项目
```bash
git clone <repository-url>
cd legal-ai-assistant
```

2. 使用本地服务器运行
```bash
# 使用Python
python -m http.server 5500

# 或使用Node.js的http-server
npx http-server -p 5500
```

3. 访问应用
```
http://localhost:5500
```

### 后端启动

详细的后端开发说明请参考：
- [后端开发完整指南](docs/backend/后端开发完整指南.md)
- [后端开发说明](docs/backend/后端开发说明.md)

快速启动：
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8001 --reload
```

---

## 📊 数据处理流程

法律知识库的构建需要先处理法律DOCX文档，然后进行向量化存储。

### 1. 法律DOCX文档准备

**注意**：法律DOCX文件需要用户自行下载。您可以从以下渠道获取：
- 政府官方网站（如中国法律法规数据库）
- 法律出版社官网
- 专业法律数据库平台

### 2. 数据处理步骤

#### 步骤1：文件转换（DOCX → TXT）
```
法律DOCX文件
    ↓
使用 scripts/batch_convert_laws.py 脚本
    ↓
提取段落和表格内容
    ↓
生成标准化TXT文件
```

**执行命令**：
```bash
cd back/PythonProject2
python scripts/batch_convert_laws.py
```

#### 步骤2：文本清洗与结构解析
```
TXT文件
    ↓
使用 scripts/2_process_laws.py 脚本
    ↓
跳过目录部分
    ↓
识别法律结构（编、章、节、条）
    ↓
按法条为单位切片
```

**执行命令**：
```bash
python scripts/2_process_laws.py
```

#### 步骤3：向量化与向量数据库构建
```
处理后的切片数据
    ↓
使用 scripts/build_vector_db_from_laws.py 脚本
    ↓
生成JSONL格式文件
    ↓
使用嵌入模型生成向量
    ↓
存储到ChromaDB向量数据库
```

**执行命令**：
```bash
python scripts/build_vector_db_from_laws.py
```

### 3. 核心技术要点

- **文件处理**：使用python-docx库提取DOCX文件内容
- **结构解析**：使用正则表达式识别法条号和章节结构
- **切片策略**：按法条为单位切片，保留编、章、节等上下文信息
- **向量化**：使用文本嵌入模型生成向量，存储到ChromaDB
- **数据格式**：构建包含上下文的RAG专用文本格式

### 4. 配置说明

#### 4.1 配置文件位置

配置文件位于 `back/PythonProject2/config.yaml`，包含了系统的所有配置项。

#### 4.2 向量数据库路径配置

在 `config.yaml` 文件中设置：

```yaml
database:
  vector_db:
    path: "F:\Project\Legal\back\PythonProject2\legal_vector_db\legal_vector_db"
    collection_name: "legal_knowledge"
    qa_collection_name: "qa_history"
    embedding_dimension: 1024
```

**说明**：
- `path`：向量数据库的存储路径
- `collection_name`：法律知识集合名称
- `qa_collection_name`：问答历史集合名称
- `embedding_dimension`：嵌入向量维度（1024）

#### 4.3 AI API接口配置

在 `config.yaml` 文件中设置：

```yaml
api:
  # 智谱AI配置
  zhipu:
    api_key: "33a5b41172f7104b289668a2a2c4c161.b21O5gZ2BfB12mF6"  # 直接填写API密钥
    base_url: "https://open.bigmodel.cn/api/paas/v4/"
    models:
      chat: "glm-4"
      embedding: "embedding-2"
    
  # 阿里云通义千问配置
  qwen:
    api_key: "sk-c73a0c2f347942068811b887161b60cb"
    base_url: "https://dashscope.aliyuncs.com/api/v1"
    model: "qwen-plus"
    
  # 讯飞ASR语音转写配置
  xfyun_asr:
    appid: ${XFYUN_APPID}
    api_key: ${XFYUN_API_KEY}
    api_secret: ${XFYUN_API_SECRET}
    
  # 得理AI配置
  delilegal:
    appid: "QthdBErlyaYvyXul"
    secret: "EC5D455E6BD348CE8E18BE05926D2EBE"
```

**说明**：
- `api_key`：各AI服务的API密钥
- `base_url`：API服务的基础URL
- `models`：使用的模型名称

#### 4.4 数据库配置

在 `config.yaml` 文件中设置：

```yaml
database:
  # 数据库类型：sqlite 或 mysql
  type: "mysql"  # 已启用MySQL
  
  # MySQL配置
  mysql:
    host: localhost
    port: 3306
    user: root
    password: "YOUR_MYSQL_PASSWORD"  # 请填写您的MySQL密码
    database: legal_ai_db
    charset: "utf8mb4"
```

**说明**：
- `type`：数据库类型（mysql或sqlite）
- `mysql`：MySQL数据库连接信息
- `user_db`：用户数据库（SQLite备用）
- `document_db`：文书数据库（SQLite备用）

#### 4.5 路径配置

在 `config.yaml` 文件中设置：

```yaml
paths:
  # 数据处理路径
  laws_packages: "./laws_packages"  # 下载的zip包
  laws_raw_docs: "./laws_raw_docs"  # 解压后的文档
  laws_knowledge_base: "./laws_knowledge_base.jsonl"  # 处理后的数据
  
  # 文书相关路径
  templates: "./templates"  # Word模板目录
  document_configs: "./document_configs"  # 文书配置目录
  outputs: "./outputs"  # 生成的文书输出目录
  
  # 上传文件路径
  uploads: "./uploads"  # 用户上传文件
  
  # 日志路径
  logs: "./logs"
```

**说明**：
- `laws_packages`：法律文档包下载路径
- `laws_raw_docs`：解压后的原始文档路径
- `laws_knowledge_base`：处理后的知识库文件
- `templates`：文书模板目录
- `uploads`：用户上传文件目录

### 5. 配置文件修改步骤

1. **打开配置文件**：
   ```bash
   cd back/PythonProject2
   # 编辑 config.yaml 文件
   ```

2. **修改向量数据库路径**：
   - 找到 `database.vector_db.path` 配置项
   - 修改为适合您系统的路径

3. **更新AI API密钥**：
   - 找到对应AI服务的配置部分
   - 替换为您自己的API密钥

4. **配置数据库信息**：
   - 找到 `database.mysql` 配置部分
   - 根据您的MySQL配置进行修改

5. **调整路径配置**：
   - 根据您的系统路径结构修改 `paths` 部分

6. **保存配置文件**：
   - 保存修改后的配置文件
   - 重启服务使配置生效

---

## 📁 项目结构

```
legal-ai-assistant/
├── index.html                          # 入口页面
├── jessica45-lady-justice-2388500_1920.jpg  # 登录背景图
├── package.json                        # 项目配置
├── README.md                           # 项目说明（本文件）
├── QUICK_START.md                      # 快速启动指南
├── PROJECT_STRUCTURE.md                # 详细项目结构说明
│
├── src/                                # 源代码目录
│   ├── pages/                          # HTML页面
│   │   ├── professional.html           # 主界面
│   │   ├── user-center.html            # 个人中心
│   │   ├── evidence-analysis.html      # 证据分析舱
│   │   ├── evidence-chain.html         # 证据链管理
│   │   ├── evidence-effectiveness.html # 证据效力分析
│   │   ├── document-generator.html     # 文书生成器
│   │   ├── document-review.html        # 文书审查
│   │   └── temp.html                   # 设计参考模板
│   │
│   ├── js/                             # JavaScript文件
│   │   ├── config.js                   # 全局配置
│   │   ├── api-client.js               # API客户端
│   │   ├── api-services.js             # API服务
│   │   ├── index.js                    # 主入口脚本
│   │   ├── user-center.js              # 个人中心主逻辑
│   │   ├── user-center-modules.js      # 个人中心模块
│   │   ├── personal-center-api.js      # 个人中心API
│   │   ├── document-functions.js       # 文书功能
│   │   ├── evidence-chain.js           # 证据链功能
│   │   ├── evidence-effectiveness.js   # 证据效力分析
│   │   └── ui-components.js            # UI组件
│   │
│   └── css/                            # 样式文件
│       ├── global-styles.css           # 全局样式
│       ├── evidence-chain.css          # 证据链样式
│       └── evidence-effectiveness.css  # 证据效力分析样式
│
└── docs/                               # 文档目录
    ├── 项目状态和计划.md                # 当前状态和下一步计划
    │
    ├── api/                            # API文档
    │   ├── API_接口文档_详细版.md
    │   ├── API快速参考.md
    │   ├── 个人中心API对接文档.md
    │   ├── 文书生成API文档.md
    │   ├── 文书模板字段清单.md
    │   ├── 证据效力分析API文档.md
    │   └── 头像上传功能_后端需求文档.md
    │
    ├── backend/                        # 后端文档
    │   ├── 后端开发完整指南.md
    │   └── 后端开发说明.md
    │
    ├── backend-reference/              # 后端参考文档
    │   ├── 后端开发说明_完整版.md
    │   ├── 前端对接快速参考.md
    │   ├── ASR与图片分析使用指南.md
    │   ├── 证据链前端开发指南.md
    │   └── 📚_前端对接文档清单.md
    │
    ├── features/                       # 功能说明
    │   └── 证据效力分析使用说明.md
    │
    └── guides/                         # 开发指南
        ├── 快速集成指南.md
        ├── 前端对接快速参考.md
        ├── 前端对接文档_ASR与图片分析.md
        ├── 前端开发_快速参考卡.md
        ├── 证据管理_前端集成指南.md
        ├── 证据管理_后端API接口文档.md
        ├── 证据链闭环管理_前端对接新API.md
        ├── 证据链闭环管理_前端开发指南.md
        └── 证据链闭环管理_后端API文档.md
```

---

## 🎨 设计特点

### 深蓝色主题
- 统一的深蓝色系配色方案 (#1a365d, #1e3a8a, #1e40af, #2563eb, #2b6cb0)
- 专业的法律主题风格
- 登录界面使用正义女神背景图，营造沉浸式体验

### 现代化UI
- 响应式设计，支持多种设备
- 流畅的动画效果
- 直观的用户交互
- 卡片式布局，信息层次清晰

### 功能完整
- 完整的用户认证系统
- 证据管理全流程支持
- 智能文书生成和审查
- 可视化数据展示（ECharts）

---

## 📚 文档导航

### 新手入门
1. [快速启动指南](QUICK_START.md) - 5分钟快速上手
2. [项目结构说明](PROJECT_STRUCTURE.md) - 了解项目组织

### 开发文档
- **前端开发**
  - [前端开发快速参考](docs/guides/前端开发_快速参考卡.md)
  - [前端对接快速参考](docs/guides/前端对接快速参考.md)
  - [快速集成指南](docs/guides/快速集成指南.md)

- **后端开发**
  - [后端开发完整指南](docs/backend/后端开发完整指南.md)
  - [后端开发说明](docs/backend/后端开发说明.md)

- **API文档**
  - [API接口文档详细版](docs/api/API_接口文档_详细版.md)
  - [API快速参考](docs/api/API快速参考.md)
  - [个人中心API对接文档](docs/api/个人中心API对接文档.md)

### 功能说明
- [证据效力分析使用说明](docs/features/证据效力分析使用说明.md)
- [证据管理前端集成指南](docs/guides/证据管理_前端集成指南.md)
- [证据链闭环管理开发指南](docs/guides/证据链闭环管理_前端开发指南.md)

---

## 🔧 配置说明

### API配置
编辑 `src/js/config.js` 修改后端API地址：
```javascript
const API_BASE_URL = 'http://localhost:8001';
const DEV_MODE = false; // 开发模式开关
```

### 功能开关
- `DEV_MODE = true`: 使用Mock数据，无需后端
- `DEV_MODE = false`: 连接真实后端API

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

## 📝 更新日志

### v1.0.0 (2026-03-05)
- ✅ 完成核心功能开发
- ✅ 统一深蓝色主题设计
- ✅ 优化登录界面（全屏背景）
- ✅ 重构证据分析风险评估界面
- ✅ 整理项目文档结构

---

## 📄 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

---

## 📞 联系方式

- 项目主页: [GitHub Repository]
- 问题反馈: [Issues]
- 邮箱: [your-email@example.com]

---

<div align="center">

**⚖️ 法律AI助手 - 让法律服务更智能、更高效**

Made with ❤️ by Development Team

</div>
