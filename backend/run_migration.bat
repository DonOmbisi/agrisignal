@echo off
cd /d "%~dp0"
python scripts\migrate_to_regions.py
pause
