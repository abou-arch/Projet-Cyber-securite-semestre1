"""Extraction des features d'un programme en JavaScript : identique à l'extracteur Python d'EMBER2024.

Les fichiers viennent de pip (petits lanceurs Windows, sains). On en teste aussi des copies abîmées au
hasard, car les malwares ont souvent des en-têtes anormaux. Rien n'est exécuté."""
import random
import shutil
import struct
import subprocess
from pathlib import Path

import pytest

pytest.importorskip("pefile")
distlib = pytest.importorskip("pip._vendor.distlib")
from scripts import verifier_extraction  # noqa: E402

pytestmark = pytest.mark.skipif(shutil.which("node") is None or not verifier_extraction.THREMBER.is_file(),
                                reason="Node.js ou EMBER2024/ absent")
PROGRAMS = sorted(Path(distlib.__file__).parent.glob("*.exe"))


def damaged(data, rng):
    """Copie d'un programme avec une à quatre anomalies : en-tête modifié, fichier coupé ou allongé."""
    data = bytearray(data)
    pe = struct.unpack_from("<I", data, 60)[0]
    for _ in range(rng.randint(1, 4)):
        kind = rng.random()
        if kind < 0.6:  # en-têtes, répertoires et table des sections
            position = pe + 4 + rng.randrange(20 + 240 + 5 * 40)
            size = rng.choice([1, 2, 4])
            data[position:position + size] = rng.choice([bytes(size), b"\xff" * size, rng.randbytes(size)])
        elif kind < 0.8:  # n'importe où
            position = rng.randrange(len(data))
            data[position:position + 16] = rng.randbytes(16)
        elif kind < 0.9:
            del data[rng.randrange(300, len(data)):]
            if len(data) < pe + 500:
                return bytes(data)
        else:
            data += rng.randbytes(rng.randrange(1, 5000))
    return bytes(data)


def test_original_programs_and_damaged_copies(tmp_path):
    rng = random.Random(0)
    paths = list(PROGRAMS)
    assert paths
    for i in range(60):
        path = tmp_path / f"abime{i}.bin"
        path.write_bytes(damaged(rng.choice(PROGRAMS).read_bytes(), rng))
        paths.append(path)
    for name, content in (("texte.txt", b"bonjour tout le monde"), ("un_octet.bin", b"M"), ("mz.bin", b"MZ" + bytes(200))):
        (tmp_path / name).write_bytes(content)
        paths.append(tmp_path / name)
    differences = {path.name: wrong[:4] for path, wrong in verifier_extraction.compare(paths).items() if wrong}
    assert not differences


def test_the_comparison_detects_a_difference(monkeypatch):
    rows = verifier_extraction.javascript_rows(PROGRAMS[:1])
    rows[0]["x"][0] += 100
    monkeypatch.setattr(verifier_extraction, "javascript_rows", lambda paths: rows)
    [wrong] = verifier_extraction.compare(PROGRAMS[:1]).values()
    assert [name for name, _, _ in wrong] == ["general_size"]


def test_a_crash_in_javascript_is_not_hidden():
    with pytest.raises(subprocess.CalledProcessError):
        verifier_extraction.javascript_rows([Path("absent.exe")])
