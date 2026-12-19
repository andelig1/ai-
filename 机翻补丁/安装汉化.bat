@echo off
setlocal
pushd "%~dp0" || exit /b 1
set "ALICE_INSTALL=1"
call build.bat
set "result=%errorlevel%"
popd
exit /b %result%
