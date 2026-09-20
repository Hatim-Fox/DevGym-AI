@echo off
echo =======================================================
echo Build DevGym-AI.exe
echo =======================================================

echo.
echo [1] Installing required libraries...
pip install -r requirements.txt
pip install pyinstaller

echo.
echo [2] Building DevGym-AI.exe...
pyinstaller --noconfirm --onefile --name DevGym-AI main.py

echo.
echo =======================================================
echo [SUCCESS] DevGym-AI.exe is ready in the dist\ folder!
echo =======================================================
pause
