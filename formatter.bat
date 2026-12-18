@echo off
rem Lesson Formatter: paste messy lesson text, get it organised. Keep this window open while you use it; close it to stop.
title Lesson Formatter (close to stop)
python "%~dp0formatter_app.py" || pause
