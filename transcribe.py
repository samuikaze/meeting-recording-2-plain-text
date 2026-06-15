#!/usr/bin/env python3
"""會議錄影／錄音轉逐字稿工具"""

import argparse
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from faster_whisper import WhisperModel
from tqdm import tqdm

load_dotenv()

WHISPER_MODEL = os.getenv("WHISPER_MODEL", "medium")
WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "cpu")
LANGUAGE = os.getenv("LANGUAGE", "zh")
OUTPUT_DIR = Path(os.getenv("OUTPUT_DIR", "./output"))
OUTPUT_FORMAT = os.getenv("OUTPUT_FORMAT", "markdown")  # markdown / txt
INCLUDE_TIMESTAMPS = os.getenv("INCLUDE_TIMESTAMPS", "true").lower() == "true"
MODEL_DIR = os.getenv("MODEL_DIR") or None

VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v", ".wmv"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".flac", ".ogg", ".aac", ".opus"}

_model_cache: WhisperModel | None = None


def check_ffmpeg() -> bool:
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def format_timestamp(seconds: float) -> str:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def extract_audio(input_path: Path, temp_dir: str) -> Path:
    print("  抽取音訊中...")
    audio_path = Path(temp_dir) / f"{input_path.stem}_audio.wav"
    result = subprocess.run(
        [
            "ffmpeg", "-i", str(input_path),
            "-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le",
            str(audio_path), "-y", "-loglevel", "error",
        ],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg 抽取音訊失敗：{result.stderr}")
    return audio_path


def get_model() -> WhisperModel:
    global _model_cache
    if _model_cache is None:
        compute_type = "float16" if WHISPER_DEVICE == "cuda" else "int8"
        print(
            f"載入模型 whisper/{WHISPER_MODEL}"
            f"（device={WHISPER_DEVICE}, compute={compute_type}）..."
        )
        _model_cache = WhisperModel(
            WHISPER_MODEL,
            device=WHISPER_DEVICE,
            compute_type=compute_type,
            download_root=MODEL_DIR,
        )
    return _model_cache


def transcribe_audio(audio_path: Path) -> list[dict]:
    model = get_model()
    lang = None if LANGUAGE == "auto" else LANGUAGE

    segments_gen, info = model.transcribe(
        str(audio_path),
        language=lang,
        beam_size=5,
        vad_filter=True,
    )

    print(
        f"  偵測語言：{info.language}"
        f"（信心度 {info.language_probability:.0%}）"
        f"，時長：{format_timestamp(info.duration)}"
    )

    results = []
    with tqdm(
        total=info.duration,
        unit="s",
        unit_scale=True,
        desc="  轉錄進度",
        ncols=72,
    ) as pbar:
        last_end = 0.0
        for segment in segments_gen:
            results.append({
                "start": segment.start,
                "end": segment.end,
                "text": segment.text.strip(),
            })
            pbar.update(segment.end - last_end)
            last_end = segment.end

    return results


def build_markdown(segments: list[dict], source_name: str) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        f"# {source_name} 逐字稿",
        "",
        f"- 來源：`{source_name}`",
        f"- 轉錄時間：{now}",
        f"- 模型：{WHISPER_MODEL}",
        "",
        "---",
        "",
    ]
    for seg in segments:
        if INCLUDE_TIMESTAMPS:
            ts = format_timestamp(seg["start"])
            lines.append(f"**[{ts}]** {seg['text']}")
        else:
            lines.append(seg["text"])
        lines.append("")
    return "\n".join(lines)


def build_txt(segments: list[dict], source_name: str) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        f"{source_name} 逐字稿",
        f"來源：{source_name}",
        f"轉錄時間：{now}",
        f"模型：{WHISPER_MODEL}",
        "=" * 40,
        "",
    ]
    for seg in segments:
        if INCLUDE_TIMESTAMPS:
            ts = format_timestamp(seg["start"])
            lines.append(f"[{ts}] {seg['text']}")
        else:
            lines.append(seg["text"])
    lines.append("")
    return "\n".join(lines)


def save_output(content: str, stem: str) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    ext = ".txt" if OUTPUT_FORMAT == "txt" else ".md"
    output_path = OUTPUT_DIR / f"{stem}_transcript{ext}"
    if output_path.exists():
        idx = 1
        while output_path.exists():
            output_path = OUTPUT_DIR / f"{stem}_transcript_{idx}{ext}"
            idx += 1
    output_path.write_text(content, encoding="utf-8")
    return output_path


def process_file(input_path: Path, ffmpeg_ok: bool) -> None:
    suffix = input_path.suffix.lower()
    is_video = suffix in VIDEO_EXTENSIONS
    is_audio = suffix in AUDIO_EXTENSIONS

    if not is_video and not is_audio:
        print(f"  跳過（不支援的格式：{suffix}）")
        return

    if is_video and not ffmpeg_ok:
        print("  跳過（影片檔案需要 ffmpeg，請先安裝）")
        return

    with tempfile.TemporaryDirectory() as temp_dir:
        audio_path = extract_audio(input_path, temp_dir) if is_video else input_path
        segments = transcribe_audio(audio_path)

    if not segments:
        print("  警告：未偵測到任何語音內容。")
        return

    content = build_txt(segments, input_path.stem) if OUTPUT_FORMAT == "txt" \
        else build_markdown(segments, input_path.stem)

    output_path = save_output(content, input_path.stem)
    print(f"  完成！共 {len(segments)} 個片段 → {output_path.resolve()}")


def collect_files(paths: list[Path], recursive: bool) -> list[Path]:
    all_extensions = VIDEO_EXTENSIONS | AUDIO_EXTENSIONS
    files = []
    for p in paths:
        if p.is_dir():
            pattern = "**/*" if recursive else "*"
            for f in sorted(p.glob(pattern)):
                if f.is_file() and f.suffix.lower() in all_extensions:
                    files.append(f)
        elif p.is_file():
            files.append(p)
        else:
            print(f"警告：找不到 {p}，跳過。")
    return files


def main() -> None:
    global WHISPER_MODEL, WHISPER_DEVICE, LANGUAGE, OUTPUT_DIR
    global INCLUDE_TIMESTAMPS, OUTPUT_FORMAT, _model_cache

    parser = argparse.ArgumentParser(
        description="會議錄影／錄音轉逐字稿工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "支援格式：\n"
            f"  影片：{', '.join(sorted(VIDEO_EXTENSIONS))}\n"
            f"  音訊：{', '.join(sorted(AUDIO_EXTENSIONS))}\n\n"
            "範例：\n"
            "  python transcribe.py meeting.mp4\n"
            "  python transcribe.py rec1.mp3 rec2.m4a\n"
            "  python transcribe.py recordings/ --recursive\n"
            "  python transcribe.py meeting.mp4 -m large-v3 -l zh -f txt"
        ),
    )
    parser.add_argument(
        "inputs", nargs="+", metavar="FILE_OR_DIR",
        help="音訊／影片檔案或目錄",
    )
    parser.add_argument(
        "-r", "--recursive", action="store_true",
        help="遞迴處理目錄下的所有檔案",
    )
    parser.add_argument(
        "-m", "--model", metavar="MODEL",
        choices=["tiny", "base", "small", "medium", "large-v2", "large-v3"],
        help="Whisper 模型大小（覆寫 .env）",
    )
    parser.add_argument(
        "-d", "--device", metavar="DEVICE",
        choices=["cpu", "cuda"],
        help="運算裝置（覆寫 .env）",
    )
    parser.add_argument(
        "-l", "--language", metavar="LANG",
        help="語言代碼，如 zh、en、auto（覆寫 .env）",
    )
    parser.add_argument(
        "-o", "--output-dir", metavar="DIR",
        help="輸出目錄（覆寫 .env）",
    )
    parser.add_argument(
        "-f", "--format", metavar="FORMAT",
        choices=["markdown", "txt"],
        help="輸出格式：markdown（預設）/ txt（覆寫 .env）",
    )
    parser.add_argument(
        "--no-timestamps", action="store_true",
        help="不在逐字稿中顯示時間戳記（覆寫 .env）",
    )

    args = parser.parse_args()

    if args.model:
        WHISPER_MODEL = args.model
        _model_cache = None
    if args.device:
        WHISPER_DEVICE = args.device
        _model_cache = None
    if args.language:
        LANGUAGE = args.language
    if args.output_dir:
        OUTPUT_DIR = Path(args.output_dir)
    if args.format:
        OUTPUT_FORMAT = args.format
    if args.no_timestamps:
        INCLUDE_TIMESTAMPS = False

    ffmpeg_ok = check_ffmpeg()
    if not ffmpeg_ok:
        print("提示：未偵測到 ffmpeg，影片檔案將被跳過（音訊格式仍可處理）。")
        print("  macOS ：brew install ffmpeg")
        print("  Windows：winget install ffmpeg")
        print()

    files = collect_files([Path(p) for p in args.inputs], args.recursive)

    if not files:
        print("未找到任何支援的音訊或影片檔案。")
        sys.exit(1)

    total = len(files)
    print(f"共找到 {total} 個檔案，開始處理...\n")

    for i, f in enumerate(files, 1):
        print(f"[{i}/{total}] {f.name}")
        try:
            process_file(f, ffmpeg_ok)
        except Exception as e:
            print(f"  錯誤：{e}")
        print()

    print("全部完成！")


if __name__ == "__main__":
    main()
