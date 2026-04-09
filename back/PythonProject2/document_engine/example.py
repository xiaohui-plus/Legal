"""
文书引擎使用示例
"""

from document_engine import DocumentEngine


def example_simple_generation():
    """示例1：简单的文书生成（直接提供所有数据）"""
    print("=== 示例1：简单文书生成 ===\n")
    
    # 初始化引擎
    engine = DocumentEngine()
    
    # 列出所有可用的文书类型
    document_types = engine.list_document_types()
    print("可用的文书类型：")
    for doc in document_types:
        print(f"  - {doc['document_name']} ({doc['document_type']})")
    print()
    
    # 假设我们要生成一个仲裁协议（如果配置存在）
    document_type = "arbitration-agreement"
    
    # 准备数据
    data = {
        'party_a_name': '张三',
        'party_a_id': '110101199001011234',
        'party_b_name': '李四',
        'party_b_id': '110101199002021234',
        'contract_subject': '房屋租赁合同纠纷',
        'arbitration_commission': '北京仲裁委员会',
        'date': '2024-01-15'
    }
    
    # 生成文书
    success, message, output_path = engine.generate_document(
        document_type,
        data
    )
    
    if success:
        print(f"✓ {message}")
        print(f"  文件路径: {output_path}")
    else:
        print(f"✗ {message}")
    print()


def example_interactive_generation():
    """示例2：交互式文书生成（逐步引导用户填写）"""
    print("=== 示例2：交互式文书生成 ===\n")
    
    engine = DocumentEngine()
    document_type = "arbitration-agreement"
    
    # 开始交互式会话
    success, session_id, first_question = engine.start_interactive_session(
        document_type
    )
    
    if not success:
        print(f"✗ 启动会话失败: {session_id}")
        return
    
    print(f"✓ 会话已启动: {session_id}\n")
    
    # 模拟用户回答问题
    answers = {
        'party_a_name': '张三',
        'party_a_id': '110101199001011234',
        'party_b_name': '李四',
        'party_b_id': '110101199002021234',
        'contract_subject': '房屋租赁合同纠纷',
        'arbitration_commission': '北京仲裁委员会',
        'date': '2024-01-15'
    }
    
    current_question = first_question
    
    while current_question:
        field_name = current_question['field']
        print(f"问题: {current_question['question_text']}")
        
        # 显示建议
        suggestions = engine.get_field_suggestions(document_type, field_name)
        if suggestions:
            print("提示:")
            for suggestion in suggestions:
                print(f"  - {suggestion}")
        
        # 获取答案
        answer = answers.get(field_name, '')
        print(f"回答: {answer}\n")
        
        # 提交答案
        success, error, next_question = engine.answer_question(
            session_id,
            field_name,
            answer
        )
        
        if not success:
            print(f"✗ 验证失败: {error}\n")
            break
        
        # 显示进度
        progress = engine.get_session_progress(session_id)
        if progress:
            print(f"进度: {progress['completion_rate']:.1f}% "
                  f"({progress['filled_fields']}/{progress['total_fields']} 字段已填写)\n")
        
        current_question = next_question
    
    # 生成文书
    print("所有字段已填写完成，正在生成文书...\n")
    success, message, output_path = engine.generate_from_session(session_id)
    
    if success:
        print(f"✓ {message}")
        print(f"  文件路径: {output_path}")
    else:
        print(f"✗ {message}")
    
    # 关闭会话
    engine.close_session(session_id)
    print()


def example_validation():
    """示例3：数据验证"""
    print("=== 示例3：数据验证 ===\n")
    
    engine = DocumentEngine()
    document_type = "arbitration-agreement"
    
    # 不完整的数据
    incomplete_data = {
        'party_a_name': '张三',
        # 缺少其他必填字段
    }
    
    # 验证数据
    is_valid, errors = engine.validate_document_data(document_type, incomplete_data)
    
    if not is_valid:
        print("✗ 数据验证失败:")
        for error in errors:
            print(f"  - {error}")
    
    # 获取缺失字段
    missing = engine.get_missing_fields(document_type, incomplete_data)
    print(f"\n缺失的必填字段: {', '.join(missing)}")
    print()


def example_preview():
    """示例4：预览文书"""
    print("=== 示例4：预览文书 ===\n")
    
    engine = DocumentEngine()
    document_type = "arbitration-agreement"
    
    data = {
        'party_a_name': '张三',
        'party_a_id': '110101199001011234',
        'party_b_name': '李四',
        'party_b_id': '110101199002021234',
        'contract_subject': '房屋租赁合同纠纷',
        'arbitration_commission': '北京仲裁委员会',
        'date': '2024-01-15'
    }
    
    # 预览文书
    preview_text = engine.preview_document(document_type, data)
    
    if preview_text:
        print("文书预览:")
        print("-" * 50)
        print(preview_text)
        print("-" * 50)
    else:
        print("✗ 无法生成预览")
    print()


if __name__ == "__main__":
    print("文书生成引擎使用示例\n")
    print("=" * 60)
    print()
    
    # 运行示例
    # example_simple_generation()
    # example_interactive_generation()
    # example_validation()
    # example_preview()
    
    print("提示: 取消注释上面的函数调用来运行示例")
    print("注意: 需要先创建相应的文书配置和模板文件")
