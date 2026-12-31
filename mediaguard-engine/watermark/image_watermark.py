from pathlib import Path

import jpeglib
import numpy as np
from PIL import Image, ImageSequence
from PIL.PngImagePlugin import PngInfo


class ImageWatermark:
    """
    Invisible image watermarking that keeps the original format and
    attributes (mode, bit depth, palette, ICC profile, EXIF, DPI, text
    chunks, animation timing, JPEG tables and markers).

    - JPEG: embedded directly in the quantized DCT coefficients. The file is
      never decoded to pixels or re-encoded, so everything else is preserved.
    - GIF: palette-pair trick. Original colors are kept exactly when the GIF
      uses at most 128 colors (127 with transparency); otherwise it falls
      back to quantizing to that many colors.
    - PNG / BMP / TIFF / WebP: LSB in one sample channel of the existing
      pixel data. WebP is written losslessly, otherwise the LSB is lost.
    """

    REPETITION = 31
    PAYLOAD_BITS = 32

    # JPEG DCT watermark configuration (dequantized coefficient margin)
    DCT_STRENGTH = 56.0
    DCT_POS_A = (3, 2)
    DCT_POS_B = (2, 3)

    SUPPORTED_FORMATS = {
        ".png", ".jpg", ".jpeg", ".tif", ".tiff",
        ".webp", ".bmp", ".gif"
    }

    LOSSLESS_TIFF = {
        "raw", "tiff_lzw", "tiff_adobe_deflate", "packbits"
    }

    # -------------------------------------------------
    # BIT HELPERS
    # -------------------------------------------------

    @staticmethod
    def _encode_bits(payload):
        value = int(payload, 16)
        bits = format(value, "032b")

        return np.repeat(
            np.array([int(bit) for bit in bits], dtype=np.uint8),
            ImageWatermark.REPETITION
        )

    @staticmethod
    def _vote(bits):
        """Majority vote over repeated bits -> 8 hex characters."""

        grouped = np.asarray(bits, dtype=np.uint8).reshape(
            ImageWatermark.PAYLOAD_BITS,
            ImageWatermark.REPETITION
        )

        recovered = (
            grouped.sum(axis=1) > ImageWatermark.REPETITION // 2
        ).astype(np.uint8)

        return format(
            int("".join(map(str, recovered)), 2),
            "08X"
        )

    @staticmethod
    def _required_bits():
        return (
            ImageWatermark.PAYLOAD_BITS * ImageWatermark.REPETITION
        )

    @staticmethod
    def _extract_bits(samples):

        required = ImageWatermark._required_bits()

        if len(samples) < required:
            raise ValueError("Image is too small for watermark extraction")

        return ImageWatermark._vote(samples[:required] & 1)

    # -------------------------------------------------
    # JPEG: DIRECT DCT-COEFFICIENT EMBEDDING
    # -------------------------------------------------

    @staticmethod
    def _embed_jpeg(input_path, output_path, payload):

        bits = ImageWatermark._encode_bits(payload)

        jpeg = jpeglib.read_dct(str(input_path))

        blocks = jpeg.Y
        block_rows, block_cols = blocks.shape[:2]

        if block_rows * block_cols < len(bits):
            raise ValueError("JPEG image is too small for DCT watermark")

        qt = jpeg.get_component_qt(0).astype(np.float64)

        a_row, a_col = ImageWatermark.DCT_POS_A
        b_row, b_col = ImageWatermark.DCT_POS_B

        step_a = qt[a_row, a_col]
        step_b = qt[b_row, b_col]

        margin = ImageWatermark.DCT_STRENGTH / 2.0

        for index, bit in enumerate(bits):

            block = blocks[index // block_cols, index % block_cols]

            deq_a = block[a_row, a_col] * step_a
            deq_b = block[b_row, b_col] * step_b

            midpoint = (deq_a + deq_b) / 2.0

            sign = 1.0 if bit == 1 else -1.0

            quant_a = int(np.rint((midpoint + sign * margin) / step_a))
            quant_b = int(np.rint((midpoint - sign * margin) / step_b))

            # Rounding to the quantization grid can flip the order when the
            # steps are large; nudge until the order is correct.
            for _ in range(64):
                if sign * (quant_a * step_a - quant_b * step_b) > 0:
                    break

                quant_a += int(sign)
                quant_b -= int(sign)

            block[a_row, a_col] = quant_a
            block[b_row, b_col] = quant_b

        jpeg.write_dct(str(output_path))

        return output_path

    @staticmethod
    def _extract_jpeg(image_path):

        jpeg = jpeglib.read_dct(str(image_path))

        blocks = jpeg.Y
        block_rows, block_cols = blocks.shape[:2]

        required = ImageWatermark._required_bits()

        if block_rows * block_cols < required:
            raise ValueError(
                "JPEG image is too small for watermark extraction"
            )

        qt = jpeg.get_component_qt(0).astype(np.float64)

        a_row, a_col = ImageWatermark.DCT_POS_A
        b_row, b_col = ImageWatermark.DCT_POS_B

        recovered = []

        for index in range(required):

            block = blocks[index // block_cols, index % block_cols]

            deq_a = block[a_row, a_col] * qt[a_row, a_col]
            deq_b = block[b_row, b_col] * qt[b_row, b_col]

            recovered.append(1 if deq_a > deq_b else 0)

        return ImageWatermark._vote(recovered)

    # -------------------------------------------------
    # PALETTE-PAIR HELPERS (GIF and palette PNG/BMP/TIFF)
    # -------------------------------------------------

    @staticmethod
    def _paired_palette(rgb_entries):
        """Duplicate every RGB entry so index 2k and 2k+1 look identical."""

        paired = []

        for rgb in rgb_entries:
            paired.extend(rgb)
            paired.extend(rgb)

        return paired

    @staticmethod
    def _embed_palette_image(source, bits):
        """
        Mode "P" image (PNG/BMP/TIFF). Returns (image, transparency).
        Colors are untouched: each palette entry is duplicated and the
        index parity carries the bit.
        """

        indices = np.array(source, dtype=np.uint8)
        used = int(indices.max()) + 1

        if used > 128:
            raise ValueError(
                "Palette image uses more than 128 colors; embedding "
                "would change its colors"
            )

        palette = source.getpalette() or []
        palette = palette + [0] * (3 * used - len(palette))

        entries = [
            palette[i * 3:i * 3 + 3] for i in range(used)
        ]

        transparency = source.info.get("transparency")

        flat = indices.flatten()
        flat = flat * 2

        positions = np.arange(flat.size)

        if isinstance(transparency, int):
            # GIF-style single transparent index must stay untouched.
            positions = positions[indices.flatten() != transparency]
            new_transparency = transparency * 2

        elif isinstance(transparency, (bytes, bytearray)):
            new_transparency = bytes(
                value
                for alpha in transparency[:used]
                for value in (alpha, alpha)
            )

        else:
            new_transparency = None

        if len(positions) < len(bits):
            raise ValueError("Image is too small for watermark embedding")

        targets = positions[:len(bits)]
        flat[targets] = flat[targets] | bits

        result = Image.frombytes(
            "P", source.size, flat.astype(np.uint8).tobytes()
        )
        result.putpalette(ImageWatermark._paired_palette(entries))

        return result, new_transparency

    @staticmethod
    def _extract_palette_indices(image):

        indices = np.array(image, dtype=np.uint8).flatten()

        transparency = image.info.get("transparency")

        if isinstance(transparency, int):
            indices = indices[indices != transparency]

        return indices

    # -------------------------------------------------
    # GIF
    # -------------------------------------------------

    @staticmethod
    def _gif_frames(source):

        frames, durations, disposals = [], [], []

        for frame in ImageSequence.Iterator(source):
            frames.append(frame.convert("RGBA"))
            durations.append(frame.info.get("duration", 100))
            disposals.append(
                getattr(frame, "disposal_method", 2) or 2
            )

        return frames, durations, disposals

    @staticmethod
    def _embed_gif(input_path, output_path, payload):

        bits = ImageWatermark._encode_bits(payload)

        with Image.open(input_path) as source:
            loop = source.info.get("loop", 0)
            frames, durations, _ = ImageWatermark._gif_frames(source)

        arrays = [np.array(frame) for frame in frames]

        has_alpha = any((a[:, :, 3] < 128).any() for a in arrays)

        limit = 127 if has_alpha else 128

        opaque = np.concatenate([
            (
                a[:, :, 0].astype(np.int64) << 16
                | a[:, :, 1].astype(np.int64) << 8
                | a[:, :, 2].astype(np.int64)
            )[a[:, :, 3] >= 128]
            for a in arrays
        ])

        colors = np.unique(opaque)

        if len(colors) <= limit:
            # Exact palette: keep every original color.
            entries = [
                [(c >> 16) & 255, (c >> 8) & 255, c & 255]
                for c in colors
            ]
            exact = True

        else:
            # Fallback: more colors than the pair trick can hold.
            reference = frames[0].convert("RGB").quantize(
                colors=limit,
                method=Image.Quantize.MEDIANCUT,
                dither=Image.Dither.NONE
            )
            entries = [
                reference.getpalette()[i * 3:i * 3 + 3]
                for i in range(limit)
            ]
            exact = False

        transparent_index = 2 * len(entries) if has_alpha else None

        index_frames = []

        for array in arrays:

            if exact:
                key = (
                    array[:, :, 0].astype(np.int64) << 16
                    | array[:, :, 1].astype(np.int64) << 8
                    | array[:, :, 2].astype(np.int64)
                )
                # Transparent pixels may not be in `colors`; they are
                # overwritten with the transparent index below.
                mapped = np.clip(
                    np.searchsorted(colors, key), 0, len(entries) - 1
                )

            else:
                rgb = Image.fromarray(array[:, :, :3])
                mapped = np.array(
                    rgb.quantize(
                        palette=reference,
                        dither=Image.Dither.NONE
                    )
                )

            indices = (mapped * 2).astype(np.uint8)

            if has_alpha:
                indices[array[:, :, 3] < 128] = transparent_index

            index_frames.append(indices)

        first = index_frames[0]
        flat = first.flatten()

        positions = np.arange(flat.size)

        if has_alpha:
            positions = positions[flat != transparent_index]

        if len(positions) < len(bits):
            raise ValueError("GIF is too small for watermark embedding")

        targets = positions[:len(bits)]
        flat[targets] = flat[targets] | bits

        index_frames[0] = flat.reshape(first.shape)

        palette = ImageWatermark._paired_palette(entries)

        if has_alpha:
            palette = palette + [0, 0, 0]

        gif_frames = []

        for indices in index_frames:
            image = Image.frombytes(
                "P",
                (indices.shape[1], indices.shape[0]),
                indices.tobytes()
            )
            image.putpalette(palette)
            gif_frames.append(image)

        save_args = dict(
            save_all=True,
            append_images=gif_frames[1:],
            duration=durations,
            loop=loop,
            optimize=False,
            disposal=2,
        )

        if has_alpha:
            save_args["transparency"] = transparent_index

        gif_frames[0].save(output_path, format="GIF", **save_args)

        return output_path

    @staticmethod
    def _extract_gif(image_path):

        with Image.open(image_path) as gif:
            gif.seek(0)
            indices = ImageWatermark._extract_palette_indices(gif)

        return ImageWatermark._extract_bits(indices)

    # -------------------------------------------------
    # LSB FORMATS: PNG / BMP / TIFF / WEBP
    # -------------------------------------------------

    @staticmethod
    def _carrier(array):
        """View of the sample plane that carries the watermark."""

        if array.ndim == 2:
            return array

        channel = 2 if array.shape[2] >= 3 else 0

        return array[:, :, channel]

    @staticmethod
    def _embed_lsb_frame(frame, bits):

        if frame.mode == "P":
            image, transparency = (
                ImageWatermark._embed_palette_image(frame, bits)
            )
            return image, transparency

        if frame.mode == "1":
            raise ValueError(
                "1-bit images cannot carry an invisible watermark"
            )

        array = np.array(frame)

        if array.dtype.kind not in "iu":
            raise ValueError(
                f"Unsupported image mode for watermarking: {frame.mode}"
            )

        carrier = ImageWatermark._carrier(array)
        flat = carrier.flatten()

        if len(flat) < len(bits):
            raise ValueError("Image is too small for watermark embedding")

        count = len(bits)

        flat[:count] = (
            flat[:count] - (flat[:count] & 1) + bits.astype(flat.dtype)
        )

        carrier[...] = flat.reshape(carrier.shape)

        result = Image.frombytes(
            frame.mode, frame.size, array.tobytes()
        )

        return result, frame.info.get("transparency")

    @staticmethod
    def _save_kwargs(source, extension):

        info = source.info
        kwargs = {}

        for key in ("icc_profile", "dpi"):
            if info.get(key):
                kwargs[key] = info[key]

        exif = source.getexif()

        if len(exif):
            kwargs["exif"] = exif.tobytes()

        if extension == ".png":
            text = getattr(source, "text", None) or {}

            if text:
                pnginfo = PngInfo()

                for key, value in text.items():
                    pnginfo.add_text(key, str(value))

                kwargs["pnginfo"] = pnginfo

        elif extension in {".tif", ".tiff"}:
            compression = info.get("compression")

            kwargs["compression"] = (
                compression
                if compression in ImageWatermark.LOSSLESS_TIFF
                else "raw"
            )

        elif extension == ".webp":
            kwargs["lossless"] = True
            kwargs["quality"] = 100

        return kwargs

    @staticmethod
    def _embed_lsb(input_path, output_path, payload, extension):

        bits = ImageWatermark._encode_bits(payload)

        formats = {
            ".png": "PNG", ".bmp": "BMP", ".webp": "WEBP",
            ".tif": "TIFF", ".tiff": "TIFF",
        }

        with Image.open(input_path) as source:

            kwargs = ImageWatermark._save_kwargs(source, extension)

            frames, durations = [], []

            for frame in ImageSequence.Iterator(source):
                durations.append(frame.info.get("duration"))
                frames.append(frame.copy())

            loop = source.info.get("loop")

        watermarked, transparency = ImageWatermark._embed_lsb_frame(
            frames[0], bits
        )

        if transparency is not None:
            kwargs["transparency"] = transparency

        if extension == ".bmp":
            kwargs.pop("icc_profile", None)
            kwargs.pop("exif", None)

        if len(frames) > 1 and extension != ".bmp":
            kwargs["save_all"] = True
            kwargs["append_images"] = frames[1:]

            if all(d is not None for d in durations):
                kwargs["duration"] = durations

            if loop is not None:
                kwargs["loop"] = loop

        watermarked.save(
            output_path, format=formats[extension], **kwargs
        )

        return output_path

    @staticmethod
    def _extract_lsb(image_path):

        with Image.open(image_path) as source:
            source.seek(0)

            if source.mode == "P":
                samples = ImageWatermark._extract_palette_indices(source)

            else:
                array = np.array(source)

                if array.dtype.kind not in "iu":
                    raise ValueError(
                        f"Unsupported image mode: {source.mode}"
                    )

                samples = ImageWatermark._carrier(array).flatten()

        return ImageWatermark._extract_bits(samples)

    # -------------------------------------------------
    # MAIN METHODS
    # -------------------------------------------------

    @staticmethod
    def embed_watermark(input_path, output_path, payload):

        if not isinstance(payload, str) or len(payload) != 8:
            raise ValueError(
                "Payload must contain exactly 8 hexadecimal characters"
            )

        try:
            int(payload, 16)
        except ValueError:
            raise ValueError("Payload must be hexadecimal")

        input_extension = Path(input_path).suffix.lower()
        output_extension = Path(output_path).suffix.lower()

        if input_extension not in ImageWatermark.SUPPORTED_FORMATS:
            raise ValueError("Unsupported input image format")

        jpeg_extensions = {".jpg", ".jpeg"}

        if (
            input_extension != output_extension
            and not {input_extension, output_extension} <= jpeg_extensions
            and not {input_extension, output_extension} <= {".tif", ".tiff"}
        ):
            raise ValueError(
                "Output format must match the original format"
            )

        payload = payload.upper()

        if output_extension == ".gif":
            return ImageWatermark._embed_gif(
                input_path, output_path, payload
            )

        if output_extension in jpeg_extensions:
            return ImageWatermark._embed_jpeg(
                input_path, output_path, payload
            )

        return ImageWatermark._embed_lsb(
            input_path, output_path, payload, output_extension
        )

    @staticmethod
    def extract_watermark(image_path):

        extension = Path(image_path).suffix.lower()

        if extension == ".gif":
            return ImageWatermark._extract_gif(image_path)

        if extension in {".jpg", ".jpeg"}:
            return ImageWatermark._extract_jpeg(image_path)

        return ImageWatermark._extract_lsb(image_path)
