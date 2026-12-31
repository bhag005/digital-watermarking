
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from pathlib import Path
from uuid import uuid4
from PIL import Image, UnidentifiedImageError
import subprocess

from watermark.image_watermark import ImageWatermark
from watermark.audio_watermark import AudioWatermark
from watermark.video_watermark import VideoWatermark


app = FastAPI(
    title="MediaGuard Watermark Engine",
    description="Invisible media watermarking and tracking service",
    version="1.2.0"
)

BASE_DIR = Path(__file__).resolve().parent
PROCESSED_DIR = BASE_DIR / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

MAX_UPLOAD_SIZE = 500 * 1024 * 1024
MAX_VIDEO_UPLOAD_SIZE = 4 * 1024 * 1024 * 1024

SUPPORTED_VIDEO_FORMATS = {".mp4", ".mkv", ".mov", ".webm", ".avi"}

VIDEO_MEDIA_TYPES = {
    ".mp4": "video/mp4",
    ".mkv": "video/x-matroska",
    ".mov": "video/quicktime",
    ".webm": "video/webm",
    ".avi": "video/x-msvideo",
}

SUPPORTED_AUDIO_FORMATS = {
    ".wav",
    ".mp3",
    ".m4a",
    ".aac",
    ".flac",
    ".ogg",
    ".wma",
    ".aiff",
    ".aif",
    ".mp4"
}

SUPPORTED_IMAGE_FORMATS = {
    ".png", ".jpg", ".jpeg", ".webp",
    ".bmp", ".tif", ".tiff", ".gif"
}

AUDIO_MEDIA_TYPES = {
    ".wav": "audio/wav",
    ".mp3": "audio/mpeg",
    ".m4a": "audio/mp4",
    ".aac": "audio/aac",
    ".flac": "audio/flac",
    ".ogg": "audio/ogg",
    ".wma": "audio/x-ms-wma",
    ".aiff": "audio/aiff",
    ".aif": "audio/aiff",
    ".mp4": "audio/mp4"
}

IMAGE_MEDIA_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".bmp": "image/bmp",
    ".tif": "image/tiff",
    ".tiff": "image/tiff",
    ".gif": "image/gif"
}


# VALIDATION HELPERS

async def read_upload(file: UploadFile) -> bytes:
    content = await file.read(MAX_UPLOAD_SIZE + 1)

    if not content:
        raise HTTPException(400, "Uploaded file is empty")

    if len(content) > MAX_UPLOAD_SIZE:
        raise HTTPException(413, "File exceeds the 500 MB limit")

    return content


async def save_video_upload(file: UploadFile, path: Path):
    """Stream a video upload to disk (videos are too big for memory)."""

    size = 0

    with open(path, "wb") as target:
        while chunk := await file.read(1024 * 1024):
            size += len(chunk)

            if size > MAX_VIDEO_UPLOAD_SIZE:
                raise HTTPException(413, "Video exceeds the 4 GB limit")

            target.write(chunk)

    if size == 0:
        raise HTTPException(400, "Uploaded file is empty")


def validate_payload(payload: str):
    if len(payload) != 8:
        raise HTTPException(
            400,
            "Payload must contain exactly 8 hexadecimal characters"
        )

    try:
        int(payload, 16)
    except ValueError:
        raise HTTPException(
            400,
            "Payload must contain hexadecimal characters only"
        )


def validate_image(input_path: Path):
    try:
        with Image.open(input_path) as image:
            image.verify()

    except (UnidentifiedImageError, OSError, ValueError):
        raise HTTPException(
            400,
            "Invalid or unsupported image content"
        )


# HOME AND HEALTH

@app.get("/")
def home():
    return {
        "message": "MediaGuard Engine is running",
        "status": "success"
    }


@app.get("/health")
def health_check():
    return {
        "service": "MediaGuard Engine",
        "status": "healthy"
    }


# AUDIO WATERMARK EMBEDDING

@app.post("/watermarks/audio/embed")
async def embed_audio_watermark(
    file: UploadFile = File(...),
    payload: str = Form(...)
):
    validate_payload(payload)

    extension = Path(file.filename or "").suffix.lower()

    if extension not in SUPPORTED_AUDIO_FORMATS:
        raise HTTPException(400, "Unsupported audio format")

    request_id = uuid4().hex

    input_path = BASE_DIR / f"audio_input_{request_id}{extension}"
    output_path = (
        PROCESSED_DIR / f"watermarked_audio_{request_id}{extension}"
    )

    try:
        content = await read_upload(file)
        input_path.write_bytes(content)

        # Pass the original input to AudioWatermark.
        # Its read_audio method handles format conversion.
        AudioWatermark.embed_watermark(
            str(input_path),
            str(output_path),
            payload.upper()
        )

        if not output_path.exists():
            raise ValueError("Watermarked audio output was not created")

        return FileResponse(
            path=output_path,
            media_type=AUDIO_MEDIA_TYPES[extension],
            filename=output_path.name
        )

    except HTTPException:
        raise

    except subprocess.TimeoutExpired:
        raise HTTPException(408, "Audio conversion timed out")

    except Exception as exception:
        raise HTTPException(
            500,
            f"Audio watermarking failed: {str(exception)}"
        )

    finally:
        input_path.unlink(missing_ok=True)


# AUDIO WATERMARK EXTRACTION

@app.post("/watermarks/audio/extract")
async def extract_audio_watermark(file: UploadFile = File(...)):

    extension = Path(file.filename or "").suffix.lower()

    if extension not in SUPPORTED_AUDIO_FORMATS:
        raise HTTPException(400, "Unsupported audio format")

    request_id = uuid4().hex

    input_path = BASE_DIR / f"audio_extract_{request_id}{extension}"

    try:
        content = await read_upload(file)
        input_path.write_bytes(content)

        # Pass the original file to AudioWatermark.
        # Embedding and extraction use the same audio reading pipeline.
        payload = AudioWatermark.extract_watermark(
            str(input_path)
        )

        return {
            "message": "Audio watermark extraction completed",
            "payload": payload
        }

    except HTTPException:
        raise

    except subprocess.TimeoutExpired:
        raise HTTPException(408, "Audio extraction timed out")

    except Exception as exception:
        raise HTTPException(
            500,
            f"Audio extraction failed: {str(exception)}"
        )

    finally:
        input_path.unlink(missing_ok=True)


# IMAGE WATERMARK EMBEDDING

@app.post("/watermarks/image/embed")
async def embed_image_watermark(
    file: UploadFile = File(...),
    payload: str = Form(...),
    output_format: str = Form(None)
):
    validate_payload(payload)

    input_extension = Path(file.filename or "").suffix.lower()
    # The original format is always kept; output_format is ignored.
    output_extension = input_extension

    if input_extension not in SUPPORTED_IMAGE_FORMATS:
        raise HTTPException(400, "Unsupported input image format")

    request_id = uuid4().hex

    input_path = BASE_DIR / f"image_input_{request_id}{input_extension}"

    output_path = (
        PROCESSED_DIR / f"watermarked_{request_id}{output_extension}"
    )

    try:
        content = await read_upload(file)
        input_path.write_bytes(content)

        validate_image(input_path)

        ImageWatermark.embed_watermark(
            str(input_path),
            str(output_path),
            payload.upper()
        )

        if not output_path.exists():
            raise ValueError("Watermarked image output was not created")

        return FileResponse(
            path=output_path,
            media_type=IMAGE_MEDIA_TYPES[output_extension],
            filename=output_path.name
        )

    except HTTPException:
        raise

    except Exception as exception:
        raise HTTPException(
            500,
            f"Image watermarking failed: {str(exception)}"
        )

    finally:
        input_path.unlink(missing_ok=True)


# IMAGE WATERMARK EXTRACTION

@app.post("/watermarks/image/extract")
async def extract_image_watermark(file: UploadFile = File(...)):

    extension = Path(file.filename or "").suffix.lower()

    if extension not in SUPPORTED_IMAGE_FORMATS:
        raise HTTPException(400, "Unsupported image format")

    request_id = uuid4().hex

    input_path = BASE_DIR / f"image_extract_{request_id}{extension}"

    try:
        content = await read_upload(file)
        input_path.write_bytes(content)

        validate_image(input_path)

        payload = ImageWatermark.extract_watermark(
            str(input_path)
        )

        return {
            "message": "Image watermark extraction completed",
            "payload": payload
        }

    except HTTPException:
        raise

    except Exception as exception:
        raise HTTPException(
            500,
            f"Image extraction failed: {str(exception)}"
        )

    finally:
        input_path.unlink(missing_ok=True)


# VIDEO WATERMARK EMBEDDING

@app.post("/watermarks/video/embed")
async def embed_video_watermark(
    file: UploadFile = File(...),
    payload: str = Form(...)
):
    validate_payload(payload)

    extension = Path(file.filename or "").suffix.lower()

    if extension not in SUPPORTED_VIDEO_FORMATS:
        raise HTTPException(400, "Unsupported video format")

    request_id = uuid4().hex

    input_path = BASE_DIR / f"video_input_{request_id}{extension}"
    output_path = (
        PROCESSED_DIR / f"watermarked_video_{request_id}{extension}"
    )

    try:
        await save_video_upload(file, input_path)

        await run_in_threadpool(
            VideoWatermark.embed_watermark,
            str(input_path),
            str(output_path),
            payload.upper()
        )

        return FileResponse(
            path=output_path,
            media_type=VIDEO_MEDIA_TYPES[extension],
            filename=output_path.name
        )

    except HTTPException:
        raise

    except ValueError as exception:
        raise HTTPException(400, str(exception))

    except Exception as exception:
        raise HTTPException(
            500,
            f"Video watermarking failed: {str(exception)}"
        )

    finally:
        input_path.unlink(missing_ok=True)


# VIDEO WATERMARK EXTRACTION

@app.post("/watermarks/video/extract")
async def extract_video_watermark(file: UploadFile = File(...)):

    extension = Path(file.filename or "").suffix.lower()

    if extension not in SUPPORTED_VIDEO_FORMATS:
        raise HTTPException(400, "Unsupported video format")

    input_path = BASE_DIR / f"video_extract_{uuid4().hex}{extension}"

    try:
        await save_video_upload(file, input_path)

        result = await run_in_threadpool(
            VideoWatermark.extract_watermark, str(input_path)
        )

        return {
            "message": "Video watermark extraction completed",
            **result
        }

    except HTTPException:
        raise

    except ValueError as exception:
        raise HTTPException(400, str(exception))

    except Exception as exception:
        raise HTTPException(
            500,
            f"Video extraction failed: {str(exception)}"
        )

    finally:
        input_path.unlink(missing_ok=True)
