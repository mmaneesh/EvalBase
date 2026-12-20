"""Structure checks for the EvalBase skill (self-eval layer 1). Standard library only.

Checks, for every skill in .agents/skills/: SKILL.md frontmatter (name matches the folder, description present and
at most 1,024 characters), SKILL.md under 500 lines, every references/, assets/ and scripts/ path named in a skill
file exists in that skill, every skill named in backticks exists, CSV templates have a header row. Across the repo:
no private term appears in the public files, and the chat prompt (prompts/evalbase-chat.md) has not drifted from the
skills: it holds all 11 step headings, every ground-rule title from shared/ground-rules.md and the verdict words.

Private terms: one per line in .private/banned_terms.txt (gitignored; optional). Use it for names of employers,
internal products or systems that must never land in the public repo.

Exit codes: 0 all checks pass, 1 a check failed (each failure printed), 2 the check could not run.
"""
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".agents" / "skills"
PRIVATE_TERMS = ROOT / ".private" / "banned_terms.txt"
CHAT_PROMPT = ROOT / "prompts" / "evalbase-chat.md"
GROUND_RULES = ROOT / "shared" / "ground-rules.md"
VERDICT_WORDS = ["PASS", "FAIL", "INCOMPLETE", "REGRESSED"]
PUBLIC_DIRS = [".agents", "shared", "prompts", "examples", "evals", "scripts", "docs"]
PUBLIC_FILES = ["README.md", "CHANGELOG.md"]
MAX_LINES = 500
MAX_DESCRIPTION = 1024
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
PATH_RE = re.compile(r"(?<![\w/.-])((?:references|assets|scripts)/[\w./-]*\w)")
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
SKILL_NAME_RE = re.compile(r"`(evalbase(?:-[a-z]+)*)`")


def frontmatter(text):
    """Parse the simple YAML header of SKILL.md: top-level keys, with '>-' folded blocks."""
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end == -1:
        return None
    fields, key = {}, None
    for line in text[4:end].splitlines():
        m = re.match(r"^([a-z][\w-]*):\s*(.*)$", line)
        if m:
            key, value = m.group(1), m.group(2).strip()
            fields[key] = "" if value in (">-", ">", "|", "|-") else value.strip("\"'")
        elif key and line.startswith(" "):
            fields[key] = (fields[key] + " " + line.strip()).strip()
    return fields


def check_skill(skill):
    errors = []
    md = skill / "SKILL.md"
    if not md.exists():
        return [f"{skill.name}: SKILL.md missing"]
    text = md.read_text(encoding="utf-8")
    fm = frontmatter(text)
    if fm is None:
        return [f"{skill.name}/SKILL.md: no frontmatter between --- lines"]
    name, desc = fm.get("name", ""), fm.get("description", "")
    if name != skill.name:
        errors.append(f"{skill.name}/SKILL.md: name '{name}' does not match folder '{skill.name}'")
    if not NAME_RE.match(name) or len(name) > 64:
        errors.append(f"{skill.name}/SKILL.md: name '{name}' must be lowercase letters, digits and single hyphens, at most 64")
    if not desc:
        errors.append(f"{skill.name}/SKILL.md: description is empty")
    elif len(desc) > MAX_DESCRIPTION:
        errors.append(f"{skill.name}/SKILL.md: description is {len(desc)} characters (max {MAX_DESCRIPTION})")
    lines = text.count("\n") + 1
    if lines >= MAX_LINES:
        errors.append(f"{skill.name}/SKILL.md: {lines} lines (keep under {MAX_LINES})")
    for f in sorted(skill.rglob("*.md")):
        body = COMMENT_RE.sub("", f.read_text(encoding="utf-8"))  # maintainer comments name repo paths
        for ref in sorted(set(PATH_RE.findall(body))):
            if not (skill / ref).exists():
                errors.append(f"{skill.name}/{f.relative_to(skill)}: names {ref}, which does not exist")
        for other in sorted(set(SKILL_NAME_RE.findall(body))):
            if not (skill.parent / other / "SKILL.md").exists():
                errors.append(f"{skill.name}/{f.relative_to(skill)}: names skill {other}, which does not exist")
    for f in sorted((skill / "assets").glob("*.csv")):
        rows = list(csv.reader(f.read_text(encoding="utf-8").splitlines()))
        if not rows or not all(c.strip() for c in rows[0]):
            errors.append(f"{skill.name}/assets/{f.name}: needs a header row with no blank column names")
    return errors


def private_terms(path=PRIVATE_TERMS):
    if not path.exists():
        return []
    lines = path.read_text(encoding="utf-8").splitlines()
    return [t.strip().lower() for t in lines if t.strip() and not t.startswith("#")]


def check_private_terms(root=ROOT, terms=None):
    terms = private_terms() if terms is None else terms
    files = [root / f for f in PUBLIC_FILES if (root / f).exists()]
    for d in PUBLIC_DIRS:
        files += [p for p in (root / d).rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    errors = []
    for p in sorted(files):
        rel = str(p.relative_to(root))
        try:
            text = p.read_text(encoding="utf-8").lower()
        except UnicodeDecodeError:
            text = ""
        text += "\n" + rel.lower()
        for t in terms:
            if re.search(r"(?<![a-z0-9])" + re.escape(t) + r"(?![a-z])", text):
                errors.append(f"{rel}: contains a private term (see .private/banned_terms.txt)")
    return errors


def check_chat_prompt(path=CHAT_PROMPT, rules=GROUND_RULES):
    """The chat prompt must carry every step heading, every ground-rule title and the verdict words."""
    if not path.exists():
        return [f"{path.name}: missing"]
    text = path.read_text(encoding="utf-8")
    errors = [f"{path.name}: no heading '## Step {n}:'" for n in range(1, 12)
              if not re.search(rf"^## Step {n}:", text, re.M)]
    titles = re.findall(r"^- \*\*(.+?)\*\*", rules.read_text(encoding="utf-8"), re.M)
    errors += [f"{path.name}: ground rule '{t.rstrip('.')}' (shared/ground-rules.md) is missing"
               for t in titles if t.rstrip(".").lower() not in text.lower()]
    errors += [f"{path.name}: verdict word {w} is missing" for w in VERDICT_WORDS
               if not re.search(rf"\b{w}\b", text)]
    return errors


def check_all_skills(root=SKILLS):
    skills = sorted(p for p in root.iterdir() if p.is_dir())
    if not skills:
        return [f"{root}: no skills found"]
    return [e for s in skills for e in check_skill(s)]


def main():
    errors = check_all_skills() + check_chat_prompt() + check_private_terms()
    for e in errors:
        print(f"FAIL {e}")
    if not errors:
        note = "" if PRIVATE_TERMS.exists() else " (no .private/banned_terms.txt, private-term scan skipped)"
        print(f"ok: structure checks pass{note}")
    return 1 if errors else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except OSError as exc:
        print(f"error: {exc}")
        sys.exit(2)
