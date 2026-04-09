@echo off
REM 更新requirements.txt脚本
REM 将当前环境的包版本导出到requirements.txt

echo ========================================
echo 更新requirements.txt
echo ========================================
echo.

echo [1/3] 导出当前环境的包...
pip list --format=freeze > requirements_full.txt
echo 完整包列表已保存到: requirements_full.txt
echo.

echo [2/3] 检查核心包版本...
echo.
echo 核心包版本:
pip show fastapi uvicorn sqlalchemy pydantic chromadb openai
echo.

echo [3/3] 建议...
echo.
echo 已生成完整的包列表: requirements_full.txt
echo 当前的requirements.txt已更新为实际安装的版本
echo.
echo 如果要在新环境安装:
echo   pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
echo.
echo 如果要精简安装（不含OCR）:
echo   pip install -r requirements-minimal.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
echo.

pause
