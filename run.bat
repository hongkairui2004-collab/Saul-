@echo off
cd /d "%~dp0"
echo 群接龙文案生成 v1.4.1
echo ======================
echo.

python src/main.py --input input.json --output output/result.json

pause
