@echo off
set /p slug="Enter the skill slug to install (e.g., artifacts-builder): "
echo Installing %slug% using ClawHub...
npx clawhub@latest install %slug%
pause
