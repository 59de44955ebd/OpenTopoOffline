@echo off

cd /d %~dp0

python _make_accels.py
python _make_resources_py.py

set TOOLS_DIR=D:\src\winapp\tools

set PATH=%TOOLS_DIR%\rc_compile;%PATH%
set INCLUDE=%TOOLS_DIR%\rc_compile

rc /nologo /fo resources.res resources.rc
rc /nologo /fo accels.res accels.rc
rc /nologo /fo menu.res menu.rc

link /nologo /dll /NOENTRY /MACHINE:X86 resources.res accels.res menu.res /OUT:..\resources.dll

del /Q *.res

pause
