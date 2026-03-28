"""FastAPI application for the Vocal Harmony Splitter."""
import os
import tempfile
import zipfile
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse

from src.core.downloader import download_youtube, load_audio_file
from src.core.harmony_splitter import detect_key, list_keys, split_harmony
from src.core.separator import extract_vocals

app = FastAPI(
    title="Vocal Harmony Splitter",
    description=(
        "Extract vocals from an MP3 or YouTube link, then split them into "
        "Alto, Soprano, and Tenor parts — in any key."
    ),
    version="1.0.0",
)

WORK_DIR = Path(os.getenv("WORK_DIR", "/tmp/vocal_harmony_work"))


@app.get("/keys", summary="List all available musical keys")
def get_keys():
    """Return all 12 chromatic keys and their semitone offsets."""
    return {"keys": list_keys()}


@app.post("/process/youtube", summary="Process a YouTube link")
def process_youtube(
    url: Annotated[str, Form()],
    key_shift: Annotated[int, Form(ge=-11, le=11)] = 0,
):
    """
    Download audio from a YouTube URL, extract vocals, and split into
    Alto / Soprano / Tenor stems.

    - **url**: YouTube video URL
    - **key_shift**: Semitone transposition (-11 to +11). 0 = original key.
    """
    session_dir = WORK_DIR / _make_session()
    try:
        audio_path = download_youtube(url, str(session_dir / "download"))
        return _run_pipeline(audio_path, session_dir, key_shift)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/process/upload", summary="Upload an MP3 file")
async def process_upload(
    file: Annotated[UploadFile, File()],
    key_shift: Annotated[int, Form(ge=-11, le=11)] = 0,
):
    """
    Upload an MP3 file, extract vocals, and split into Alto / Soprano / Tenor.

    - **file**: MP3 audio file
    - **key_shift**: Semitone transposition (-11 to +11). 0 = original key.
    """
    if not file.filename or not file.filename.lower().endswith(".mp3"):
        raise HTTPException(status_code=400, detail="Only MP3 files are accepted.")

    session_dir = WORK_DIR / _make_session()
    upload_dir = session_dir / "upload"
    upload_dir.mkdir(parents=True, exist_ok=True)
    mp3_path = upload_dir / file.filename

    contents = await file.read()
    mp3_path.write_bytes(contents)

    try:
        return _run_pipeline(str(mp3_path), session_dir, key_shift)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/download/{session_id}", summary="Download all stems as a ZIP")
def download_stems(session_id: str):
    """Download the Alto, Soprano, and Tenor WAV files as a single ZIP archive."""
    stems_dir = WORK_DIR / session_id / "stems"
    if not stems_dir.exists():
        raise HTTPException(status_code=404, detail="Session not found.")

    zip_path = WORK_DIR / session_id / "stems.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for wav in stems_dir.glob("*.wav"):
            zf.write(wav, wav.name)

    return FileResponse(
        str(zip_path),
        media_type="application/zip",
        filename="harmony_stems.zip",
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_session() -> str:
    import uuid
    return uuid.uuid4().hex


def _run_pipeline(audio_path: str, session_dir: Path, key_shift: int) -> dict:
    vocals_dir = session_dir / "vocals"
    stems_dir = session_dir / "stems"

    vocals_path = extract_vocals(audio_path, str(vocals_dir))
    detected = detect_key(vocals_path)
    stems = split_harmony(vocals_path, str(stems_dir), key_shift_semitones=key_shift)

    return {
        "session_id": session_dir.name,
        "detected_key": detected,
        "applied_shift_semitones": key_shift,
        "stems": {name: Path(path).name for name, path in stems.items()},
        "download_url": f"/download/{session_dir.name}",
    }
