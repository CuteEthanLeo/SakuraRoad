"""阶段 0：测试图可复现、路面高度按半格量化且相邻格高差不超过半格。"""
import hashlib
from pathlib import Path

from mapgen.road import quantize, ramp_profile
from mapgen.testtrack import build


def digest(world: Path) -> dict[str, str]:
    return {str(p.relative_to(world)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(world.rglob("*")) if p.is_file()}


def test_reproducible(tmp_path):
    a, b = tmp_path / "a" / "w", tmp_path / "b" / "w"
    build(a)
    build(b)
    assert digest(a) == digest(b)


def test_ramp_steps_at_most_half_block():
    for grade in (0.03, 0.06, 0.10, 0.15, 0.20):
        q = [quantize(h, True) for h in ramp_profile(64, 12, grade)]
        assert max(abs(x - y) for x, y in zip(q, q[1:])) <= 0.5
        assert max(q) == 76 and q[0] == 64 and q[-1] == 64
