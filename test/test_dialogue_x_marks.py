"""X Marks the Spot as its live playthroughs send it (RSProx revisions 240 and 241)."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOT_VISITED = "starting-off-if-the-player-has-not-visited-great-kourend-before"
VISITED = "starting-off-if-the-player-has-visited-great-kourend-before"
RETAKE = (
    "starting-off-talking-to-veos-again-if-the-player-previously-did-not-have-"
    "inventory-space-for-the-treasure-scroll"
)
CLUES = [f"talking-to-veos-after-receiving-the-{n}-clue" for n in ("first", "second", "third", "fourth")]


def variants():
    data = json.loads((ROOT / "docs/npc-dialogues.json").read_text(encoding="utf8"))
    return data["X Marks the Spot"]["variants"]


def nodes(steps):
    for step in steps or []:
        yield step
        yield from nodes(step.get("steps"))
        for option in step.get("options") or []:
            yield from nodes(option.get("steps"))


def spoken(steps):
    return [node.get("text") or node.get("player") or node.get("npc") for node in nodes(steps)]


def menus(steps):
    return [(node.get("prompt"), [o["text"] for o in node["options"]]) for node in nodes(steps) if node.get("options")]


def test_both_starts_ask_before_starting():
    prompt = ("Start the X Marks the Spot quest?", ["Yes.", "No."])
    assert prompt in menus(variants()[NOT_VISITED])
    assert prompt in menus(variants()[VISITED])


def test_unvisited_start_sends_the_captured_lines_and_closing_menu():
    steps = variants()[NOT_VISITED]
    lines = spoken(steps)
    assert (
        "I am here on a bit of a hunt. The hunt for treasure. Back in my home of Great Kourend "
        "I came across a scroll. I believe it will lead me to something of great value."
    ) in lines
    assert not any(line and "If you need any extra help" in line for line in lines)
    assert (None, ["Okay, thanks Veos.", "Tell me more about Great Kourend."]) in menus(steps)


def test_retaking_the_scroll_hands_it_over_instead_of_replaying_a_menu():
    steps = variants()[RETAKE]
    assert not any(node.get("type") == "jump" for node in nodes(steps))
    assert any(line and line.startswith("Take this scroll.") for line in spoken(steps))
    assert "6c4VUj" in [node.get("id") for node in nodes(steps)]


def test_mid_quest_talks_open_with_the_captured_menu():
    menu = (None, ["Let's talk about my quest.", "Tell me more about Great Kourend.", "See you later."])
    for name in CLUES:
        assert menus(variants()[name])[0] == menu, name
    first = spoken(variants()[CLUES[0]])
    assert "I could do with some extra help." in first
    assert any(line and line.endswith("Maybe look for someone called Bob?") for line in first)


def test_casket_lines_match_the_captures():
    assert "Hmm... Must have been the wind." in spoken(variants()["digging-the-last-clue"])
    (refusal,) = spoken(variants()["attempting-to-open-the-ancient-casket"])
    assert "he's docked at the northernmost pier" in refusal


def test_ids_the_consumer_binds_are_kept():
    found = {node.get("id") for steps in variants().values() for node in nodes(steps)}
    assert {"eWfCON", "mr8wL6", "72KzXR", "vNA0zu", "6c4VUj", "dwNSh0", "HSuTNF", "03vD77", "TS1Ekm",
            "LwCVJ0", "o1ZFeh", "lPfEU9", "J70ben"} <= found
