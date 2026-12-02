"""Secrets of the North keeps each Hazeel Cult side to itself and shows the disguised heads."""

import json
from pathlib import Path

import config
from scripts.dialogues import update
from scripts.dialogues.hooks import speaker_ids

ROOT = Path(__file__).resolve().parents[1]
NAME = "Secrets of the North"


def record():
    path = ROOT / "docs/npc-dialogues.json"
    return json.loads(path.read_text(encoding="utf8"))[NAME]


def walk(nodes):
    for node in nodes:
        yield node
        yield from walk(node.get("steps", []))
        for option in node.get("options", []):
            yield from walk(option.get("steps", []))


def test_annotation_changes_only_the_three_reviewed_bullet_depths():
    page = json.loads(
        (config.DATA_PATH / "dialogues" / "quest-pages.json").read_text(encoding="utf8")
    )[f"Transcript:{NAME}"]
    structure = json.loads(
        (config.DATA_PATH / "dialogues" / "runtime-bindings.json").read_text(
            encoding="utf8"
        )
    )[NAME]["structure"]
    assert structure["revision"] == page["revision"]
    annotated = update.apply_structure_annotations(
        NAME, page["wikitext"], structure, page["revision"]
    )
    changed = [
        number
        for number, pair in enumerate(
            zip(page["wikitext"].splitlines(), annotated.splitlines()), 1
        )
        if pair[0] != pair[1]
    ]
    assert changed == [473, 499, 523]


def test_each_side_summons_hazeel_inside_its_own_condition():
    steps = record()["variants"]["on-the-trail-talking-to-hazeel-alomone"]
    opposed, helped = steps[0], steps[1]
    assert opposed["text"] == "If the player opposed the cult:"
    assert helped["text"] == "If the player helped the cult:"
    # Nothing of either side is left outside its condition.
    assert not [step for step in steps[2:] if step.get("type") == "action"]
    actions = [
        [node["text"] for node in walk(side["steps"]) if node.get("type") == "action"]
        for side in (opposed, helped)
    ]
    assert actions == [
        ["Khazard appears before Hazeel, Clivet, and the player."],
        ["Hazeel appears.", "Khazard appears before Hazeel, Alomone, and the player."],
    ]


def test_disguised_speakers_get_the_disguise_chathead():
    lines = {
        node["speaker"]: node.get("speaker_ids")
        for variant in record()["variants"].values()
        for node in walk(variant)
        if node.get("type") == "line" and "(" in node.get("speaker", "")
    }
    assert lines == {
        "Big Fish (Hazeel)": [12053],
        "Dead Wolf (General Khazard)": [12060],
    }


def test_a_disguise_needs_both_names_to_be_participants():
    participants = ["Dead Wolf", "General Khazard"]
    identities = {
        "Dead Wolf": ([2], {"Dead Wolf"}),
        "General Khazard": ([1], {"General Khazard"}),
    }
    assert speaker_ids("Dead Wolf (General Khazard)", participants, identities) == [2]
    assert speaker_ids("Dead Wolf (Hazeel)", participants, identities) == []
    assert speaker_ids("Big Fish (General Khazard)", participants, identities) == []


REPORT = "a-death-in-the-family-talking-to-the-carnillean-guard-after-inspecting-the-crime-scene"


def test_the_report_menu_is_one_menu_of_five_options():
    choices = [
        node
        for node in walk(record()["variants"][REPORT])
        if node.get("type") == "choice"
    ]
    menu = choices[0]
    assert [option["text"] for option in menu["options"]] == [
        "I think that's everything.",
        "The window was broken from the outside.",
        "Ceril was stabbed from behind.",
        "A hidden room above us was broken into.",
        "I have to go.",
    ]
    assert (
        menu["options"][0]["condition"]
        == "If the player has gone through the three options:"
    )
    # Every option has its own words; none only points at another's.
    assert all(option["steps"][0].get("type") != "jump" for option in menu["options"])
    for option in menu["options"][1:4]:
        assert option["steps"][-1] == {
            "type": "jump",
            "reference": "other",
            "id": option["steps"][-1]["id"],
        }


def test_the_guard_asked_again_before_the_family_says_the_captured_line():
    steps = record()["variants"][
        "the-mysterious-benefactor-talking-to-the-carnillean-guard-after-being-allowed-to-question-the-family"
    ]
    assert steps[0]["text"].startswith("Hello there. If you wish to ask some questions")
    assert "Claus, who's down in the kitchen." in steps[0]["text"]


SUMMONED = "on-the-trail-talking-to-hazeel-after-he-is-summoned"


def test_hazeel_after_he_is_summoned_still_plays_the_helped_side_conversation():
    data = record()
    steps = data["variants"][SUMMONED]
    jump = steps[-1]
    assert jump["id"] == "PDi7_i"
    # The navigation binding resolves it: no bare "above" reference is left.
    assert "reference" not in jump
    branch = data["branches"][jump["steps"][0]["branch"]]
    spoken = [
        node.get("player") or node.get("text")
        for node in walk(branch)
        if node.get("type") in (None, "line")
    ]
    assert "I assure you, this is important." in spoken
    assert any(
        node.get("type") == "action"
        and node["text"] == "Khazard appears before Hazeel, Alomone, and the player."
        for node in walk(branch)
    )
