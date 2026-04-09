# 法律文书生成引擎

一个插件化、可扩展的法律文书生成系统。

## 特性

- ✅ **插件化架构**: 通过配置文件动态添加新文书类型，无需修改代码
- ✅ **字段验证**: 自动验证必填项、格式、范围等
- ✅ **交互式引导**: 自动识别缺失字段并生成问题
- ✅ **模板渲染**: 支持条件渲染、默认值等高级功能
- ✅ **法律效力检查**: 确保生成的文书符合法律要求（待实现）

## 架构

```
document_engine/
├── __init__.py          # 模块入口
├── registry.py          # 文书注册器（动态加载配置）
├── validator.py         # 字段验证器
├── interactive.py       # 交互式问答引擎
├── renderer.py          # 模板渲染引擎
├── engine.py            # 核心引擎（统一接口）
├── example.py           # 使用示例
└── README.md            # 本文档
```

## 快速开始

### 1. 安装依赖

```bash
pip install python-docx pyyaml
```

### 2. 创建文书配置

在 `document_configs/` 目录下创建 YAML 配置文件，例如 `rental-contract.yaml`:

```yaml
document_type: rental-contract
document_name: 租赁合同
version: 1.0.0
category: 合同类
description: 标准房屋租赁合同
template_file: rental_contract.docx

fields:
  landlord_name:
    label: 出租方姓名
    type: text
    required: true
    placeholder: 请输入出租方姓名
    example: 张三
  
  tenant_name:
    label: 承租方姓名
    type: text
    required: true
    placeholder: 请输入承租方姓名
    example: 李四
  
  property_address:
    label: 房屋地址
    type: address
    required: true
    description: 房屋的详细地址
    example: 北京市朝阳区XX路XX号XX室
  
  rent_amount:
    label: 月租金
    type: money
    required: true
    validation:
      min: 0
    example: 5000.00
  
  rent_period:
    label: 租赁期限（月）
    type: number
    required: true
    validation:
      min: 1
      max: 120
    example: 12

legal_validity:
  required_elements:
    - element: 当事人信息
      description: 必须包含出租方和承租方的完整信息
      fields: [landlord_name, tenant_name]
    - element: 租赁标的
      description: 必须明确房屋地址
      fields: [property_address]
    - element: 租金条款
      description: 必须明确租金金额和支付方式
      fields: [rent_amount]

workflow:
  steps:
    - step_id: parties
      title: 当事人信息
      description: 请提供出租方和承租方的基本信息
      fields: [landlord_name, tenant_name]
    
    - step_id: property
      title: 房屋信息
      description: 请提供房屋的详细信息
      fields: [property_address]
    
    - step_id: terms
      title: 租赁条款
      description: 请提供租金和租赁期限
      fields: [rent_amount, rent_period]
```

### 3. 创建Word模板

在 `templates/` 目录下创建 Word 模板文件 `rental_contract.docx`，使用占位符：

```
房屋租赁合同

出租方（甲方）：{{landlord_name}}
承租方（乙方）：{{tenant_name}}

一、租赁房屋
甲方将位于{{property_address}}的房屋出租给乙方使用。

二、租金
月租金为人民币{{rent_amount}}元，租赁期限为{{rent_period}}个月。

{{#if deposit_amount}}
三、押金
乙方需支付押金人民币{{deposit_amount}}元。
{{/if}}

甲方签字：____________  日期：____________
乙方签字：____________  日期：____________
```

### 4. 使用引擎

```python
from document_engine import DocumentEngine

# 初始化引擎
engine = DocumentEngine()

# 方式1：直接生成（提供所有数据）
data = {
    'landlord_name': '张三',
    'tenant_name': '李四',
    'property_address': '北京市朝阳区XX路XX号XX室',
    'rent_amount': '5000.00',
    'rent_period': 12
}

success, message, output_path = engine.generate_document(
    'rental-contract',
    data
)

if success:
    print(f"文书已生成: {output_path}")

# 方式2：交互式生成（逐步引导）
success, session_id, first_question = engine.start_interactive_session(
    'rental-contract'
)

# 回答问题
while first_question:
    print(first_question['question_text'])
    answer = input("请输入: ")
    
    success, error, next_question = engine.answer_question(
        session_id,
        first_question['field'],
        answer
    )
    
    if not success:
        print(f"错误: {error}")
        continue
    
    first_question = next_question

# 生成文书
success, message, output_path = engine.generate_from_session(session_id)
```

## API 文档

### DocumentEngine

核心引擎类，提供统一的文书生成接口。

#### 初始化

```python
engine = DocumentEngine(
    config_dir="document_configs",  # 配置文件目录
    template_dir="templates",        # 模板文件目录
    output_dir="outputs"             # 输出文件目录
)
```

#### 主要方法

##### list_document_types()
列出所有可用的文书类型。

```python
types = engine.list_document_types()
# 返回: [{'document_type': 'rental-contract', 'document_name': '租赁合同', ...}, ...]
```

##### get_document_info(document_type)
获取文书的详细信息。

```python
info = engine.get_document_info('rental-contract')
# 返回: {'document_type': ..., 'fields': {...}, ...}
```

##### generate_document(document_type, data, output_filename=None, validate=True)
生成文书。

```python
success, message, output_path = engine.generate_document(
    'rental-contract',
    {'landlord_name': '张三', ...}
)
```

##### start_interactive_session(document_type, initial_data=None)
开始交互式会话。

```python
success, session_id, first_question = engine.start_interactive_session(
    'rental-contract'
)
```

##### answer_question(session_id, field_name, value)
回答问题并获取下一个问题。

```python
success, error, next_question = engine.answer_question(
    session_id,
    'landlord_name',
    '张三'
)
```

##### get_session_progress(session_id)
获取会话进度。

```python
progress = engine.get_session_progress(session_id)
# 返回: {'completion_rate': 50.0, 'filled_fields': 3, 'total_fields': 6, ...}
```

##### validate_document_data(document_type, data)
验证文书数据。

```python
is_valid, errors = engine.validate_document_data('rental-contract', data)
```

##### preview_document(document_type, data)
预览文书内容（文本格式）。

```python
preview_text = engine.preview_document('rental-contract', data)
```

## 配置规范

详细的配置规范请参考 `document_config_schema.json`。

### 字段类型

- `text`: 文本
- `number`: 数字
- `date`: 日期（YYYY-MM-DD）
- `select`: 单选
- `multiline`: 多行文本
- `phone`: 手机号
- `id_card`: 身份证号
- `address`: 地址
- `money`: 金额

### 验证规则

- `pattern`: 正则表达式
- `min`: 最小值/最小长度
- `max`: 最大值/最大长度
- `options`: 选项列表（用于select类型）

### 模板占位符

- `{{field_name}}`: 简单替换
- `{{field_name|default:默认值}}`: 带默认值
- `{{#if field_name}}...{{/if}}`: 条件渲染（字段有值时显示）
- `{{#unless field_name}}...{{/unless}}`: 条件渲染（字段无值时显示）

## 扩展开发

### 添加新文书类型

1. 在 `document_configs/` 创建配置文件
2. 在 `templates/` 创建Word模板
3. 无需修改代码，引擎会自动加载

### 自定义验证规则

在 `validator.py` 中添加自定义验证函数：

```python
def validate_custom_rule(value, config):
    # 自定义验证逻辑
    return is_valid, error_message
```

### 自定义渲染逻辑

在 `renderer.py` 中扩展渲染功能。

## 注意事项

1. 配置文件必须符合 `document_config_schema.json` 规范
2. 模板文件必须是 .docx 格式
3. 占位符名称必须与配置中的字段名一致
4. 建议为每个文书类型编写测试用例

## 许可证

MIT License
