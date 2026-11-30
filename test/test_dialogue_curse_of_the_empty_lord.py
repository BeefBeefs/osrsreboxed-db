"""Curse of the Empty Lord's miniquest transcript is exported and indexed to its ghosts."""

import hashlib
import json
from pathlib import Path

import pytest

from scripts.dialogues.update import apply_capture_lines

ROOT = Path(__file__).resolve().parents[1]
PAGE = "Transcript:Curse of the Empty Lord"
# Wiki NPC IDs of the six ghosts (Rennard, Dhalak, Valdez, Kharrim, Lennissa, Viggora).
GHOSTS = {3450: "rennard", 3451: "dhalak", 3452: "valdez", 3453: "kharrim", 3454: "lennissa", 3455: "viggora"}
# Who each ghost points the player to next, one location per sequence.
NEXT = {
    "valdez": "Rennard",
    "rennard": "Kharrim",
    "kharrim": "Lennissa",
    "lennissa": "Dhalak",
    "dhalak": "Viggora",
}


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf8"))


def conditions(steps):
    found = []
    for step in steps or []:
        if step.get("type") == "condition":
            found.append(step)
        found += conditions(step.get("steps"))
        for option in step.get("options") or []:
            found += conditions(option.get("steps"))
    return found


def test_miniquest_record_is_exported_with_every_ghost_section():
    record = load("docs/npc-dialogues.json")["Curse of the Empty Lord"]
    variants = record["variants"]
    for ghost in GHOSTS.values():
        assert f"talking-to-{ghost}" in variants
        assert f"talking-to-{ghost}-talking-to-{ghost}-again" in variants
    assert "talking-to-any-mysterious-ghost-without-a-ghostspeak-amulet" in variants
    assert "talking-to-any-mysterious-ghost-in-the-wrong-location" in variants


def test_each_ghost_keeps_one_identified_branch_per_sequence():
    variants = load("docs/npc-dialogues.json")["Curse of the Empty Lord"]["variants"]
    for ghost, target in NEXT.items():
        for variant in (f"talking-to-{ghost}", f"talking-to-{ghost}-talking-to-{ghost}-again"):
            located = [c for c in conditions(variants[variant]) if c["text"].startswith(f"If {target} is ")]
            assert len(located) == 3, (variant, located)
            assert all(c.get("id") for c in located)


def test_transcript_is_a_candidate_for_each_ghost():
    index = load("docs/npc-dialogue-index.json")
    for npc_id in GHOSTS:
        assert any(entry["page"] == PAGE for entry in index[str(npc_id)])


def test_cached_source_is_the_reviewed_revision():
    pages = load("data/dialogues/quest-pages.json")
    assert pages[PAGE]["revision"] == 15354024


def test_captured_wording_is_layered_over_the_reviewed_revision():
    source = load("data/dialogues/capture-sources.json")["Curse of the Empty Lord"]
    page = load("data/dialogues/quest-pages.json")[PAGE]
    assert source["revision"] == page["revision"]
    lines = page["wikitext"].splitlines()
    for fix in source["lines"]:
        assert hashlib.sha256(lines[fix["line"] - 1].encode()).hexdigest() == fix["sha256"]
    raw = apply_capture_lines("Curse of the Empty Lord", page["wikitext"], source, page["revision"])
    assert raw == apply_capture_lines("Curse of the Empty Lord", page["wikitext"], source, page["revision"])
    with pytest.raises(ValueError, match="Stale dialogue capture source"):
        apply_capture_lines("Curse of the Empty Lord", page["wikitext"], source, page["revision"] + 1)


def test_exported_lines_follow_the_revision_242_capture():
    record = load("docs/npc-dialogues.json")["Curse of the Empty Lord"]
    exported = json.dumps(record, ensure_ascii=False)
    assert "[lad/lass]" not in exported
    assert "Ah, yer misunderstand me. I wasn't generalising" in exported
    assert "But the God Wars were another story entirely..." in exported
    # Both of Kharrim's talks give the Entrana directions with the second line (capture tick 2200).
    for variant in ("talking-to-kharrim", "talking-to-kharrim-talking-to-kharrim-again"):
        entrana = [
            c for c in conditions(record["variants"][variant])
            if c["text"] == "If Lennissa is in the Entrana church:"
        ]
        assert len(entrana) == 1
        called = record["branches"][entrana[0]["steps"][0]["branch"]]
        assert called[1]["text"] == "I suggest you search the larger temples to his honour."

