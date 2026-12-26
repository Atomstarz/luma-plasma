"""Small translation catalog. Each record must have all locales."""
from pathlib import Path
LANGS = dict(ru="Русский", en="English", de="Deutsch", es="Español", fr="Français")
TEXT = {}
for row in Path(__file__).with_name("strings.tsv").read_text(encoding="utf-8").splitlines():
    if row:
        key, *translations = row.split("\t")
        if len(translations) != len(LANGS) or key in TEXT:
            raise ValueError(key)
        TEXT[key] = dict(zip(LANGS,translations))


def tr(key, lang):
    return TEXT[key][lang]
