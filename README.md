# Vocal Harmony Splitter

An AI-powered tool that extracts vocals from any MP3 file or YouTube link and splits them into three harmony parts — **Alto**, **Soprano**, and **Tenor** — with full key transposition support.

---

## Features

| Feature | Details |
|---|---|
| **Input** | MP3 file or YouTube URL |
| **Vocal extraction** | [Demucs](https://github.com/facebookresearch/demucs) (state-of-the-art music source separation) |
| **Voice splitting** | Alto · Soprano · Tenor (pitch-shifted + bandpass filtered) |
| **Key detection** | Automatic chroma-based key detection |
| **Key transposition** | All 12 keys (-11 to +11 semitones, or specify target key by name) |
| **Interface** | CLI + REST API (FastAPI) |

---

## Setup

```bash
# 1. Create a virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# 2. Install dependencies (requires FFmpeg on PATH)
pip install -r requirements.txt

# 3. Install FFmpeg  (macOS)
brew install ffmpeg
# Ubuntu/Debian:  sudo apt install ffmpeg
```

---

## CLI Usage

```bash
# From a YouTube URL (original key)
python cli.py --url "https://youtu.be/VIDEO_ID" --output ./output

# From an MP3 file
python cli.py --file song.mp3 --output ./output

# Transpose up 2 semitones
python cli.py --file song.mp3 --output ./output --key-shift 2

# Transpose to a specific key
python cli.py --file song.mp3 --output ./output --target-key G

# Just detect the key without splitting
python cli.py --file song.mp3 --detect-only

# List all 12 available keys
python cli.py --list-keys
```

### Output

```
output/
└── stems/
    ├── soprano.wav   ← highest part (+4 semitones, 261–1047 Hz)
    ├── alto.wav      ← mid-range reference (0 semitones, 174–698 Hz)
    └── tenor.wav     ← lower part (−5 semitones, 130–523 Hz)
```

---

## REST API

```bash
uvicorn src.api.main:app --reload
# Docs available at http://localhost:8000/docs
```

### Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/keys` | List all 12 keys |
| `POST` | `/process/youtube` | Process a YouTube URL |
| `POST` | `/process/upload` | Upload and process an MP3 |
| `GET` | `/download/{session_id}` | Download stems as ZIP |

### Example — YouTube (curl)

```bash
curl -X POST http://localhost:8000/process/youtube \
  -F "url=https://youtu.be/VIDEO_ID" \
  -F "key_shift=5"
```

### Example — File upload (curl)

```bash
curl -X POST http://localhost:8000/process/upload \
  -F "file=@song.mp3" \
  -F "key_shift=-3"
```

Response:
```json
{
  "session_id": "abc123",
  "detected_key": {"key": "A", "semitones": 9, "confidence": 0.72},
  "applied_shift_semitones": -3,
  "stems": {"alto": "alto.wav", "soprano": "soprano.wav", "tenor": "tenor.wav"},
  "download_url": "/download/abc123"
}
```

---

## Voice Part Ranges

| Voice | Frequency Range | Pitch Shift |
|---|---|---|
| Soprano | C4–C6 (261–1047 Hz) | +4 semitones |
| Alto | F3–F5 (174–698 Hz) | reference (0) |
| Tenor | C3–C5 (130–523 Hz) | −5 semitones |

---

## Running Tests

```bash
pytest tests/ -v
```

---

## Architecture

```
src/
├── core/
│   ├── downloader.py       # YouTube & MP3 loading (yt-dlp)
│   ├── separator.py        # Vocal extraction (Demucs)
│   └── harmony_splitter.py # Pitch shifting + bandpass filtering (librosa)
└── api/
    └── main.py             # FastAPI REST endpoints
cli.py                      # Command-line interface
```
