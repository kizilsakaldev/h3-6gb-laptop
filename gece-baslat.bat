@echo off
rem Gece kuyrugu: kuyruk\*.json sahnelerini uretir, sabah ciktilar\index.html'i ac.
cd /d "%~dp0"
python gece.py
echo.
echo Bitti. Galeri: %~dp0ciktilar\index.html
pause
