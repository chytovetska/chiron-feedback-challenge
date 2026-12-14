"""Chiron principles (CHIRON.md, 'Що має вміти студент') as stable keys."""
from typing import Literal

PRINCIPLES: dict[str, str] = {
    "open_question": "Поставити відкрите питання",
    "rerunnable_system": "Побудувати систему, яку можна запустити знову",
    "agreed_check": "Домовитися, що означає «працює»",
    "own_ai_work": "Показати власну роботу з ШІ",
    "learning_from_variety": "Вчитися на різних рішеннях однієї задачі",
}
PrincipleKey = Literal[
    "open_question", "rerunnable_system", "agreed_check", "own_ai_work", "learning_from_variety"
]


def principles_legend() -> str:
    return "\n".join(f"- {k}: {v}" for k, v in PRINCIPLES.items())
