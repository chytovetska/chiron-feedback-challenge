from src.store import CODE_DIR


def load_prompt(name: str) -> str:
    return (CODE_DIR / "prompts" / f"{name}.md").read_text(encoding="utf-8")
