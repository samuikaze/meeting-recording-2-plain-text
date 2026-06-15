@echo off
chcp 65001 >nul
echo === 會議轉錄工具 - 環境建立 (Windows) ===

REM 建立虛擬環境
if not exist ".venv" (
    echo 建立 Python 虛擬環境...
    python -m venv .venv
) else (
    echo 虛擬環境已存在，跳過建立。
)

REM 啟用虛擬環境並安裝套件
echo 安裝 Python 套件...
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip -q
pip install -r requirements.txt

REM 複製 .env 範本
if not exist ".env" (
    copy .env.example .env >nul
    echo .env 已建立，請依需求調整設定。
) else (
    echo .env 已存在，跳過建立。
)

REM 提示 ffmpeg
where ffmpeg >nul 2>&1
if errorlevel 1 (
    echo.
    echo [警告] 未偵測到 ffmpeg，轉錄影片檔案時需要安裝：
    echo   方式一：winget install ffmpeg
    echo   方式二：至 https://ffmpeg.org 下載並加入 PATH
)

echo.
echo === 安裝完成 ===
echo 使用方式：
echo   .venv\Scripts\activate
echo   python transcribe.py meeting.mp4                     # 單一檔案
echo   python transcribe.py rec1.mp3 rec2.m4a               # 多個檔案
echo   python transcribe.py recordings\ --recursive          # 整個目錄
pause
