"""Install the six EvalBase skills, and nothing else from this repo. Standard library only.

Usage:
  python scripts/install.py --tool claude [--scope project|user] [--force]
  python scripts/install.py --tool agents [--scope project|user] [--force]
  python scripts/install.py --zip evalbase-skills.zip [--force]

  --tool claude   copy the skills to .claude/skills                        (Claude Code)
  --tool agents   copy the skills to .agents/skills   (Codex, Gemini CLI, Copilot, Antigravity)
  --scope project (default) under the current folder; --scope user under your home folder (~/.claude or ~/.agents)
  --zip FILE      also (or only) write a zip holding just the six skill folders, for people who cannot run Python
  --force         replace a skill folder that is already installed (and an existing zip file). Without it, the
                  command refuses and copies nothing.

It copies only the six skill folders from .agents/skills/ (SKILL.md, references, assets, scripts of each). It never
copies shared/, scripts/, tests, docs or examples, and it writes only inside the target skills folder (or the zip
file you name). Only folders named evalbase or evalbase-* are ever replaced; other skills in the target are untouched.

Exit codes: 0 done, 1 refused because something already exists (use --force), 2 the command could not run.
"""
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / ".agents" / "skills"
SKILL_RE = re.compile(r"^evalbase(-[a-z]+)*$")
TARGETS = {"claude": ".claude", "agents": ".agents"}
SKIP_DIRS, SKIP_SUFFIXES, SKIP_NAMES = {"__pycache__"}, {".pyc"}, {".DS_Store"}


def skill_names(source=SOURCE):
    """The skill folders in the source: folders named evalbase or evalbase-*, each holding a SKILL.md."""
    names = sorted(p.name for p in source.iterdir() if p.is_dir() and SKILL_RE.match(p.name) and (p / "SKILL.md").exists())
    if not names:
        raise ValueError(f"no skills found in {source}")
    return names


def skill_files(skill, source=SOURCE):
    """Every file of one skill, as paths relative to the skills folder, without caches."""
    rels = (p.relative_to(source) for p in (source / skill).rglob("*") if p.is_file())
    return sorted(r for r in rels if not (set(r.parts) & SKIP_DIRS) and r.suffix not in SKIP_SUFFIXES
                  and r.name not in SKIP_NAMES)


def target_dir(tool, scope, cwd, home):
    return (Path(home) if scope == "user" else Path(cwd)) / TARGETS[tool] / "skills"


def install(dest, names, force, source=SOURCE):
    """Copy the skills into dest atomically via staging. Returns (copied names, refused names)."""
    existing = [n for n in names if (dest / n).exists()]
    if existing and not force:
        return [], existing
    dest.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(dir=dest, prefix=".evalbase-install-"))
    backup = Path(tempfile.mkdtemp(dir=dest, prefix=".evalbase-backup-"))
    swapped = []
    try:
        for name in names:
            for rel in skill_files(name, source):
                target = staging / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source / rel, target)
        for name in names:
            out = dest / name
            bak = backup / name
            if out.exists():
                out.rename(bak)
            swapped.append((out, bak))
            (staging / name).rename(out)
    except Exception:
        for out, bak in reversed(swapped):
            if out.exists():
                shutil.rmtree(out, ignore_errors=True)
            if bak.exists():
                bak.rename(out)
        raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)
        shutil.rmtree(backup, ignore_errors=True)
    return list(names), []


def make_zip(path, names, source=SOURCE):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name in names:
            for rel in skill_files(name, source):
                z.write(source / rel, rel.as_posix())
    return path


def parse(args):
    opts = {"tool": None, "scope": "project", "force": False, "zip": None}
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--force":
            opts["force"] = True
        elif a in ("--tool", "--scope", "--zip") and i + 1 < len(args):
            opts[a[2:]] = args[i + 1]
            i += 1
        else:
            raise ValueError(f"unknown or incomplete option {a}")
        i += 1
    if opts["tool"] is None and opts["zip"] is None:
        raise ValueError("give --tool claude|agents, or --zip <file>, or both")
    if opts["tool"] not in (None, *TARGETS):
        raise ValueError("--tool must be claude or agents")
    if opts["scope"] not in ("project", "user"):
        raise ValueError("--scope must be project or user")
    return opts


def main(argv, cwd=None, home=None, source=SOURCE):
    try:
        opts = parse(argv[1:])
        names = skill_names(source)
    except (ValueError, OSError) as exc:
        print(f"error: {exc}\n{__doc__.split('Exit codes')[0].split('Usage:')[1].rstrip()}")
        return 2
    cwd, home = cwd or Path.cwd(), home or Path.home()
    try:
        if opts["zip"]:
            zpath = Path(opts["zip"])
            if zpath.exists() and not opts["force"]:
                print(f"refused: {zpath} already exists; use --force to replace it")
                return 1
            make_zip(zpath, names, source)
            print(f"wrote {zpath}: {len(names)} skills ({', '.join(names)})")
        if opts["tool"]:
            dest = target_dir(opts["tool"], opts["scope"], cwd, home)
            copied, refused = install(dest, names, opts["force"], source)
            if refused:
                print(f"refused: already installed in {dest}: {', '.join(refused)}. Nothing was copied. "
                      f"Use --force to replace them.")
                return 1
            print(f"copied {len(copied)} skills to {dest}:")
            for name in copied:
                print(f"  {name} ({len(skill_files(name, source))} files)")
            print("Next: paste into your assistant -> Start EvalBase for the AI feature in this repo. "
                  "Read the files you can see and tell me what you think it does. Help me check one real output "
                  "for the most important thing that could go wrong. Ask me only for what you need next. "
                  "(If your assistant does not know EvalBase yet, run /reload-skills in Claude Code, "
                  "/skills reload in Gemini CLI, or start a new session.)")
    except OSError as exc:
        print(f"error: {exc}")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
