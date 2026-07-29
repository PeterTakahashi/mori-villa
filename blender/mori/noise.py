"""
The same deterministic value noise the web build uses, ported exactly, so the
Blender terrain is the identical landform — the columns land where they land in
src/world/terrain.ts.
"""
import math

_MASK = 0xFFFFFFFF


def _imul(a: int, b: int) -> int:
    """JavaScript Math.imul: 32-bit signed multiply."""
    r = (a * b) & _MASK
    return r - 0x100000000 if r & 0x80000000 else r


def hash2(x: int, y: int) -> float:
    h = _imul(int(x), 374761393) + _imul(int(y), 668265263)
    h &= _MASK
    h = _imul(h ^ ((h & _MASK) >> 13), 1274126177)
    return ((h ^ ((h & _MASK) >> 16)) & _MASK) / 4294967295.0


def value_noise(x: float, y: float) -> float:
    xi = math.floor(x)
    yi = math.floor(y)
    xf = x - xi
    yf = y - yi
    u = xf * xf * (3 - 2 * xf)
    v = yf * yf * (3 - 2 * yf)
    a = hash2(xi, yi)
    b = hash2(xi + 1, yi)
    c = hash2(xi, yi + 1)
    d = hash2(xi + 1, yi + 1)
    return a * (1 - u) * (1 - v) + b * u * (1 - v) + c * (1 - u) * v + d * u * v


def fbm(x: float, y: float, octaves: int = 4, lacunarity: float = 2.03, gain: float = 0.5) -> float:
    amp = 0.5
    freq = 1.0
    total = 0.0
    norm = 0.0
    for _ in range(octaves):
        total += amp * value_noise(x * freq, y * freq)
        norm += amp
        freq *= lacunarity
        amp *= gain
    return total / norm


def smoothstep(e0: float, e1: float, x: float) -> float:
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


class Rng:
    """mulberry32, matching the web build's makeRng."""

    def __init__(self, seed: int):
        self.a = seed & _MASK

    def __call__(self) -> float:
        self.a = (self.a + 0x6D2B79F5) & _MASK
        t = _imul(self.a ^ ((self.a & _MASK) >> 15), 1 | self.a) & _MASK
        t = (t + (_imul(t ^ ((t >> 7) & _MASK), 61 | t) & _MASK)) & _MASK ^ t
        return ((t ^ ((t & _MASK) >> 14)) & _MASK) / 4294967296.0

    def range(self, lo: float, hi: float) -> float:
        return lo + self() * (hi - lo)


def terrain_height(x: float, y: float) -> float:
    """Blender Y here is the web build's Z. Same landform."""
    slope = -0.085 * y
    broad = (fbm(x * 0.012 + 11.3, y * 0.012 + 4.7, 4) - 0.5) * 5.6
    mid = (fbm(x * 0.045 - 3.1, y * 0.045 + 9.2, 3) - 0.5) * 1.5
    fine = (fbm(x * 0.17, y * 0.17, 2) - 0.5) * 0.34
    d = math.hypot(x * 0.62, y * 0.8)
    calm = smoothstep(9, 26, d)
    return slope + broad + mid * (0.35 + 0.65 * calm) + fine * (0.3 + 0.7 * calm)
