@echo off
cd /d "%~dp0"
python lungs.py
if errorlevel 1 pause
