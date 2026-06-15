#!/bin/bash
set -e

echo "=== 會議轉錄工具 - 環境建立 (macOS / Linux) ==="

# 建立虛擬環境
if [ ! -d ".venv" ]; then
    echo "建立 Python 虛擬環境..."
    python3 -m venv .venv
else
    echo "虛擬環境已存在，跳過建立。"
fi

# 啟用虛擬環境並安裝套件
echo "安裝 Python 套件..."
source .venv/bin/activate
pip install --upgrade pip -q
pip install -r requirements.txt

# 複製 .env 範本
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo ".env 已建立，請依需求調整設定。"
else
    echo ".env 已存在，跳過建立。"
fi

# 提示 ffmpeg
if ! command -v ffmpeg &>/dev/null; then
    echo ""
    echo "[警告] 未偵測到 ffmpeg，轉錄影片檔案時需要安裝："
    echo "  macOS：brew install ffmpeg"
    echo "  Linux：sudo apt install ffmpeg"
fi

echo ""
echo "=== 安裝完成 ==="
echo "使用方式："
echo "  source .venv/bin/activate"
echo "  python transcribe.py meeting.mp4            # 單一檔案"
echo "  python transcribe.py rec1.mp3 rec2.m4a      # 多個檔案"
echo "  python transcribe.py recordings/ --recursive # 整個目錄"
