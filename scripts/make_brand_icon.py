"""Draw the integration icon (a neutral fan symbol, no vendor logo).

Writes custom_components/bayernluft/brand/icon.png (256 px) and icon@2x.png (512 px)
with plain Python (zlib), 4x4 supersampling for smooth edges.
"""

from __future__ import annotations

import math
import struct
import zlib
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "custom_components" / "bayernluft" / "brand"

TEAL = (0, 121, 107)
WHITE = (255, 255, 255)
WARM = (255, 143, 0)
COOL = (41, 182, 246)


def _blade(x: float, y: float, angle: float) -> bool:
    """One fan blade: an ellipse pointing outwards, slightly bent by a tilt."""
    ca, sa = math.cos(angle), math.sin(angle)
    # rotate the point into the blade frame
    u = x * ca + y * sa
    v = -x * sa + y * ca
    u -= 0.30
    v += 0.06 * (u / 0.25) ** 2
    return (u / 0.25) ** 2 + (v / 0.105) ** 2 <= 1.0


def _sample(x: float, y: float) -> tuple[tuple[int, int, int], float] | None:
    """Color of a point in [-1, 1]^2, or None for transparent."""
    r = math.hypot(x, y)
    if r > 0.98:
        return None
    # outer ring: warm half on top, cool half below (supply / extract air)
    if r > 0.86:
        return (WARM if y < 0 else COOL), 1.0
    if r > 0.82:
        return WHITE, 1.0
    if r < 0.11:
        return TEAL, 1.0
    if r < 0.17:
        return WHITE, 1.0
    for i in range(4):
        if _blade(x, y, i * math.pi / 2 + math.pi / 4):
            return WHITE, 1.0
    return TEAL, 1.0


def render(size: int, samples: int = 4) -> bytes:
    rows = []
    for py in range(size):
        row = bytearray([0])  # filter type 0
        for px in range(size):
            acc = [0.0, 0.0, 0.0, 0.0]
            for sy in range(samples):
                for sx in range(samples):
                    x = ((px + (sx + 0.5) / samples) / size) * 2 - 1
                    y = ((py + (sy + 0.5) / samples) / size) * 2 - 1
                    hit = _sample(x, y)
                    if hit is None:
                        continue
                    color, alpha = hit
                    acc[0] += color[0] * alpha
                    acc[1] += color[1] * alpha
                    acc[2] += color[2] * alpha
                    acc[3] += alpha
            n = samples * samples
            a = acc[3] / n
            if a > 0:
                row += bytes(
                    (
                        round(acc[0] / acc[3]),
                        round(acc[1] / acc[3]),
                        round(acc[2] / acc[3]),
                        round(a * 255),
                    )
                )
            else:
                row += b"\x00\x00\x00\x00"
        rows.append(bytes(row))
    raw = b"".join(rows)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        )

    header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "icon.png").write_bytes(render(256))
    (OUT / "icon@2x.png").write_bytes(render(512))
    print(f"written to {OUT}")


if __name__ == "__main__":
    main()
