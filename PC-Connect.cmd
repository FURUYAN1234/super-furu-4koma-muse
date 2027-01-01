@echo off
setlocal
chcp 65001 >nul
pushd "%~dp0"
if exist "..\python_embeded\python.exe" (
  "..\python_embeded\python.exe" -B -c "import runpy,sys,os;sys.path.insert(0,os.getcwd());runpy.run_path('pc_setup.py',run_name='__main__')" %*
) else (
  where py.exe >nul 2>nul
  if errorlevel 1 (
    python.exe -B -X utf8 pc_setup.py %*
  ) else (
    py.exe -3 -B -X utf8 pc_setup.py %*
  )
)
set "result=%errorlevel%"
popd
if /I not "%~1"=="--check" pause
exit /b %result%

