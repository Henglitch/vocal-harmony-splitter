#!/usr/bin/env python3
"""
Command-line interface for Vocal Harmony Splitter.

Usage examples:
  # From a YouTube URL (original key):
  python cli.py --url "https://youtu.be/..." --output ./output

  # From an MP3 file, transposed up 2 semitones (key of D if original was C):
  python cli.py --file song.mp3 --output ./output --key-shift 2

  # Show detected key, then transpose to a specific target key:
  python cli.py --file song.mp3 --output ./output --target-key G

  # List all available keys:
  python cli.py --list-keys
"""
import argparse
import sys
import tempfile
from pathlib import Path

from src.core.downloader import download_youtube, load_audio_file
from src.core.harmony_splitter import detect_key, list_keys, split_harmony
from src.core.separator import extract_vocals


KEY_NAME_TO_SEMITONES = {k["key"]: k["semitones"] for k in list_keys()}
# Add flat/sharp aliases
KEY_NAME_TO_SEMITONES.update(
    {
        "Db": 1, "Eb": 3, "Gb": 6, "Ab": 8, "Bb": 10,
        "C#": 1, "D#": 3, "F#": 6, "G#": 8, "A#": 10,
    }
)


def main():
    parser = argparse.ArgumentParser(
        description="Extract vocals and split into Alto, Soprano, Tenor."
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--url", help="YouTube video URL")
    source.add_argument("--file", help="Path to an MP3 file")

    parser.add_argument(
        "--output", default="./output", help="Output directory (default: ./output)"
    )
    parser.add_argument(
        "--key-shift",
        type=int,
        default=0,
        metavar="SEMITONES",
        help="Transpose by N semitones (-11 to +11). Overridden by --target-key.",
    )
    parser.add_argument(
        "--target-key",
        metavar="KEY",
        help=(
            "Target musical key (e.g. C, D, F#, Bb). "
            "The app detects the source key and computes the shift automatically."
        ),
    )
    parser.add_argument(
        "--list-keys", action="store_true", help="Print available keys and exit."
    )
    parser.add_argument(
        "--detect-only",
        action="store_true",
        help="Only detect the key of the input, do not split.",
    )
    parser.add_argument(
        "--model",
        default="htdemucs",
        help="Demucs model for vocal extraction (default: htdemucs).",
    )

    args = parser.parse_args()

    if args.list_keys:
        print("Available keys:")
        for k in list_keys():
            print(f"  {k['key']:8s}  (semitones from C: {k['semitones']:+d})")
        sys.exit(0)

    if not args.url and not args.file:
        parser.error("Provide --url or --file.")

    output_dir = Path(args.output)
    session_dir = output_dir / "session"
    session_dir.mkdir(parents=True, exist_ok=True)

    # --- Step 1: Obtain audio ---
    print("[1/4] Obtaining audio...")
    if args.url:
        audio_path = download_youtube(args.url, str(session_dir / "download"))
    else:
        audio_path = load_audio_file(args.file, str(session_dir / "download"))
    print(f"      Audio ready: {audio_path}")

    # --- Step 2: Extract vocals ---
    print("[2/4] Extracting vocals (this may take a minute)...")
    vocals_path = extract_vocals(audio_path, str(session_dir / "vocals"), model=args.model)
    print(f"      Vocals extracted: {vocals_path}")

    # --- Step 3: Detect key ---
    print("[3/4] Detecting musical key...")
    detected = detect_key(vocals_path)
    print(
        f"      Detected key: {detected['key']}  "
        f"(confidence: {detected['confidence']:.0%})"
    )

    if args.detect_only:
        sys.exit(0)

    # Compute key shift
    key_shift = args.key_shift
    if args.target_key:
        target = args.target_key.strip()
        if target not in KEY_NAME_TO_SEMITONES:
            parser.error(
                f"Unknown key '{target}'. Run --list-keys to see valid options."
            )
        source_semitones = detected["semitones"]
        target_semitones = KEY_NAME_TO_SEMITONES[target]
        key_shift = (target_semitones - source_semitones + 6) % 12 - 6  # shortest path
        print(f"      Target key: {target}  → shift = {key_shift:+d} semitones")

    # --- Step 4: Split harmony ---
    print("[4/4] Splitting into Alto, Soprano, Tenor...")
    stems_dir = output_dir / "stems"
    stems = split_harmony(vocals_path, str(stems_dir), key_shift_semitones=key_shift)

    print("\nDone! Output files:")
    for voice, path in sorted(stems.items()):
        print(f"  {voice.capitalize():10s}  →  {path}")


if __name__ == "__main__":
    main()
