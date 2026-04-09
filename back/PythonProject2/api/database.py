"""
数据库连接和会话管理（支持SQLite和MySQL）
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session, declarative_base
from sqlalchemy.pool import QueuePool
from pathlib import Path
import sys

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from config_loader import get_config
from logger import get_logger

logger = get_logger(__name__)

# 创建声明式基类
Base = declarative_base()


def get_database_url():
    """
    根据配置获取数据库连接URL
    
    Returns:
        数据库连接字符串
    """
    db_type = get_config('database.type', 'sqlite')
    
    if db_type == 'mysql':
        # MySQL连接配置
        host = get_config('database.mysql.host', 'localhost')
        port = get_config('database.mysql.port', 3306)
        user = get_config('database.mysql.user', 'root')
        password = get_config('database.mysql.password', '')
        database = get_config('database.mysql.database', 'legal_ai_db')
        charset = get_config('database.mysql.charset', 'utf8mb4')
        
        # 构建MySQL连接URL（使用pymysql驱动）
        url = f"mysql+pymysql://{user}:{password}@{host}:{port}/{database}?charset={charset}"
        
        logger.info(f"使用MySQL数据库: {host}:{port}/{database}")
        return url
        
    else:
        # SQLite连接配置（默认）
        db_path = get_config('database.user_db.path', './data/users.db')
        url = f"sqlite:///{db_path}"
        
        logger.info(f"使用SQLite数据库: {db_path}")
        return url


def create_database_engine():
    """
    创建数据库引擎
    
    Returns:
        SQLAlchemy Engine对象
    """
    database_url = get_database_url()
    db_type = get_config('database.type', 'sqlite')
    
    if db_type == 'mysql':
        # MySQL引擎配置
        engine = create_engine(
            database_url,
            poolclass=QueuePool,
            pool_size=get_config('database.mysql.pool_size', 5),
            max_overflow=get_config('database.mysql.max_overflow', 10),
            pool_recycle=get_config('database.mysql.pool_recycle', 3600),
            pool_pre_ping=get_config('database.mysql.pool_pre_ping', True),
            echo=get_config('server.debug', False)
        )
    else:
        # SQLite引擎配置
        engine = create_engine(
            database_url,
            connect_args={"check_same_thread": False},
            echo=get_config('server.debug', False)
        )
    
    return engine


# 创建数据库引擎
engine = create_database_engine()

# 创建会话工厂
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """初始化数据库（创建所有表）"""
    try:
        db_type = get_config('database.type', 'sqlite')
        
        if db_type == 'sqlite':
            # 确保SQLite数据目录存在
            db_path = Path(get_config('database.user_db.path', './data/users.db'))
            db_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 创建所有表
        Base.metadata.create_all(bind=engine)
        logger.info("✅ 数据库表创建成功")
        
        # 显示创建的表
        tables = Base.metadata.tables.keys()
        logger.info(f"已创建的表: {', '.join(tables)}")
        
    except Exception as e:
        logger.error(f"❌ 数据库初始化失败: {e}", exc_info=True)
        raise


def get_db():
    """
    获取数据库会话（依赖注入）
    
    使用方法：
        @app.get("/users")
        def get_users(db: Session = Depends(get_db)):
            return db.query(User).all()
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def close_db():
    """关闭数据库连接"""
    engine.dispose()
    logger.info("数据库连接已关闭")


def test_connection():
    """测试数据库连接"""
    try:
        from sqlalchemy import text
        db = SessionLocal()
        # 执行简单查询测试连接
        db.execute(text("SELECT 1"))
        db.close()
        logger.info("✅ 数据库连接测试成功")
        return True
    except Exception as e:
        logger.error(f"❌ 数据库连接测试失败: {e}")
        return False


if __name__ == "__main__":
    # 测试数据库初始化
    print("🔧 测试数据库连接...")
    
    try:
        # 测试连接
        if test_connection():
            print("✅ 数据库连接成功")
        else:
            print("❌ 数据库连接失败")
            exit(1)
        
        # 初始化数据库
        print("\n🔧 初始化数据库表...")
        init_db()
        print("✅ 数据库初始化成功")
        
        # 测试会话
        print("\n🔧 测试数据库会话...")
        db = SessionLocal()
        print(f"✅ 数据库会话创建成功: {db}")
        db.close()
        
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
