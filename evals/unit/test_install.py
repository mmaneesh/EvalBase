import zipfile
from pathlib import Path

import install

ROOT = Path(__file__).resolve().parents[2]
SIX = ["evalbase", "evalbase-error-analysis", "evalbase-examples", "evalbase-judge-check", "evalbase-rules",
       "evalbase-run"]


def run(args, cwd, home):
    return install.main(["install.py", *args], cwd=cwd, home=home)


def tree(root):
    return sorted(str(p.relative_to(root)) for p in Path(root).rglob("*"))


def test_the_six_skills_are_found():
    assert install.skill_names() == SIX


def test_copies_exactly_six_folders_for_each_tool(tmp_path, capsys):
    for tool, folder in (("claude", ".claude"), ("agents", ".agents")):
        proj, home = tmp_path / f"proj-{tool}", tmp_path / f"home-{tool}"
        proj.mkdir(), home.mkdir()
        assert run(["--tool", tool], proj, home) == 0
        skills = proj / folder / "skills"
        assert sorted(p.name for p in skills.iterdir()) == SIX
        assert all((skills / n / "SKILL.md").exists() for n in SIX)
        assert sorted(p.name for p in proj.iterdir()) == [folder]  # nothing else in the project
        assert tree(home) == []  # and nothing in the home folder
    assert "copied 6 skills" in capsys.readouterr().out


def test_copies_no_repo_folders_or_caches(tmp_path):
    assert run(["--tool", "claude"], tmp_path, tmp_path / "h") == 0
    files = tree(tmp_path)
    assert not any(part in ("shared", "docs", "examples", "evals", "__pycache__") for f in files for part in f.split("/")[:3])
    assert not any(f.endswith((".pyc", ".DS_Store")) for f in files)
    assert (tmp_path / ".claude/skills/evalbase-run/scripts/score_run.py").exists()


def test_user_scope_writes_only_to_home(tmp_path):
    proj, home = tmp_path / "proj", tmp_path / "home"
    proj.mkdir(), home.mkdir()
    assert run(["--tool", "agents", "--scope", "user"], proj, home) == 0
    assert tree(proj) == []
    assert sorted(p.name for p in (home / ".agents" / "skills").iterdir()) == SIX


def test_refuses_to_overwrite_without_force(tmp_path, capsys):
    assert run(["--tool", "claude"], tmp_path, tmp_path) == 0
    marker = tmp_path / ".claude/skills/evalbase-run/MY-NOTE.txt"
    marker.write_text("keep me", encoding="utf-8")
    assert run(["--tool", "claude"], tmp_path, tmp_path) == 1
    assert "refused" in capsys.readouterr().out and marker.exists()


def test_refusal_copies_nothing_when_only_one_skill_exists(tmp_path):
    (tmp_path / ".claude/skills/evalbase-rules").mkdir(parents=True)
    assert run(["--tool", "claude"], tmp_path, tmp_path) == 1
    assert [p.name for p in (tmp_path / ".claude/skills").iterdir()] == ["evalbase-rules"]


def test_force_replaces_only_evalbase_skills(tmp_path):
    assert run(["--tool", "claude"], tmp_path, tmp_path) == 0
    skills = tmp_path / ".claude/skills"
    (skills / "evalbase-run/MY-NOTE.txt").write_text("stale", encoding="utf-8")
    (skills / "other-skill").mkdir()
    (skills / "other-skill/SKILL.md").write_text("mine", encoding="utf-8")
    assert run(["--tool", "claude", "--force"], tmp_path, tmp_path) == 0
    assert not (skills / "evalbase-run/MY-NOTE.txt").exists()
    assert (skills / "other-skill/SKILL.md").read_text(encoding="utf-8") == "mine"


def test_zip_holds_only_the_six_skill_folders(tmp_path, capsys):
    z = tmp_path / "out" / "skills.zip"
    z.parent.mkdir()
    assert run(["--zip", str(z)], tmp_path, tmp_path) == 0
    names = zipfile.ZipFile(z).namelist()
    assert sorted({n.split("/")[0] for n in names}) == SIX
    assert all(n.split("/")[0] in SIX for n in names)
    assert not any(n.endswith((".pyc", ".DS_Store")) or "__pycache__" in n for n in names)
    assert tree(tmp_path) == ["out", "out/skills.zip"]  # only the zip was written
    assert run(["--zip", str(z)], tmp_path, tmp_path) == 1  # refuses to replace it without --force
    assert run(["--zip", str(z), "--force"], tmp_path, tmp_path) == 0


def test_bad_arguments_exit_2_and_write_nothing(tmp_path):
    for args in ([], ["--tool", "vim"], ["--tool", "claude", "--scope", "world"], ["--bogus"], ["--tool"]):
        assert run(args, tmp_path, tmp_path) == 2
    assert tree(tmp_path) == []


def test_imports_are_standard_library_only():
    import re
    text = (ROOT / "scripts" / "install.py").read_text(encoding="utf-8")
    mods = set(re.findall(r"^(?:import|from) (\w+)", text, re.M))
    assert mods <= {"re", "shutil", "sys", "tempfile", "zipfile", "pathlib"}, mods
