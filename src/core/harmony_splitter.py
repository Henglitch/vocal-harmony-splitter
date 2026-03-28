"""
Split extracted vocals into Alto, Soprano, and Tenor harmony parts.

Strategy:
  - Load the mono/stereo vocals track.
  - Analyze the dominant pitch range using librosa.
  - Apply harmonic pitch shifting to generate three voice parts:
      Soprano  → +4 semitones above fundamental (highest)
      Alto     → fundamental (mid-range women's voice)
      Tenor    → -5 semitones below fundamental (highest men's voice)
  - Each part is also bandpass-filtered to the typical vocal range for that voice type.
"""
import numpy as np
import librosa
import soundfile as sf
from pathlib import Path
from scipy.signal import butter, sosfilt


# Typical vocal frequency ranges (Hz)
VOICE_RANGES = {
    "soprano": (261, 1047),   # C4–C6
    "alto":    (174, 698),    # F3–F5
    "tenor":   (130, 523),    # C3–C5
}

# Semitone offsets relative to the source track
VOICE_SHIFTS = {
    "soprano": 4,
    "alto":    0,
    "tenor":   -5,
}


def _bandpass(audio: np.ndarray, sr: int, low_hz: float, high_hz: float) -> np.ndarray:
    """Apply a Butterworth bandpass filter."""
    nyq = sr / 2
    low = max(low_hz / nyq, 1e-4)
    high = min(high_hz / nyq, 0.9999)
    sos = butter(4, [low, high], btype="band", output="sos")
    if audio.ndim == 1:
        return sosfilt(sos, audio)
    # stereo: filter each channel
    return np.stack([sosfilt(sos, audio[ch]) for ch in range(audio.shape[0])])


def split_harmony(
    vocals_path: str,
    output_dir: str,
    key_shift_semitones: int = 0,
) -> dict[str, str]:
    """
    Split vocals into Alto, Soprano, and Tenor.

    Args:
        vocals_path: Path to the extracted vocals file.
        output_dir: Directory to write the three voice stems.
        key_shift_semitones: Global key transposition in semitones (-11 to +11).
                             0 = original key, +2 = up a whole step, -3 = down a minor third, etc.

    Returns:
        Dict mapping voice name → output file path.
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    audio, sr = librosa.load(vocals_path, mono=False, sr=None)
    # Ensure shape is (channels, samples); librosa returns (samples,) for mono
    if audio.ndim == 1:
        audio = audio[np.newaxis, :]

    results = {}

    for voice, base_shift in VOICE_SHIFTS.items():
        total_shift = base_shift + key_shift_semitones

        # Pitch-shift using librosa (high-quality phase vocoder)
        shifted_channels = []
        for ch in range(audio.shape[0]):
            shifted = librosa.effects.pitch_shift(
                audio[ch], sr=sr, n_steps=total_shift
            )
            shifted_channels.append(shifted)
        shifted_audio = np.stack(shifted_channels)  # (channels, samples)

        # Bandpass filter to the voice's typical range
        low_hz, high_hz = VOICE_RANGES[voice]
        filtered = _bandpass(shifted_audio, sr, low_hz, high_hz)

        # Write to file
        out_path = output_dir / f"{voice}.wav"
        # soundfile expects (samples, channels)
        sf.write(str(out_path), filtered.T, sr, subtype="PCM_24")
        results[voice] = str(out_path)

    return results


def list_keys() -> list[dict]:
    """Return all 12 chromatic keys with their semitone offsets from C."""
    keys = [
        {"key": "C",  "semitones": 0},
        {"key": "C#/Db", "semitones": 1},
        {"key": "D",  "semitones": 2},
        {"key": "D#/Eb", "semitones": 3},
        {"key": "E",  "semitones": 4},
        {"key": "F",  "semitones": 5},
        {"key": "F#/Gb", "semitones": 6},
        {"key": "G",  "semitones": 7},
        {"key": "G#/Ab", "semitones": 8},
        {"key": "A",  "semitones": 9},
        {"key": "A#/Bb", "semitones": 10},
        {"key": "B",  "semitones": 11},
    ]
    return keys


def detect_key(vocals_path: str) -> dict:
    """
    Estimate the musical key of the vocal track using chroma features.

    Returns:
        {"key": "G", "semitones": 7, "confidence": 0.84}
    """
    audio, sr = librosa.load(vocals_path, mono=True, sr=None)
    chroma = librosa.feature.chroma_cqt(y=audio, sr=sr)
    chroma_mean = chroma.mean(axis=1)
    semitone = int(np.argmax(chroma_mean))
    confidence = float(chroma_mean[semitone] / chroma_mean.sum())
    all_keys = list_keys()
    key_info = all_keys[semitone % 12]
    return {**key_info, "confidence": round(confidence, 3)}
