"""
Round-trip check: embed + extract for every supported format and compare
attributes before/after.  Run from mediaguard-engine:

    .\\venv\\Scripts\\python.exe tests\\roundtrip_check.py
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from watermark.audio_watermark import AudioWatermark  # noqa: E402
from watermark.image_watermark import ImageWatermark  # noqa: E402

PAYLOAD = "A1B2C3D4"
LOSSY = ("mp3", "m4a", "ogg", "aac")
failures = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  {detail}" if detail and not ok else ""))
    if not ok:
        failures.append(name)


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format",
         "-of", "json", str(path)],
        capture_output=True, text=True, check=True).stdout
    return json.loads(out)


# ----------------------------------------------------------- images

def image_cases(tmp):
    rng = np.random.default_rng(7)
    noise = (rng.random((320, 320, 3)) * 255).astype("uint8")
    smooth = np.tile(np.linspace(0, 255, 320).astype("uint8"), (320, 1))
    photo = np.stack([smooth, smooth.T, smooth[::-1]], axis=2)

    exif = Image.Exif()
    exif[274] = 6  # orientation
    exif[270] = "keep me"

    Image.fromarray(photo).save(tmp / "a.jpg", quality=75, dpi=(300, 300),
                                exif=exif.tobytes())
    Image.fromarray(photo[:, :, 0]).save(tmp / "gray.jpg", quality=90)

    rgb = Image.fromarray(photo)
    rgb.save(tmp / "rgb.png", dpi=(144, 144), exif=exif.tobytes())
    Image.fromarray(np.dstack([photo, noise[:, :, 0]])).save(tmp / "rgba.png")
    Image.fromarray(photo[:, :, 0]).save(tmp / "gray.png")
    Image.fromarray(photo[:, :, 0].astype("uint16") * 257).save(tmp / "g16.png")
    pal = rgb.quantize(colors=64, dither=Image.Dither.NONE)
    pal.save(tmp / "pal.png")
    pal.save(tmp / "pal.bmp")
    rgb.save(tmp / "rgb.bmp")
    rgb.save(tmp / "rgb.tif", compression="tiff_lzw", dpi=(200, 200))
    rgb.save(tmp / "rgb.webp", lossless=True)

    frames = [Image.fromarray(np.roll(photo, 20 * i, axis=1))
              .quantize(colors=100, dither=Image.Dither.NONE) for i in range(3)]
    frames[0].save(tmp / "anim.gif", save_all=True, append_images=frames[1:],
                   duration=[40, 80, 120], loop=3)

    tr = Image.fromarray(photo).quantize(colors=50, dither=Image.Dither.NONE)
    tr.save(tmp / "trans.gif", transparency=0)

    return ["a.jpg", "gray.jpg", "rgb.png", "rgba.png", "gray.png", "g16.png",
            "pal.png", "pal.bmp", "rgb.bmp", "rgb.tif", "rgb.webp",
            "anim.gif", "trans.gif"]


def run_images(tmp):
    for name in image_cases(tmp):
        src, dst = tmp / name, tmp / ("wm_" + name)
        try:
            ImageWatermark.embed_watermark(str(src), str(dst), PAYLOAD)
            got = ImageWatermark.extract_watermark(str(dst))
        except Exception as exc:  # noqa: BLE001
            check(f"image {name}", False, repr(exc))
            continue

        with Image.open(src) as a, Image.open(dst) as b:
            same = (a.format == b.format and a.mode == b.mode
                    and a.size == b.size
                    and getattr(a, "n_frames", 1) == getattr(b, "n_frames", 1))
            meta = all(a.info.get(k) == b.info.get(k)
                       for k in ("dpi", "loop") if k in a.info)
            exif_ok = a.getexif().get(274) == b.getexif().get(274) and \
                a.getexif().get(270) == b.getexif().get(270)
        check(f"image {name}: payload", got == PAYLOAD, got)
        check(f"image {name}: format/mode/size/frames", same,
              f"{a.format,a.mode,a.size} vs {b.format,b.mode,b.size}")
        check(f"image {name}: dpi/loop/exif", meta and exif_ok)

    # JPEG specifics: tables and subsampling untouched.
    import jpeglib
    a = jpeglib.read_dct(str(tmp / "a.jpg"))
    b = jpeglib.read_dct(str(tmp / "wm_a.jpg"))
    check("jpeg: quant tables identical", (a.qt == b.qt).all())
    check("jpeg: subsampling identical", (a.samp_factor == b.samp_factor).all())
    check("jpeg: chroma coefficients identical",
          (a.Cb == b.Cb).all() and (a.Cr == b.Cr).all())


# ------------------------------------------------------------ audio

SR = 44100
SILENCE = (SR * 40, SR * 44)


def make_audio(tmp):
    t = np.arange(SR * 120) / SR
    rng = np.random.default_rng(3)
    f = np.fft.rfftfreq(t.size, 1 / SR)
    pink = np.fft.irfft(
        np.fft.rfft(rng.standard_normal(t.size)) / np.sqrt(np.maximum(f, 50)),
        t.size)
    pink /= np.abs(pink).max()
    sig = (0.25 * pink * (0.5 + 0.5 * np.sin(2 * np.pi * 0.7 * t) ** 2)
           + 0.2 * np.sin(2 * np.pi * 440 * t))
    sig[SILENCE[0]:SILENCE[1]] = 0.0  # digital silence
    stereo = np.column_stack([sig, sig * 0.8]).astype("float32")
    sf.write(tmp / "src24.wav", stereo, SR, subtype="PCM_24")
    sf.write(tmp / "a24.flac", stereo, SR, subtype="PCM_24")
    sf.write(tmp / "a16.flac", stereo, SR, subtype="PCM_16")
    sf.write(tmp / "a24.wav", stereo, SR, subtype="PCM_24")

    # cover art
    Image.fromarray((rng.random((64, 64, 3)) * 255).astype("uint8")).save(tmp / "cover.jpg")
    base = ["ffmpeg", "-y", "-v", "error", "-i", str(tmp / "src24.wav"),
            "-i", str(tmp / "cover.jpg"), "-map", "0:a", "-map", "1:v",
            "-metadata", "title=Keep Title", "-metadata", "artist=Keep Artist",
            "-disposition:v", "attached_pic", "-c:v", "copy"]
    subprocess.run(base + ["-c:a", "libmp3lame", "-b:a", "128k", str(tmp / "a.mp3")], check=True)
    subprocess.run(base + ["-c:a", "aac", "-b:a", "96k", str(tmp / "a.m4a")], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(tmp / "src24.wav"),
                    "-c:a", "libvorbis", "-b:a", "96k", str(tmp / "a.ogg")], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(tmp / "src24.wav"),
                    "-c:a", "aac", "-b:a", "96k", str(tmp / "a.aac")], check=True)
    return ["a24.wav", "a24.flac", "a16.flac", "a.mp3", "a.m4a", "a.ogg", "a.aac"]


def run_audio(tmp):
    for name in make_audio(tmp):
        src, dst = tmp / name, tmp / ("wm_" + name)
        lossy = name.endswith(LOSSY)
        try:
            AudioWatermark.embed_watermark(str(src), str(dst), PAYLOAD)
            got = AudioWatermark.extract_watermark(str(dst))
        except Exception as exc:  # noqa: BLE001
            check(f"audio {name}", False, repr(exc))
            continue

        pa, pb = probe(src), probe(dst)
        sa = next(s for s in pa["streams"] if s["codec_type"] == "audio")
        sb = next(s for s in pb["streams"] if s["codec_type"] == "audio")

        check(f"audio {name}: payload", got == PAYLOAD, got)
        for key in ("codec_name", "sample_rate", "channels", "sample_fmt",
                    "bits_per_raw_sample"):
            check(f"audio {name}: {key}", sa.get(key) == sb.get(key),
                  f"{sa.get(key)} vs {sb.get(key)}")
        # Raw .aac (ADTS) has no gapless info, so encoder padding adds a
        # few tens of ms; everything else must match closely.
        limit = 0.15 if name.endswith(".aac") else 0.05
        delta = abs(float(pa["format"]["duration"]) - float(pb["format"]["duration"]))
        check(f"audio {name}: duration within {int(limit * 1000)} ms",
              delta < limit, f"{delta:.3f}s")
        tags_a = {k.lower(): v for k, v in pa["format"].get("tags", {}).items()}
        tags_b = {k.lower(): v for k, v in pb["format"].get("tags", {}).items()}
        check(f"audio {name}: title/artist tags",
              all(tags_a.get(k) == tags_b.get(k) for k in ("title", "artist") if k in tags_a))
        vid_a = [s for s in pa["streams"] if s["codec_type"] == "video"]
        vid_b = [s for s in pb["streams"] if s["codec_type"] == "video"]
        check(f"audio {name}: cover art kept", len(vid_a) == len(vid_b))

        if lossy:
            try:
                AudioWatermark.extract_watermark(str(src))
                check(f"audio {name}: unmarked file rejected", False)
            except ValueError as exc:
                check(f"audio {name}: unmarked file rejected",
                      "No watermark" in str(exc), str(exc))
        else:
            orig, _ = sf.read(src, dtype="float32")
            new, _ = sf.read(dst, dtype="float32")
            lo, hi = SILENCE[0] + 4096, SILENCE[1] - 4096
            check(f"audio {name}: silence bit-exact",
                  np.array_equal(orig[lo:hi], new[lo:hi]))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        run_images(Path(d))
        run_audio(Path(d))
    print(f"\n{len(failures)} failure(s)")
    sys.exit(1 if failures else 0)
