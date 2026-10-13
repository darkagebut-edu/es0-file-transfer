import tomllib
from pathlib import Path


def test_docs_do_not_hardcode_version():
    root = Path(__file__).resolve().parents[2]
    pyproject = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    version = pyproject["project"]["version"]

    docs_to_check = [
        root / "README.md",
        root / "skill" / "SKILL.md",
        root / "skill" / "references" / "cli.md",
        root / "OPENCODE_PROMPT.md",
        root / "INTRANET_README.md",
    ]

    for doc in docs_to_check:
        if doc.exists():
            text = doc.read_text(encoding="utf-8")
            assert version not in text, f"Version '{version}' should not be hardcoded in {doc}"
