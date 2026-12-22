@echo off
cd /d "%~dp0"
python -I -X utf8 panel.py %*
pause
