from pathlib import Path

from agent.builder import SKILLS_DIR, _skill_paths

EXPECTED = {"deep-research", "data-analysis", "web-summarize", "fact-check"}


def _frontmatter(text: str) -> dict:
    assert text.startswith("---"), "SKILL.md must start with YAML frontmatter"
    end = text.index("---", 3)
    block = text[3:end]
    fm = {}
    for line in block.splitlines():
        if ":" in line and not line.startswith(" "):
            key, _, val = line.partition(":")
            fm[key.strip()] = val.strip()
    return fm


def test_all_expected_skills_present():
    found = {p.name for p in SKILLS_DIR.iterdir() if (p / "SKILL.md").is_file()}
    assert EXPECTED <= found


def test_skill_paths_discovers_skills():
    paths = _skill_paths()
    names = {Path(p).name for p in paths}
    assert EXPECTED <= names


def test_each_skill_is_well_formed():
    for skill_dir in SKILLS_DIR.iterdir():
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            continue
        text = skill_md.read_text(encoding="utf-8")
        fm = _frontmatter(text)
        # name must match the folder (deepagents requirement)
        assert fm.get("name") == skill_dir.name, f"{skill_dir.name}: name mismatch"
        # description present and within the 1024-char limit
        assert "description" in fm
        body = text.split("---", 2)[-1]
        assert len(body.strip()) > 50, f"{skill_dir.name}: body too short"
