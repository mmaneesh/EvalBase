"""Build shared files into each skill, then copy the skills for Claude Code, or check that nothing drifted.

Usage:
  python scripts/sync_skills.py          write shared files into the skills, then copy .agents -> .claude
  python scripts/sync_skills.py --check  exit 1 if anything differs from what a sync would write

Source of truth:
  shared/                 text used by more than one skill, written once
  .agents/skills/<skill>/ everything else
The copies inside the skills and the whole of .claude/skills/ are generated: never edit them.
Standard library only.
"""
import filecmp
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHARED = ROOT / "shared"
AGENTS = ROOT / ".agents" / "skills"
CLAUDE = ROOT / ".claude" / "skills"
IGNORE = ["__pycache__", ".DS_Store"]

PLAYBOOKS = [f"playbook-{p}.md" for p in (
    "test-automation", "chatbot", "rag", "agent", "content-generation",
    "classification-extraction", "search-recommendation")]
ALL_SKILLS = ["evalbase", "evalbase-examples", "evalbase-error-analysis", "evalbase-rules",
              "evalbase-judge-check", "evalbase-run"]

# shared file -> skills that get a copy (in references/, or assets/ for non-markdown files)
MANIFEST = {
    **{p: ["evalbase", "evalbase-examples", "evalbase-error-analysis", "evalbase-rules"] for p in PLAYBOOKS},
    "domain-notes.md": ["evalbase"],
    "overlay-regulated.md": ["evalbase", "evalbase-examples", "evalbase-rules", "evalbase-run"],
    "multi-turn-and-agents.md": ["evalbase-error-analysis", "evalbase-rules", "evalbase-run"],
    "judges.md": ["evalbase-rules", "evalbase-judge-check"],
    "trace-event.schema.json": ["evalbase-error-analysis", "evalbase-rules", "evalbase-run"],
}
GROUND_RULES = "ground-rules.md"
BEGIN = f"<!-- BEGIN shared/{GROUND_RULES} (copied by scripts/sync_skills.py; edit the source) -->"
END = f"<!-- END shared/{GROUND_RULES} -->"
GENERATED = "<!-- Generated from shared/{name} by scripts/sync_skills.py. Edit the source, not this copy. -->\n\n"


def target(skill, name):
    folder = "references" if name.endswith(".md") else "assets"
    return AGENTS / skill / folder / name


def expected_shared(name):
    text = (SHARED / name).read_text(encoding="utf-8")
    return GENERATED.format(name=name) + text if name.endswith(".md") else text


def with_ground_rules(skill_md_text, rules):
    start, end = skill_md_text.find(BEGIN), skill_md_text.find(END)
    if start == -1 or end == -1 or end < start:
        raise ValueError("SKILL.md has no ground-rules markers")
    return skill_md_text[:start] + BEGIN + "\n" + rules.rstrip("\n") + "\n" + skill_md_text[end:]


def planned_writes():
    """Every generated file inside .agents and the text it should hold."""
    writes = {}
    for name, skills in MANIFEST.items():
        for skill in skills:
            writes[target(skill, name)] = expected_shared(name)
    rules = (SHARED / GROUND_RULES).read_text(encoding="utf-8")
    for skill in ALL_SKILLS:
        md = AGENTS / skill / "SKILL.md"
        writes[md] = with_ground_rules(md.read_text(encoding="utf-8"), rules)
    return writes


def tree_differences(a, b):
    if not b.exists():
        return [f"{b.relative_to(ROOT)} (missing)"]
    out = []

    def walk(c, rel):
        out.extend(str(rel / n) for n in c.left_only + c.right_only + c.funny_files)
        _, mismatch, errors = filecmp.cmpfiles(c.left, c.right, c.common_files, shallow=False)
        out.extend(str(rel / n) for n in mismatch + errors)
        for name, sub in c.subdirs.items():
            walk(sub, rel / name)

    walk(filecmp.dircmp(a, b, ignore=IGNORE), Path(b.relative_to(ROOT)))
    return sorted(out)


def differences():
    diff = []
    for path, text in planned_writes().items():
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            diff.append(str(path.relative_to(ROOT)))
    return sorted(diff) + tree_differences(AGENTS, CLAUDE)


def sync():
    for path, text in planned_writes().items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            path.write_text(text, encoding="utf-8")
    if CLAUDE.exists():
        shutil.rmtree(CLAUDE)
    shutil.copytree(AGENTS, CLAUDE, ignore=shutil.ignore_patterns("*.pyc", *IGNORE))


def main(argv):
    if argv[1:] == ["--check"]:
        diff = differences()
        if diff:
            print("error: generated files are out of date; run python scripts/sync_skills.py")
            for d in diff:
                print(f"  {d}")
            return 1
        print("ok: shared files and the Claude Code copy are in sync")
        return 0
    if argv[1:]:
        print("error: usage: sync_skills.py [--check]")
        return 2
    sync()
    print(f"synced shared/ into {len(ALL_SKILLS)} skills and copied .agents/skills -> .claude/skills")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
