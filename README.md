# Digital Watermarking Platform

MediaGuard embeds an **invisible, per-recipient watermark** in audio, image and video files, and later
**detects it again** to show which delivery a leaked or suspicious copy came from.

## Goal

When media (tracks, artwork, videos) is delivered to partners, each delivery gets its own hidden
watermark. If a file turns up somewhere it shouldn't, you upload it, the platform extracts the
watermark, looks it up, and tells you which partner and delivery it belongs to.

The aim is that the watermarked file is **the same kind of file as the original** – same format, codec,
and metadata – with only the invisible mark added.

## Architecture

High-level view (renders as a diagram on GitHub and in most Markdown viewers):

```mermaid
flowchart TD
    Operator["Operator (browser)"]
    FE["Frontend<br/>React, port 5173"]
    BE["Backend API<br/>Spring Boot, port 8080"]
    ENG["Watermark engine<br/>FastAPI, port 8000"]
    DB[("PostgreSQL<br/>registry, audit log")]
    FS[("File storage<br/>original and watermarked files")]
    FF["FFmpeg<br/>decode / encode"]

    Operator --> FE
    FE <--> BE
    BE <--> ENG
    BE --> DB
    BE --> FS
    ENG --> FF
```

| Folder | What it is | Tech | Port |
|---|---|---|---|
| `audiotrack-frontend` | Web UI: partners, media assets, deliveries, detection, history | React 19, Vite, MUI | 5173 |
| `audiotrack-backend` | REST API, registry, encryption, storage, audit log | Spring Boot (Java), PostgreSQL | 8080 |
| `mediaguard-engine` | Watermark embedding and extraction | Python, FastAPI, FFmpeg | 8000 |

The frontend calls the backend (the Vite dev server proxies `/api` to port 8080). The backend calls the
engine on `127.0.0.1:8000`. Only the backend touches the database, the stored files and the encryption
key; the engine only processes the files it is sent.

## How it works (end-to-end flow)

```mermaid
sequenceDiagram
    actor Op as Operator
    participant FE as Frontend
    participant BE as Backend API
    participant DB as PostgreSQL
    participant FS as File storage
    participant EN as Engine + FFmpeg

    Note over Op,EN: Setup
    Op->>FE: Add partner, upload media asset
    FE->>BE: POST /api/assets/upload
    BE->>FS: Save original file
    BE->>DB: Save asset record
    Op->>FE: Create delivery (asset to partner)
    FE->>BE: Create delivery
    BE->>DB: Save encrypted payload in watermark registry

    Note over Op,EN: Embed
    Op->>FE: Run watermark processing
    FE->>BE: Process delivery
    BE->>BE: Decrypt payload
    BE->>EN: Original file + payload (/watermarks/.../embed)
    EN-->>BE: Watermarked file
    BE->>FS: Save watermarked file
    BE->>DB: Delivery = WATERMARKED, audit log

    Note over Op,EN: Detect
    Op->>FE: Upload suspect file
    FE->>BE: POST /api/watermarks/detect/(audio|image|video)
    BE->>EN: File (/watermarks/.../extract)
    EN-->>BE: Hidden payload
    BE->>DB: Hash payload, look up registry, save history
    BE-->>FE: Delivery and partner, or no match
```

Step by step:

1. **Setup.** The operator adds a **partner** and uploads a **media asset**. The backend keeps the original
   file in file storage and the record in PostgreSQL.
2. **Delivery.** Creating a delivery (asset to partner) generates a unique 32-bit payload. It is encrypted
   with `MEDIAGUARD_PAYLOAD_ENCRYPTION_KEY` (AES-256-GCM) and saved in the watermark registry.
3. **Embed.** Watermark processing decrypts the payload and sends the original file and the payload to the
   engine (`/watermarks/audio|image|video/embed`). The engine embeds the mark; FFmpeg decodes and re-encodes
   audio and video in the same format.
4. **Store.** The watermarked file returns to the backend and is saved in file storage. The delivery becomes
   `WATERMARKED` and the step is written to the audit log.
5. **Detect.** The operator uploads a suspect file. The backend sends it to the engine
   (`/watermarks/audio|image|video/extract`), which returns the hidden payload.
6. **Match.** The backend hashes the payload (SHA-256) and looks it up in the registry. It reports the
   delivery and partner, or "no match", and records the check in detection history and the audit log.

## Supported formats

### Audio

| Type | Formats | Watermark method |
|---|---|---|
| Lossless | WAV, FLAC, AIFF / AIF | DCT + QIM; bit depth, sample rate, channels kept; silent passages left bit-exact |
| Lossy | MP3, M4A, AAC, OGG | Spread-spectrum, survives the lossy re-encode of its own output |
| Other | WMA, MP4 (audio) | Accepted by the audio endpoints (WMA and MP4 are less tested) |

Output always keeps the original format. Cover art, chapters, tags and (for `.mp4`) video are carried over.
Lossy files need roughly 2 minutes or more of audio for reliable detection.

### Image

| Format | Notes |
|---|---|
| JPEG (`.jpg`, `.jpeg`) | Written directly into DCT coefficients; no re-encode, tables/EXIF/ICC untouched |
| PNG | Mode, bit depth, palette, ICC, EXIF, text chunks kept |
| BMP | Mode and palette kept |
| TIFF (`.tif`, `.tiff`) | Lossless compression kept, DPI/ICC/EXIF, multi-page |
| WebP | Saved lossless so the mark survives; animation kept |
| GIF | Exact colors kept for up to 128 colors (127 with transparency); more colors are reduced |

Limits: 1-bit images are rejected; palette images over 128 colors are rejected; 16-bit RGB PNG is read as 8-bit.

### Video

| Container | Video codecs |
|---|---|
| MP4 | H.264, H.265 (HEVC) |
| MOV | H.264, H.265 (HEVC) |
| MKV | H.264, H.265 (also VP9, AV1, MPEG-4) |
| WebM | VP9, AV1 |
| AVI | MPEG-4 |

The mark goes in both the **picture** and the **first audio track**. Container, codec, profile, bitrate,
frame rate, resolution, color tags, other audio tracks, subtitles, chapters and metadata are kept. The
video and first audio track are re-encoded with the same codec. Upload limit: 4 GB. Picture detection
needs at least 256x256 and the same resolution (no scaling or cropping).

### Upload limits

Video 4 GB; audio and image 500 MB.

## Prerequisites

| Tool | Version | Used by |
|---|---|---|
| Java JDK | 17 or newer | backend |
| Maven | wrapper included (`mvnw`) | backend |
| PostgreSQL | any recent version | backend |
| Node.js | 20 or newer (with npm) | frontend |
| Python | 3.10 or newer | engine |
| FFmpeg + FFprobe | recent build, on `PATH`, with `libx264`, `libx265`, `libvpx-vp9`, `libsvtav1`, `libopus`, `libvorbis`, `libmp3lame` | engine |

Install FFmpeg on Windows with `winget install Gyan.FFmpeg`, then reopen the terminal and check
`ffmpeg -version` and `ffprobe -version`.

## Setup

### 1. Database

Create the database (tables are created automatically on first run):

```sql
CREATE DATABASE audiotrack_db;
```

### 2. Backend configuration

Settings are in `audiotrack-backend/audiotrack-backend/src/main/resources/application.properties`:

| Setting | Default | Change it when |
|---|---|---|
| `spring.datasource.url / username / password` | `localhost:5432/audiotrack_db`, `postgres` | your PostgreSQL differs |
| `spring.security.user.name / password` | `admin` / `admin` | always for non-local use |
| `audiotrack.storage.original` / `.watermarked` | `C:/AudioTrack/audio-storage/...` | you want another storage folder |
| `mediaguard.engine.url` | `http://127.0.0.1:8000` | the engine runs elsewhere |

### 3. Encryption key (`MEDIAGUARD_PAYLOAD_ENCRYPTION_KEY`)

Each delivery's watermark payload is stored encrypted (AES-256-GCM). The backend reads the key from the
environment variable `MEDIAGUARD_PAYLOAD_ENCRYPTION_KEY` and **will not start without it**
(`Could not resolve placeholder 'MEDIAGUARD_PAYLOAD_ENCRYPTION_KEY'`).

The key must be **32 random bytes, Base64-encoded** (a 44-character string ending in `=`).

**Generate a key** (any one of these):

```powershell
# PowerShell
[Convert]::ToBase64String((1..32 | ForEach-Object { Get-Random -Maximum 256 }) -as [byte[]])
```

```powershell
# Python
python -c "import os,base64; print(base64.b64encode(os.urandom(32)).decode())"
```

```bash
# OpenSSL / Git Bash
openssl rand -base64 32
```

**Set it** (pick one):

- **IntelliJ:** Run > Edit Configurations > your Spring Boot config > *Environment variables* >
  `MEDIAGUARD_PAYLOAD_ENCRYPTION_KEY=<your key>`.
- **Current PowerShell window only** (when starting the backend from the terminal):

  ```powershell
  $env:MEDIAGUARD_PAYLOAD_ENCRYPTION_KEY = "<your key>"
  ```

- **Permanently for your Windows user** (then open a new terminal / restart the IDE):

  ```powershell
  setx MEDIAGUARD_PAYLOAD_ENCRYPTION_KEY "<your key>"
  ```

**Rules:**
- Generate it **once** and reuse it. If the key changes or is lost, every stored payload becomes
  undecryptable and past deliveries can no longer be matched.
- Back it up somewhere safe, use a different key per environment, and never commit it. IDE files such as
  `.idea/workspace.xml` can contain it, so keep `.idea/` out of git.
- If the startup error is `Encryption key must be exactly 32 bytes`, the value is not a Base64-encoded
  32-byte key; generate a new one with a command above.

### 4. Frontend configuration

Create `audiotrack-frontend/.env.local` (it is git-ignored):

```
VITE_API_USERNAME=admin
VITE_API_PASSWORD=admin
```

These must match the backend's `spring.security.user` values. Do not use `VITE_` credentials in a
production build; they are readable in the bundle.

### 5. Engine (Python)

Install Python if needed (Windows):

```powershell
winget install --id Python.Python.3.12 --exact
```

Then, from `mediaguard-engine`, create the virtual environment (an isolated folder named `venv` that holds
the engine's packages) and install the requirements:

```powershell
cd mediaguard-engine
python -m venv venv
```

```powershell
.\venv\Scripts\Activate.ps1
```

`Activate.ps1` switches the current terminal to use the venv, so `python` and `pip` refer to it. It is
needed only for the manual commands below; **`start-mediaguard.bat` does not need it**. If PowerShell
blocks the script, run `Set-ExecutionPolicy -Scope Process RemoteSigned` first.

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

The first line updates pip itself; the second installs every pinned package the engine needs. Always use
`requirements.txt`: it is the full, current list (including `jpeglib`, used for JPEG watermarking). A long
`python -m pip install <package>==<version> ...` line is the same thing written out by hand, and goes stale
when a dependency is added.

If you prefer not to activate the venv, call it directly:

```powershell
.\venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 6. Frontend packages

```powershell
cd audiotrack-frontend
npm install
```

This installs everything in `package.json`, including **Vite** (the dev server and bundler, already a
dev dependency). `npm install vite --save-dev` only adds Vite to `package.json`; you do not need it
again after `npm install`.

## Run

Start the three parts, each in its own terminal, **engine first**.

**1. Engine** (port 8000) – **start it with `start-mediaguard.bat`**

```powershell
cd mediaguard-engine
.\start-mediaguard.bat
```

Use the bat file rather than typing the uvicorn command yourself. It:
- runs from its own folder, so it works from anywhere;
- checks that the `venv` exists and stops with a clear message if not;
- uses the venv's Python directly (no activation needed);
- starts the engine on `127.0.0.1:8000`, the address the backend expects.

Keep this window open while you use the project. What the bat file runs is the same as:

```powershell
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

`main:app` is the FastAPI app in `main.py`; `--reload` restarts the engine when code changes
(development); `--host`/`--port` set where it listens. You may see `uvicorn main:app --reload --host
0.0.0.0 --port 8000` elsewhere: `0.0.0.0` also exposes the engine to other machines on your network,
so use it only if you need that and the engine is firewalled. The `No supported WebSocket library`
warning from uvicorn is harmless.

**2. Backend** (port 8080) – run `AudiotrackBackendApplication` from your IDE (with the environment
variable set), or:

```powershell
cd audiotrack-backend\audiotrack-backend
.\mvnw.cmd spring-boot:run
```

**3. Frontend** (port 5173)

```powershell
cd audiotrack-frontend
npm install
npm run dev
```

Open <http://localhost:5173>.

## Using it

1. **Partners** – add the recipients you deliver to.
2. **Media Assets** – upload an audio, image or video file.
3. Create a **delivery** of the asset to a partner, then run **watermark processing**. The watermarked
   copy is stored in the watermarked folder.
4. **Watermark Detection** – upload a suspect file. The result shows whether a watermark was found and,
   if so, the delivery it belongs to.
5. **Detection History** – review past checks.

## Checks

From `mediaguard-engine`:

```powershell
.\venv\Scripts\python.exe tests\roundtrip_check.py   # images and audio
.\venv\Scripts\python.exe tests\video_check.py       # all video containers (takes several minutes)
```

They embed and extract a mark for each format and compare codec, bit depth, sample rate, dimensions,
metadata and size before and after.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Backend fails: `Could not resolve placeholder 'MEDIAGUARD_PAYLOAD_ENCRYPTION_KEY'` | Set the environment variable (see setup step 2). |
| Browser keeps asking for a username/password | The frontend has no `.env.local`; add it and restart `npm run dev`. |
| `I/O error on POST ... 127.0.0.1:8000` | The engine is not running; start it first. |
| Engine says venv not found | Create the venv and install requirements. |
| Audio/video requests fail with HTTP 500 | FFmpeg is not installed or not on `PATH`. |
| `Unsupported media format` on upload | Use a format from the lists above. |
| Lossy audio returns "No watermark detected" | The clip is too short, or was edited or re-encoded after watermarking. |

## Limitations

- The watermark does not survive heavy editing: resizing or cropping images and videos, large pitch or
  speed changes, or very short audio clips.
- Lossy formats are always re-encoded when watermarked (unavoidable when changing the signal).
- Watermarking a video takes a long time; very large files may need longer HTTP timeouts.
- `admin` / `admin` is for local development only.
