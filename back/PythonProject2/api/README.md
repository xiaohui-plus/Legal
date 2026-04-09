# 法律AI系统 FastAPI 后端

## 📁 目录结构

```
api/
├── __init__.py          # 包初始化
├── main.py              # FastAPI主应用入口
├── models.py            # SQLAlchemy数据库模型
├── schemas.py           # Pydantic请求/响应模型
├── database.py          # 数据库连接和会话管理
├── utils.py             # 工具函数（密码、JWT、响应格式化等）
└── README.md            # 本文档
```

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

创建 `.env` 文件：

```env
# 智谱AI API Key
ZHIPU_API_KEY=your_zhipu_api_key

# JWT密钥（生成随机密钥）
JWT_SECRET_KEY=your_secret_key_here

# 可选：通义千问API Key
DASHSCOPE_API_KEY=your_qwen_api_key
```

### 3. 初始化数据库

```bash
cd api
python database.py
```

### 4. 启动服务器

```bash
# 开发模式（自动重载）
python main.py

# 或使用uvicorn
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 5. 访问API文档

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## 📚 核心模块说明

### main.py - 主应用

- FastAPI应用初始化
- CORS配置（支持uniapp跨域）
- 全局异常处理
- 健康检查接口
- 路由注册（待实现）

### models.py - 数据库模型

定义了以下数据表：

- **User**: 用户表
- **Document**: 文书表
- **QAHistory**: 问答历史表
- **Feedback**: 用户反馈表
- **UploadedFile**: 上传文件表
- **APILog**: API调用日志表

### schemas.py - 数据验证模型

使用Pydantic定义请求/响应模型：

- **ResponseModel**: 统一响应格式
- **UserCreate/UserLogin/UserResponse**: 用户相关
- **LegalQuestionRequest/LegalAnswerResponse**: 法律问答
- **DocumentGenerateRequest/DocumentResponse**: 文书生成
- **FeedbackCreate/FeedbackResponse**: 用户反馈
- 等等...

### database.py - 数据库管理

- 数据库引擎创建
- 会话管理
- 依赖注入函数 `get_db()`
- 数据库初始化函数 `init_db()`

### utils.py - 工具函数

- **密码处理**: `hash_password()`, `verify_password()`
- **JWT Token**: `create_access_token()`, `decode_token()`
- **响应格式化**: `success_response()`, `error_response()`
- **文件处理**: `generate_unique_filename()`, `validate_file_extension()`
- **数据验证**: `validate_phone()`, `mask_sensitive_data()`

## 🔧 配置说明

所有配置都在 `config.yaml` 中定义：

```yaml
server:
  host: "0.0.0.0"
  port: 8000
  debug: false
  
  cors:
    enabled: true
    allow_origins: ["*"]  # 生产环境应指定具体域名
    
  jwt:
    secret_key: ${JWT_SECRET_KEY}
    algorithm: "HS256"
    access_token_expire_minutes: 1440  # 24小时
    
  upload:
    max_file_size: 10485760  # 10MB
    allowed_extensions: [".pdf", ".docx", ".jpg", ".png"]
```

## 📝 API响应格式

### 成功响应

```json
{
  "code": 200,
  "message": "success",
  "data": {
    "key": "value"
  }
}
```

### 错误响应

```json
{
  "code": 400,
  "message": "错误消息",
  "data": null,
  "error": "详细错误信息（仅调试模式）"
}
```

## 🔐 认证流程

1. **注册**: `POST /api/v1/auth/register`
2. **登录**: `POST /api/v1/auth/login` -> 返回 access_token
3. **使用Token**: 在请求头中添加 `Authorization: Bearer <token>`
4. **刷新Token**: `POST /api/v1/auth/refresh`

## 🛣️ 待实现的路由

### 法律问答 API
- `POST /api/v1/legal/ask` - 提交法律问题
- `GET /api/v1/legal/history` - 获取问答历史
- `POST /api/v1/legal/search` - 检索法条

### 文书生成 API
- `POST /api/v1/document/generate` - 生成文书
- `POST /api/v1/document/analyze` - 分析缺失字段
- `GET /api/v1/document/templates` - 获取模板列表

### 用户认证 API
- `POST /api/v1/auth/register` - 用户注册
- `POST /api/v1/auth/login` - 用户登录
- `POST /api/v1/auth/refresh` - 刷新Token

### 文件上传 API
- `POST /api/v1/upload/file` - 上传文件
- `GET /api/v1/upload/list` - 文件列表

### 反馈 API
- `POST /api/v1/feedback/submit` - 提交反馈
- `POST /api/v1/feedback/rating` - 答案评分

## 🧪 测试

```bash
# 运行所有测试
pytest

# 运行特定测试文件
pytest tests/test_api.py

# 查看覆盖率
pytest --cov=api tests/
```

## 📦 依赖说明

主要依赖包：

- **fastapi**: Web框架
- **uvicorn**: ASGI服务器
- **sqlalchemy**: ORM
- **pydantic**: 数据验证
- **python-jose**: JWT处理
- **passlib**: 密码加密
- **python-multipart**: 文件上传支持

## 🔍 调试技巧

### 查看SQL语句

在 `config.yaml` 中设置：

```yaml
server:
  debug: true
```

### 查看详细日志

```yaml
logging:
  level: "DEBUG"
```

### 使用Swagger UI测试

访问 http://localhost:8000/docs，可以直接在浏览器中测试所有API接口。

## 📖 相关文档

- [FastAPI官方文档](https://fastapi.tiangolo.com/)
- [SQLAlchemy文档](https://docs.sqlalchemy.org/)
- [Pydantic文档](https://docs.pydantic.dev/)
- [项目需求文档](../.kiro/specs/legal-ai-optimization/requirements.md)
- [任务列表](../.kiro/specs/legal-ai-optimization/tasks.md)

## 🤝 贡献指南

1. 创建新的路由文件（如 `routers/legal.py`）
2. 在 `main.py` 中注册路由
3. 编写对应的测试用例
4. 更新API文档

## 📞 联系方式

如有问题，请查看项目文档或联系开发团队。
