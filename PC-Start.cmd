@echo off
setlocal
chcp 65001 >nul
pushd "%~dp0" || exit /b 1
set "option="
if /i "%~1"=="--check" set "option=-Check"
powershell.exe -NoLogo -NoProfile -File ".\pc_start.ps1" %option%
set "result=%errorlevel%"
if not "%result%"=="0" echo 支援を開始できないときは保護設定を変えず README.md の手動手順へ。既存環境は PC-Connect.cmd も使えます。
popd
if not defined option pause
exit /b %result%
