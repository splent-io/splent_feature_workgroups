"""The Spanish catalog is complete, compiled and extracted from the code."""

from pathlib import Path

from babel.messages.mofile import read_mo
from babel.messages.pofile import read_po

TRANSLATIONS = Path(__file__).resolve().parents[2] / "translations"
PO = TRANSLATIONS / "es" / "LC_MESSAGES" / "messages.po"
MO = PO.with_suffix(".mo")
POT = TRANSLATIONS / "messages.pot"


def _read(path, locale=None):
    with open(path, "rb") as f:
        return read_po(f, locale=locale)


def _ids(catalog):
    return {m.id for m in catalog if m.id}


def _messages(catalog):
    def forms(value):
        return tuple(value) if isinstance(value, (tuple, list)) else (value,)

    return {
        (m.context, forms(m.id)): forms(m.string)
        for m in catalog
        if m.id and not m.fuzzy
    }


def test_every_message_is_translated_and_none_is_fuzzy():
    catalog = _read(PO, "es")
    assert [m.id for m in catalog if m.id and not m.string] == []
    assert [m.id for m in catalog if m.id and m.fuzzy] == []


def test_the_compiled_catalog_says_what_the_source_says():
    """By content, not by the files' dates, which git does not keep."""
    with open(MO, "rb") as f:
        compiled = read_mo(f)
    assert _messages(compiled) == _messages(_read(PO, "es"))


def test_the_catalog_matches_the_extracted_messages():
    assert _ids(_read(PO, "es")) == _ids(_read(POT))
