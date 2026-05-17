@echo off
chcp 65001 >nul
echo 正在打包为 EXE ...

REM 先确认已安装依赖
pip install -r requirements.txt

REM 用 PyInstaller 打包单文件
pyinstaller --onefile --name TaskManager --add-data "static;static" main.py

echo.
echo 打包完成！EXE 位于 dist\TaskManager.exe
echo 双击运行即可启动桌面应用（自动打开浏览器）。
pause