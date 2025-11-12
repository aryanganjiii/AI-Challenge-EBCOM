from __future__ import annotations
import re

class LanguageService:
    @staticmethod
    def detect(text: str) -> str:
        return "fa" if re.search(r"[\u0600-\u06FF]", text or "") else "en"

    @staticmethod
    def note_for_summary(lang: str) -> str:
        return "\n\nLanguage: {0}\nWrite all `key_points` and `caveats` in {1}.".format(
            lang, "Persian (Farsi)" if lang == "fa" else "English"
        )

    @staticmethod
    def note_for_synthesis(lang: str) -> str:
        return (
            "\n\nLanguage: {0}\n"
            "Write `thesis` and every item in `points` in {1}. "
            "Keep citation brackets like [S1] as-is."
        ).format(lang, "Persian (Farsi)" if lang == "fa" else "English")
