#!/usr/bin/env python3
"""Extra Hot, No Regrets — entry for the make.fun snowman coffee contest.

The picture: on a snowy morning a snowman in teal earmuffs and a
mustard scarf queues patiently at a tiny outdoor coffee kiosk, empty
cup in his twig hand, one melt drip already sliding down his cheek,
while the man behind him stares in disbelief. He knows exactly what
hot coffee does to snowmen. He is ordering it extra hot anyway.

This script validates the bundled snowman.png against the competition
gate — a whole PNG with verified chunk CRCs, square, at most
1024x1024 pixels and at most 1 MiB — then writes it to
/output/entry.png. Standard library only.
"""
import binascii
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "snowman.png")
OUTPUT = "/output/entry.png"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_PIXELS = 1024
MAX_BYTES = 1024 * 1024


def inspect_png(raw):
    """Return (width, height) after verifying every chunk CRC."""
    if not raw.startswith(PNG_SIGNATURE):
        raise ValueError("not a PNG file (bad signature)")
    offset = len(PNG_SIGNATURE)
    width = height = None
    seen_iend = False
    while offset < len(raw):
        if offset + 8 > len(raw):
            raise ValueError("truncated chunk header")
        (length,) = struct.unpack(">I", raw[offset:offset + 4])
        chunk_type = raw[offset + 4:offset + 8]
        data_start = offset + 8
        data_end = data_start + length
        crc_end = data_end + 4
        if crc_end > len(raw):
            raise ValueError(f"truncated {chunk_type!r} chunk")
        data = raw[data_start:data_end]
        (stored_crc,) = struct.unpack(">I", raw[data_end:crc_end])
        actual_crc = binascii.crc32(chunk_type + data) & 0xFFFFFFFF
        if actual_crc != stored_crc:
            raise ValueError(f"CRC mismatch in {chunk_type!r} chunk")
        if chunk_type == b"IHDR":
            width, height = struct.unpack(">II", data[:8])
        elif chunk_type == b"IEND":
            seen_iend = True
            offset = crc_end
            break
        offset = crc_end
    if width is None or height is None:
        raise ValueError("missing IHDR chunk")
    if not seen_iend:
        raise ValueError("missing IEND chunk")
    return width, height


def validate(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError(f"image is {len(raw)} bytes, over the 1 MiB gate")
    width, height = inspect_png(raw)
    if width != height:
        raise ValueError(f"image is {width}x{height}, not square")
    if width > MAX_PIXELS:
        raise ValueError(f"image is {width}x{height}, over 1024x1024")
    return width, height


def write_output(raw):
    try:
        os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
        with open(OUTPUT, "wb") as fh:
            fh.write(raw)
        return OUTPUT
    except OSError:
        fallback = os.path.join(HERE, "output", "entry.png")
        os.makedirs(os.path.dirname(fallback), exist_ok=True)
        with open(fallback, "wb") as fh:
            fh.write(raw)
        return fallback


def main():
    if not os.path.isfile(SOURCE):
        print(f"missing source image: {SOURCE}", file=sys.stderr)
        return 1
    with open(SOURCE, "rb") as fh:
        raw = fh.read()
    try:
        width, height = validate(raw)
    except ValueError as exc:
        print(f"validation failed: {exc}", file=sys.stderr)
        return 1
    destination = write_output(raw)
    print(f"ok: {width}x{height} PNG, {len(raw)} bytes -> {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
