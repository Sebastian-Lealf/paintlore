@echo off
rem Leaves Paintlore ready: its own copy of three small Python libraries, and then the pieces that you choose.
cd /d "%~dp0"
where py >nul 2>nul || (echo Python is missing. Install it from https://www.python.org/downloads/ and open this again. & pause & exit /b 1)
if not exist app\.venv\Scripts\python.exe py -3 -m venv app\.venv || (pause & exit /b 1)
app\.venv\Scripts\python.exe -m pip install -q --disable-pip-version-check numpy pillow xatlas || (pause & exit /b 1)
if not exist python\bin mkdir python\bin
app\.venv\Scripts\python.exe -c "open('python/bin/py','w',newline='\n').write('#!/bin/bash\nexec \"$(dirname \"$0\")/../../app/.venv/Scripts/python.exe\" \"$@\"\n')"
app\.venv\Scripts\python.exe -X utf8 paintlore.py install
echo.
set /p A=Install the piece "paint" now, everything it needs to paint? (y/n)
if /i "%A%"=="y" app\.venv\Scripts\python.exe -X utf8 paintlore.py install paint --yes
echo.
set /p B=Let your AI work inside Blender too? It connects MCP for Blender to the AI apps you choose and copies 28 modelling guides. (y/n)
if /i "%B%"=="y" app\.venv\Scripts\python.exe -X utf8 app\forja3d\blender_ai.py install
echo.
echo Now connect it to your AI:
echo.
app\.venv\Scripts\python.exe -X utf8 paintlore.py connect
pause
