@echo off
chcp 65001 >nul
echo ========================================
echo OCR状态字段部署脚本
echo ========================================
echo.

echo 步骤1: 运行数据库迁移...
echo ----------------------------------------
python migrate_add_ocr_status.py
if %errorlevel% neq 0 (
    echo.
    echo ❌ 数据库迁移失败！
    echo 请检查数据库连接和配置
    pause
    exit /b 1
)

echo.
echo 步骤2: 运行测试验证...
echo ----------------------------------------
python test_ocr_status_field.py
if %errorlevel% neq 0 (
    echo.
    echo ⚠️  测试未完全通过
    echo 请查看上面的错误信息
    pause
)

echo.
echo ========================================
echo ✅ 部署完成！
echo ========================================
echo.
echo 下一步:
echo 1. 重启后端服务: start_server_8001.bat
echo 2. 测试API: curl http://localhost:8001/api/user/evidence
echo 3. 前端集成测试
echo.
echo 查看文档:
echo - 详细说明: OCR状态字段添加说明.md
echo - 快速参考: OCR状态字段_快速参考.md
echo - 实现总结: OCR状态功能实现总结.md
echo.
pause
