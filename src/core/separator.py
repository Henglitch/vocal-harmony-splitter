"""Vocal extraction using Demucs source separation."""
import subprocess
from pathlib import Path


def extract_vocals(audio_path: str, output_dir: str, model: str = "htdemucs") -> str:
    """
    Extract vocals from an audio file using Demucs.

    Args:
        audio_path: Path to the input MP3 file.
        output_dir: Directory to write separated stems.
        model: Demucs model name (htdemucs recommended for quality).

    Returns:
        Path to the extracted vocals WAV file.
    """
    audio_path = Path(audio_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    cmd = [
        "python", "-m", "demucs",
        "--two-stems", "vocals",
        "--out", str(output_dir),
        "--mp3",
        "-n", model,
        str(audio_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"Demucs failed:\n{result.stderr}")

    # Demucs outputs to: output_dir/<model>/<song_name>/vocals.mp3
    stem_dir = output_dir / model / audio_path.stem
    vocals_file = stem_dir / "vocals.mp3"
    if not vocals_file.exists():
        # fallback: wav output
        vocals_file = stem_dir / "vocals.wav"
    if not vocals_file.exists():
        raise FileNotFoundError(
            f"Demucs did not produce vocals file at {stem_dir}"
        )

    return str(vocals_file)
