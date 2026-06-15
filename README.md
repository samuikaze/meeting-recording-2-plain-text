# 會議錄影／錄音轉逐字稿工具

<!-- markdownlint-disable MD028 -->
<!-- markdownlint-disable MD033 -->

使用 [faster-whisper](https://github.com/SYSTRAN/faster-whisper)
在本機將會議錄影或錄音轉錄為 Markdown 逐字稿，
支援 macOS 與 Windows，不需上傳任何雲端服務。

## 系統需求

- Python 3.10 以上
- [ffmpeg](https://ffmpeg.org)（僅處理影片格式時需要）

## 安裝

### macOS / Linux

```bash
./setup.sh
```

### Windows

```batch
setup.bat
```

兩個腳本均會自動完成以下步驟：

1. 建立 Python 虛擬環境（`.venv/`）
2. 安裝所有 Python 套件
3. 從 `.env.example` 建立 `.env`（若尚不存在）
4. 提示是否需要安裝 ffmpeg

若尚未安裝 ffmpeg，請依系統執行：

- macOS：`brew install ffmpeg`
- Windows：`winget install ffmpeg`

## AI 助理整合

`skills/transcribe/SKILL.md` 為 Skill 的標準描述檔，
各 AI 工具可直接讀取此檔案了解轉錄功能的操作方式。

AI 相關設定資料夾（`.claude/`、`.cursor/` 等）已加入 `.gitignore`，
需由每位使用者自行在本機建立。

### Claude Code

在專案根目錄建立 Symlink，讓 Claude Code 讀取 Skill：

macOS / Linux：

```bash
mkdir -p .claude/skills
ln -s ../../skills/transcribe .claude/skills/transcribe
```

Windows（需以系統管理員身分開啟 PowerShell）：

```powershell
New-Item -ItemType Directory -Force -Path ".claude\skills"
New-Item -ItemType SymbolicLink `
  -Path ".claude\skills\transcribe" `
  -Target "..\..\skills\transcribe"
```

完成後在此專案開啟 Claude Code，即可用「轉錄」、「轉逐字稿」等
關鍵字觸發 Skill。

## 設定

安裝後編輯 `.env` 調整設定：

| 設定項目 | 預設值 | 說明 |
| --- | --- | --- |
| `WHISPER_MODEL` | `medium` | 模型大小（見下方說明） |
| `WHISPER_DEVICE` | `cpu` | 運算裝置：`cpu` / `cuda`（NVIDIA GPU） |
| `LANGUAGE` | `zh` | 語言：`zh` / `en` / `auto`（自動偵測） |
| `OUTPUT_FORMAT` | `markdown` | 輸出格式：`markdown` / `txt` |
| `OUTPUT_DIR` | `./output` | 逐字稿輸出目錄 |
| `INCLUDE_TIMESTAMPS` | `true` | 是否顯示時間戳記 |
| `MODEL_DIR` | （空白） | 模型快取目錄，留空使用系統預設 |

Apple Silicon（M1 ～ M5）使用者：`WHISPER_DEVICE=cpu` 即為最佳設定。
底層的 [CTranslate2](https://github.com/OpenNMT/CTranslate2) 不支援
Metal/MPS，但在 ARM 架構上會自動套用 NEON SIMD 最佳化，無需額外設定。

### 模型大小參考

| 模型 | 速度 | 準確度 | 建議情境 |
| --- | --- | --- | --- |
| `tiny` / `base` | 最快 | 低 | 快速測試 |
| `small` | 快 | 中 | 英文為主的會議 |
| `medium` | 中（**預設**） | 高 | 多數場景 |
| `large-v2` / `large-v3` | 慢 | 最高 | 中文、多語混合 |

## 使用方式

首先啟用虛擬環境：

```bash
# macOS / Linux
source .venv/bin/activate
```

```batch
REM Windows
.venv\Scripts\activate
```

### 單一檔案

```bash
python transcribe.py meeting.mp4
```

### 多個檔案

```bash
python transcribe.py rec1.mp3 rec2.m4a rec3.mp4
```

### 處理整個目錄

```bash
python transcribe.py recordings/
```

### 遞迴處理目錄（含子目錄）

```bash
python transcribe.py recordings/ --recursive
```

### CLI 參數

所有 `.env` 設定均可透過 CLI 參數即時覆寫，不影響 `.env` 檔案內容：

| 參數 | 短版 | 說明 |
| --- | --- | --- |
| `--model MODEL` | `-m` | 模型大小 |
| `--device DEVICE` | `-d` | 運算裝置：`cpu` / `cuda` |
| `--language LANG` | `-l` | 語言代碼，如 `zh`、`en`、`auto` |
| `--output-dir DIR` | `-o` | 輸出目錄 |
| `--format FORMAT` | `-f` | 輸出格式：`markdown` / `txt` |
| `--no-timestamps` | | 不顯示時間戳記 |
| `--recursive` | `-r` | 遞迴處理子目錄 |

範例：

```bash
# 使用 large-v3 模型，輸出純文字，不顯示時間戳記
python transcribe.py meeting.mp4 -m large-v3 -f txt --no-timestamps

# 英文會議，輸出至指定目錄
python transcribe.py meeting.mp4 -l en -o /tmp/transcripts
```

## 輸出格式

轉錄結果儲存於 `OUTPUT_DIR`，檔名為 `<原始檔名>_transcript.md`（或 `.txt`）。

若同名輸出檔已存在，會自動加上數字後綴（`_1`、`_2`...）避免覆蓋。

Markdown 格式（`-f markdown`，預設）：

```markdown
# meeting_2026_06_15 逐字稿

- 來源：`meeting_2026_06_15`
- 轉錄時間：2026-06-15 11:30
- 模型：medium

---

**[00:00:05]** 歡迎各位參加今天的週會。

**[00:00:12]** 首先來看上週的進度報告。
```

純文字格式（`-f txt`）：

```text
meeting_2026_06_15 逐字稿
來源：meeting_2026_06_15
轉錄時間：2026-06-15 11:30
模型：medium
========================================

[00:00:05] 歡迎各位參加今天的週會。
[00:00:12] 首先來看上週的進度報告。
```

## 支援格式

| 類型 | 副檔名 |
| --- | --- |
| 影片（需 ffmpeg） | `.mp4` `.mov` `.avi` `.mkv` `.webm` `.m4v` `.wmv` |
| 音訊 | `.mp3` `.wav` `.m4a` `.flac` `.ogg` `.aac` `.opus` |

## 常見問題

### 首次執行速度較慢

首次使用時會自動從網路下載模型（`medium` 約 1.5 GB）。

下載完成後快取於本機，後續不需再次下載。若需離線使用，
可預先在能連線的環境下載，再透過 `MODEL_DIR` 指定快取路徑。

### 轉錄中文準確度不佳

建議將 `WHISPER_MODEL` 改為 `large-v2` 或 `large-v3`，
並確認 `.env` 中 `LANGUAGE=zh`。

### Windows 終端機顯示亂碼

確認終端機使用 UTF-8 編碼。在 PowerShell 中執行以下指令可切換：

```powershell
chcp 65001
```
