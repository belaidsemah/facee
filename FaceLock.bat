@echo off
chcp 65001 >nul
title FaceLock - Protection par Faciale
cd /d "%~dp0"
python main.py
pause