@echo off
rem Double-click to see what the camera sees, with the color it reads at each spot.
rem Close this window (press q in it) before running the demo: only one program can use the camera.
cd /d "%~dp0"
title Camera view - press q in the picture window to close
"%USERPROFILE%\miniforge3\envs\lerobot\python.exe" -W ignore color_reader.py
