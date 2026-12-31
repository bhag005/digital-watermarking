"""
Video check: for each supported container/codec, make a clip, watermark it,
extract, and compare stream attributes.  Run from mediaguard-engine:

    .\\venv\\Scripts\\python.exe tests\\video_check.py [mp4-h264 ...]
"""
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from watermark.video_watermark import VideoWatermark  # noqa: E402

PAYLOAD = "A1B2C3D4"

# name -> (extension, video args, audio args)
CASES = {
    "mp4-h264": (".mp4", ["-c:v", "libx264", "-b:v", "1500k"], ["-c:a", "aac", "-b:a", "128k"]),
    "mp4-h265": (".mp4", ["-c:v", "libx265", "-b:v", "1200k", "-tag:v", "hvc1"], ["-c:a", "aac", "-b:a", "128k"]),
    "mkv-h264": (".mkv", ["-c:v", "libx264", "-b:v", "1500k"], ["-c:a", "libopus", "-b:a", "96k"]),
    "mkv-h265": (".mkv", ["-c:v", "libx265", "-b:v", "1200k"], ["-c:a", "aac", "-b:a", "128k"]),
    "mov-h264": (".mov", ["-c:v", "libx264", "-b:v", "1500k"], ["-c:a", "aac", "-b:a", "128k"]),
    "mov-h265": (".mov", ["-c:v", "libx265", "-b:v", "1200k", "-tag:v", "hvc1"], ["-c:a", "aac", "-b:a", "128k"]),
    "webm-vp9": (".webm", ["-c:v", "libvpx-vp9", "-b:v", "1200k"], ["-c:a", "libopus", "-b:a", "96k"]),
    "webm-av1": (".webm", ["-c:v", "libsvtav1", "-b:v", "1000k"], ["-c:a", "libvorbis", "-b:a", "96k"]),
    "avi-mpeg4": (".avi", ["-c:v", "mpeg4", "-b:v", "1500k", "-vtag", "XVID"], ["-c:a", "libmp3lame", "-b:a", "128k"]),
}

failures = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  {detail}" if detail and not ok else ""))
    if not ok:
        failures.append(name)


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        capture_output=True, text=True, check=True).stdout
    data = json.loads(out)
    v = next(s for s in data["streams"] if s["codec_type"] == "video")
    a = next(s for s in data["streams"] if s["codec_type"] == "audio")
    return v, a, data["format"]


def make_clip(path, vargs, aargs):
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error",
         "-f", "lavfi", "-i", "mandelbrot=size=640x360:rate=25,noise=alls=12:allf=t",
         "-f", "lavfi", "-i", "anoisesrc=d=12:c=pink:a=0.2",
         "-t", "12", "-pix_fmt", "yuv420p", "-metadata", "title=Keep Title"] + vargs + aargs + [str(path)],
        check=True)


def run(name, tmp):
    ext, vargs, aargs = CASES[name]
    src, dst = tmp / f"{name}{ext}", tmp / f"wm_{name}{ext}"
    make_clip(src, vargs, aargs)

    start = time.time()
    try:
        VideoWatermark.embed_watermark(str(src), str(dst), PAYLOAD)
        result = VideoWatermark.extract_watermark(str(dst))
    except Exception as exc:  # noqa: BLE001
        check(f"{name}", False, repr(exc))
        return
    print(f"     {name}: {time.time() - start:.0f}s, picture z={result['picture']['confidence']}, "
          f"sound={result['sound']}")

    check(f"{name}: payload", result["payload"] == PAYLOAD, str(result))
    check(f"{name}: picture mark", result["picture"]["detected"]
          and result["picture"]["payload"] == PAYLOAD, str(result["picture"]))
    check(f"{name}: sound mark", result["sound"]["payload"] == PAYLOAD, str(result["sound"]))

    try:
        VideoWatermark.extract_watermark(str(src))
        check(f"{name}: unmarked video rejected", False)
    except ValueError as exc:
        check(f"{name}: unmarked video rejected", "No watermark" in str(exc), str(exc))

    va, aa, fa = probe(src)
    vb, ab, fb = probe(dst)
    for key in ("codec_name", "profile", "pix_fmt", "width", "height",
                "avg_frame_rate", "color_range", "sample_aspect_ratio"):
        check(f"{name}: video {key}", va.get(key) == vb.get(key), f"{va.get(key)} vs {vb.get(key)}")
    for key in ("codec_name", "sample_rate", "channels"):
        check(f"{name}: audio {key}", aa.get(key) == ab.get(key), f"{aa.get(key)} vs {ab.get(key)}")
    ratio = float(fb["size"]) / float(fa["size"])
    check(f"{name}: size within 30%", 0.7 < ratio < 1.3, f"{ratio:.2f}x")
    check(f"{name}: duration within 0.2s",
          abs(float(fa["duration"]) - float(fb["duration"])) < 0.2)
    check(f"{name}: title tag kept",
          fb.get("tags", {}).get("title") == "Keep Title" or fb.get("tags", {}).get("TITLE") == "Keep Title")


if __name__ == "__main__":
    names = sys.argv[1:] or list(CASES)
    with tempfile.TemporaryDirectory() as d:
        for n in names:
            run(n, Path(d))
    print(f"\n{len(failures)} failure(s)")
    sys.exit(1 if failures else 0)
