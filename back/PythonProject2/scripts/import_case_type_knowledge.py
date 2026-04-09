"""
导入案由知识库数据到数据库

使用方法:
    python scripts/import_case_type_knowledge.py
"""

import sys
import os
import json
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from data.case_type_knowledge_data import ALL_CASE_TYPES
from config_loader import get_all_config

def import_knowledge_data():
    """导入案由知识库数据"""
    
    # 加载配置
    config = get_all_config()
    db_config = config['database']['mysql']
    
    # 创建数据库连接
    db_url = f"mysql+pymysql://{db_config['user']}:{db_config['password']}@{db_config['host']}:{db_config['port']}/{db_config['database']}?charset=utf8mb4"
    engine = create_engine(db_url, echo=True)
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        print("开始导入案由知识库数据...")
        print(f"共有 {len(ALL_CASE_TYPES)} 个案由类型")
        
        imported_count = 0
        updated_count = 0
        
        for case_data in ALL_CASE_TYPES:
            case_type = case_data['case_type']
            
            # 检查是否已存在
            result = session.execute(
                text("SELECT id FROM case_type_knowledge WHERE case_type = :case_type"),
                {"case_type": case_type}
            )
            existing = result.fetchone()
            
            # 准备JSON数据
            legal_elements_json = json.dumps(case_data['legal_elements'], ensure_ascii=False)
            evidence_types_json = json.dumps(
                list(set([et for elem in case_data['legal_elements'] for et in elem['evidence_types']])),
                ensure_ascii=False
            )
            evidence_ranking_json = json.dumps(
                list(set([er for elem in case_data['legal_elements'] for er in elem['proof_strength_ranking']])),
                ensure_ascii=False
            )
            burden_of_proof_json = json.dumps(case_data['burden_of_proof'], ensure_ascii=False)
            legal_provisions_json = json.dumps(case_data['legal_provisions'], ensure_ascii=False)
            typical_cases_json = json.dumps(case_data['typical_cases'], ensure_ascii=False)
            
            if existing:
                # 更新现有记录
                session.execute(
                    text("""
                        UPDATE case_type_knowledge 
                        SET case_category = :case_category,
                            legal_elements = :legal_elements,
                            evidence_types = :evidence_types,
                            evidence_ranking = :evidence_ranking,
                            burden_of_proof = :burden_of_proof,
                            legal_provisions = :legal_provisions,
                            typical_cases = :typical_cases,
                            keywords = :keywords,
                            version = :version,
                            updated_at = :updated_at
                        WHERE case_type = :case_type
                    """),
                    {
                        "case_type": case_type,
                        "case_category": case_data['case_category'],
                        "legal_elements": legal_elements_json,
                        "evidence_types": evidence_types_json,
                        "evidence_ranking": evidence_ranking_json,
                        "burden_of_proof": burden_of_proof_json,
                        "legal_provisions": legal_provisions_json,
                        "typical_cases": typical_cases_json,
                        "keywords": case_data['keywords'],
                        "version": case_data['version'],
                        "updated_at": datetime.now()
                    }
                )
                updated_count += 1
                print(f"✓ 更新案由: {case_type}")
            else:
                # 插入新记录
                session.execute(
                    text("""
                        INSERT INTO case_type_knowledge 
                        (case_type, case_category, legal_elements, evidence_types, 
                         evidence_ranking, burden_of_proof, legal_provisions, 
                         typical_cases, keywords, version, created_at, updated_at)
                        VALUES 
                        (:case_type, :case_category, :legal_elements, :evidence_types,
                         :evidence_ranking, :burden_of_proof, :legal_provisions,
                         :typical_cases, :keywords, :version, :created_at, :updated_at)
                    """),
                    {
                        "case_type": case_type,
                        "case_category": case_data['case_category'],
                        "legal_elements": legal_elements_json,
                        "evidence_types": evidence_types_json,
                        "evidence_ranking": evidence_ranking_json,
                        "burden_of_proof": burden_of_proof_json,
                        "legal_provisions": legal_provisions_json,
                        "typical_cases": typical_cases_json,
                        "keywords": case_data['keywords'],
                        "version": case_data['version'],
                        "created_at": datetime.now(),
                        "updated_at": datetime.now()
                    }
                )
                imported_count += 1
                print(f"✓ 导入案由: {case_type}")
        
        # 提交事务
        session.commit()
        
        print("\n" + "="*60)
        print("导入完成!")
        print(f"新增: {imported_count} 个案由")
        print(f"更新: {updated_count} 个案由")
        print(f"总计: {imported_count + updated_count} 个案由")
        print("="*60)
        
        # 验证导入结果
        result = session.execute(text("SELECT COUNT(*) FROM case_type_knowledge"))
        total_count = result.fetchone()[0]
        print(f"\n数据库中共有 {total_count} 个案由类型")
        
        # 显示导入的案由列表
        result = session.execute(
            text("SELECT case_type, case_category, version FROM case_type_knowledge ORDER BY id")
        )
        print("\n已导入的案由列表:")
        print("-" * 60)
        for row in result:
            print(f"  {row[0]} ({row[1]}) - v{row[2]}")
        print("-" * 60)
        
    except Exception as e:
        session.rollback()
        print(f"\n❌ 导入失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        session.close()
    
    return True

if __name__ == "__main__":
    success = import_knowledge_data()
    sys.exit(0 if success else 1)
