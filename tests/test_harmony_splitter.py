"""Tests for harmony splitting and key detection logic."""
import numpy as np
import soundfile as sf
import pytest
from pathlib import Path

from src.core.harmony_splitter import detect_key, list_keys, split_harmony, VOICE_SHIFTS


@pytest.fixture
def sine_wav(tmp_path):
    """Generate a simple 440 Hz (A4) sine wave WAV for testing."""
    sr = 22050
    duration = 3.0
    t = np.linspace(0, duration, int(sr * duration), endpoint=False)
    audio = 0.5 * np.sin(2 * np.pi * 440 * t)
    path = tmp_path / "test_vocals.wav"
    sf.write(str(path), audio, sr)
    return str(path)


def test_list_keys_returns_12():
    keys = list_keys()
    assert len(keys) == 12
    assert keys[0]["key"] == "C"
    assert keys[0]["semitones"] == 0


def test_voice_shifts_defined():
    assert set(VOICE_SHIFTS.keys()) == {"soprano", "alto", "tenor"}
    assert VOICE_SHIFTS["alto"] == 0   # alto is the reference voice
    assert VOICE_SHIFTS["soprano"] > 0
    assert VOICE_SHIFTS["tenor"] < 0


def test_split_harmony_creates_three_files(sine_wav, tmp_path):
    stems = split_harmony(sine_wav, str(tmp_path / "stems"), key_shift_semitones=0)
    assert set(stems.keys()) == {"soprano", "alto", "tenor"}
    for voice, path in stems.items():
        assert Path(path).exists(), f"{voice} file missing: {path}"
        assert Path(path).stat().st_size > 0


def test_split_harmony_with_key_shift(sine_wav, tmp_path):
    stems = split_harmony(sine_wav, str(tmp_path / "stems_shifted"), key_shift_semitones=5)
    for voice, path in stems.items():
        assert Path(path).exists()


def test_detect_key_returns_valid_key(sine_wav):
    result = detect_key(sine_wav)
    valid_keys = {k["key"] for k in list_keys()}
    assert result["key"] in valid_keys
    assert 0.0 <= result["confidence"] <= 1.0
    assert -1 <= result["semitones"] <= 11
