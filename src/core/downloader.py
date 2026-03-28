"""YouTube and audio file downloader."""
import os
import shutil
import tempfile
from pathlib import Path

import yt_dlp


def download_youtube(url: str, output_dir: str) -> str:
    """Download audio from a YouTube URL, return path to MP3 file."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": str(output_dir / "%(title)s.%(ext)s"),
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
        "quiet": True,
        "no_warnings": True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        title = info.get("title", "audio")
        # sanitize title to find the file
        safe_title = ydl.prepare_filename(info).replace(
            Path(ydl.prepare_filename(info)).suffix, ".mp3"
        )
        return safe_title


def load_audio_file(file_path: str, output_dir: str) -> str:
    """Copy an MP3 file to the working directory, return new path."""
    src = Path(file_path)
    if not src.exists():
        raise FileNotFoundError(f"Audio file not found: {file_path}")
    if src.suffix.lower() != ".mp3":
        raise ValueError(f"Only MP3 files are supported, got: {src.suffix}")

    dest = Path(output_dir) / src.name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    return str(dest)
