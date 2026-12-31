import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.fft import dct, idct


class AudioWatermark:
    """
    MediaGuard Audio Watermarking using DCT + QIM.

    Features:
    - 32-bit hexadecimal watermark payload.
    - DCT + QIM embedding and extraction.
    - Fixed QIM step for consistent extraction.
    - Silence-aware watermark embedding.
    - Preserves sample rate and channel count.
    - Preserves original duration for lossless formats.
    - Retains original codec where supported.
    """

    PAYLOAD_BITS = 32
    BLOCK_SIZE = 4096
    PAIRS_PER_BIT = 3

    RANDOM_SEED = 20261223

    # Fixed QIM configuration
    QIM_STEP = 0.015

    # Silence detection threshold
    SILENCE_RMS_THRESHOLD = 0.0005

    SUPPORTED_FORMATS = {
        ".wav", ".mp3", ".m4a", ".aac", ".flac",
        ".ogg", ".wma", ".aiff", ".aif",".mp4",
    }

    CODEC_ENCODER_MAP = {
        "mp3": "libmp3lame",
        "aac": "aac",
        "flac": "flac",
        "vorbis": "libvorbis",
        "opus": "libopus",
        "wmav2": "wmav2",
        "wma": "wmav2",
        "alac": "alac",
        "pcm_s16le": "pcm_s16le",
        "pcm_s24le": "pcm_s24le",
        "pcm_s32le": "pcm_s32le",
        "pcm_f32le": "pcm_f32le",
        "pcm_f64le": "pcm_f64le",
        "pcm_s16be": "pcm_s16be",
        "pcm_s24be": "pcm_s24be",
        "pcm_u8": "pcm_u8",
        "pcm_alaw": "pcm_alaw",
        "pcm_mulaw": "pcm_mulaw",
    }

    EXTENSION_ENCODER_MAP = {
        ".wav": "pcm_s16le",
        ".mp3": "libmp3lame",
        ".m4a": "aac",
        ".mp4": "aac",
        ".aac": "aac",
        ".flac": "flac",
        ".ogg": "libvorbis",
        ".wma": "wmav2",
        ".aiff": "pcm_s16be",
        ".aif": "pcm_s16be",
    }

    # =========================================================
    # PAYLOAD VALIDATION
    # =========================================================

    @staticmethod
    def validate_payload(payload):

        if not isinstance(payload, str) or len(payload) != 8:
            raise ValueError(
                "Payload must be exactly 8 hexadecimal characters"
            )

        try:
            return int(payload, 16)

        except ValueError as exc:
            raise ValueError(
                "Payload must contain hexadecimal characters only"
            ) from exc

    # =========================================================
    # AUDIO METADATA
    # =========================================================

    @staticmethod
    def _has_video(input_path):
        """True if the file has a video stream (cover art or real video)."""

        result = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-select_streams", "v",
                "-show_entries", "stream=index",
                "-of", "csv=p=0",
                str(input_path),
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )

        return result.returncode == 0 and bool(result.stdout.strip())

    @staticmethod
    def probe_audio(input_path):

        command = [
            "ffprobe",
            "-v", "error",
            "-select_streams", "a:0",
            "-show_entries",
            (
                "stream=codec_name,sample_rate,channels,"
                "channel_layout,bit_rate,sample_fmt,bits_per_sample,"
                "bits_per_raw_sample:"
                "format=bit_rate"
            ),
            "-of", "json",
            str(input_path),
        ]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=60,
        )

        if result.returncode != 0:
            raise ValueError(
                "Unable to inspect original audio: "
                + result.stderr[-1000:]
            )

        data = json.loads(result.stdout or "{}")

        streams = data.get("streams", [])

        if not streams:
            raise ValueError("No audio stream was found")

        stream = streams[0]
        format_info = data.get("format", {})

        bitrate = (
            stream.get("bit_rate")
            or format_info.get("bit_rate")
        )

        try:
            bitrate = (
                int(bitrate)
                if bitrate not in (None, "N/A")
                else None
            )

        except (TypeError, ValueError):
            bitrate = None

        return {
            "has_video": AudioWatermark._has_video(input_path),
            "codec_name": stream.get("codec_name"),
            "sample_rate": (
                int(stream["sample_rate"])
                if stream.get("sample_rate")
                else None
            ),
            "channels": (
                int(stream["channels"])
                if stream.get("channels")
                else None
            ),
            "channel_layout": stream.get("channel_layout"),
            "bit_rate": bitrate,
            "sample_fmt": stream.get("sample_fmt"),
            "bits_per_sample": stream.get("bits_per_sample"),
            "bits_per_raw_sample": stream.get("bits_per_raw_sample"),
        }

    # =========================================================
    # AUDIO READING
    # =========================================================

    @staticmethod
    def read_audio(input_path, check_format=True):

        input_path = Path(input_path)

        if (
            check_format
            and input_path.suffix.lower()
            not in AudioWatermark.SUPPORTED_FORMATS
        ):
            raise ValueError("Unsupported audio format")

        metadata = AudioWatermark.probe_audio(input_path)

        with tempfile.TemporaryDirectory() as temp_dir:

            temporary_wav = Path(temp_dir) / "decoded.wav"

            command = [
                "ffmpeg",
                "-y",
                "-i", str(input_path),
                "-map", "0:a:0",
                "-vn",
                "-c:a", "pcm_f32le",
                "-f", "wav",
                str(temporary_wav),
            ]

            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=300,
            )

            if result.returncode != 0 or not temporary_wav.exists():
                raise ValueError(
                    "Audio decoding failed: "
                    + result.stderr[-1000:]
                )

            audio, sample_rate = sf.read(
                str(temporary_wav),
                dtype="float32",
                always_2d=False,
            )

        if audio.size == 0:
            raise ValueError("Audio file is empty")

        return audio, sample_rate, metadata

    # =========================================================
    # AUDIO VALIDATION
    # =========================================================

    @staticmethod
    def prepare_audio(audio):

        audio = np.asarray(audio, dtype=np.float32)

        if audio.ndim not in (1, 2) or audio.size == 0:
            raise ValueError("Invalid audio data")

        if not np.all(np.isfinite(audio)):
            raise ValueError("Audio contains invalid samples")

        return audio

    # =========================================================
    # FREQUENCY PAIR GENERATION
    # =========================================================

    @staticmethod
    def get_frequency_pairs():

        rng = np.random.default_rng(
            AudioWatermark.RANDOM_SEED
        )

        first_bins = np.arange(64, 1800, 2)

        rng.shuffle(first_bins)

        required = (
            AudioWatermark.PAYLOAD_BITS
            * AudioWatermark.PAIRS_PER_BIT
        )

        selected = first_bins[:required]

        pairs = np.column_stack(
            (selected, selected + 1)
        )

        return pairs.reshape(
            AudioWatermark.PAYLOAD_BITS,
            AudioWatermark.PAIRS_PER_BIT,
            2,
        )

    # =========================================================
    # BLOCK PROCESSING
    # =========================================================

    @staticmethod
    def split_into_blocks(channel):

        block_size = AudioWatermark.BLOCK_SIZE

        padding = (
            block_size - len(channel) % block_size
        ) % block_size

        padded = np.pad(channel, (0, padding))

        blocks = padded.reshape(-1, block_size)

        return blocks, len(channel)

    # =========================================================
    # SILENCE DETECTION
    # =========================================================

    @staticmethod
    def get_active_blocks(channel):

        blocks, _ = AudioWatermark.split_into_blocks(channel)

        rms_values = np.sqrt(
            np.mean(
                blocks.astype(np.float64) ** 2,
                axis=1
            )
        )

        return (
            rms_values >= AudioWatermark.SILENCE_RMS_THRESHOLD
        )

    # =========================================================
    # DCT + QIM EMBEDDING
    # =========================================================

    @staticmethod
    def embed_block(block, bits, pairs):

        # Normalize each block so QIM decisions are independent of block gain.
        block = np.asarray(block, dtype=np.float64)
        block_rms = float(np.sqrt(np.mean(block * block)))
        if block_rms < 1e-12:
            return block.astype(np.float32)

        normalized_block = block / block_rms
        coefficients = dct(
            normalized_block,
            type=2,
            norm="ortho"
        )

        step = AudioWatermark.QIM_STEP

        for bit_index in range(
            AudioWatermark.PAYLOAD_BITS
        ):

            bit = int(bits[bit_index])

            for pair_index in range(
                AudioWatermark.PAIRS_PER_BIT
            ):

                bin_a, bin_b = pairs[
                    bit_index,
                    pair_index
                ]

                difference = (
                    coefficients[bin_a]
                    - coefficients[bin_b]
                )

                lattice_index = np.rint(
                    (difference / step - bit) / 2.0
                )

                target = (
                    2.0 * lattice_index + bit
                ) * step

                adjustment = (
                    target - difference
                ) / 2.0

                coefficients[bin_a] += adjustment
                coefficients[bin_b] -= adjustment

        reconstructed = idct(
            coefficients,
            type=2,
            norm="ortho"
        ) * block_rms

        # Limit only blocks that would exceed full scale. Extraction uses
        # the same RMS-normalized domain, so this gain correction is compatible.
        peak = float(np.max(np.abs(reconstructed)))
        if peak > 0.999999:
            reconstructed *= (0.999999 / peak)

        return reconstructed.astype(np.float32)

    # =========================================================
    # DCT + QIM EXTRACTION
    # =========================================================

    @staticmethod
    def extract_block(block, pairs):

        # Match the normalized embedding domain. This also tolerates the
        # per-block peak protection applied during embedding.
        block = np.asarray(block, dtype=np.float64)
        block_rms = float(np.sqrt(np.mean(block * block)))
        if block_rms < 1e-12:
            raise ValueError("Cannot extract watermark from a silent block")

        normalized_block = block / block_rms
        coefficients = dct(
            normalized_block,
            type=2,
            norm="ortho"
        )

        step = AudioWatermark.QIM_STEP

        recovered = np.zeros(
            AudioWatermark.PAYLOAD_BITS,
            dtype=np.uint8
        )

        for bit_index in range(
            AudioWatermark.PAYLOAD_BITS
        ):

            votes = []

            for pair_index in range(
                AudioWatermark.PAIRS_PER_BIT
            ):

                bin_a, bin_b = pairs[
                    bit_index,
                    pair_index
                ]

                difference = (
                    coefficients[bin_a]
                    - coefficients[bin_b]
                )

                lattice_index = int(
                    np.rint(difference / step)
                )

                votes.append(lattice_index % 2)

            recovered[bit_index] = (
                1
                if sum(votes) > AudioWatermark.PAIRS_PER_BIT // 2
                else 0
            )

        return recovered

    # =========================================================
    # MULTI-CHANNEL WATERMARK EMBEDDING
    # =========================================================

    @staticmethod
    def _encode_channels(audio, bits, pairs):

        was_mono = audio.ndim == 1

        channels = (
            audio[:, np.newaxis]
            if was_mono
            else audio
        )

        output_channels = []

        for channel_index in range(channels.shape[1]):

            channel = channels[:, channel_index]

            blocks, original_length = (
                AudioWatermark.split_into_blocks(channel)
            )

            active_blocks = (
                AudioWatermark.get_active_blocks(channel)
            )

            if not np.any(active_blocks):
                raise ValueError(
                    "No audio blocks exceed the silence threshold"
                )

            output_blocks = blocks.copy()

            for block_index, block in enumerate(blocks):

                if not active_blocks[block_index]:
                    continue

                output_blocks[block_index] = (
                    AudioWatermark.embed_block(
                        block,
                        bits,
                        pairs
                    )
                )

            output_channels.append(
                output_blocks.reshape(-1)[:original_length]
            )

        result = np.column_stack(output_channels)

        return result[:, 0] if was_mono else result

    # =========================================================
    # ENCODER SELECTION
    # =========================================================

    @staticmethod
    def _select_encoder(output_extension, metadata):

        original_codec = metadata.get("codec_name")

        encoder = AudioWatermark.CODEC_ENCODER_MAP.get(
            original_codec
        )

        if output_extension in {".wav", ".aiff", ".aif"}:

            if encoder and encoder.startswith("pcm_"):
                return encoder

        elif output_extension == ".flac":
            return "flac"

        elif output_extension == ".mp3":
            return "libmp3lame"

        elif output_extension in {".m4a", ".mp4"}:

            if encoder in {"aac", "alac"}:
                return encoder

            return "aac"

        elif output_extension == ".aac":
            return "aac"

        elif output_extension == ".ogg":

            if encoder in {"libvorbis", "libopus"}:
                return encoder

            return "libvorbis"

        elif output_extension == ".wma":
            return "wmav2"

        return AudioWatermark.EXTENSION_ENCODER_MAP[
            output_extension
        ]

    # =========================================================
    # AUDIO EXPORT
    # =========================================================

    @staticmethod
    def _export_audio(
        watermarked,
        sample_rate,
        output_path,
        original_path,
        metadata,
    ):

        output_path = Path(output_path)

        output_extension = output_path.suffix.lower()

        output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        expected_frames = int(watermarked.shape[0])

        expected_channels = (
            1 if watermarked.ndim == 1
            else int(watermarked.shape[1])
        )

        with tempfile.TemporaryDirectory() as temp_dir:

            master_wav = (
                Path(temp_dir) / "watermarked_master.wav"
            )

            sf.write(
                str(master_wav),
                watermarked,
                sample_rate,
                subtype="FLOAT"
            )

            encoder = AudioWatermark._select_encoder(
                output_extension,
                metadata
            )

            command = [
                "ffmpeg",
                "-y",
                "-i", str(master_wav),
                "-i", str(original_path),
                "-map", "0:a:0",
                "-map_metadata", "1",
                "-map_chapters", "1",
            ]

            # Carry cover art (or the video of an .mp4) over unchanged.
            if (
                metadata.get("has_video")
                and output_extension in {".mp3", ".m4a", ".flac", ".mp4"}
            ):
                command.extend(["-map", "1:v?", "-c:v", "copy"])

                if output_extension != ".mp4":
                    command.extend(["-disposition:v", "attached_pic"])

            else:
                command.append("-vn")

            command.extend(["-c:a", encoder])

            bitrate = metadata.get("bit_rate")

            if (
                bitrate
                and output_extension not in {
                    ".wav", ".aiff", ".aif", ".flac"
                }
            ):

                command.extend([
                    "-b:a",
                    str(bitrate)
                ])

            # The master is 32-bit float; without this FLAC defaults to
            # 32-bit and the file roughly doubles. Match the original depth.
            if (
                output_extension == ".flac"
                and metadata.get("sample_fmt") in {"s16", "s32"}
            ):
                command.extend(["-sample_fmt", metadata["sample_fmt"]])

                # 24-bit FLAC is reported as s32; keep the 24-bit depth.
                raw_bits = metadata.get("bits_per_raw_sample")
                if metadata["sample_fmt"] == "s32" and raw_bits in {"24", 24}:
                    command.extend(["-bits_per_raw_sample", "24"])

            command.extend([
                "-ar",
                str(sample_rate)
            ])

            command.append(str(output_path))

            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=300
            )

            if (
                result.returncode != 0
                or not output_path.exists()
            ):

                raise ValueError(
                    "Audio export failed: "
                    + result.stderr[-1500:]
                )

        # Strict validation for lossless formats.
        if output_extension in {
            ".wav", ".aiff", ".aif", ".flac"
        }:

            check_audio, check_rate = sf.read(
                str(output_path),
                dtype="float32",
                always_2d=True
            )

            if check_rate != sample_rate:

                output_path.unlink(missing_ok=True)

                raise ValueError(
                    "Output sample rate does not match original"
                )

            if len(check_audio) != expected_frames:

                output_path.unlink(missing_ok=True)

                raise ValueError(
                    f"Frame-count mismatch. Expected "
                    f"{expected_frames}, got {len(check_audio)}"
                )

            if check_audio.shape[1] != expected_channels:

                output_path.unlink(missing_ok=True)

                raise ValueError(
                    "Output channel count does not match original"
                )

        return str(output_path)

    # =========================================================
    # SPREAD-SPECTRUM WATERMARK (LOSSY FORMATS)
    # =========================================================
    #
    # Every STFT frame carries all 32 bits. Bit k owns a private, randomly
    # chosen set of frequency-bin groups; each group gets a tiny
    # pseudo-random gain change (+/- SS_ALPHA) whose sign follows the bit
    # and a secret code that changes every SS_HOLD frames (period
    # SS_PERIOD). Detection correlates the log-magnitude spectrum with the
    # same code over the whole file, trying every code phase, so it needs
    # no frame alignment: codec start delay, trimming and gain changes do
    # not matter. The time-varying code also cancels any steady host
    # spectrum that would otherwise bias the result.

    LOSSY_FORMATS = {".mp3", ".m4a", ".aac", ".ogg", ".wma", ".mp4"}

    SS_FRAME = 2048
    SS_HOP = 512
    SS_BIN_LOW = 24
    SS_BIN_HIGH = 600
    SS_GROUP = 4
    SS_ALPHA = 0.15
    SS_PERIOD = 16
    SS_HOLD = 8
    SS_MIN_T = 12.0         # mean |t| over the 32 bits needed to accept
    SS_SEED = 20261224

    @staticmethod
    def _ss_layout():
        """Return (carrier[P, bins], bit_sign_map[bins], sets[32])."""

        rng = np.random.default_rng(AudioWatermark.SS_SEED)

        group = AudioWatermark.SS_GROUP
        low = AudioWatermark.SS_BIN_LOW
        high = AudioWatermark.SS_BIN_HIGH
        period = AudioWatermark.SS_PERIOD

        group_count = (high - low) // group
        per_bit = group_count // AudioWatermark.PAYLOAD_BITS

        shuffled = rng.permutation(group_count)

        # Balanced over the period (equal +1 and -1) so any steady host
        # spectrum cancels out of the correlation.
        balanced = np.array([1.0, -1.0] * (period // 2))

        group_signs = np.column_stack([
            rng.permutation(balanced) for _ in range(group_count)
        ])

        carrier = np.zeros((period, high))

        for g in range(group_count):
            carrier[:, low + g * group:low + (g + 1) * group] = (
                group_signs[:, g:g + 1]
            )

        sets = []

        for k in range(AudioWatermark.PAYLOAD_BITS):
            groups = shuffled[k * per_bit:(k + 1) * per_bit]
            sets.append(np.concatenate([
                np.arange(low + g * group, low + (g + 1) * group)
                for g in groups
            ]))

        return carrier, sets

    @staticmethod
    def _ss_frames(channel):

        frame = AudioWatermark.SS_FRAME
        hop = AudioWatermark.SS_HOP

        padded = np.pad(channel.astype(np.float64), (frame, frame + hop))
        count = 1 + (len(padded) - frame) // hop

        index = (
            np.arange(count)[:, None] * hop + np.arange(frame)[None, :]
        )

        return padded, padded[index], np.hanning(frame + 1)[:-1]

    @staticmethod
    def _ss_active(raw_frames):

        rms = np.sqrt(np.mean(raw_frames ** 2, axis=1))

        return rms >= AudioWatermark.SILENCE_RMS_THRESHOLD

    @staticmethod
    def _ss_embed_channel(channel, bits):

        frame = AudioWatermark.SS_FRAME
        hop = AudioWatermark.SS_HOP
        high = AudioWatermark.SS_BIN_HIGH

        carrier, sets = AudioWatermark._ss_layout()

        bit_sign = np.zeros(high)

        for k, bins in enumerate(sets):
            bit_sign[bins] = 1.0 if bits[k] else -1.0

        padded, frames, window = AudioWatermark._ss_frames(channel)

        active = AudioWatermark._ss_active(frames)

        code = (
            np.arange(len(frames)) // AudioWatermark.SS_HOLD
        ) % AudioWatermark.SS_PERIOD

        gains = np.ones((len(frames), frame // 2 + 1))

        gains[:, :high] = 1.0 + (
            AudioWatermark.SS_ALPHA * carrier[code] * bit_sign
        )

        spectra = np.fft.rfft(frames * window, axis=1)
        spectra[active] *= gains[active]

        rebuilt = np.fft.irfft(spectra, n=frame, axis=1) * window

        output = np.zeros(len(padded))
        norm = np.zeros(len(padded))

        for number in range(len(frames)):
            start = number * hop
            output[start:start + frame] += rebuilt[number]
            norm[start:start + frame] += window ** 2

        norm[norm < 1e-9] = 1.0

        output = (output / norm)[frame:frame + len(channel)]

        original = channel.astype(np.float64)

        # Leave quiet stretches exactly as they were: restore any 512-sample
        # block below the silence threshold, and any long run of exact zeros.
        pad = (-len(original)) % hop
        blocks = np.pad(original, (0, pad)).reshape(-1, hop)
        quiet = np.sqrt(np.mean(blocks ** 2, axis=1)) < (
            AudioWatermark.SILENCE_RMS_THRESHOLD
        )
        keep = np.repeat(quiet, hop)[:len(original)]

        zeros = original == 0.0
        keep |= np.convolve(zeros, np.ones(64), mode="same") >= 64

        output[keep] = original[keep]

        return output.astype(np.float32)

    @staticmethod
    def _ss_embed(audio, bits):

        if audio.ndim == 1:
            return AudioWatermark._ss_embed_channel(audio, bits)

        return np.column_stack([
            AudioWatermark._ss_embed_channel(audio[:, c], bits)
            for c in range(audio.shape[1])
        ])

    @staticmethod
    def _ss_detect(audio):
        """Return (payload_hex, mean |t| over the 32 bits)."""

        from scipy.ndimage import uniform_filter1d

        carrier, sets = AudioWatermark._ss_layout()

        low = AudioWatermark.SS_BIN_LOW
        high = AudioWatermark.SS_BIN_HIGH
        period = AudioWatermark.SS_PERIOD
        hold = AudioWatermark.SS_HOLD
        classes = period * hold

        width = high - low

        channels = audio[:, None] if audio.ndim == 1 else audio

        sums = np.zeros((classes, width))
        counts = np.zeros((classes, width))
        collected = []

        for c in range(channels.shape[1]):

            _, frames, window = AudioWatermark._ss_frames(channels[:, c])

            active = AudioWatermark._ss_active(frames)

            if not np.any(active):
                continue

            magnitude = np.abs(
                np.fft.rfft(frames * window, axis=1)
            )[:, low:high]

            floor = magnitude.max(axis=1, keepdims=True) * 1e-3

            log_mag = np.log(np.maximum(magnitude, 1e-12))
            log_mag -= uniform_filter1d(log_mag, 17, axis=1)
            log_mag = np.clip(log_mag, -4.0, 4.0)

            valid = (magnitude > floor) & active[:, None]

            log_mag = np.where(valid, log_mag, 0.0)

            collected.append(log_mag[valid])

            frame_class = np.arange(len(frames)) % classes

            np.add.at(sums, frame_class, log_mag)
            np.add.at(counts, frame_class, valid.astype(np.float64))

        if not collected:
            raise ValueError("No suitable audio found for extraction")

        sigma = float(np.std(np.concatenate(collected))) + 1e-12

        # per-bit templates: template[p, k, bin] = carrier * (bin in set k)
        template = np.zeros((period, len(sets), width))

        for k, bins in enumerate(sets):
            template[:, k, bins - low] = carrier[:, bins]

        # M[r, p, k] = sum over bins of template * class-sum
        partial = np.einsum("rb,pkb->rpk", sums, template)

        class_index = np.arange(classes)

        best_phase, best_scores, best_strength = 0, None, -1.0

        for phase in range(classes):

            code = ((class_index + phase) // hold) % period

            scores = partial[class_index, code, :].sum(axis=0)

            strength = float(np.sum(scores ** 2))

            if strength > best_strength:
                best_phase, best_scores, best_strength = (
                    phase, scores, strength
                )

        # effective independent cells per bit (overlap makes 4 frames ~ 1)
        cells = np.array([
            counts[:, bins - low].sum() for bins in sets
        ]) / 4.0

        t_stats = best_scores / (sigma * np.sqrt(cells) + 1e-12)

        bits = (t_stats > 0).astype(np.uint8)

        payload = format(int("".join(map(str, bits)), 2), "08X")

        return payload, float(np.mean(np.abs(t_stats)))

    # =========================================================
    # WATERMARK EMBEDDING
    # =========================================================

    @staticmethod
    def embed_watermark(
        input_path,
        output_path,
        payload
    ):

        payload_value = AudioWatermark.validate_payload(payload)

        input_path = Path(input_path)
        output_path = Path(output_path)

        input_extension = input_path.suffix.lower()
        output_extension = output_path.suffix.lower()

        if input_extension not in AudioWatermark.SUPPORTED_FORMATS:
            raise ValueError("Unsupported input audio format")

        if output_extension not in AudioWatermark.SUPPORTED_FORMATS:
            raise ValueError("Unsupported output audio format")

        if input_extension != output_extension:
            raise ValueError(
                "Output extension must match the original format"
            )

        audio, sample_rate, metadata = (
            AudioWatermark.read_audio(input_path)
        )

        audio = AudioWatermark.prepare_audio(audio)

        # Do not reduce the level of the entire recording. Peak protection
        # is handled locally inside embed_block().

        bits = np.array(
            [
                int(bit)
                for bit in format(payload_value, "032b")
            ],
            dtype=np.uint8
        )

        pairs = AudioWatermark.get_frequency_pairs()

        if output_extension in AudioWatermark.LOSSY_FORMATS:
            # Robust spread-spectrum mark that survives lossy re-encoding.
            watermarked = np.clip(
                AudioWatermark._ss_embed(audio, bits), -1.0, 1.0
            )
        else:
            watermarked = AudioWatermark._encode_channels(
                audio,
                bits,
                pairs
            )

        if watermarked.shape != audio.shape:
            raise ValueError(
                "Watermarking unexpectedly changed audio dimensions"
            )

        peak = float(np.max(np.abs(watermarked)))

        if peak > 1.0:
            raise ValueError(
                f"Watermark embedding exceeded audio range: {peak:.6f}. "
                "The input needs more headroom before embedding."
            )

        return AudioWatermark._export_audio(
            watermarked,
            sample_rate,
            output_path,
            input_path,
            metadata
        )

    @staticmethod
    def embed_array(audio, payload, lossy):
        """Watermark decoded samples (used for audio inside videos)."""

        payload_value = AudioWatermark.validate_payload(payload)

        audio = AudioWatermark.prepare_audio(audio)

        bits = np.array(
            [int(b) for b in format(payload_value, "032b")],
            dtype=np.uint8
        )

        if lossy:
            return np.clip(
                AudioWatermark._ss_embed(audio, bits), -1.0, 1.0
            )

        result = AudioWatermark._encode_channels(
            audio, bits, AudioWatermark.get_frequency_pairs()
        )

        if float(np.max(np.abs(result))) > 1.0:
            raise ValueError("Watermark exceeded the audio range")

        return result

    # =========================================================
    # WATERMARK EXTRACTION
    # =========================================================

    @staticmethod
    def extract_watermark(input_path, lossy=None, check_format=True):
        """
        lossy=None picks the method from the file extension. Video files
        pass lossy explicitly (and check_format=False).
        """

        audio, sample_rate, metadata = (
            AudioWatermark.read_audio(input_path, check_format)
        )

        audio = AudioWatermark.prepare_audio(audio)

        if lossy is None:
            lossy = (
                Path(input_path).suffix.lower()
                in AudioWatermark.LOSSY_FORMATS
            )

        if lossy:

            payload, confidence = AudioWatermark._ss_detect(audio)

            if confidence < AudioWatermark.SS_MIN_T:
                raise ValueError(
                    "No watermark detected "
                    f"(confidence {confidence:.1f} < "
                    f"{AudioWatermark.SS_MIN_T})"
                )

            return payload

        if audio.shape[0] < AudioWatermark.BLOCK_SIZE:
            raise ValueError(
                "Audio must contain at least 4096 samples"
            )

        was_mono = audio.ndim == 1

        channels = (
            audio[:, np.newaxis]
            if was_mono
            else audio
        )

        pairs = AudioWatermark.get_frequency_pairs()

        block_results = []

        for channel_index in range(channels.shape[1]):

            channel = channels[:, channel_index]

            blocks, _ = AudioWatermark.split_into_blocks(channel)

            active_blocks = (
                AudioWatermark.get_active_blocks(channel)
            )

            for block_index, block in enumerate(blocks):

                if not active_blocks[block_index]:
                    continue

                recovered = AudioWatermark.extract_block(
                    block,
                    pairs
                )

                block_results.append(recovered)

        if not block_results:
            raise ValueError(
                "No suitable audio blocks found for extraction"
            )

        results = np.asarray(
            block_results,
            dtype=np.uint8
        )

        recovered_bits = (
            np.sum(results, axis=0) > len(results) / 2
        ).astype(np.uint8)

        binary_payload = "".join(
            str(bit) for bit in recovered_bits
        )

        return format(
            int(binary_payload, 2),
            "08X"
        )