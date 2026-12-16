@echo off
cd /d "%~dp0"
python "tools\launch_editor.py"
if errorlevel 1 pause
