@echo off
rem Double-click to run the color-pattern demo. Works from wherever this folder is kept.
cd /d "%~dp0"
title SO-101 color pattern demo
"%USERPROFILE%\miniforge3\envs\lerobot\python.exe" -W ignore main.py %*
echo.
pause
