import zipfile
import shutil
from pathlib import Path
from tqdm import tqdm

from config_loader import get_config
from logger import get_logger
from docx_to_txt import DocxToTxtConverter

logger = get_logger(__name__)


def fix_filename_encoding(filename):
    """修复 Zip 文件名中文乱码"""
    try:
        return filename.encode('cp437').decode('gbk')
    except:
        try:
            return filename.encode('cp437').decode('utf-8', 'ignore')
        except:
            logger.warning(f"无法修复文件名编码: {filename}")
            return filename


def unzip_and_flatten(convert_to_txt=True):
    """
    解压并展平目录结构
    
    Args:
        convert_to_txt: 是否自动转换docx为txt（默认True）
    """
    # 从配置读取路径
    source_dir = Path(get_config('paths.laws_packages', './laws_packages'))
    target_dir = Path(get_config('paths.laws_raw_docs', './laws_raw_docs'))

    # 创建目标目录
    target_dir.mkdir(parents=True, exist_ok=True)

    # 获取所有zip文件
    zip_files = list(source_dir.glob('*.zip'))

    if not zip_files:
        logger.warning(f"在 {source_dir} 中未找到zip文件")
        return

    logger.info(f"📦 发现 {len(zip_files)} 个压缩包，开始解压...")

    success_count = 0
    file_count = 0
    docx_files = []  # 记录解压的docx文件

    for zip_file in tqdm(zip_files, desc="解压进度"):
        zip_path = source_dir / zip_file
        try:
            with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                for file_info in zip_ref.infolist():
                    # 排除文件夹和非 word 文件
                    if file_info.is_dir() or not file_info.filename.endswith(('.docx', '.doc')):
                        continue

                    # 修复乱码文件名
                    try:
                        original_name = file_info.filename
                        decoded_name = fix_filename_encoding(original_name)
                    except Exception as e:
                        logger.warning(f"文件名解码失败: {e}")
                        decoded_name = original_name

                    # 只取文件名，去掉路径（展平结构）
                    basename = Path(decoded_name).name
                    if not basename:
                        continue

                    target_path = target_dir / basename

                    # 解压并重命名
                    try:
                        with zip_ref.open(file_info) as source, open(target_path, "wb") as target:
                            shutil.copyfileobj(source, target)
                        file_count += 1
                        
                        # 记录docx文件用于后续转换
                        if target_path.suffix.lower() == '.docx':
                            docx_files.append(target_path)
                            
                    except Exception as e:
                        logger.error(f"解压文件失败 {basename}: {e}")

            success_count += 1
            logger.debug(f"成功解压: {zip_file.name}")

        except Exception as e:
            logger.error(f"❌ 解压失败 {zip_file.name}: {e}")

    logger.info(f"\n✅ 解压完成！文件已存放至: {target_dir}")
    logger.info(f"📊 成功处理压缩包: {success_count}/{len(zip_files)}")
    logger.info(f"📄 解压文件总数: {file_count}")
    
    # 自动转换docx为txt
    if convert_to_txt and docx_files:
        logger.info(f"\n📝 开始转换 {len(docx_files)} 个docx文件为txt...")
        converter = DocxToTxtConverter(input_dir=str(target_dir), output_dir=str(target_dir))
        
        convert_success = 0
        convert_fail = 0
        
        for docx_file in tqdm(docx_files, desc="转换进度"):
            txt_file = docx_file.with_suffix('.txt')
            if converter.convert_docx_to_txt(str(docx_file), str(txt_file)):
                convert_success += 1
            else:
                convert_fail += 1
        
        logger.info(f"✅ 转换完成 - 成功: {convert_success}, 失败: {convert_fail}")
    
    return success_count, file_count


if __name__ == "__main__":
    try:
        logger.info("=" * 50)
        logger.info("法律文档解压工具启动")
        logger.info("=" * 50)
        unzip_and_flatten()
    except KeyboardInterrupt:
        logger.info("用户中断程序")
    except Exception as e:
        logger.error(f"程序异常退出: {e}", exc_info=True)
