@echo off
REM Build a single-file Windows .exe for 猪猪B站剪贴板链接解析工具.
REM Run on Windows (PyInstaller does NOT cross-compile from Linux).
REM
REM Slim build: only includes QtCore + QtGui + QtWidgets. We do NOT use
REM QtNetwork (uses `requests` instead), QtMultimedia (uses stdlib winsound
REM instead), Qt WebEngine, Qt 3D / Charts / Quick / QML / SQL / Test, etc.
REM Excluding these brings the .exe from ~230 MB down to ~60-80 MB.

setlocal
cd /d "%~dp0"

echo === Installing build dependencies ===
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip install pyinstaller

echo === Generating icon.ico ===
python make_icon.py icon.ico
if errorlevel 1 (
    echo Icon generation failed.
    exit /b 1
)

echo === Building PiggyBVClient.exe (slim) ===
pyinstaller ^
  --noconfirm --clean ^
  --noconsole ^
  --onefile ^
  --name PiggyBVClient ^
  --icon icon.ico ^
  --hidden-import PySide6.QtCore ^
  --hidden-import PySide6.QtGui ^
  --hidden-import PySide6.QtWidgets ^
  --exclude-module PySide6.QtNetwork ^
  --exclude-module PySide6.QtMultimedia ^
  --exclude-module PySide6.QtMultimediaWidgets ^
  --exclude-module PySide6.QtSpatialAudio ^
  --exclude-module PySide6.QtWebEngineCore ^
  --exclude-module PySide6.QtWebEngineWidgets ^
  --exclude-module PySide6.QtWebEngineQuick ^
  --exclude-module PySide6.QtWebChannel ^
  --exclude-module PySide6.QtWebSockets ^
  --exclude-module PySide6.QtQml ^
  --exclude-module PySide6.QtQuick ^
  --exclude-module PySide6.QtQuick3D ^
  --exclude-module PySide6.QtQuickWidgets ^
  --exclude-module PySide6.QtQuickControls2 ^
  --exclude-module PySide6.QtSql ^
  --exclude-module PySide6.QtTest ^
  --exclude-module PySide6.QtSvg ^
  --exclude-module PySide6.QtSvgWidgets ^
  --exclude-module PySide6.QtPrintSupport ^
  --exclude-module PySide6.QtOpenGL ^
  --exclude-module PySide6.QtOpenGLWidgets ^
  --exclude-module PySide6.QtCharts ^
  --exclude-module PySide6.QtDataVisualization ^
  --exclude-module PySide6.QtPdf ^
  --exclude-module PySide6.QtPdfWidgets ^
  --exclude-module PySide6.Qt3DCore ^
  --exclude-module PySide6.Qt3DRender ^
  --exclude-module PySide6.Qt3DInput ^
  --exclude-module PySide6.Qt3DLogic ^
  --exclude-module PySide6.Qt3DAnimation ^
  --exclude-module PySide6.Qt3DExtras ^
  --exclude-module PySide6.QtBluetooth ^
  --exclude-module PySide6.QtPositioning ^
  --exclude-module PySide6.QtLocation ^
  --exclude-module PySide6.QtSensors ^
  --exclude-module PySide6.QtSerialPort ^
  --exclude-module PySide6.QtSerialBus ^
  --exclude-module PySide6.QtRemoteObjects ^
  --exclude-module PySide6.QtScxml ^
  --exclude-module PySide6.QtStateMachine ^
  --exclude-module PySide6.QtNfc ^
  --exclude-module PySide6.QtAxContainer ^
  --exclude-module PySide6.QtDesigner ^
  --exclude-module PySide6.QtUiTools ^
  --exclude-module PySide6.QtConcurrent ^
  --exclude-module PySide6.QtHelp ^
  --exclude-module PySide6.QtXml ^
  --exclude-module PySide6.QtTextToSpeech ^
  --exclude-module PySide6.QtHttpServer ^
  --exclude-module tkinter ^
  --exclude-module unittest ^
  --exclude-module pydoc ^
  --exclude-module xml ^
  --exclude-module pdb ^
  --exclude-module distutils ^
  main.py

echo.
echo === Done ===
echo Output: dist\PiggyBVClient.exe
echo.
echo TIP: if you want even smaller, install UPX (https://upx.github.io/)
echo      and re-run with `--upx-dir "C:\path\to\upx"` added above. UPX
echo      typically halves the .exe size at the cost of slower startup.
endlocal
