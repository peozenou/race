"""Name helpers shared by the free-source drafts (standard library only).

THE RACE keys players the way Tennis Explorer did: "Last First", accents
stripped, e.g. "Auger Aliassime Felix" or "Struff Jan-Lennard". The new
sources spell names differently (ATP link slugs such as
"felix-auger-aliassime", or separate first/last fields), so joins compare
the set of name tokens rather than the exact string. An optional alias CSV
covers the rare player whose tokens differ between sources.
"""
import csv
import json
import re
import unicodedata
from pathlib import Path


def strip_accents(text):
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def tokens(text):
    """Order-free token set: lowercase, no accents, hyphens/dots/apostrophes split."""
    plain = strip_accents(text).lower()
    plain = re.sub(r"[-_.'’]", " ", plain)
    return frozenset(t for t in plain.split() if t)


def te_key(first, last):
    """Build a Tennis-Explorer-style "Last First" key from separate fields."""
    return f"{strip_accents(last).strip()} {strip_accents(first).strip()}".strip()


def load_expected(path):
    """Expected keys from a TE-shaped JSON ({"atp": {...}, "race": {...}}),
    a JSON list, or a text file with one "Last First" name per line."""
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    if p.suffix == ".json":
        data = json.loads(text)
        if isinstance(data, list):
            return list(dict.fromkeys(data))
        keys = []
        for part in ("race", "atp"):
            keys.extend(data.get(part, {}))
        return list(dict.fromkeys(keys))
    return [line.strip() for line in text.splitlines() if line.strip() and not line.startswith("#")]


def load_aliases(path):
    """CSV with columns te_key,source_name (source_name may be an ATP slug)."""
    if not path:
        return {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        return {tokens(r["source_name"]): r["te_key"] for r in csv.DictReader(f)}


class Matcher:
    """Map a source spelling to one expected "Last First" key, or None."""

    def __init__(self, expected, aliases=None):
        self.by_tokens = {}
        clashes = set()
        for key in expected:
            t = tokens(key)
            if t in self.by_tokens and self.by_tokens[t] != key:
                clashes.add(key)
            self.by_tokens[t] = key
        if clashes:
            raise ValueError(f"Expected names share the same tokens: {sorted(clashes)}")
        self.aliases = aliases or {}

    def match(self, source_name):
        t = tokens(source_name)
        return self.aliases.get(t) or self.by_tokens.get(t)
