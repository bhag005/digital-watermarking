# MediaGuard Engine

Python (FastAPI) service that embeds and detects watermarks. Runs on `127.0.0.1:8000` and is called by `audiotrack-backend`.

## Prerequisites

- **Python 3.x** (with `venv`)
- **FFmpeg** (provides both `ffmpeg` and `ffprobe`), installed and available on `PATH`.
  It is a system program, not a pip package, so it is not in `requirements.txt`.

  ```powershell
  winget install Gyan.FFmpeg
  ```

  Reopen the terminal afterwards and verify with `ffmpeg -version` and `ffprobe -version`.
  Without it, audio embed/detect requests fail with a 500 error.

## Setup

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run

```powershell
.\start-mediaguard.bat
```

The `No supported WebSocket library detected` warning from uvicorn is harmless.

## Video watermarking

`POST /watermarks/video/embed` (file + 8-hex `payload`) and `POST /watermarks/video/extract`.

| Container | Video codecs |
|---|---|
| MP4, MOV | H.264, H.265 |
| MKV | H.264, H.265 (also VP9, AV1, MPEG-4) |
| WebM | VP9, AV1 |
| AVI | MPEG-4 |

- The mark goes in both the picture (luma blocks) and the first audio track. The video is re-encoded
  with the same codec, profile, bitrate, frame rate, resolution and color tags; other audio tracks,
  subtitles, chapters and metadata are copied.
- Needs ffmpeg with `libx264`, `libx265`, `libvpx-vp9`, `libsvtav1` and `mpeg4` (the Gyan full build has them).
- Limits: the picture mark needs at least 256x256 and the same resolution when read back (no scaling
  or cropping); RGB/odd pixel formats are converted to 4:2:0; variable-frame-rate sources become
  constant-rate; videos with no audio carry only the picture mark.
- Check: `.\venv\Scripts\python.exe tests\video_check.py`
