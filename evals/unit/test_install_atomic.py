import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import install as inst  # noqa: E402


def test_interrupted_force_install_preserves_existing_skills(tmp_path):
    dest = tmp_path / "dest"
    names = inst.skill_names()
    copied, refused = inst.install(dest, names, force=False)
    assert copied == names and refused == []
    sentinel = dest / names[0] / "KEEP.txt"
    sentinel.write_text("working", encoding="utf-8")

    orig_copy2 = shutil.copy2
    calls = 0

    def failing_copy(src, dst, *a, **kw):
        nonlocal calls
        calls += 1
        if calls == 3:
            raise OSError("simulated disk failure")
        return orig_copy2(src, dst, *a, **kw)

    inst.shutil.copy2 = failing_copy
    try:
        try:
            inst.install(dest, names, force=True)
            assert False, "expected OSError"
        except OSError:
            pass
    finally:
        inst.shutil.copy2 = orig_copy2

    assert sentinel.read_text(encoding="utf-8") == "working"
    assert not any(p.name.startswith(".evalbase-install-") for p in dest.iterdir())


def test_swap_failure_rolls_back_previous_install(tmp_path):
    dest = tmp_path / "dest"
    names = inst.skill_names()
    inst.install(dest, names, force=False)
    sentinel = dest / names[0] / "KEEP.txt"
    sentinel.write_text("working", encoding="utf-8")

    orig_rename = Path.rename

    def failing_rename(self, target):
        if self.parent.name.startswith(".evalbase-install-") and Path(target).name == names[1]:
            raise OSError("simulated rename failure")
        return orig_rename(self, target)

    Path.rename = failing_rename
    try:
        try:
            inst.install(dest, names, force=True)
            assert False, "expected OSError"
        except OSError:
            pass
    finally:
        Path.rename = orig_rename

    assert sentinel.read_text(encoding="utf-8") == "working"
    assert all((dest / n / "SKILL.md").exists() for n in names)
    assert not any(p.name.startswith((".evalbase-install-", ".evalbase-backup-")) for p in dest.iterdir())
