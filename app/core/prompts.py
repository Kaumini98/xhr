"""The rules XHR sends to the model before every conversation (T1.9).

Each version is one file in app/prompts/, and the whole file is sent. The file name is the
version in the logs, so never edit a merged prompt: add system_v6.md and change SYSTEM_PROMPT.
"""

from dataclasses import dataclass, field, replace
from datetime import date
from pathlib import Path

PROMPT_FOLDER = Path(__file__).parents[1] / "prompts"


# repr=False keeps the text out of logs if a prompt is ever printed.
@dataclass(frozen=True)
class SystemPrompt:
    version: str
    text: str = field(repr=False)

    def in_language(self, language: str) -> "SystemPrompt":
        """The same prompt and version, with "{language}" filled in."""
        return replace(self, text=self.text.replace("{language}", language))

    def on_day(self, day: date) -> "SystemPrompt":
        """The same prompt and version, with "{today}" filled in, e.g. "2026-12-18 (Friday)"."""
        return replace(self, text=self.text.replace("{today}", f"{day:%Y-%m-%d (%A)}"))


def load_prompt(version: str, folder: Path = PROMPT_FOLDER) -> SystemPrompt:
    """Read <version>.md. Raises if the file is missing or empty."""
    text = (folder / f"{version}.md").read_text(encoding="utf-8").strip()
    if not text:
        raise ValueError(f"The prompt file {version}.md is empty")
    return SystemPrompt(version, text)


# Read once, when the API starts: without its rules XHR must not start.
SYSTEM_PROMPT = load_prompt("system_v5")
