"""
配置管理命令行工具
"""

import argparse
import sys
from pathlib import Path
from config_validator import ConfigValidator
from config_generator import ConfigGenerator


def validate_command(args):
    """验证配置文件"""
    validator = ConfigValidator()
    
    if args.file:
        # 验证单个文件
        report = validator.generate_validation_report(args.file)
        print(report)
    elif args.dir:
        # 验证目录下所有配置
        config_dir = Path(args.dir)
        if not config_dir.exists():
            print(f"错误: 目录不存在: {args.dir}")
            return
        
        config_files = list(config_dir.glob("*.yaml")) + list(config_dir.glob("*.yml"))
        
        print(f"找到{len(config_files)}个配置文件\n")
        
        valid_count = 0
        invalid_count = 0
        
        for config_file in config_files:
            is_valid, errors = validator.validate_file(str(config_file))
            status = "✓" if is_valid else "✗"
            print(f"{status} {config_file.name}")
            
            if not is_valid:
                for error in errors[:3]:  # 只显示前3个错误
                    print(f"    - {error}")
                if len(errors) > 3:
                    print(f"    ... 还有{len(errors)-3}个错误")
                invalid_count += 1
            else:
                valid_count += 1
            print()
        
        print(f"总计: {valid_count}个有效, {invalid_count}个无效")


def generate_command(args):
    """生成配置文件"""
    generator = ConfigGenerator()
    
    if args.template == 'contract':
        # 生成合同模板
        config = generator.generate_contract_template(
            args.type,
            args.name,
            args.party_a or '甲方',
            args.party_b or '乙方'
        )
    elif args.template == 'basic':
        # 生成基础模板
        config = generator.generate_basic_config(
            args.type,
            args.name,
            args.category or '合同类'
        )
    else:
        print(f"错误: 未知的模板类型: {args.template}")
        return
    
    # 保存配置
    output_file = args.output or f"document_configs/{args.type}.yaml"
    success = generator.save_config(config, output_file)
    
    if success:
        print(f"✓ 配置已生成: {output_file}")
        print("\n下一步:")
        print(f"1. 编辑配置文件: {output_file}")
        print(f"2. 创建Word模板: templates/{args.type}.docx")
        print(f"3. 验证配置: python config_tool.py validate -f {output_file}")
    else:
        print("✗ 生成配置失败")


def example_command(args):
    """生成示例配置"""
    generator = ConfigGenerator()
    output_dir = args.output or "document_configs"
    
    generator.generate_example_configs(output_dir)
    print(f"✓ 示例配置已生成到: {output_dir}")


def main():
    parser = argparse.ArgumentParser(
        description='文书配置管理工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 验证单个配置文件
  python config_tool.py validate -f document_configs/rental_contract.yaml
  
  # 验证整个目录
  python config_tool.py validate -d document_configs
  
  # 生成合同类配置
  python config_tool.py generate -t contract --type rental-contract --name 租赁合同
  
  # 生成基础配置
  python config_tool.py generate -t basic --type my-document --name 我的文书
  
  # 生成示例配置
  python config_tool.py example
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='子命令')
    
    # validate命令
    validate_parser = subparsers.add_parser('validate', help='验证配置文件')
    validate_group = validate_parser.add_mutually_exclusive_group(required=True)
    validate_group.add_argument('-f', '--file', help='配置文件路径')
    validate_group.add_argument('-d', '--dir', help='配置目录路径')
    
    # generate命令
    generate_parser = subparsers.add_parser('generate', help='生成配置文件')
    generate_parser.add_argument('-t', '--template', required=True,
                                choices=['contract', 'basic'],
                                help='模板类型')
    generate_parser.add_argument('--type', required=True,
                                help='文书类型（kebab-case）')
    generate_parser.add_argument('--name', required=True,
                                help='文书中文名称')
    generate_parser.add_argument('--category',
                                help='文书分类（默认：合同类）')
    generate_parser.add_argument('--party-a',
                                help='甲方标签（默认：甲方）')
    generate_parser.add_argument('--party-b',
                                help='乙方标签（默认：乙方）')
    generate_parser.add_argument('-o', '--output',
                                help='输出文件路径')
    
    # example命令
    example_parser = subparsers.add_parser('example', help='生成示例配置')
    example_parser.add_argument('-o', '--output',
                               help='输出目录（默认：document_configs）')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    if args.command == 'validate':
        validate_command(args)
    elif args.command == 'generate':
        generate_command(args)
    elif args.command == 'example':
        example_command(args)


if __name__ == '__main__':
    main()
