---
name: transcribe
description: >
  將會議錄影或錄音轉錄為 Markdown / 純文字逐字稿。
  當使用者說「轉錄」、「轉逐字稿」、「轉文字稿」、「transcribe」、
  「會議錄音轉錄」、「幫我轉」，或提供音訊 / 影片檔案路徑並要求
  轉錄時，必須啟用此 Skill。即使使用者只說「幫我處理這個 mp4」
  或「把錄音變成文字」也應啟用。
version: 1.0.0
---

# 會議錄影／錄音轉逐字稿

<!-- markdownlint-disable MD028 -->
<!-- markdownlint-disable MD033 -->

執行專案內的 `transcribe.py`，將音訊或影片轉錄為逐字稿。

## 步驟一：確認環境

檢查虛擬環境是否已建立：

```bash
ls .venv 2>/dev/null && echo "ready" || echo "not found"
```

若輸出為 `not found`，告知使用者先執行安裝腳本後再重試，然後停止：

- macOS / Linux：`./setup.sh`
- Windows：`setup.bat`

## 步驟二：取得輸入路徑

若使用者訊息中已包含檔案或目錄路徑，直接使用。

若未提供，詢問：「請提供要轉錄的音訊或影片檔案路徑（或目錄路徑）。」

## 步驟三：解析選項

從使用者訊息中判斷是否有額外偏好，對應的 CLI 參數如下：

| 使用者意圖 | 加入參數 |
| --- | --- |
| 提到「最準確」、「大模型」、`large` | `-m large-v3` |
| 提到「英文」、`English` | `-l en` |
| 提到「自動偵測語言」 | `-l auto` |
| 提到「純文字」、「不要 Markdown」、`txt` | `-f txt` |
| 提到「不要時間戳記」、「沒有時間」 | `--no-timestamps` |
| 輸入路徑是目錄且提到「全部」、「遞迴」 | `-r` |
| 提到「輸出到」某路徑 | `-o <路徑>` |
| 提到「用 CUDA」、「GPU 加速」 | `-d cuda` |

未提及的選項不加，讓 `.env` 預設值生效。

## 步驟四：偵測作業系統

```bash
test -f .venv/bin/activate && echo "unix" || echo "windows"
```

## 步驟五：執行轉錄

**macOS / Linux：**

```bash
source .venv/bin/activate && python transcribe.py <路徑> [選項]
```

**Windows（在 PowerShell 中）：**

```powershell
.venv\Scripts\Activate.ps1; python transcribe.py <路徑> [選項]
```

轉錄過程中會顯示即時進度條，耗時視檔案長度與模型大小而定。

## 步驟六：回報結果

轉錄完成後，從輸出中擷取並告知使用者：

- 輸出檔案的完整路徑
- 共轉錄幾個片段
- 若有錯誤，說明原因（常見：ffmpeg 未安裝、檔案格式不支援）

若輸出目錄預設為 `./output`，提示使用者可在 `.env` 的 `OUTPUT_DIR`
修改輸出位置。
