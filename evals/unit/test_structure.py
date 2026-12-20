import shutil

import pytest

import check_structure as cs
import sync_skills


def test_repo_skills_pass_structure_checks():
    assert cs.check_all_skills() == []


def test_every_skill_in_the_sync_list_exists_and_vice_versa():
    on_disk = sorted(p.name for p in cs.SKILLS.iterdir() if p.is_dir())
    assert on_disk == sorted(sync_skills.ALL_SKILLS)


def test_generated_files_and_claude_copy_are_in_sync():
    assert sync_skills.differences() == []


def test_every_skill_carries_the_ground_rules():
    rules = (sync_skills.SHARED / sync_skills.GROUND_RULES).read_text(encoding="utf-8").strip()
    for skill in sync_skills.ALL_SKILLS:
        assert rules in (cs.SKILLS / skill / "SKILL.md").read_text(encoding="utf-8"), skill


@pytest.fixture
def skill_copy(tmp_path):
    root = tmp_path / "skills"
    shutil.copytree(cs.SKILLS, root)
    return root


def test_name_must_match_folder(skill_copy):
    md = skill_copy / "evalbase-run" / "SKILL.md"
    md.write_text(md.read_text(encoding="utf-8").replace("name: evalbase-run", "name: other"), encoding="utf-8")
    assert any("does not match folder" in e for e in cs.check_all_skills(skill_copy))


def test_missing_reference_is_caught(skill_copy):
    (skill_copy / "evalbase-error-analysis" / "references" / "error-analysis.md").unlink()
    assert any("references/error-analysis.md" in e for e in cs.check_all_skills(skill_copy))


def test_reference_to_another_skills_file_is_caught(skill_copy):
    # evalbase-judge-check has no copy of code-checks.md, so naming it there must fail
    md = skill_copy / "evalbase-judge-check" / "SKILL.md"
    md.write_text(md.read_text(encoding="utf-8") + "\nSee `references/code-checks.md`.\n", encoding="utf-8")
    assert any("code-checks.md" in e for e in cs.check_all_skills(skill_copy))


def test_unknown_skill_name_is_caught(skill_copy):
    md = skill_copy / "evalbase" / "SKILL.md"
    md.write_text(md.read_text(encoding="utf-8") + "\nThen use `evalbase-magic`.\n", encoding="utf-8")
    assert any("evalbase-magic" in e for e in cs.check_all_skills(skill_copy))


def test_long_skill_md_is_caught(skill_copy):
    md = skill_copy / "evalbase" / "SKILL.md"
    md.write_text(md.read_text(encoding="utf-8") + "x\n" * 500, encoding="utf-8")
    assert any("lines" in e for e in cs.check_all_skills(skill_copy))


def test_private_term_is_caught(tmp_path):
    (tmp_path / "README.md").write_text("Built at Acmecorp.\n", encoding="utf-8")
    assert cs.check_private_terms(tmp_path, ["acmecorp"])
    assert cs.check_private_terms(tmp_path, ["acme"]) == []  # glued into a longer word: not a hit


def test_ground_rules_are_replaced_between_markers():
    text = f"intro\n{sync_skills.BEGIN}\nold rules\n{sync_skills.END}\noutro\n"
    out = sync_skills.with_ground_rules(text, "new rules\n")
    assert "old rules" not in out and "new rules" in out and out.startswith("intro") and out.endswith("outro\n")
    with pytest.raises(ValueError):
        sync_skills.with_ground_rules("no markers", "rules")


# --- the chat prompt must not drift from the skills (P4 follow-up) ---

def prompt_copy(tmp_path, transform=lambda t: t):
    p = tmp_path / "evalbase-chat.md"
    p.write_text(transform(cs.CHAT_PROMPT.read_text(encoding="utf-8")), encoding="utf-8")
    return p


def test_real_chat_prompt_passes_the_drift_check():
    assert cs.check_chat_prompt() == []


def test_prompt_missing_a_step_fails_the_drift_check(tmp_path):
    p = prompt_copy(tmp_path, lambda t: t.replace("## Step 7: Pick graders", "## Pick graders"))
    errors = cs.check_chat_prompt(p)
    assert any("Step 7" in e for e in errors)


def test_prompt_missing_a_ground_rule_title_fails(tmp_path):
    p = prompt_copy(tmp_path, lambda t: t.replace("Unknown is not no", "Unknown is fine"))
    assert any("Unknown is not no" in e for e in cs.check_chat_prompt(p))


def test_prompt_missing_a_verdict_word_fails(tmp_path):
    p = prompt_copy(tmp_path, lambda t: t.replace("REGRESSED", "WORSE"))
    assert any("REGRESSED" in e for e in cs.check_chat_prompt(p))


def test_missing_prompt_file_is_a_failure(tmp_path):
    assert cs.check_chat_prompt(tmp_path / "nope.md") != []
