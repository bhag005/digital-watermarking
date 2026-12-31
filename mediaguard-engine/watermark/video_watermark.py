import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.ndimage import uniform_filter

from watermark.audio_watermark import AudioWatermark


class VideoWatermark:
    """
    Watermarks both the picture and the soundtrack of a video file.

    Picture: a static, key-dependent pattern of tiny luma offsets on 8x8
    blocks. Each of the 32 payload bits owns a random set of blocks. The
    offset size is chosen per bit from the video's own content ("informed
    embedding") so the mark clears the host's noise. Detection averages the
    block means over time and correlates them with the pattern; the result
    is compared with 64 wrong keys, so a clean video is rejected.

    Sound: the existing audio watermark is applied to the first audio
    stream, which is re-encoded with the same codec.

    The container, codec, profile, bitrate, frame rate, resolution, pixel
    format, color tags, other audio/subtitle streams, chapters and metadata
    are carried over. The picture must be re-encoded (that is unavoidable
    when changing pixels); the video stream is the only thing re-encoded
    besides the first audio track.
    """

    BLOCK = 8
    SEED = 20261225
    TARGET_Z = 6.0
    A_MIN = 1.5
    A_MAX = 2.5              # luma levels at 8-bit (kept low: no visible patches)
    TEX_LOW_STEPS = (50, 35, 20, 0)  # flat-block cut-off percentiles, tried in order
    MIN_ENERGY_PER_BIT = 60.0        # weighted blocks each bit needs
    TEX_HIGH_PCT = 95        # blocks at/above this percentile get the full mark
    REF_BLOCKS_PER_BIT = 300  # picture size at which A_MIN/A_MAX apply as-is
    NULL_KEYS = 64
    MIN_BLOCKS_PER_BIT = 32
    SAMPLE_EVERY = 5         # analyse every Nth frame
    FRAME_MIN_Z = 1.7        # mean |z| over 32 bits to accept the picture mark

    CONTAINERS = {
        ".mp4": {"h264", "hevc"},
        ".mkv": {"h264", "hevc", "vp9", "av1", "mpeg4"},
        ".mov": {"h264", "hevc"},
        ".webm": {"vp9", "av1"},
        ".avi": {"mpeg4"},
    }

    # pix_fmt -> (chroma width shift, chroma height shift, bytes per sample)
    PIX_FORMATS = {
        "yuv420p": (1, 1, 1), "yuvj420p": (1, 1, 1),
        "yuv422p": (1, 0, 1), "yuvj422p": (1, 0, 1),
        "yuv444p": (0, 0, 1), "yuvj444p": (0, 0, 1),
        "yuv420p10le": (1, 1, 2), "yuv422p10le": (1, 0, 2),
        "yuv444p10le": (0, 0, 2),
    }

    AUDIO_ENCODERS = {
        "aac": "aac", "mp3": "libmp3lame", "opus": "libopus",
        "vorbis": "libvorbis", "ac3": "ac3", "eac3": "eac3",
        "mp2": "mp2", "flac": "flac", "alac": "alac",
    }

    # ---------------------------------------------------------
    # PROBING
    # ---------------------------------------------------------

    @staticmethod
    def _probe(path):

        result = subprocess.run(
            ["ffprobe", "-v", "error", "-show_streams", "-show_format",
             "-of", "json", str(path)],
            capture_output=True, text=True, timeout=120
        )

        if result.returncode != 0:
            raise ValueError("Unable to inspect video: " + result.stderr[-500:])

        data = json.loads(result.stdout or "{}")

        streams = data.get("streams", [])

        video = next(
            (s for s in streams
             if s.get("codec_type") == "video"
             and not s.get("disposition", {}).get("attached_pic")),
            None
        )

        if video is None:
            raise ValueError("No video stream was found")

        audio = next(
            (s for s in streams if s.get("codec_type") == "audio"), None
        )

        if not VideoWatermark._int(video.get("bit_rate")):
            total = VideoWatermark._int(data.get("format", {}).get("bit_rate"))

            if total:
                audio_rate = 0

                if audio is not None:
                    audio_rate = (
                        VideoWatermark._int(audio.get("bit_rate"))
                        or VideoWatermark._int(
                            (audio.get("tags") or {}).get("BPS")
                        )
                        or 128000
                    )

                video["bit_rate"] = str(max(total - audio_rate, total // 2))

        return video, audio

    @staticmethod
    def _int(value):
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _frame_rate(video):

        for key in ("avg_frame_rate", "r_frame_rate"):
            value = video.get(key) or ""
            try:
                num, den = value.split("/")
                if int(num) > 0 and int(den) > 0:
                    return value
            except ValueError:
                continue

        return "25/1"

    @staticmethod
    def _pix_format(video):

        pix_fmt = video.get("pix_fmt")

        if pix_fmt in VideoWatermark.PIX_FORMATS:
            return pix_fmt

        return "yuv420p"

    @staticmethod
    def _frame_bytes(width, height, pix_fmt):

        sx, sy, bps = VideoWatermark.PIX_FORMATS[pix_fmt]

        cw = -(-width // (1 << sx))
        ch = -(-height // (1 << sy))

        return bps * (width * height + 2 * cw * ch)

    # ---------------------------------------------------------
    # FRAME I/O
    # ---------------------------------------------------------

    @staticmethod
    def _decode_command(path, pix_fmt, sample):

        command = [
            "ffmpeg", "-v", "error", "-noautorotate",
            "-i", str(path), "-map", "0:v:0",
            "-an", "-sn", "-dn",
            "-fps_mode", "passthrough",
        ]

        if sample:
            command += [
                "-vf",
                f"select=not(mod(n\\,{VideoWatermark.SAMPLE_EVERY}))",
            ]

        return command + ["-f", "rawvideo", "-pix_fmt", pix_fmt, "-"]

    @staticmethod
    def _read_frames(command, frame_bytes):

        process = subprocess.Popen(
            command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
        )

        try:
            while True:
                buffer = process.stdout.read(frame_bytes)

                if len(buffer) < frame_bytes:
                    break

                yield buffer
        finally:
            process.stdout.close()
            process.wait()

    @staticmethod
    def _luma(buffer, width, height, pix_fmt):

        bps = VideoWatermark.PIX_FORMATS[pix_fmt][2]

        dtype = np.uint8 if bps == 1 else np.dtype("<u2")

        return np.frombuffer(
            buffer, dtype=dtype, count=width * height
        ).reshape(height, width)

    # ---------------------------------------------------------
    # PICTURE MARK
    # ---------------------------------------------------------

    @staticmethod
    def _layout(blocks_h, blocks_w, key=0):
        """Return (carrier[h, w] of +-1, set_id[h, w] in 0..31 or -1)."""

        rng = np.random.default_rng(VideoWatermark.SEED + key)

        count = blocks_h * blocks_w
        per_bit = count // AudioWatermark.PAYLOAD_BITS

        order = rng.permutation(count)
        carrier = rng.choice(np.array([-1.0, 1.0]), size=count)

        set_id = np.full(count, -1, dtype=np.int64)

        for k in range(AudioWatermark.PAYLOAD_BITS):
            set_id[order[k * per_bit:(k + 1) * per_bit]] = k

        return (
            carrier.reshape(blocks_h, blocks_w),
            set_id.reshape(blocks_h, blocks_w),
        )

    @staticmethod
    def _high_pass(mean_map):
        return mean_map - uniform_filter(mean_map, size=5, mode="reflect")

    @staticmethod
    def _grid(width, height):

        blocks_h = height // VideoWatermark.BLOCK
        blocks_w = width // VideoWatermark.BLOCK

        if (
            blocks_h * blocks_w
            < VideoWatermark.MIN_BLOCKS_PER_BIT * AudioWatermark.PAYLOAD_BITS
        ):
            raise ValueError("Video resolution is too small for watermarking")

        return blocks_h, blocks_w

    @staticmethod
    def _mean_map(path, width, height, pix_fmt):
        """Average 8x8 block means of the luma over the sampled frames."""

        blocks_h, blocks_w = VideoWatermark._grid(width, height)
        block = VideoWatermark.BLOCK

        total = np.zeros((blocks_h, blocks_w), dtype=np.float64)
        texture = np.zeros((blocks_h, blocks_w), dtype=np.float64)
        frames = 0

        frame_bytes = VideoWatermark._frame_bytes(width, height, pix_fmt)

        for buffer in VideoWatermark._read_frames(
            VideoWatermark._decode_command(path, pix_fmt, True), frame_bytes
        ):
            luma = VideoWatermark._luma(buffer, width, height, pix_fmt)

            cropped = luma[:blocks_h * block, :blocks_w * block]

            tiles = cropped.reshape(
                blocks_h, block, blocks_w, block
            ).astype(np.float64)

            total += tiles.mean(axis=(1, 3))
            texture += tiles.std(axis=(1, 3))

            frames += 1

        if frames == 0:
            raise ValueError("Unable to decode any video frames")

        return total / frames, texture / frames

    @staticmethod
    def _weights(texture, pix_fmt):
        """
        0..1 per block: how much mark the local texture can hide. Judged
        against the video's own texture, so a dark, hazy film and a busy
        one are both handled: the flatter half of the picture (smooth walls,
        sky, letterbox bars) carries no mark, where a block pattern would
        show; the most textured blocks carry the full mark.
        """

        high = float(np.percentile(texture, VideoWatermark.TEX_HIGH_PCT))

        # Skip as much of the flat half as the picture size allows: small
        # pictures have too few blocks to spare, so they use more of them.
        for percentile in VideoWatermark.TEX_LOW_STEPS:

            low = max(float(np.percentile(texture, percentile)), 1.0)

            weights = np.clip(
                (texture - low) / (max(high, low + 1.0) - low), 0.0, 1.0
            )

            if (
                float((weights ** 2).sum()) / AudioWatermark.PAYLOAD_BITS
                >= VideoWatermark.MIN_ENERGY_PER_BIT
            ):
                break

        return weights

    @staticmethod
    def _plan_offsets(mean_map, texture, bits, pix_fmt):
        """Per-block luma offsets (informed, texture-weighted embedding)."""

        blocks_h, blocks_w = mean_map.shape

        carrier, set_id = VideoWatermark._layout(blocks_h, blocks_w)

        weights = VideoWatermark._weights(texture, pix_fmt)

        high_pass = VideoWatermark._high_pass(mean_map)
        sigma = float(high_pass.std()) + 1e-6

        scale = 4.0 if VideoWatermark.PIX_FORMATS[pix_fmt][2] == 2 else 1.0

        # Big pictures give every bit many blocks to average over, so they
        # need a much fainter mark; small ones need a stronger one.
        per_bit = blocks_h * blocks_w / AudioWatermark.PAYLOAD_BITS

        size_factor = float(np.clip(
            np.sqrt(VideoWatermark.REF_BLOCKS_PER_BIT / per_bit), 0.9, 4.0
        ))

        offsets = np.zeros((blocks_h, blocks_w))

        for k in range(AudioWatermark.PAYLOAD_BITS):

            mask = set_id == k

            w = weights[mask]
            energy = float((w ** 2).sum())

            if energy < 1e-6:
                raise ValueError(
                    "Video is too flat to carry a picture watermark"
                )

            sign = 1.0 if bits[k] else -1.0

            host = float((w * carrier[mask] * high_pass[mask]).sum())

            needed = (
                VideoWatermark.TARGET_Z * sigma * np.sqrt(energy)
                - sign * host
            ) / energy

            amplitude = float(np.clip(
                needed,
                VideoWatermark.A_MIN * size_factor,
                VideoWatermark.A_MAX * size_factor,
            )) * scale

            offsets[mask] = amplitude * sign * carrier[mask] * w

        return offsets

    @staticmethod
    def _detect_picture(mean_map, texture, pix_fmt):
        """Return (payload_hex, mean |z|)."""

        blocks_h, blocks_w = mean_map.shape

        high_pass = VideoWatermark._high_pass(mean_map)
        weights = VideoWatermark._weights(texture, pix_fmt)

        def scores(key):
            carrier, set_id = VideoWatermark._layout(blocks_h, blocks_w, key)

            weighted = weights * carrier * high_pass

            return np.array([
                weighted[set_id == k].sum()
                for k in range(AudioWatermark.PAYLOAD_BITS)
            ])

        real = scores(0)

        null = np.concatenate([
            scores(key) for key in range(1, VideoWatermark.NULL_KEYS + 1)
        ])

        z = (real - null.mean()) / (null.std() + 1e-12)

        bits = (z > 0).astype(np.uint8)

        payload = format(int("".join(map(str, bits)), 2), "08X")

        return payload, float(np.mean(np.abs(z)))

    # ---------------------------------------------------------
    # ENCODER SETTINGS (keep the original codec attributes)
    # ---------------------------------------------------------

    @staticmethod
    def _video_encoder_args(video, extension, pix_fmt):

        codec = video.get("codec_name")
        bit_rate = VideoWatermark._int(video.get("bit_rate"))

        def rate(crf_args):
            return ["-b:v", str(bit_rate)] if bit_rate else crf_args

        if codec == "h264":
            args = ["-c:v", "libx264", "-preset", "medium"]
            args += rate(["-crf", "18"])

            profile = (video.get("profile") or "").lower().replace(" ", "")
            profile = {"constrainedbaseline": "baseline"}.get(profile, profile)

            if profile in {
                "baseline", "main", "high", "high10", "high422", "high444"
            } or profile == "high444predictive":
                args += ["-profile:v", (
                    "high444" if profile == "high444predictive" else profile
                )]

        elif codec == "hevc":
            args = ["-c:v", "libx265", "-preset", "medium",
                    "-x265-params", "log-level=error"]
            args += rate(["-crf", "20"])

            if extension in {".mp4", ".mov"}:
                args += ["-tag:v", "hvc1"]

        elif codec == "vp9":
            args = ["-c:v", "libvpx-vp9", "-row-mt", "1",
                    "-deadline", "good", "-cpu-used", "4"]
            args += rate(["-b:v", "0", "-crf", "30"])

        elif codec == "av1":
            args = ["-c:v", "libsvtav1", "-preset", "8"]
            args += rate(["-crf", "30"])

        else:  # mpeg4
            args = ["-c:v", "mpeg4"]
            args += rate(["-qscale:v", "3"])

            tag = video.get("codec_tag_string") or ""

            if len(tag) == 4 and tag.isalnum():
                args += ["-vtag", tag]

        args += ["-pix_fmt", pix_fmt]

        for key, flag in (
            ("color_range", "-color_range"),
            ("color_space", "-colorspace"),
            ("color_primaries", "-color_primaries"),
            ("color_transfer", "-color_trc"),
        ):
            value = video.get(key)

            # RGB matrices (gbr) are not valid for a YUV encode.
            if value and value not in {"unknown", "gbr", "rgb"}:
                args += [flag, value]

        sar = video.get("sample_aspect_ratio")

        if sar and sar not in {"0:1", "N/A"} and ":" in sar:
            args += ["-vf", "setsar=" + sar.replace(":", "/")]

        return args

    @staticmethod
    def _rotation(video):

        for item in video.get("side_data_list", []) or []:
            if "rotation" in item:
                return int(item["rotation"])

        return 0

    # ---------------------------------------------------------
    # PICTURE PIPELINE
    # ---------------------------------------------------------

    @staticmethod
    def _embed_picture(input_path, video_out, video, offsets, pix_fmt):

        width = int(video["width"])
        height = int(video["height"])

        block = VideoWatermark.BLOCK
        blocks_h, blocks_w = offsets.shape

        bps = VideoWatermark.PIX_FORMATS[pix_fmt][2]
        maximum = 255 if bps == 1 else 1023

        pattern = np.kron(offsets, np.ones((block, block)))

        frame_bytes = VideoWatermark._frame_bytes(width, height, pix_fmt)

        command = [
            "ffmpeg", "-y", "-v", "error",
            "-f", "rawvideo", "-pix_fmt", pix_fmt,
            "-s", f"{width}x{height}",
            "-framerate", VideoWatermark._frame_rate(video),
        ]

        rotation = VideoWatermark._rotation(video)

        if rotation:
            command += ["-display_rotation", str(rotation)]

        command += ["-i", "-"]
        command += VideoWatermark._video_encoder_args(
            video, Path(video_out).suffix.lower(), pix_fmt
        )
        command += [str(video_out)]

        with tempfile.TemporaryFile() as error_log:

            encoder = subprocess.Popen(
                command, stdin=subprocess.PIPE, stderr=error_log
            )

            try:
                for buffer in VideoWatermark._read_frames(
                    VideoWatermark._decode_command(
                        input_path, pix_fmt, False
                    ),
                    frame_bytes,
                ):
                    luma = VideoWatermark._luma(
                        buffer, width, height, pix_fmt
                    )

                    marked = luma.astype(np.float32)

                    marked[:blocks_h * block, :blocks_w * block] += pattern

                    marked = np.clip(np.rint(marked), 0, maximum).astype(
                        luma.dtype
                    )

                    try:
                        encoder.stdin.write(marked.tobytes())
                        encoder.stdin.write(buffer[luma.nbytes:])
                    except BrokenPipeError:
                        break  # encoder died; its log is reported below

            finally:
                try:
                    encoder.stdin.close()
                except BrokenPipeError:
                    pass

                encoder.wait()

            if encoder.returncode != 0 or not Path(video_out).exists():
                error_log.seek(0)
                raise ValueError(
                    "Video encoding failed: "
                    + error_log.read().decode(errors="replace")[-1500:]
                )

    # ---------------------------------------------------------
    # SOUND
    # ---------------------------------------------------------

    @staticmethod
    def _audio_is_lossy(audio):

        codec = audio.get("codec_name") or ""

        return not (codec in {"flac", "alac"} or codec.startswith("pcm_"))

    @staticmethod
    def _audio_encoder(audio):

        codec = audio.get("codec_name") or ""

        if codec.startswith("pcm_"):
            return codec

        if codec in VideoWatermark.AUDIO_ENCODERS:
            return VideoWatermark.AUDIO_ENCODERS[codec]

        raise ValueError(f"Unsupported audio codec in video: {codec}")

    @staticmethod
    def _embed_audio(input_path, audio_out, audio, payload, workdir):

        samples, sample_rate, _ = AudioWatermark.read_audio(
            input_path, check_format=False
        )

        marked = AudioWatermark.embed_array(
            samples, payload, VideoWatermark._audio_is_lossy(audio)
        )

        master = Path(workdir) / "audio_master.wav"

        sf.write(str(master), marked, sample_rate, subtype="FLOAT")

        command = [
            "ffmpeg", "-y", "-v", "error", "-i", str(master),
            "-c:a", VideoWatermark._audio_encoder(audio),
        ]

        bit_rate = VideoWatermark._int(audio.get("bit_rate"))

        if bit_rate and VideoWatermark._audio_is_lossy(audio):
            command += ["-b:a", str(bit_rate)]

        command += ["-ar", str(sample_rate), str(audio_out)]

        result = subprocess.run(
            command, capture_output=True, text=True, timeout=1800
        )

        if result.returncode != 0 or not Path(audio_out).exists():
            raise ValueError(
                "Audio encoding failed: " + result.stderr[-1000:]
            )

    # ---------------------------------------------------------
    # PUBLIC API
    # ---------------------------------------------------------

    @staticmethod
    def validate(path, extension):

        video, audio = VideoWatermark._probe(path)

        allowed = VideoWatermark.CONTAINERS.get(extension)

        if allowed is None:
            raise ValueError("Unsupported video container")

        if video.get("codec_name") not in allowed:
            raise ValueError(
                f"{extension} with codec {video.get('codec_name')} is not "
                f"supported (supported: {', '.join(sorted(allowed))})"
            )

        return video, audio

    @staticmethod
    def embed_watermark(input_path, output_path, payload):

        payload = payload.upper()

        bits_value = AudioWatermark.validate_payload(payload)

        bits = [int(b) for b in format(bits_value, "032b")]

        input_path = Path(input_path)
        output_path = Path(output_path)

        extension = output_path.suffix.lower()

        if input_path.suffix.lower() != extension:
            raise ValueError("Output extension must match the original")

        video, audio = VideoWatermark.validate(input_path, extension)

        pix_fmt = VideoWatermark._pix_format(video)

        width, height = int(video["width"]), int(video["height"])

        with tempfile.TemporaryDirectory() as workdir:

            mean_map, texture = VideoWatermark._mean_map(
                input_path, width, height, pix_fmt
            )

            offsets = VideoWatermark._plan_offsets(
                mean_map, texture, bits, pix_fmt
            )

            video_tmp = Path(workdir) / f"video{extension}"

            VideoWatermark._embed_picture(
                input_path, video_tmp, video, offsets, pix_fmt
            )

            audio_tmp = None

            if audio is not None:
                audio_tmp = Path(workdir) / "audio.mka"

                VideoWatermark._embed_audio(
                    input_path, audio_tmp, audio, payload, workdir
                )

            command = [
                "ffmpeg", "-y", "-v", "error",
                "-i", str(input_path), "-i", str(video_tmp),
            ]

            if audio_tmp:
                command += ["-i", str(audio_tmp)]

            command += ["-map", "1:v:0"]

            if audio_tmp:
                command += ["-map", "2:a:0", "-map", "0:a", "-map", "-0:a:0"]
            else:
                command += ["-map", "0:a?"]

            command += [
                "-map", "0:s?", "-map", "0:t?",
                "-c", "copy",
                "-map_metadata", "0", "-map_chapters", "0",
                "-map_metadata:s:v:0", "0:s:v:0",
            ]

            if audio_tmp:
                command += ["-map_metadata:s:a:0", "0:s:a:0"]

            command += [str(output_path)]

            result = subprocess.run(
                command, capture_output=True, text=True, timeout=3600
            )

            if result.returncode != 0 or not output_path.exists():
                raise ValueError("Video muxing failed: " + result.stderr[-1500:])

        return str(output_path)

    @staticmethod
    def extract_watermark(input_path):
        """Return a dict with the picture and sound results."""

        input_path = Path(input_path)

        video, audio = VideoWatermark.validate(
            input_path, input_path.suffix.lower()
        )

        pix_fmt = VideoWatermark._pix_format(video)

        width, height = int(video["width"]), int(video["height"])

        mean_map, texture = VideoWatermark._mean_map(
            input_path, width, height, pix_fmt
        )

        picture_payload, picture_confidence = (
            VideoWatermark._detect_picture(mean_map, texture, pix_fmt)
        )

        picture = {
            "detected": picture_confidence >= VideoWatermark.FRAME_MIN_Z,
            "payload": picture_payload,
            "confidence": round(picture_confidence, 2),
        }

        sound = {"detected": False, "payload": None}

        if audio is not None:
            try:
                sound = {
                    "detected": True,
                    "payload": AudioWatermark.extract_watermark(
                        input_path,
                        lossy=VideoWatermark._audio_is_lossy(audio),
                        check_format=False,
                    ),
                }
            except ValueError:
                pass

        if picture["detected"]:
            payload = picture["payload"]
        elif sound["detected"]:
            payload = sound["payload"]
        else:
            raise ValueError("No watermark detected in the video")

        return {
            "payload": payload,
            "picture": picture,
            "sound": sound,
            "consistent": (
                not (picture["detected"] and sound["detected"])
                or picture["payload"] == sound["payload"]
            ),
        }
