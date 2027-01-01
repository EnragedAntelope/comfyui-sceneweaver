"""Every concern a user reported, as a combination the generator must never produce again.

Each row locks what the report needs locked, sweeps seeds through the real engine
and asserts the reported combination never comes back. Rows are added in the same
commit as the fix that closes them, and are never removed.
"""
from __future__ import annotations

import re
import unittest
from dataclasses import dataclass, field
from typing import Callable, Mapping

from data import fantasy as FANTASY
from data import horror as HORROR
from data import scifi as SCIFI
from data.genre import POSTURE_VERBS, RANDOM, relation_key, _FAR_PLACEMENT, GenrePack, archetype_for, subjects, type_field, affordances_of, group_of, pool_for, resolved_needs
from data.fantasy import FANTASY_PACK
from data.horror import HORROR_PACK
from data.scifi import SCIFI_PACK
from engine.grammar import head_is_plural
from engine.scene import generate_entity, generate_scene
from scripts.coherence_sweep import pair_classes

SEEDS = 120


@dataclass(frozen=True)
class Concern:
    name: str
    forbidden: Callable[[dict, dict, str], bool]
    widgets: Mapping[str, str] = field(default_factory=dict)
    #: When set, a Scene Entity with this kind *drawn* (not locked) is wired into slot 1.
    wired_kind: "str | None" = None
    #: The genre the row was reported against.
    pack: GenrePack = SCIFI_PACK
    #: The genre the wired entity comes from, when it is not ``pack``.
    guest: "GenrePack | None" = None


def scenes(concern: Concern):
    for seed in range(SEEDS):
        wired = {}
        if concern.wired_kind is not None:
            _text, payload = generate_entity(
                seed, concern.guest or concern.pack, widgets={"kind": concern.wired_kind}
            )
            wired = {1: dict(payload, locked=[])}
        text, document = generate_scene(
            seed + 50_000, concern.pack, widgets=dict(concern.widgets),
            wired_entities=wired, entity_count=1,
        )
        if document["entities"]:
            yield seed, document["entities"][0], document, text


_FORM_WORDS = {"stand": {"standing", "upright"}, "sit": {"seated", "slumped"}}


def _posture(text: str, table: Mapping) -> "str | None":
    """The posture a form's or an act's first word names, if any."""
    first = text.split(" ")[0] if text else ""
    return next((p for p, words in table.items() if first in words), None)


def _posture_clash(record: dict) -> bool:
    form = _posture(said(record, "form"), _FORM_WORDS)
    act = _posture(said(record, "situation"), POSTURE_VERBS)
    return None not in (form, act) and form != act


def said(record: dict, name: str) -> str:
    return (record.get(name) or "").lower()


_WORLD_TYPES = (
    "rocky planet", "ice moon", "ringed world", "dwarf planet", "ocean world", "rogue planet",
    "volcanic moon", "lava world", "carbon planet", "gas giant", "ice giant", "ring system",
)
_BUILT_SCENERY = (
    "scatter of dead hulls", "distant station with a row of lights",
    "swarm of support landers at a safe distance", "scatter of navigation beacons",
    "distant formation holding station", "distant wrecked starship turning end over end",
)
#: Robot forms with no legs, so a leg appendage on one is bolted to nothing.
_LEGLESS_FORMS = (
    "serpentine segmented chassis", "tracked chassis", "boxy utility chassis",
    "twin-armed hauler frame", "hovering disc chassis", "spherical drone body",
    "wheeled drone body",
)

#: More than two of something, and the cardinality classes whose noun cannot
#: honestly appear more than twice. Read against ``value_cardinality`` rather
#: than against a list of nouns, so the row keeps working as the pools grow.
_MANY_COUNTS = frozenset({
    "a dozen", "rows of", "banks of", "a constellation of", "a ring of",
    "a cluster of", "a fan of", "eight", "six", "four", "three",
})
_AT_MOST_TWO = frozenset({
    "a lone part", "a matched pair", "a worn fitting", "a satellite",
    "a long arm", "a hand weapon", "a spinal mount",
})
#: A person's anatomy, or kit worn on the body. None of it is *carried*.
_ANATOMY_OR_WORN = (
    "gauntleted hand", "magnetic boot", "prosthetic arm", "articulated exo-limb",
    "backpack thruster pod", "magnetic safety clamp", "shoulder optic boom",
)

#: The two places with no air to breathe: a face shown there is a render trap.
_NO_AIR = ("high polar orbit", "deep ocean trench of a water world")
_EARTH = (
    r"\b(ships?|freighters?|frigates?|lamps?|lanterns?|derricks?|cranes?|trucks?|trailers?|sleds?|"
    r"galley|overalls?|vests?|jackets?|batons?|tribal|hitch|exhaust pipes?|desert|beach|lakes?|"
    r"forest|jungle|swamp|(?<!hover )boats?|planes?|convoys?|tankers?|barges?|tugs?|buoys?|crates?|catwalks?|"
    r"satellites?)\b"
)


CONCERNS: tuple[Concern, ...] = (
    Concern(
        "a subject drawn into deep space has no silhouette",
        lambda r, d, t: r.get("form") is None,
        widgets={"environment": "deep interstellar void"},
    ),
    Concern(
        "a subject drawn into open orbit has no silhouette",
        lambda r, d, t: r.get("form") is None,
        widgets={"environment": "polar orbit above an ice world"},
    ),
    Concern(
        "a wired gelatinous mass loses its body to the repeat guard",
        lambda r, d, t: r.get("subkind") == "gelatinous mass" and r.get("form") is None,
        wired_kind="alien creature",
    ),
    Concern(
        "a locked robot in deep space is neither a drone nor built for the void",
        lambda r, d, t: r.get("form") is None or r.get("subkind") not in (
            "swarm drone", "courier drone", "repair drone", "survey drone", "welding drone",
            "void combat mech", "hull-crawler robot", "salvage construction mech"),
        widgets={"environment": "deep interstellar void", "entity1_kind": "robot or mech"},
    ),
    Concern(
        "a locked person in open orbit has no silhouette",
        lambda r, d, t: r.get("form") is None,
        widgets={"environment": "polar orbit above an ice world", "entity1_kind": "spacefarer"},
    ),
    Concern(
        "a hover vehicle in a cloud deck is replaced by a wheeled one",
        lambda r, d, t: r.get("kind") == "surface vehicle" and "rolls" in (
            SCIFI_PACK.value_stances["form"].get(r.get("form")) or ()),
        widgets={"environment": "storm band of a gas giant"},
    ),
    Concern(
        "a person in a barren wilderness straps into a seat",
        lambda r, d, t: "seat" in said(r, "situation"),
        widgets={"environment": "barren alien wilderness", "entity1_kind": "spacefarer"},
    ),
    Concern(
        "a person in open orbit wakes from cryo",
        lambda r, d, t: "cryo" in said(r, "situation"),
        widgets={"environment": "polar orbit above an ice world", "entity1_kind": "spacefarer"},
    ),
    Concern(
        "a person in open orbit does anything but an open-space action",
        lambda r, d, t: "open-space" not in resolved_needs(
            SCIFI_PACK, "situation", r.get("situation") or ""),
        widgets={"environment": "high polar orbit", "entity1_kind": "spacefarer"},
    ),
    Concern(
        "a wreck in a star cluster spills across the ground",
        lambda r, d, t: "ground" in said(r, "situation"),
        widgets={"environment": "globular star cluster", "entity1_kind": "wreck"},
    ),
    Concern(
        "a wreck in a comet belt collapses under its own weight",
        lambda r, d, t: bool(re.search(
            r"\b(under its own weight|slide|avalanche|slumping)\b", said(r, "situation"))),
        widgets={"environment": "frozen comet belt", "entity1_kind": "wreck"},
    ),
    Concern(
        "a starship is drawn inside an ice cavern",
        lambda r, d, t: r.get("kind") == "starship",
        widgets={"environment": "subsurface ice cavern"},
    ),
    Concern(
        "a robot in deep void aims into a shaft",
        lambda r, d, t: "shaft" in said(r, "situation"),
        widgets={"environment": "deep interstellar void", "entity1_kind": "robot or mech"},
    ),
    Concern(
        "a hover bike bursts a hub or loses a wheel",
        lambda r, d, t: bool(re.search(r"\b(hub|wheels?|axle|treads?|tracks?)\b", said(r, "situation"))),
        widgets={"entity1_kind": "surface vehicle", "entity1_subkind": "hover bike"},
    ),
    Concern(
        "a disc drone breaks apart at the hip",
        lambda r, d, t: bool(re.search(r"\b(hip|knee|legs?|stamping|striding)\b", said(r, "situation"))),
        widgets={"entity1_kind": "robot or mech", "entity1_subkind": "repair drone"},
    ),
    Concern(
        "an energy being sheds scales or bares jaws",
        lambda r, d, t: bool(re.search(r"\b(scales|jaws|snout|gills?|spines|quills)\b", said(r, "situation"))),
        widgets={"entity1_kind": "alien creature", "entity1_subkind": "energy being"},
    ),
    Concern(
        "an arachnoid coils",
        lambda r, d, t: "coil" in said(r, "situation"),
        widgets={"entity1_kind": "alien creature", "entity1_subkind": "arachnoid"},
    ),
    Concern(
        "a survey glider grinds through grit on wheels",
        lambda r, d, t: bool(re.search(r"\b(grit|gravel|hub|wheels?|tracks?|axle)\b", said(r, "situation"))),
        widgets={"entity1_kind": "surface vehicle", "entity1_subkind": "survey glider"},
    ),
    Concern(
        "a binary star cracks like a planet or wears an aurora",
        lambda r, d, t: bool(re.search(
            r"\b(canyon|continent|crater|crust|aurora|poles?|polar|geysers)\b", said(r, "situation"))),
        widgets={"entity1_kind": "celestial body", "entity1_subkind": "binary star pair"},
    ),
    Concern(
        "a dwarf planet sheds a continent or is banded like a gas giant",
        lambda r, d, t: bool(re.search(r"\b(continent|slide|canyon|crater)\b", said(r, "situation")))
        or r.get("form") in ("banded sphere", "belted sphere"),
        widgets={"entity1_kind": "celestial body", "entity1_subkind": "dwarf planet"},
    ),
    Concern(
        "a world is drawn inside an asteroid field",
        lambda r, d, t: r.get("subkind") in _WORLD_TYPES,
        widgets={"environment": "asteroid field", "entity1_kind": "celestial body"},
    ),
    Concern(
        "a gas giant has a crust",
        lambda r, d, t: bool(re.search(r"\bcrust\b", t.lower())),
        widgets={"entity1_kind": "celestial body", "entity1_subkind": "gas giant"},
    ),
    Concern(
        "a ring system has a pole, an aurora or a crust",
        lambda r, d, t: bool(re.search(r"\b(poles?|polar|aurora|crust|lava)\b", t.lower())),
        widgets={"entity1_kind": "celestial body", "entity1_subkind": "ring system"},
    ),
    Concern(
        "a world stands before built scenery",
        lambda r, d, t: d.get("context") in _BUILT_SCENERY,
        widgets={"entity1_kind": "celestial body"},
    ),
    Concern(
        "a celestial body is counted like an industrial array",
        lambda r, d, t: any(r.get(name) in ("rows of", "banks of", "a constellation of", "a dozen")
                            for name in ("appendage_count", "emitter_count")),
        widgets={"entity1_kind": "celestial body"},
    ),
    *(
        Concern(
            f"a {subkind} carries a weapon or a claw",
            lambda r, d, t: r.get("armament") in (
                "shoulder cannon", "arm-mounted repeater", "missile pod", "gauss rifle mount",
                "flame projector", "vibro-saw blade", "stun emitter", "micro-missile cell",
                "needle gun mount",
            ) or "claw" in said(r, "armament") + said(r, "appendages"),
            widgets={"entity1_kind": "robot or mech", "entity1_subkind": subkind},
        )
        for subkind in ("medical automaton", "courier drone", "survey drone")
    ),
    *(
        Concern(
            f"a {subkind} is drawn tiny or small",
            lambda r, d, t: r.get("scale") in ("tiny", "small"),
            widgets={"entity1_kind": kind, "entity1_subkind": subkind},
        )
        for kind, subkind in (("robot or mech", "siege mech"), ("alien artifact", "monolith"))
    ),
    *(
        Concern(
            f"a {kind} is mothballed, unfinished or half-built",
            lambda r, d, t: r.get("condition") in (
                "mothballed", "unfinished", "half-built", "half-disassembled"),
            widgets={"entity1_kind": kind},
        )
        for kind in ("starship", "robot or mech", "surface vehicle")
    ),
    Concern(
        "a station is sunburnt",
        lambda r, d, t: r.get("condition") == "sunburnt",
        widgets={"entity1_kind": "space station"},
    ),
    Concern(
        "a wreck glows with an array of neon ports",
        lambda r, d, t: r.get("emitter_count") in (
            "a ring of", "a dozen", "rows of", "banks of", "a constellation of", "eight", "six")
        or r.get("emitter_color") in ("magenta", "hot pink", "plasma pink", "signal green",
                                      "soft magenta", "acid green"),
        widgets={"entity1_kind": "wreck"},
    ),
    Concern(
        "an artifact is a cube",
        lambda r, d, t: "cube" in said(r, "form"),
        widgets={"entity1_kind": "alien artifact"},
    ),
    Concern(
        "a vehicle is clad in a part",
        lambda r, d, t: bool(re.search(r"\b(canopy|rubber|tread)\b", said(r, "material"))),
        widgets={"entity1_kind": "surface vehicle"},
    ),
    Concern(
        "a void creature grows a venom spine or a second head",
        lambda r, d, t: r.get("armament") == "venom spine" or r.get("extras") == "secondary head",
        widgets={"entity1_kind": "alien creature", "entity1_subkind": "vacuum drifter"},
    ),
    Concern(
        "a body built for ground or water drifts in a ring system",
        lambda r, d, t: group_of(SCIFI_PACK, "subkind", r.get("subkind") or "") not in (
            "diffuse being", "void dweller"),
        widgets={"environment": "gas giant ring system", "entity1_kind": "alien creature"},
    ),
    Concern(
        "an Earth object reaches the prompt",
        lambda r, d, t: bool(re.search(_EARTH, t.lower())),
    ),
    Concern(
        "an Earth object reaches a wired scene",
        lambda r, d, t: bool(re.search(_EARTH, t.lower())),
        wired_kind="surface vehicle",
    ),
    Concern(
        "a cavern shows a landing field, a horizon or a sky",
        lambda r, d, t: bool(re.search(r"\b(horizon|landing field|sky)\b", d.get("context") or "")),
        widgets={"environment": "hollowed geode cavern"},
    ),
    Concern(
        "a plural context breaks its sentence's verb",
        lambda r, d, t: bool(d.get("context")) and head_is_plural(d["context"]),
    ),
    *(
        Concern(
            f"a suited person in {place} shows a bare face",
            lambda r, d, t: not re.search(r"\bhelmet\b", t.lower()),
            widgets={"environment": place, "entity1_kind": "spacefarer"},
        )
        for place in _NO_AIR
    ),
    Concern(
        "a person carries a helmet as a gadget",
        lambda r, d, t: bool(re.search(r"\bcarry [^.]*\bhelmet", t.lower())),
        wired_kind="spacefarer",
    ),
    *(
        Concern(
            f"a starship in {place} is shaped like an Earth craft",
            lambda r, d, t: resolved_needs(
                SCIFI_PACK, "form", r.get("form") or ""
            ) >= {"open-space"},
            widgets={"environment": place, "entity1_kind": "starship"},
        )
        for place in (
            "upper cloud deck of a gas giant", "methane sea shore", "frozen methane flats",
        )
    ),
    *(
        Concern(
            f"a {kind} is drawn with a tether, cable, chain, rope, net or container",
            lambda r, d, t: bool(re.search(
                r"\b(tether\w*|cables?|chains?|ropes?|nets?|webbing|canisters?|drums?|"
                r"barrels?|eggs?|bladders?|skeleton)\b",
                # The entity's own words and the context; the environment is a
                # named structure, and ``orbital elevator tether`` is a real one.
                " ".join(
                    str(v) for name, v in r.items()
                    if name not in ("index", "source", "genre", "archetype")
                ).lower() + " " + (d.get("context") or "").lower(),
            )),
            wired_kind=kind,
        )
        for kind in ("wreck", "robot or mech", "starship")
    ),
    Concern(
        "a dust lane is drawn as a spine of something vast",
        lambda r, d, t: "spine" in (d.get("context") or ""),
        widgets={"environment": "interstellar dust lane"},
    ),
    Concern(
        "a scout walker is drawn on a serpentine or tracked chassis",
        lambda r, d, t: bool(re.search(
            r"(serpentine|tracked|wheel|disc|spherical|boxy|gantry)", r.get("form") or ""
        )),
        widgets={"entity1_kind": "robot or mech", "entity1_subkind": "scout walker"},
    ),
    Concern(
        "an ice cutter is drawn where there is no cold",
        lambda r, d, t: "cold" not in affordances_of(
            SCIFI_PACK, d.get("environment") or ""
        ),
        widgets={"entity1_kind": "surface vehicle", "entity1_subkind": "ice cutter"},
    ),
    Concern(
        "a starliner carries a weapon",
        lambda r, d, t: bool(r.get("armament")),
        widgets={"entity1_kind": "starship", "entity1_subkind": "starliner"},
    ),
    Concern(
        "a bioship is clad in metal",
        lambda r, d, t: bool(re.search(
            r"(steel|chrome|alloy|titanium|foil|aluminium|ferro)",
            (r.get("material") or "").lower(),
        )),
        widgets={"entity1_kind": "starship", "entity1_subkind": "bioship"},
    ),
    Concern(
        "a small creature is drawn on the furniture of a furnished room",
        lambda r, d, t: r.get("scale") in ("tiny", "small"),
        widgets={"environment": "crew commons", "entity1_kind": "alien creature"},
    ),
    Concern(
        "a flying or floating vehicle carries tracks or wheels",
        lambda r, d, t: bool(re.search(
            r"\b(tracks?|treads?|wheels?|axles?)\b",
            " ".join(said(r, n) for n in ("appendages", "extras", "emitters")),
        )),
        widgets={"environment": "upper cloud deck of a gas giant"},
        wired_kind="surface vehicle",
    ),
    Concern(
        "a legless robot grows a leg",
        lambda r, d, t: said(r, "form") in _LEGLESS_FORMS and bool(
            re.search(r"\blegs?\b", said(r, "appendages"))
        ),
        wired_kind="robot or mech",
    ),
    *(
        Concern(
            f"a {kind} hull stands on struts",
            lambda r, d, t: bool(re.search(
                r"\b(struts?|stubs?)\b",
                " ".join(said(r, n) for n in ("appendages", "extras", "armament")),
            )),
            wired_kind=kind,
        )
        for kind in ("starship", "wreck")
    ),
    Concern(
        "a station is drawn as a building",
        lambda r, d, t: bool(re.search(
            r"\b(tower|pyramidal|curtain wall|vent stacks?|exhaust)\b", t.lower()
        )),
        wired_kind="space station",
    ),
    *(
        Concern(
            f"a civilian {subkind} carries a weapon",
            lambda r, d, t: bool(r.get("armament")),
            widgets={"entity1_kind": "robot or mech", "entity1_subkind": subkind},
        )
        for subkind in ("survey drone", "repair drone")
    ),
    Concern(
        "a submersible carries a weapon",
        lambda r, d, t: bool(r.get("armament")),
        widgets={"environment": "deep ocean trench of a water world",
                 "entity1_kind": "surface vehicle", "entity1_subkind": "submersible"},
    ),
    Concern(
        "a civilian crew member carries a heavy weapon",
        lambda r, d, t: said(r, "armament") in (
            "shoulder-mounted missile tube", "plasma charge harness",
            "magnetic slug thrower", "shoulder-braced arc lance"
        ),
        widgets={"entity1_kind": "spacefarer", "entity1_subkind": "salvager"},
    ),
    # ---- round XIII (the 2026-09-15 batch) ----
    Concern(
        "a count noun is drawn more times than it can exist",
        lambda r, d, t: any(
            (r.get(count_field) or "") in _MANY_COUNTS
            and (SCIFI_PACK.value_cardinality.get(noun_field) or {}).get(
                r.get(noun_field) or ""
            ) in _AT_MOST_TWO
            for noun_field, count_field in SCIFI_PACK.counts.items()
        ),
    ),
    Concern(
        "a person carries their own hands or boots",
        lambda r, d, t: bool(
            (m := re.search(r"\bcarr(?:y|ies)\b([^.]*)", t.lower()))
            and any(w in m.group(1) for w in _ANATOMY_OR_WORN)
        ),
        widgets={"entity1_kind": "spacefarer"},
    ),
    *(
        Concern(
            f"a {role} carries a weapon",
            lambda r, d, t: bool(r.get("armament")),
            widgets={"entity1_kind": "spacefarer", "entity1_subkind": role},
        )
        for role in ("scientist", "cartographer", "engineer", "archaeologist")
    ),
    Concern(
        "a crew weapon is drawn as a present-day firearm",
        lambda r, d, t: bool(re.search(
            r"\b(sidearms?|rifles?|carbines?|pistols?|bandoliers?|shotguns?)\b", t.lower()
        )),
        widgets={"entity1_kind": "spacefarer"},
    ),
    Concern(
        "a world bears a counted row of moonlets",
        lambda r, d, t: "moonlet" in said(r, "appendages"),
        widgets={"entity1_kind": "celestial body"},
    ),
    Concern(
        "a framing that needs distance is used inside a room",
        lambda r, d, t: bool(re.search(
            r"\b(in the distance|further back|further off|far edge|on the horizon)\b",
            t.lower(),
        )),
        widgets={"environment": "cockpit interior"},
    ),
    Concern(
        "something burns at the bottom of an ocean",
        lambda r, d, t: bool(re.search(
            r"\b(fire|burning|ablaze|igniting|aflame|flames?)\b", said(r, "situation")
        )),
        widgets={"environment": "deep ocean trench of a water world"},
    ),
    Concern(
        "a subject with a silhouette available renders without one",
        lambda r, d, t: r.get("form") is None and bool(pool_for(
            SCIFI_PACK, "form",
            {"kind": r.get("kind"), "subkind": r.get("subkind")},
        )),
        widgets={"environment": "observation cupola", "entity1_kind": "robot or mech"},
    ),
    *(
        Concern(
            f"a {subkind} takes a mobile action with a still body",
            lambda r, d, t: bool(re.search(
                r"(limb|fleeing|retreating|stalking|crawling|rearing|burrowing|"
                r"bursting through|lunge|swarming|weaving)", said(r, "situation")
            )),
            widgets={"entity1_kind": "alien creature", "entity1_subkind": subkind},
        )
        for subkind in ("crystalline growth", "plasma drifter", "sessile brooder")
    ),
    *(
        Concern(
            f"a {kind} is drawn with an Earth colour word, animal or room",
            lambda r, d, t: bool(re.search(
                r"\b(rose|brick|moss|mustard|plum|pearl|jade|ivory|chalk|seafoam|salmon|"
                r"coral|mint|mites|street|mess deck|headlamps?|sail-creatures?)\b", t.lower()
            )),
            wired_kind=kind,
        )
        for kind in ("wreck", "surface vehicle", "spacefarer", "alien creature")
    ),
    Concern(
        "a wreck carries a crew in its action",
        lambda r, d, t: bool(re.search(
            r"\b(crew|crews|team|colonists|cordon|troops)\b", said(r, "situation")
        )),
        wired_kind="wreck",
    ),
    Concern(
        "a sealed helmet is drawn with an open face",
        # A helmet the act names belongs to someone else ("anointing a kneeling
        # marine's helmet"), not to this subject's face.
        lambda r, d, t: "helmet" in t.lower().replace(said(r, "situation"), "") and said(r, "aperture") in (
            "open visor", "hood opening", "respirator grille", "breathing mask vent"
        ),
        widgets={"entity1_kind": "spacefarer"},
    ),
    Concern(
        "a heavy frame is drawn in a cramped room",
        lambda r, d, t: said(r, "subkind") in (
            "exosuit walker", "siege mech", "terraforming walker", "mining loader",
            "combat mech", "scout walker", "cargo hauler unit",
        ) or said(r, "scale") in ("massive", "colossal"),
        widgets={"environment": "cockpit interior", "entity1_kind": "robot or mech"},
    ),
    Concern(
        "a station in a debris belt does not say it floats",
        lambda r, d, t: "out in open space" not in t.lower(),
        widgets={"environment": "orbital debris belt"},
        wired_kind="space station",
    ),
    Concern(
        "a submersible in a trench does not say it is underwater",
        lambda r, d, t: "deep underwater" not in t.lower(),
        widgets={"environment": "deep ocean trench of a water world"},
        wired_kind="surface vehicle",
    ),
    Concern(
        "a world shows a terrain feature a person would have to stand on",
        lambda r, d, t: said(r, "aperture") in (
            "lava tube opening", "polar sink hole", "collapsed cave mouth",
            "sinkhole throat", "geothermal vent mouth",
        ),
        wired_kind="celestial body",
    ),
    Concern(
        "an alien person in vacuum shows a bare face",
        lambda r, d, t: "helmet" not in t.lower(),
        widgets={"environment": "high polar orbit", "entity1_kind": "spacefarer",
                 "entity1_subkind": "tusked mercenary"},
    ),
    # --- Round XIV: the 2026-09-16 batch ---
    *(
        Concern(
            f"a {kind} is abandoned, derelict, crashed or breached instead of being a wreck",
            lambda r, d, t: said(r, "condition") in (
                "abandoned", "derelict", "crashed", "breached"),
            widgets={"entity1_kind": kind},
        )
        for kind in ("starship", "robot or mech", "surface vehicle", "space station")
    ),
    Concern(
        "a wreck shows lit emitters or a live act (engines firing, sparks, fire)",
        lambda r, d, t: bool(r.get("emitters")) or bool(
            re.search(r"\b(spark\w*|fire|smouldering|firing|thrusters?)\b", said(r, "situation"))),
        widgets={"entity1_kind": "wreck"},
    ),
    Concern(
        "a wreck carries cables or boxes that read as plugged in",
        lambda r, d, t: bool(re.search(
            r"\b(conduits?|cables?|junction box\w*|scanner housings?|detector housings?"
            r"|ammunition cassettes?)\b",
            " ".join(said(r, n) for n in ("appendages", "extras", "sensors", "armament")))),
        widgets={"entity1_kind": "wreck"},
    ),
    Concern(
        "a context sentence imposes a stance on its context",
        lambda r, d, t: bool(re.search(
            r"crowds in close|stands further back|\bstands\.|\blies\.|further off,", t.lower())),
    ),
    Concern(
        "a creature inside a hull goes for a craft",
        lambda r, d, t: bool(re.search(
            r"\b(drones?|pods?|hulls?|shuttlecraft|ships?|probes?)\b", said(r, "situation"))),
        widgets={"environment": "cockpit interior", "entity1_kind": "alien creature"},
    ),
    Concern(
        "a tiny or small creature takes a craft",
        lambda r, d, t: said(r, "scale") in ("tiny", "small") and bool(re.search(
            r"\b(drones?|pods?|shuttlecraft|ships?|probes?|whole hull|across a hull)\b",
            said(r, "situation"))),
        widgets={"environment": "frozen methane flats", "entity1_kind": "alien creature"},
    ),
    Concern(
        "a creature is drawn over a craft at a place where nothing falls",
        lambda r, d, t: said(r, "situation") == "tearing into a fallen hull",
        widgets={"environment": "lagrange point station cluster",
                 "entity1_kind": "alien creature"},
    ),
    Concern(
        "an arachnoid or insectoid wears an Earth arthropod shell",
        lambda r, d, t: said(r, "material") in ("chitinous carapace", "keratinous plate"),
        widgets={"entity1_kind": "alien creature", "entity1_subkind": "arachnoid"},
    ),
    Concern(
        "a creature carries sail, boom or gimbal rigging",
        lambda r, d, t: bool(re.search(r"\b(sail\w*|booms?|gimbal\w*)\b", t.lower())),
        widgets={"entity1_kind": "alien creature", "entity1_subkind": "void grazer"},
    ),
    Concern(
        "a crew works calmly beside a creature",
        lambda r, d, t: "crew" in (d.get("context") or ""),
        widgets={"environment": "station docking ring interior",
                 "entity1_kind": "alien creature"},
    ),
    Concern(
        "an android bears a cockpit hatch",
        lambda r, d, t: "cockpit" in said(r, "aperture"),
        widgets={"entity1_kind": "robot or mech", "entity1_subkind": "android"},
    ),
    Concern(
        "a droid breaks itself apart with no cause in the frame",
        lambda r, d, t: bool(re.search(
            r"\b(spark\w*|severed|shower of parts|losing a|shorting|hip joint|bursting)\b",
            said(r, "situation"))),
        widgets={"entity1_kind": "robot or mech", "entity1_subkind": "android"},
    ),
    Concern(
        "a machine catches fire in a hangar",
        lambda r, d, t: bool(re.search(r"\b(fire|burning|igniting|smouldering)\b",
                                       said(r, "situation"))),
        widgets={"environment": "spacecraft hangar deck", "entity1_kind": "surface vehicle"},
    ),
    Concern(
        "a person eats or shares a meal",
        lambda r, d, t: bool(re.search(r"\b(meal|food|feast|eating)\b", t.lower())),
        widgets={"environment": "hydrothermal vent field of a water world",
                 "entity1_kind": "spacefarer"},
    ),
    Concern(
        "a person's gear or act says patch or stitching",
        lambda r, d, t: bool(re.search(r"\b(patch kit|patched|stitching|patchwork)\b",
                                       t.lower())),
        widgets={"entity1_kind": "spacefarer"},
    ),
    Concern(
        "a mining machine is spoken as construction equipment",
        lambda r, d, t: bool(re.search(r"\b(loader|breaker arms?|booms?)\b", t.lower())),
        widgets={"entity1_kind": "robot or mech", "entity1_subkind": "mining loader"},
    ),
    Concern(
        "a station shows exhaust, vents or welding lights",
        lambda r, d, t: bool(re.search(r"\b(thrusters?|vents?|welding|grilles?|seams?)\b",
                                       said(r, "emitters"))),
        widgets={"entity1_kind": "space station"},
    ),
    Concern(
        "a starship shows exhaust while its act already describes a plume",
        lambda r, d, t: bool(re.search(r"\b(plume|sheath|long burn|stuck open)\b",
                                       said(r, "situation")))
        and bool(re.search(r"\b(thrusters?|nozzles?|torch|exhaust|nacelles?|drive pods?|vents?)\b",
                           said(r, "emitters"))),
        widgets={"entity1_kind": "starship"},
    ),
    Concern(
        "a deep-space scene trails frozen vapour",
        lambda r, d, t: "frozen vapour" in t.lower(),
        widgets={"environment": "emission nebula"},
    ),
    # --- round XV: the 0916-evening sci-fi batch -------------------------------
    *(
        Concern(
            f"a moon in the sky over {place} is a bare or cratered moon",
            lambda r, d, t: bool(re.search(
                r"\b(twin moons|two moons|cratered moon|in front of a moon|a nearby moon)\b",
                t.lower())),
            widgets={"environment": place},
        )
        for place in ("black sand tidal flat", "barren alien wilderness", "basalt mesa badlands")
    ),
    *(
        Concern(
            f"a context in {place} draws smokestacks, an airport, panels or a string of machines",
            lambda r, d, t: bool(re.search(
                r"(venting steam|venting vapour|landing field|string of|queue of|line of dead"
                r"|solar collectors|scaffold of gantries|curtain of vapour)", said(d, "context"))),
            widgets={"environment": place},
        )
        for place in ("crater basin", "orbital debris belt", "hollowed geode cavern",
                      "storm band of a gas giant")
    ),
    Concern(
        "a creature is half inside a cocoon, a shell or a husk",
        lambda r, d, t: bool(re.search(r"(cocoon|shell of hardened resin|husk)",
                                       said(r, "situation"))),
        widgets={"entity1_kind": "alien creature"},
    ),
    Concern(
        "a creature closes on a drone, a probe or a cargo pod",
        lambda r, d, t: bool(re.search(r"\b(drones?|probes?|cargo pods?)\b", said(r, "situation"))),
        widgets={"entity1_kind": "alien creature"},
    ),
    Concern(
        "a starship carries a detached panel, boom, clamp, arm or pod",
        lambda r, d, t: bool(re.search(
            r"(solar|radiator vane|grapple|clamp|outrigger|towed|external fuel|boom arm"
            r"|refuelling probe|mine rack|cargo pod)",
            said(r, "appendages") + " " + said(r, "extras"))),
        widgets={"entity1_kind": "starship"},
    ),
    Concern(
        "a surface vehicle carries a mast, clamp, hoist or outrigger",
        lambda r, d, t: bool(re.search(
            r"(mast|clamp|outrigger|hoist|gantry|whip aerial|array panel|locker)",
            " ".join(said(r, f) for f in ("appendages", "extras", "sensors")))),
        widgets={"entity1_kind": "surface vehicle"},
    ),
    *(
        Concern(
            f"a wheeled or tracked {kind} is under water",
            lambda r, d, t: "rolls" in SCIFI_PACK.value_stances["form"].get(r.get("form"), ()),
            widgets={"environment": "hydrothermal vent field of a water world", "entity1_kind": kind},
        )
        for kind in ("robot or mech", "surface vehicle")
    ),
    Concern(
        "a crewmate in open space is not said to be suited",
        lambda r, d, t: "crewmate" in said(r, "situation") and "suit" not in said(r, "situation"),
        widgets={"environment": "orbital debris belt", "entity1_kind": "spacefarer"},
    ),
    Concern(
        "a starship at a planet's surface flies a fleet manoeuvre",
        lambda r, d, t: bool(re.search(
            r"(formation|escorts|moon|banded world|past a derelict|blockade|interceptors"
            r"|searchlight|signal beacon|wake of particles|long plume|debris curtain)",
            said(r, "situation"))),
        widgets={"environment": "red dust plain of a dead world", "entity1_kind": "starship"},
    ),
    Concern(
        "a ground vehicle with no flight stance burns through re-entry",
        lambda r, d, t: "re-entry" in said(r, "situation") and not (
            {"flies", "hovers"} & set(SCIFI_PACK.value_stances["form"].get(r.get("form"), ()))),
        widgets={"environment": "floating-rock plateau", "entity1_kind": "surface vehicle"},
    ),
    Concern(
        "a rooted growth grows out of a deck",
        lambda r, d, t: said(r, "subkind") in ("fungal colony", "plant-form", "crystalline growth"),
        widgets={"environment": "hydroponics bay", "entity1_kind": "alien creature"},
    ),
    Concern(
        "a bell-bodied swimmer sits on dry ground",
        lambda r, d, t: said(r, "subkind") == "cephalopod",
        widgets={"environment": "cracked salt flat", "entity1_kind": "alien creature"},
    ),
    Concern(
        "a machine is said to carry an arm or a limb",
        lambda r, d, t: bool(re.search(r"\bcarr(y|ies)\b[^.]*\b(arms?|limbs?)\b", t.lower())),
        widgets={"entity1_kind": "robot or mech"},
    ),
    Concern(
        "a submersible shows treads or tracks",
        lambda r, d, t: bool(re.search(r"\b(treads?|tracks?)\b", t.lower())),
        widgets={"entity1_kind": "surface vehicle", "entity1_subkind": "submersible"},
    ),
    # --- round XV: the 0917 fantasy batch ---------------------------------------
    Concern(
        "a giant's size is a vague word",
        lambda r, d, t: said(r, "scale") in ("large", "huge", "colossal", "small", "tiny"),
        widgets={"entity1_kind": "giant-kin"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a forge holds a library's, a temple's or a hall's furniture",
        lambda r, d, t: bool(re.search(r"(books|feasting|pews|altar|lectern)", said(d, "context"))),
        widgets={"environment": "blacksmith's forge"}, pack=FANTASY_PACK,
    ),
    *(
        Concern(
            f"birds or wild horses stand behind a subject in {place}",
            lambda r, d, t: bool(re.search(r"(ravens|gulls|heron|eagles|wild horses)",
                                           said(d, "context"))),
            widgets={"environment": place}, pack=FANTASY_PACK,
        )
        for place in ("rolling highland hills", "shallow river ford", "sea of clouds")
    ),
    Concern(
        "a wizard's tower has a weapon",
        lambda r, d, t: r.get("armament") is not None,
        widgets={"entity1_kind": "structure", "entity1_subkind": "wizard's tower"},
        pack=FANTASY_PACK,
    ),
    *(
        Concern(
            f"a {subkind} is said to carry a body part",
            lambda r, d, t: bool(re.search(
                r"\bcarr(y|ies)\b[^.]*\b(talons?|claws?|arms?|fists?)\b", t.lower())),
            widgets={"entity1_subkind": subkind, "entity1_kind": kind}, pack=FANTASY_PACK,
        )
        for kind, subkind in (("hybrid folk", "harpy"), ("construct", "gargoyle"))
    ),
    Concern(
        "a minotaur carries reed pipes into a fight",
        lambda r, d, t: "pipes" in t.lower(),
        widgets={"entity1_kind": "hybrid folk", "entity1_subkind": "minotaur"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a sea-going ship sits in a shallow ford",
        lambda r, d, t: said(r, "subkind") in ("galleon", "longship", "war galley", "pirate sloop"),
        widgets={"environment": "shallow river ford", "entity1_kind": "vessel"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a wagon carries a ship's parts",
        lambda r, d, t: bool(re.search(r"\b(anchor|stern|waterline|sails?|masts?|barnacled)\b",
                                       t.lower())),
        widgets={"entity1_kind": "vessel", "entity1_subkind": "painted travelling wagon"},
        pack=FANTASY_PACK,
    ),
    Concern(
        "a wheeled vehicle climbs a mountain peak",
        lambda r, d, t: said(r, "subkind") in FANTASY.SUBKIND_GROUPS["land vehicle"],
        widgets={"environment": "snowbound mountain peak", "entity1_kind": "vessel"},
        pack=FANTASY_PACK,
    ),
    Concern(
        "a newly launched vessel is rotting or abandoned",
        lambda r, d, t: bool(re.search(r"(abandoned|peeling|rotting|overgrown|broken)",
                                       said(r, "situation"))),
        widgets={"entity1_kind": "vessel", "entity1_condition": "newly launched"},
        pack=FANTASY_PACK,
    ),
    Concern(
        "a living beast weathers like a statue",
        lambda r, d, t: r.get("situation") in FANTASY._STONE_ACTS
        and r.get("condition") != "petrified",
        widgets={"entity1_kind": "mythic beast"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a structure rings an Earth bell",
        lambda r, d, t: bool(re.search(r"\bbells?\b", t.lower())),
        widgets={"entity1_kind": "structure"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a sea wyrm hangs a lure from its mouth",
        lambda r, d, t: "lure" in t.lower(),
        widgets={"entity1_kind": "dragon", "entity1_subkind": "leviathan"}, pack=FANTASY_PACK,
    ),
    *(
        Concern(
            f"a {kind} in a warm forest coats things in ice",
            lambda r, d, t: bool(re.search(r"\b(rime|freezing|hail|frost-rimed)\b", t.lower())),
            widgets={"environment": "ancient oak forest", "entity1_kind": kind}, pack=FANTASY_PACK,
        )
        for kind in ("artifact", "dragon", "structure")
    ),
    Concern(
        "an artifact hangs in open sky",
        lambda r, d, t: said(r, "kind") == "artifact",
        widgets={"environment": "sea of clouds"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a forest or marsh spirit haunts a crypt",
        lambda r, d, t: said(r, "subkind") in ("forest spirit", "will-o'-wisp", "sylph", "dryad"),
        widgets={"environment": "catacomb crypt", "entity1_kind": "spirit or elemental"},
        pack=FANTASY_PACK,
    ),
    Concern(
        "an act attacks something that is not in the frame",
        lambda r, d, t: bool(re.search(r"(barricade|line of attackers|hunter's net)",
                                       said(r, "situation"))),
        widgets={"environment": "field of standing stones", "entity1_kind": "undead"},
        pack=FANTASY_PACK,
    ),
    Concern(
        "a creature named giant is small",
        lambda r, d, t: said(r, "scale") in ("small", "tiny"),
        widgets={"entity1_kind": "mythic beast", "entity1_subkind": "giant sea turtle"},
        pack=FANTASY_PACK,
    ),
    Concern(
        "an act names a weapon the entity does not carry",
        lambda r, d, t: bool(re.search(r"(arrow|longbow)", said(r, "situation")))
        and bool(re.search(r"(sword|mace|hammer|staff|axe|dagger|rapier|flail|shield)",
                           said(r, "armament"))),
        widgets={"entity1_kind": "folk"}, pack=FANTASY_PACK,
    ),
    # Round XXV -- the 924 noon batch.
    Concern(
        "a swarm is a pile of bodies, or a few large insects",
        lambda r, d, t: "bodies" in said(r, "form") or bool(r.get("scale")),
        widgets={"entity1_kind": "swarm"}, pack=HORROR_PACK,
    ),
    Concern(
        "a rat swarm sheds husks",
        lambda r, d, t: "husk" in t.lower(),
        widgets={"entity1_kind": "swarm", "entity1_subkind": "swarm of rats"}, pack=HORROR_PACK,
    ),
    *(
        Concern(
            f"a {subkind} is made of brass",
            lambda r, d, t: said(r, "material") == "tarnished brass",
            widgets={"entity1_kind": "cursed object", "entity1_subkind": subkind}, pack=HORROR_PACK,
        )
        for subkind in ("porcelain doll", "ventriloquist dummy", "living marionette")
    ),
    # 0.14.0: a box, a board or a piece of furniture was a still life with its act missing.
    Concern(
        "a cursed object is a prop, not a doll",
        lambda r, d, t: r.get("subkind") not in ("porcelain doll", "ventriloquist dummy", "living marionette"),
        widgets={"entity1_kind": "cursed object"}, pack=HORROR_PACK,
    ),
    Concern(
        "a cursed object just trembles, drips or rattles",
        lambda r, d, t: said(r, "situation") in (
            "trembling faintly", "dripping water onto the floor", "rattling faintly on its own",
            "shifting when nobody looks", "beaded with cold condensation",
        ),
        widgets={"entity1_kind": "cursed object"}, pack=HORROR_PACK,
    ),
    Concern(
        "a priest carries a survivor's headlamp and map",
        lambda r, d, t: said(r, "emitters") == "headlamp" or "map" in said(r, "situation"),
        widgets={"entity1_kind": "mortal", "entity1_subkind": "village priest"}, pack=HORROR_PACK,
    ),
    Concern(
        "a cult high priest wears a work apron",
        lambda r, d, t: "apron" in said(r, "material") or said(r, "emitters") == "headlamp",
        widgets={"entity1_kind": "mortal", "entity1_subkind": "cult high priest"}, pack=HORROR_PACK,
    ),
    Concern(
        "a flashlight is raised under a lit headlamp",
        lambda r, d, t: "flashlight" in said(r, "situation") and said(r, "emitters") == "headlamp",
        widgets={"entity1_kind": "mortal", "entity1_subkind": "lone survivor"}, pack=HORROR_PACK,
    ),
    Concern(
        "a ghost slams the doors of a room on a village square",
        lambda r, d, t: "in the room" in said(r, "situation"),
        widgets={"environment": "boarded-up village square", "entity1_kind": "spirit"}, pack=HORROR_PACK,
    ),
    Concern(
        "a relic flares as a disembodied hand reaches for it",
        lambda r, d, t: "someone" in said(r, "situation"),
        widgets={"entity1_kind": "artifact"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a lich wears a visor, chainmail or a soldier's blade",
        lambda r, d, t: said(r, "aperture") == "rusted visor" or said(r, "material") == "rusted chainmail"
        or said(r, "armament") in ("rusted longsword", "notched axe", "reaping scythe"),
        widgets={"entity1_kind": "undead", "entity1_subkind": "lich"}, pack=FANTASY_PACK,
    ),
    Concern(
        "an elven tree palace is a plaster cottage with chimneys",
        lambda r, d, t: bool(re.search(r"(plaster|chimney)", t.lower())),
        widgets={"entity1_kind": "structure", "entity1_subkind": "elven tree palace"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a giant's gear bears scarification",
        lambda r, d, t: "scarification" in said(r, "markings"),
        widgets={"entity1_kind": "giant-kin"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a pegasus burns with ember plumage",
        lambda r, d, t: "ember" in t.lower(),
        widgets={"entity1_kind": "mythic beast", "entity1_subkind": "pegasus"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a hellhound wears a bridle or a saddle",
        lambda r, d, t: bool(re.search(r"(bridle|saddle|harness)", t.lower())),
        widgets={"entity1_kind": "mythic beast", "entity1_subkind": "hellhound"}, pack=FANTASY_PACK,
    ),
    Concern(
        "an airship sails through a crypt",
        lambda r, d, t: said(r, "subkind") in FANTASY.SUBKIND_GROUPS["flying ship"],
        widgets={"environment": "catacomb crypt", "entity1_kind": "vessel"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a flying ship lurches like a boat on the ground",
        lambda r, d, t: r.get("situation") in FANTASY._S_VESSEL_EV + FANTASY._S_VESSEL_ACT,
        widgets={"entity1_kind": "vessel", "entity1_subkind": "cloud skiff"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a monk with no blade raises a weapon with a flourish",
        lambda r, d, t: r.get("situation") in FANTASY._WEAPON_ACTS and not r.get("armament"),
        widgets={"entity1_kind": "folk", "entity1_subkind": "monk"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a banshee drags a chain across a coral reef",
        lambda r, d, t: said(r, "subkind") == "banshee",
        widgets={"environment": "coral reef grotto", "entity1_kind": "undead"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a dragon has a single raking claw",
        lambda r, d, t: said(r, "armament") in ("raking claw", "curved fang")
        and said(r, "armament_count") == "a single",
        widgets={"entity1_kind": "dragon"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a troll's bare hide bears metal accents",
        lambda r, d, t: said(r, "accent_color") in ("gold", "silver", "bronze", "copper", "pewter"),
        widgets={"entity1_kind": "giant-kin", "entity1_subkind": "river troll"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a hydra has a coins wedged between its scales",
        lambda r, d, t: bool(re.search(r"\ba (coins|halls)\b", t)),
        widgets={"entity1_kind": "dragon", "entity1_subkind": "hydra"}, pack=FANTASY_PACK,
    ),
    Concern(
        "an alien artifact drifts in a cloud deck",
        lambda r, d, t: said(r, "kind") == "alien artifact",
        widgets={"environment": "acid cloud deck"},
    ),
    Concern(
        "a small planet is drawn as a boulder",
        lambda r, d, t: said(r, "scale") in ("small", "tiny"),
        widgets={"entity1_kind": "celestial body"},
    ),
    Concern(
        "a tracked hauler rolls on wheels",
        lambda r, d, t: "wheel" in said(r, "form"),
        widgets={"entity1_kind": "surface vehicle", "entity1_subkind": "tracked hauler"},
    ),
    Concern(
        "a tracked hauler spins or loses a wheel",
        lambda r, d, t: bool(re.search(r"\b(wheels?(?! ruts)|hub|axle)\b", said(r, "situation"))),
        widgets={"entity1_kind": "surface vehicle", "entity1_subkind": "tracked hauler"},
    ),
    Concern(
        "a tracked hull spins or loses a wheel",
        lambda r, d, t: bool(re.search(r"\b(wheels?(?! ruts)|hub|axle)\b", said(r, "situation"))),
        widgets={"entity1_kind": "surface vehicle", "entity1_form": "boxy tracked hull"},
    ),
    Concern(
        "a six-wheeled rover throws a track",
        lambda r, d, t: bool(re.search(r"\b(a track|a tread|its tracks)\b", said(r, "situation"))),
        widgets={"entity1_kind": "surface vehicle", "entity1_form": "six-wheeled rover chassis"},
    ),
    Concern(
        "a relic turns on its pedestal and rests on something else",
        lambda r, d, t: r.get("extras") is not None,
        widgets={"entity1_situation": "turning slowly on its pedestal toward the sound of footsteps"},
        pack=FANTASY_PACK,
    ),
    Concern(
        "a half-buried egg is held up or set on something",
        lambda r, d, t: r.get("extras") is not None
        or bool(re.search(r"aloft|lifts it|pedestal|shelf|levitat|cage|cloth|altar", said(r, "situation"))),
        widgets={"entity1_subkind": "dragon egg", "entity1_form": "half-buried scaled ovoid"},
        pack=FANTASY_PACK,
    ),
    Concern(
        "a relic gathers dust on a shelf in open country",
        lambda r, d, t: bool(re.search(r"moor|hills|coast|beach|desert|forest|meadow|glacier|marsh", d["environment"])),
        widgets={"entity1_situation": "gathering dust on a forgotten shelf"},
        pack=FANTASY_PACK,
    ),
    Concern(
        "a wreck is field-repaired",
        lambda r, d, t: said(r, "condition") == "field-repaired",
        widgets={"entity1_kind": "wreck"},
    ),
    Concern(
        "a starship spins out standing on the ground",
        lambda r, d, t: said(r, "situation") in (
            "spinning out with a thruster stuck open", "slewing hard as a hull section tears away"),
        widgets={"environment": "toxic seep basin", "entity1_kind": "starship"},
    ),
    Concern(
        "a gravlift flyer rocks over a boulder",
        lambda r, d, t: said(r, "situation") in (
            "rocking over a boulder", "clawing up a rocky slope", "cresting a rise in a cloud of dust"),
        widgets={"entity1_kind": "surface vehicle", "entity1_form": "blunt gravlift wedge"},
    ),
    # --- Round XXVI: the 925 morning batch ---
    Concern(
        "a sci-fi starship rests in a dwarven great hall",
        lambda r, d, t: not affordances_of(FANTASY_PACK, d["environment"]) & {"sky", "void"},
        wired_kind="starship", guest=SCIFI_PACK, pack=FANTASY_PACK,
    ),
    Concern(
        "a space station stands on a carnival midway",
        lambda r, d, t: "High in the sky above" not in t,
        wired_kind="space station", guest=SCIFI_PACK, pack=HORROR_PACK,
    ),
    Concern(
        "a hover skimmer drives down a hotel hallway or the bottom of a sunken hold",
        lambda r, d, t: "room" in affordances_of(HORROR_PACK, d["environment"])
        or ("submerged" in affordances_of(HORROR_PACK, d["environment"])
            and _has_trait(SCIFI_PACK, "subkind", r.get("subkind"), "dry-craft")),
        wired_kind="surface vehicle", guest=SCIFI_PACK, pack=HORROR_PACK,
    ),
    Concern(
        "a horror mausoleum stands in a starship medical bay",
        lambda r, d, t: "ground" not in affordances_of(SCIFI_PACK, d["environment"]),
        wired_kind="haunted place", guest=HORROR_PACK, pack=SCIFI_PACK,
    ),
    Concern(
        "a wired river barge is moved into a blacksmith's forge",
        lambda r, d, t: said(r, "kind") == "vessel"
        and "vessel" not in pool_for(FANTASY_PACK, "kind", {"environment": d["environment"]}),
        wired_kind="vessel", pack=FANTASY_PACK,
    ),
    Concern(
        "a lighthouse stands on a flooded suburban street",
        lambda r, d, t: said(r, "subkind") == "lonely lighthouse",
        widgets={"environment": "flooded suburban street", "entity1_kind": "haunted place"},
        pack=HORROR_PACK,
    ),
    Concern(
        "a ghost screams through a stitched-shut mouth",
        lambda r, d, t: said(r, "aperture") == "stitched-shut mouth",
        widgets={"entity1_kind": "spirit",
                 "entity1_situation": "screaming with its mouth stretched impossibly wide"},
        pack=HORROR_PACK,
    ),
    Concern(
        "a small hellhound has a huge body",
        lambda r, d, t: said(r, "scale") == "small",
        widgets={"entity1_kind": "cryptid", "entity1_subkind": "hellish black hound",
                 "entity1_form": "huge gaunt hound body with its ribs showing"},
        pack=HORROR_PACK,
    ),
    Concern(
        "a doll held by a priest also rests on its shelf",
        lambda r, d, t: _has_trait(HORROR_PACK, "extras", r.get("extras"), "resting-surface"),
        widgets={"entity1_kind": "cursed object", "entity1_subkind": "porcelain doll",
                 "entity1_situation": "held at arm's length by a trembling priest"},
        pack=HORROR_PACK,
    ),
    Concern(
        "a doll rising into the air is on a shelf",
        lambda r, d, t: _has_trait(HORROR_PACK, "extras", r.get("extras"), "wall-backdrop"),
        widgets={"entity1_kind": "cursed object", "entity1_subkind": "porcelain doll",
                 "entity1_situation": "rising slowly into the air"},
        pack=HORROR_PACK,
    ),
    Concern(
        "vermin sit in a crate, a sack or a heap with nobody to threaten",
        lambda r, d, t: said(r, "situation") in (
            "boiling up out of an overturned crate", "spilling out of a torn sack in a writhing flood",
            "pouring out from under a heap of rags", "lying in a quivering heap",
            "writhing in a seething heap", "gathering in a restless rustling mass",
            "piling over one another in a heaving mound", "swarming over a half-eaten meal"),
        widgets={"entity1_kind": "swarm"}, pack=HORROR_PACK,
    ),
    Concern(
        "a skeleton has two pairs of eyes",
        lambda r, d, t: " eye" in f" {said(r, 'sensors')}",
        widgets={"entity1_kind": "undead", "entity1_subkind": "skeleton warrior",
                 "entity1_emitters": "ember eye socket"},
        pack=FANTASY_PACK,
    ),
    Concern(
        "a sea serpent rakes with claws",
        lambda r, d, t: said(r, "armament") == "raking claw",
        widgets={"entity1_kind": "dragon", "entity1_subkind": "sea serpent"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a necromancer carries a bard's lute and daggers and rolls like a rogue",
        lambda r, d, t: said(r, "extras") == "lute" or said(r, "armament") == "dagger"
        or _has_trait(FANTASY_PACK, "situation", r.get("situation"), "acrobatic-act"),
        widgets={"entity1_kind": "folk", "entity1_subkind": "necromancer"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a sinking reliquary rests on a stone plinth",
        lambda r, d, t: _has_trait(FANTASY_PACK, "extras", r.get("extras"), "resting-surface"),
        widgets={"environment": "rolling highland hills", "entity1_kind": "artifact",
                 "entity1_situation": "half-sunk into the ground and still sinking"},
        pack=FANTASY_PACK,
    ),
    Concern(
        "a pixie has no height and is drawn the size of a man",
        lambda r, d, t: not r.get("scale"),
        widgets={"entity1_kind": "small folk", "entity1_subkind": "pixie"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a living ettin is moss-covered",
        lambda r, d, t: said(r, "condition") != "petrified" and bool(re.search(
            r"\b(moss|lichen)", " ".join(str(r.get(k) or "") for k in (
                "condition", "material", "surface_detail", "markings", "extras")).lower())),
        widgets={"entity1_kind": "giant-kin", "entity1_subkind": "ettin"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a newly forged golem is made of cracked clay",
        lambda r, d, t: _has_trait(FANTASY_PACK, "material", r.get("material"), "worn-material"),
        widgets={"entity1_kind": "construct", "entity1_condition": "newly forged"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a relic is dust-covered at the bottom of the sea",
        lambda r, d, t: said(r, "condition") == "dust-covered",
        widgets={"environment": "sunken temple ruins", "entity1_kind": "artifact"}, pack=FANTASY_PACK,
    ),
    Concern(
        "a staff of power is tiny",
        lambda r, d, t: said(r, "scale") == "tiny",
        widgets={"entity1_kind": "artifact", "entity1_form": "long rod crowned with a claw"},
        pack=FANTASY_PACK,
    ),
    Concern(
        "a spacefarer shows a bare face in an airless asteroid pit",
        lambda r, d, t: "air" in resolved_needs(SCIFI_PACK, "material", r.get("material") or ""),
        widgets={"environment": "asteroid mining pit", "entity1_kind": "spacefarer"},
    ),
    Concern(
        "a torus habitat is a cruciform",
        lambda r, d, t: said(r, "form") not in (
            "torus", "spoke-and-hub wheel", "trussed wheel", "stacked torus spindle"),
        widgets={"entity1_kind": "space station", "entity1_subkind": "torus habitat"},
    ),
    Concern(
        "a sessile brooder sits on a heap of sand on a starship deck",
        lambda r, d, t: "ground" not in affordances_of(SCIFI_PACK, d["environment"]),
        widgets={"entity1_kind": "alien creature", "entity1_subkind": "sessile brooder"},
    ),
    Concern(
        "a hover skimmer at the bottom of an ocean trench",
        lambda r, d, t: _has_trait(SCIFI_PACK, "subkind", r.get("subkind"), "dry-craft"),
        widgets={"environment": "deep ocean trench of a water world", "entity1_kind": "surface vehicle"},
    ),
    Concern(
        "a cargo arm swings in a natural geode cavern",
        lambda r, d, t: said(r, "situation") == "being knocked from its cradle by a swinging cargo arm",
        widgets={"environment": "hollowed geode cavern", "entity1_kind": "robot or mech"},
    ),
    Concern(
        "a methane channel crosses a dry dust plain",
        lambda r, d, t: said(r, "situation") == "fording a shallow methane channel",
        widgets={"environment": "red dust plain of a dead world", "entity1_kind": "surface vehicle"},
    ),
    Concern(
        "a hull is dust-caked at the bottom of the sea",
        lambda r, d, t: said(r, "material") == "dust-caked composite",
        widgets={"environment": "deep ocean trench of a water world", "entity1_kind": "surface vehicle"},
    ),
    Concern(
        "a terraforming station is far from any world",
        lambda r, d, t: "near-world" not in affordances_of(SCIFI_PACK, d["environment"]),
        widgets={"entity1_kind": "space station", "entity1_subkind": "terraforming tower"},
    ),
    Concern(
        "a half-buried hull hangs in open space",
        lambda r, d, t: "ground" not in affordances_of(SCIFI_PACK, d["environment"]),
        widgets={"entity1_kind": "wreck", "entity1_form": "half-buried hull with its cockpit canopy still intact"},
    ),
    *(
        Concern(
            f"a {pack.slug} render trap from the 925 batch comes back",
            lambda r, d, t: bool(_TRAPS_925.search(t.lower())),
            pack=pack,
        )
        for pack in (SCIFI_PACK, FANTASY_PACK, HORROR_PACK)
    ),

    # 1002 render test (0.6.0 branch).
    Concern(
        "a bathyscaphe lowers its ramp at the bottom of an ocean trench",
        lambda r, d, t: r.get("situation") == "lowering its ramp onto a deck"
        and "air" not in affordances_of(SCIFI_PACK, d["environment"]),
        widgets={"entity1_kind": "surface vehicle"},
    ),
    Concern(
        "a giant scorpion snarls, bellows and dozes with its eyes shut like a mammal",
        lambda r, d, t: bool(re.search(r"snarl|bellow|eyes shut|fanged maw|muzzle", t)),
        widgets={"entity1_kind": "mythic beast", "entity1_subkind": "giant scorpion"},
        pack=FANTASY_PACK,
    ),
)

#: Values the 925 batch drew as something else: a burning axe, bones, roses, a crown,
#: leaves, a sword-axe, a gear halo, wheels, a second ghost, a blob, beams, cannons.
_TRAPS_925 = re.compile(
    r"\b(fire axe|bone-white|faded-rose|rose-thorn|fey-green|royal-blue|wisp-blue|halberd|"
    r"crest of spinning|energy halo|wheel-shaped|luminous shimmer|amorphous mass|"
    r"running light string|scanning bar|rubberised sheath|vibro-saw|range-finder optic|"
    r"hung with rotting bunting|swallowing a survey drone|grinding|tidal tail|"
    r"still-twitching torso|mossy island|counter-rotating|halberd)"
)


def _has_trait(pack: GenrePack, name: str, value: "str | None", trait: str) -> bool:
    return bool(value) and trait in pack.value_traits.get(name, {}).get(value, ())


#: Round XXVIII (103 batch): words the model drew as the literal object.
_TRAPS_103 = re.compile(
    r"(fork of|heart in its|iris of|iris valve|rolling body|winding key|bone charms?|bottle green|"
    r"handheld torch|with a torch|biconvex disc|spore burst|helmet stripes|five-armed radial|"
    r"twin pale moons|survey mast toward|trail of torn clothing)"
)

CONCERNS = CONCERNS + (
    *(
        Concern(
            f"a {pack.slug} render trap from the 103 batch comes back",
            lambda r, d, t: bool(_TRAPS_103.search(t.lower())),
            pack=pack,
        )
        for pack in (SCIFI_PACK, FANTASY_PACK, HORROR_PACK)
    ),
    # 103 #5 a submersible waits with its ramp down and cabin open on the seabed.
    Concern(
        "a ramp is lowered where there is no air",
        lambda r, d, t: "ramp" in (r.get("situation") or "")
        and "air" not in affordances_of(SCIFI_PACK, d["environment"]),
        widgets={"entity1_kind": "surface vehicle"},
    ),
    # 103 #21 a crawler reverses out of a gully on a floating cloud platform.
    Concern(
        "a gully is entered where there is no ground",
        lambda r, d, t: "gully" in (r.get("situation") or "")
        and "ground" not in affordances_of(SCIFI_PACK, d["environment"]),
        widgets={"entity1_kind": "surface vehicle"},
    ),
    # 103 #12 a spacefarer bandages, tapes or chalks under water.
    Concern(
        "a spacefarer bandages, tapes or chalks without air",
        lambda r, d, t: bool(re.search(r"bandage|tape|chalk", r.get("situation") or ""))
        and "air" not in affordances_of(SCIFI_PACK, d["environment"]),
        widgets={"entity1_kind": "spacefarer"},
    ),
    # 103 #27 #30 a water or ice elemental trails sparks.
    Concern(
        "a water or ice elemental trails sparks",
        lambda r, d, t: r.get("subkind") in ("water elemental", "ice elemental")
        and "spark" in t,
        widgets={"entity1_kind": "spirit or elemental"},
        pack=FANTASY_PACK,
    ),
    # 103 #33 the kind label leaks into the prose.
    Concern(
        "the disjunctive kind label is spoken",
        lambda r, d, t: "spirit or elemental" in t or "robot or mech" in t,
        widgets={"entity1_kind": "spirit or elemental"},
        pack=FANTASY_PACK,
    ),
    # 103 #48 moss or mould in a desert town.
    Concern(
        "moss or mould in a desert mining town",
        lambda r, d, t: d["environment"] == "abandoned desert mining town"
        and bool(re.search(r"moss|mould", t)),
        pack=HORROR_PACK,
    ),
    # 103 #24 a gaunt hulking troll.
    Concern(
        "a hulking body is also gaunt",
        lambda r, d, t: "hulking" in t and bool(re.search(r"gaunt|emaciated", t)),
        pack=FANTASY_PACK,
    ),
    # Round XXIX: the word "clock" drew a clock face on a construct; a brass beast never says it.
    # The place may: a clock-tower workshop and the clock face behind it are not the beast.
    *(
        Concern(
            f"a {subkind} says clock",
            lambda r, d, t: "clock" in t.replace(d["environment"], "").replace(
                d.get("context") or "\0", "").lower(),
            widgets={"entity1_kind": "construct", "entity1_subkind": subkind},
            pack=FANTASY_PACK,
        )
        for subkind in FANTASY.SUBKIND_POOLS["construct"]
    ),
    # 0.8.0 render test: shared placement and place-state pools reached the wrong place.
    Concern(
        "long grass in snowbound woods",
        lambda r, d, t: "long grass" in t,
        widgets={"environment": "snowbound pine woods"},
        pack=HORROR_PACK,
    ),
    Concern(
        "an attic is flooded",
        lambda r, d, t: "flood" in t,
        widgets={"environment": "attic crawlspace"},
        pack=HORROR_PACK,
    ),
    # 0.8.0 render test, second look: a merfolk "brandishing a weapon high" with a
    # bone spear held two weapons; a resting revenant's axe floated beside it.
    Concern("an act names a second weapon", lambda r, d, t: bool(r.get("armament")) and bool(
        re.search(r"\ba (raised |lowered |massive |heavy )?weapon\b", said(r, "situation"))),
        widgets={"entity1_subkind": "merfolk"}, pack=FANTASY_PACK),
    Concern("a resting revenant carries a weapon",
            lambda r, d, t: bool(r.get("armament")) and r.get("situation") in FANTASY.DORMANT_ACTS,
            widgets={"entity1_subkind": "drowned revenant"}, pack=FANTASY_PACK),
    Concern("the resting dead carry a weapon",
            lambda r, d, t: bool(r.get("armament")) and r.get("situation") in HORROR.DORMANT_ACTS,
            widgets={"entity1_kind": "undead"}, pack=HORROR_PACK),
    Concern("a standing doll is sitting", lambda r, d, t: _posture_clash(r),
        widgets={"entity1_subkind": "porcelain doll"}, pack=HORROR_PACK),
    Concern("a drowned revenant wears netting", lambda r, d, t: "net" in said(r, "material").split("-"),
            widgets={"entity1_subkind": "drowned revenant"}, pack=FANTASY_PACK),
    Concern("a fire-damaged look renders as live fire", lambda r, d, t: "fire-" in " ".join(
            str(v) for k, v in r.items() if k in ("variant", "material", "condition", "form", "surface_detail")),
            widgets={"entity1_subkind": "boarded-up church"}, pack=HORROR_PACK),
    Concern("a roadblock fence hung with sheeting", lambda r, d, t: "sheeting" in t,
            widgets={"environment": "military roadblock on an empty highway"}, pack=HORROR_PACK),
    Concern("a wreck reads as a sailing ship or trails a giant tube",
            lambda r, d, t: bool(re.search(r"bow section|snapped spar|ducting|by salvage drones", t)),
            widgets={"entity1_kind": "wreck"}, pack=SCIFI_PACK),
    # 0.8.0 per-kind render batch.
    Concern("coin-sized spiders render as coins", lambda r, d, t: "coin" in t,
            widgets={"entity1_subkind": "swarm of spiders"}, pack=HORROR_PACK),
    Concern("a doll lies on a cave floor or a lake bed", lambda r, d, t: d["environment"] in (
        "murky lake bottom", "cave strewn with bones", "looted supermarket aisle"),
        widgets={"entity1_kind": "cursed object"}, pack=HORROR_PACK),
    Concern("the dead claw with both hands and hold a sword", lambda r, d, t: bool(r.get("armament")) and said(
        r, "situation").startswith(("clawing", "scratching", "cracking open", "dragging a bloodied", "pushing aside")),
        widgets={"environment": "dusty manor ballroom", "entity1_subkind": "bone revenant"}, pack=HORROR_PACK),
    Concern("a skeleton eats", lambda r, d, t: bool(re.search(r"raw meat|fresh kill|strip of flesh", t)),
            widgets={"entity1_subkind": "walking skeleton"}, pack=HORROR_PACK),
    Concern("a chariot grows a scythe", lambda r, d, t: "scythe" in t,
            widgets={"entity1_subkind": "war chariot"}, pack=FANTASY_PACK),
    Concern("a spectral flame floats free", lambda r, d, t: bool(re.search(r"spectral flame(?! burning)", t)),
            widgets={"entity1_kind": "undead"}, pack=FANTASY_PACK),
    Concern("a survey glider pushes a scoop", lambda r, d, t: "scoop through" in t,
            widgets={"entity1_subkind": "survey glider"}, pack=SCIFI_PACK),
    # A faun "lowering their horned head in challenge" rendered as a whole goat,
    # its spear floating beside it: a beast's act makes a half-person a beast.
    Concern("a faun acts like a goat", lambda r, d, t: bool(re.search(r"head in challenge|with a snort", t)),
            widgets={"entity1_subkind": "faun"}, pack=FANTASY_PACK),
    Concern("a centaur turns into a horse", lambda r, d, t: bool(re.search(r"small (?:[\w-]+ )*centaur|war harness|pony|horse tail", t)),
            widgets={"entity1_subkind": "centaur"}, pack=FANTASY_PACK),
    # --- coherence_sweep --pack fantasy at 4000 seeds: what the 500-seed test sweep missed ---
    *(
        Concern(f"a dormant undead has no act in {place}", lambda r, d, t: not r.get("situation"),
                widgets={"environment": place, "entity1_kind": "undead", "entity1_condition": "dormant"},
                pack=FANTASY_PACK)
        for place in ("abyssal sea trench", "sunken temple ruins")
    ),
    *(
        Concern(f"an abandoned {subkind} has no act in {place}", lambda r, d, t: not r.get("situation"),
                widgets={"environment": place, "entity1_kind": "vessel", "entity1_subkind": subkind,
                         "entity1_condition": "abandoned"}, pack=FANTASY_PACK)
        for subkind in ("airship", "sky galleon", "cloud skiff")
        for place in ("sea of clouds", "castle courtyard", "harbour town quay")
    ),
    Concern("a wrecked airship has no act in the sky", lambda r, d, t: not r.get("situation"),
            widgets={"environment": "stormy sky above a mountain range", "entity1_subkind": "airship",
                     "entity1_form": "torn gasbag sagging over a broken hull"}, pack=FANTASY_PACK),
    # A lock a drawn field contradicts: the drawn field moves, the lock stays.
    Concern("a locked-wrecked airship has no act in the sky", lambda r, d, t: not r.get("situation"),
            widgets={"environment": "sea of clouds", "entity1_subkind": "airship",
                     "entity1_condition": "wrecked"}, pack=FANTASY_PACK),
    Concern("a torn gasbag drifts on the wind",
            lambda r, d, t: said(r, "situation") == "drifting crewless on the wind",
            widgets={"environment": "windswept moorland", "entity1_subkind": "airship",
                     "entity1_form": "torn gasbag sagging over a broken hull"}, pack=FANTASY_PACK),
    Concern("a sky galleon or a cloud skiff has a gasbag",
            lambda r, d, t: "gasbag" in said(r, "situation") and said(r, "subkind") != "airship",
            widgets={"environment": "windswept moorland", "entity1_kind": "vessel"}, pack=FANTASY_PACK),
    Concern("a sea folk braces against a gust underwater",
            lambda r, d, t: "gust" in said(r, "situation"),
            widgets={"environment": "kelp forest depths", "entity1_kind": "hybrid folk",
                     "entity1_subkind": "merfolk"}, pack=FANTASY_PACK),
    Concern("a huge subject fits in a forge",
            lambda r, d, t: said(r, "scale") in ("huge", "colossal", "titanic"),
            widgets={"environment": "blacksmith's forge"}, pack=FANTASY_PACK),
    # --- Round XXXII: the audit ---
    Concern("an act runs through a corridor the place does not have",
            lambda r, d, t: "corridor" in said(r, "situation"),
            widgets={"environment": "chapel", "entity1_kind": "spacefarer"}, pack=SCIFI_PACK),
    Concern("a canyon act over a salt flat", lambda r, d, t: "canyon" in said(r, "situation"),
            widgets={"environment": "cracked salt flat", "entity1_kind": "surface vehicle",
                     "entity1_subkind": "survey glider"}, pack=SCIFI_PACK),
    Concern("a vehicle parks inside a hangar that is not there", lambda r, d, t: "hangar" in said(r, "situation"),
            widgets={"environment": "glacier plain of an ice world", "entity1_subkind": "cargo sled"}, pack=SCIFI_PACK),
    Concern("a red scanner sweeps the room on a hive floor or a roof",
            lambda r, d, t: "across the room" in said(r, "situation"),
            widgets={"environment": "rotating habitat ring with curving ground", "entity1_kind": "robot or mech"},
            pack=SCIFI_PACK),
    Concern("a coffin or a row of bars in a courtyard market",
            lambda r, d, t: bool(re.search(r"coffin|crypt", said(r, "situation"))),
            widgets={"environment": "walled city gate", "entity1_kind": "undead"}, pack=FANTASY_PACK),
    *(
        Concern(f"a wrecked {subkind} flies under full sail",
                lambda r, d, t: "torn" not in said(r, "form") or not r.get("situation"),
                widgets={"environment": "stormy sky above a mountain range", "entity1_kind": "vessel",
                         "entity1_subkind": subkind, "entity1_condition": "wrecked"}, pack=FANTASY_PACK)
        for subkind in ("sky galleon", "cloud skiff")
    ),
    Concern("a hallway at a roadblock",
            lambda r, d, t: bool(re.search(r"hallway|doorway|staircase|window|ceiling", said(r, "situation"))),
            widgets={"environment": "military roadblock on an empty highway"}, pack=HORROR_PACK),
    Concern("a single single great eye", lambda r, d, t: bool(re.search(r"\bsingle (?:[\w-]+ )?single\b", t)),
            widgets={"entity1_subkind": "cyclops"}, pack=FANTASY_PACK),
    Concern("a battle-scarred dragon has flawless scales",
            lambda r, d, t: "gleaming" in said(r, "surface_detail") and said(r, "condition") == "battle-scarred",
            widgets={"entity1_kind": "dragon", "entity1_condition": "battle-scarred"}, pack=FANTASY_PACK),
    Concern("a suit with no article",
            lambda r, d, t: bool(re.search(r"clad in (?!an? |the )(?:[\w-]+ )*(?:suit|waistcoat|shroud|gown|dress)\b", t)),
            widgets={"entity1_kind": "undead"}, pack=HORROR_PACK),
    Concern("a ghost is made of a dress", lambda r, d, t: "made of" in t,
            widgets={"entity1_kind": "spirit"}, pack=HORROR_PACK),
    # --- Round XXXII: the render test of the new subjects ---
    *(
        Concern(f"a {subkind} is a still life, not a threat",
                lambda r, d, t: "rests on" in t or bool(r.get("extras")) or bool(r.get("armament")),
                widgets={"entity1_subkind": subkind}, pack=HORROR_PACK)
        for subkind in ("living marionette",)
    ),
    Concern("a doppelganger alone in the frame",
            lambda r, d, t: not re.search(r"double|same face|they resemble|they reflect|facing them", said(r, "situation")),
            widgets={"entity1_subkind": "doppelganger"}, pack=HORROR_PACK),
    Concern("a headless horseman under a cloak reads as a hooded rider",
            lambda r, d, t: bool(re.search(r"cloak|hood|helm", t)),
            widgets={"entity1_subkind": "headless horseman"}, pack=HORROR_PACK),
    Concern("a ring of candles on a highway", lambda r, d, t: "ring of candles" in t,
            widgets={"environment": "military roadblock on an empty highway", "entity1_subkind": "horned demon"},
            pack=HORROR_PACK),
    Concern("a rowing boat inside a church", lambda r, d, t: "boat" in t,
            widgets={"environment": "drowned church nave"}, pack=HORROR_PACK),
    Concern("nothing says the ghost train is a ghost", lambda r, d, t: "transparent ghostly steam train" not in t,
            widgets={"entity1_subkind": "ghost train"}, pack=HORROR_PACK),
    *(
        Concern(f"a worn or wrecked {subkind}",
                lambda r, d, t: said(r, "condition") in (
                    "wrecked", "abandoned", "ruined", "derelict", "weathered", "battle-scarred",
                    "storm-battered") or "trail-worn" in t,
                widgets={"entity1_subkind": subkind}, pack=FANTASY_PACK)
        for subkind in ("dog sled", "reindeer sleigh")
    ),
    Concern("a werewolf spoken as they is drawn twice", lambda r, d, t: bool(re.search(r"\bThey\b", t)),
            widgets={"entity1_subkind": "werewolf"}, pack=FANTASY_PACK),
    Concern("the fisher's haggling cook is drawn as a second fisher", lambda r, d, t: "haggling cook" in t,
            widgets={"entity1_subkind": "fisher"}, pack=FANTASY_PACK),
    Concern("the imp holds the crucifix it laughs at", lambda r, d, t: "crucifix blackens in front of it" in t,
            widgets={"entity1_subkind": "cackling imp"}, pack=HORROR_PACK),
    Concern("people in the upside-down manor hang from the ceiling", lambda r, d, t: "turned upside down" in t,
            widgets={"environment": "upside-down manor hall"}, pack=HORROR_PACK),
    Concern("a membrane-winged hunter with feathered wings", lambda r, d, t: "feathered wing" in t,
            widgets={"entity1_subkind": "membrane-winged hunter"}, pack=SCIFI_PACK),
    Concern("the hound's raider is off-frame", lambda r, d, t: "raider off his feet" in t,
            widgets={"entity1_subkind": "hound unit"}, pack=SCIFI_PACK),
    Concern("a fisher with nothing of the trade",
            lambda r, d, t: not re.search(r"fish|net\b|netting|hook|eel|gaff|catch|creel", t),
            widgets={"entity1_subkind": "fisher"}, pack=FANTASY_PACK),
    Concern("a golem's boulder fist holds a sword",
            lambda r, d, t: said(r, "appendages") == "boulder fist" and bool(r.get("armament")),
            widgets={"entity1_kind": "construct"}, pack=FANTASY_PACK),
    Concern("a warship is drawn as a naval battleship", lambda r, d, t: "warship" in said(r, "situation"),
            widgets={"entity1_subkind": "void combat mech"}, pack=SCIFI_PACK),
    Concern("a moon fortress behaves like a truss station",
            lambda r, d, t: bool(re.search(r"habitat ring|truss|rotation|clad in|plated", t)),
            widgets={"entity1_subkind": "hollowed moon fortress"}, pack=SCIFI_PACK),
    Concern("a hull-crawler with no hull under it", lambda r, d, t: "clamped to the side of a huge starship" not in t,
            widgets={"entity1_subkind": "hull-crawler robot"}, pack=SCIFI_PACK),
    Concern("a creature with a single wing or flipper",
            lambda r, d, t: bool(re.search(r"\ba single (?:[\w-]+ )*(?:wing|flipper|paddle fin|fin membrane)\b", t)),
            widgets={"entity1_kind": "alien creature"}, pack=SCIFI_PACK),
    *(
        Concern(f"a {subkind} kills", lambda r, d, t: bool(re.search(r"\bkill\b|carcass|prey|survivor|carrion|lure-", t)),
                widgets={"entity1_subkind": subkind}, pack=SCIFI_PACK)
        for subkind in ("cloud-grazing soarer", "shell-backed reef grazer")
    ),
    *(
        Concern(f"a {place} is deserted and crowded at once", lambda r, d, t: "deserted" in t,
                widgets={"environment": place}, pack=SCIFI_PACK)
        for place in ("megacity thoroughfare", "crowded alien bazaar", "dockside spacer cantina")
    ),
    *(
        Concern(f"a {pack.slug} act is placed too far off to be drawn",
                lambda r, d, t, pack=pack: bool(_FAR_PLACEMENT.search(r.get("staging") or ""))
                and pack.value_tiers["situation"].get(r.get("situation")) != "idle", pack=pack)
        for pack in (SCIFI_PACK, FANTASY_PACK, HORROR_PACK)
    ),
    Concern("a fantasy gargoyle away from stonework",
            lambda r, d, t: "stonework" not in affordances_of(FANTASY_PACK, d["environment"]),
            widgets={"entity1_subkind": "gargoyle"}, pack=FANTASY_PACK),
    Concern("a fisher is drawn as the animal", lambda r, d, t: "fisherman" not in t,
            widgets={"entity1_subkind": "fisher"}, pack=FANTASY_PACK),
    Concern("a servant in an apron is no spectral bride", lambda r, d, t: bool(re.search(r"apron|servant|maid", t)),
            widgets={"entity1_subkind": "spectral bride"}, pack=HORROR_PACK),
    Concern("a robot hound's head is a tank dome", lambda r, d, t: bool(re.search(r"optic dome|four-legged chassis", t)),
            widgets={"entity1_subkind": "hound unit"}, pack=SCIFI_PACK),
    # Audit of 0.10.0: the weak horror acts, re-rendered; the victim was missing.
    Concern("a marionette drags a man nobody draws",
            lambda r, d, t: "dragging a screaming man" in said(r, "situation"),
            widgets={"entity1_subkind": "living marionette"}, pack=HORROR_PACK),
    Concern("a thorn vine pins a man nobody draws",
            lambda r, d, t: said(r, "situation").startswith("pinning a screaming man"),
            widgets={"entity1_subkind": "strangling thorn vine"}, pack=HORROR_PACK),
    *(
        Concern(f"a {subkind} passes through a traveller nobody draws",
                lambda r, d, t: "passing straight through" in said(r, "situation"),
                widgets={"entity1_subkind": subkind}, pack=HORROR_PACK)
        for subkind in ("antique hearse", "ghost train", "ghost ferry")
    ),
    # Audit of 0.11.1: English a model reads literally.
    *(
        Concern(f"a {subkind} wears a plate", lambda r, d, t: bool(re.search(r"\bwears? an? (?:(?!suit of)[\w' -])*(plate|armour)[,.]", t)),
                widgets={"entity1_subkind": subkind}, pack=FANTASY_PACK)
        for subkind in ("paladin", "knight", "wood elf archer", "dwarf runesmith", "fire giant")
    ),
    *(
        Concern(f"a {subkind} has a single hair", lambda r, d, t: "a single hair" in t or "single thistle-tuft hair" in t,
                widgets={"entity1_subkind": subkind}, pack=FANTASY_PACK)
        for subkind in ("dryad", "sprite")
    ),
    Concern("a monastery is a stone halls", lambda r, d, t: bool(re.search(r"\ba (stone|pagoda-roofed) halls", t)),
            widgets={"entity1_subkind": "mountain monastery"}, pack=FANTASY_PACK),
    Concern("a boar digs with its claws", lambda r, d, t: "with its claws" in t,
            widgets={"entity1_subkind": "great tusked boar"}, pack=FANTASY_PACK),
    *(
        Concern(f"a scene is set in a {place}", lambda r, d, t: "scene set in " in t,
                widgets={"environment": place}, pack=pack)
        for pack, place in (
            (SCIFI_PACK, "glacier plain of an ice world"), (FANTASY_PACK, "windswept moorland"),
            (HORROR_PACK, "rotting fishing pier"),
        )
    ),
    Concern("a reliquary is a casket", lambda r, d, t: "casket" in t,
            widgets={"entity1_subkind": "reliquary"}, pack=FANTASY_PACK),
)


def _setup(concern: Concern) -> tuple:
    """Everything ``scenes`` reads from a row: equal setups draw the same scenes."""
    return (tuple(sorted(concern.widgets.items())), concern.wired_kind,
            concern.pack.slug, concern.guest and concern.guest.slug)


def _rows_by_setup() -> "list[list[Concern]]":
    groups: "dict[tuple, list[Concern]]" = {}
    for concern in CONCERNS:
        groups.setdefault(_setup(concern), []).append(concern)
    return list(groups.values())


#: One test per shard, so ``scripts/run_checks.py`` can spread the rows over its workers.
CONCERN_SHARDS = 24


class ConcernRegressionTests(unittest.TestCase):
    """Rows that share a setup share its scenes: drawing them once per row proved nothing more."""

    def _check_shard(self, shard: int) -> None:
        for rows in _rows_by_setup()[shard::CONCERN_SHARDS]:
            hits: "dict[str, list[int]]" = {}
            for seed, record, document, text in scenes(rows[0]):
                for concern in rows:
                    if concern.forbidden(record, document, text):
                        hits.setdefault(concern.name, []).append(seed)
            for concern in rows:
                with self.subTest(concern=concern.name):
                    seeds = hits.get(concern.name, [])
                    self.assertEqual(seeds, [], f"{concern.name}: seeds {seeds[:5]}")

    def test_every_row_is_in_one_shard(self) -> None:
        groups = _rows_by_setup()
        checked = [row for shard in range(CONCERN_SHARDS) for rows in groups[shard::CONCERN_SHARDS] for row in rows]
        self.assertEqual(sorted(map(id, checked)), sorted(map(id, CONCERNS)))
        for shard in range(CONCERN_SHARDS):
            self.assertTrue(hasattr(self, f"test_no_reported_concern_comes_back_{shard:02d}"))


def _shard_test(shard: int) -> "Callable[[ConcernRegressionTests], None]":
    return lambda self: self._check_shard(shard)


for _shard in range(CONCERN_SHARDS):
    setattr(ConcernRegressionTests, f"test_no_reported_concern_comes_back_{_shard:02d}", _shard_test(_shard))


#: What a drawn value asks of a person's two hands (round XXVIII). A sweep, not a pair
#: table: no conflict list can count, so this proves the pairs together leave room.
_TWO_HANDS = {"two-handed-weapon", "both-hands-act", "hands-busy", "bow-weapon", "hands-together"}
_ONE_HAND = {"one-hand-act", "carried-weapon", "held-item", "hand-occupying", "hand-held", "lantern-hand"}
_HAND_FIELDS = ("armament", "extras", "emitters", "sensors", "situation")


def hands_used(pack: GenrePack, record: dict) -> int:
    total = 0
    for name in _HAND_FIELDS:
        value = record.get(name)
        if not value or (name == "situation" and re.search(r"weapon|rifle|shotgun", value)):
            continue  # an act that names the weapon is the weapon's own use
        traits = set(pack.value_traits.get(name, {}).get(value, ()))
        total += 2 if traits & _TWO_HANDS else 1 if traits & _ONE_HAND else 0
    return total


#: An act whose "its" or "their" names something other than the subject.
_PRONOUN_FREE = {
    "unfurling its wings to their full span", "dragging a disembowelled body by its ankles",
    "chasing a fox with a hen in its jaws", "dragging a giant catfish out of the water by its gills",
    "chasing a screaming woman with their beaks wide open",
}


class PronounTests(unittest.TestCase):
    def test_an_act_speaks_its_subjects_pronoun(self) -> None:
        """A faun "lowering its head" rendered as a goat: "its" makes a person a beast."""
        for pack in (SCIFI_PACK, FANTASY_PACK, HORROR_PACK):
            name = type_field(pack)
            wrong: dict[str, str] = {}
            for kind, sub in subjects(pack):
                scope = {"kind": kind, **({name: sub} if name and sub else {})}
                pronoun = archetype_for(pack, scope).pronoun or pack.prose.pronoun
                other = r"\b(their|themselves)\b" if pronoun == "it" else r"\b(its|itself)\b"
                for act in pool_for(pack, "situation", scope):
                    if act not in _PRONOUN_FREE and re.search(other, act):
                        wrong.setdefault(act, sub or kind)
            with self.subTest(pack=pack.slug):
                self.assertEqual(wrong, {}, f"{pack.slug}: an act speaks the wrong pronoun")


class HandBudgetTests(unittest.TestCase):
    def _check_two_hands(self, pack: GenrePack) -> None:
        over: dict[tuple, int] = {}
        for seed in range(1500):
            _text, document = generate_scene(seed, pack, widgets={}, wired_entities={}, entity_count=1)
            for record in document["entities"]:
                if hands_used(pack, record) > 2:
                    key = tuple((n, record.get(n)) for n in _HAND_FIELDS if record.get(n))
                    over.setdefault(key, seed)
        self.assertEqual(over, {}, f"{pack.slug}: more than two hands of items {list(over)[:3]}")

    def test_a_scifi_person_never_holds_more_than_two_hands_can(self) -> None:
        self._check_two_hands(SCIFI_PACK)

    def test_a_fantasy_person_never_holds_more_than_two_hands_can(self) -> None:
        self._check_two_hands(FANTASY_PACK)

    def test_a_horror_person_never_holds_more_than_two_hands_can(self) -> None:
        self._check_two_hands(HORROR_PACK)


class PairTests(unittest.TestCase):
    """Scenes of two subjects: what one does must allow what it does to the other."""

    @staticmethod
    def _document(relation: str, first: str, second: str) -> dict:
        return {
            "entities": [{"index": 1, "situation": first}, {"index": 2, "situation": second}],
            "relations": [{"endpoints": [1, 2], "value": relation}],
        }

    def test_the_sweep_sees_a_planted_pair(self) -> None:
        for relation, first in (
            ("hunting", "sleeping on a hoard of gold"), ("pursuing", "kneeling in prayer"),
            ("attacking", "fleeing through an asteroid field"),
            ("attacking", "staggering back from a dwarf swinging a burning torch"),
            ("guarding", "breaking in half across a failing frame"),
            ("closing on", "locking up mid-motion with a seized joint"),
            ("attacking", "running a pre-flight check on a docked lander"),
            ("fleeing from", "sketching a strange fossil in a notebook"),
        ):
            with self.subTest(first=first):
                self.assertEqual(
                    pair_classes(self._document(relation, first, "standing guard")), ["relation-against-act"]
                )
        self.assertEqual(
            pair_classes(self._document("watching", "standing guard", "standing guard")), ["twin-act"]
        )
        self.assertEqual(  # The sleeper is not the subject.
            pair_classes(self._document("hunting", "stealing a ring from a sleeping traveller", "roaring")), []
        )

    def test_pairs_of_subjects_agree(self) -> None:
        for pack in (SCIFI_PACK, FANTASY_PACK, HORROR_PACK):
            bad: dict[str, int] = {}
            for seed in range(400):
                _text, document = generate_scene(
                    seed, pack, widgets={relation_key(1, 2): RANDOM}, wired_entities={}, entity_count=2
                )
                for entity in document["entities"]:
                    if not entity.get("situation"):
                        bad["no-situation"] = seed
                for name in pair_classes(document):
                    bad[name] = seed
            with self.subTest(pack=pack.slug):
                self.assertEqual(bad, {})

    def test_a_relation_fits_the_size_and_the_body(self) -> None:
        """A small station "towered over" a warship, a wreck was "attacked", a ghost carried off."""
        big = {"looming over", "towering over", "dwarfing"}
        for pack in (SCIFI_PACK, FANTASY_PACK, HORROR_PACK):
            small = {v for v, t in pack.value_traits["scale"].items() if "small-scale" in t}
            bad: list = []
            for seed in range(500):
                _text, document = generate_scene(
                    seed, pack, widgets={relation_key(1, 2): RANDOM}, wired_entities={}, entity_count=2
                )
                for relation in document["relations"]:
                    first, second = (document["entities"][i - 1] for i in relation["endpoints"])
                    value = relation["value"]
                    if (
                        (value in big and first.get("scale") in small)
                        or (value in {"half-hidden behind", "dwarfed by"} and second.get("scale") in small)
                        or (value == "attacking" and second["kind"] in {"wreck", "artifact", "haunted place"})
                        or (value in {"dragging", "carrying off", "feeding on"}
                            and second["kind"] in {"spirit", "swarm"})
                    ):
                        bad.append((seed, value, first["kind"], second["kind"]))
            with self.subTest(pack=pack.slug):
                self.assertEqual(bad, [])

    def test_a_locked_relation_moves_the_act(self) -> None:
        """A sleeping subject wakes for a locked "hunting". A state and an act that each
        hold the other in place can still defeat it, rarely, and then it is reported."""
        for pack, relation in (
            (SCIFI_PACK, "pursuing"), (FANTASY_PACK, "hunting"), (HORROR_PACK, "stalking"),
        ):
            kept = 0
            for seed in range(300):
                _text, document = generate_scene(
                    seed, pack, widgets={relation_key(1, 2): relation}, wired_entities={}, entity_count=2
                )
                self.assertEqual([r["value"] for r in document["relations"]], [relation])
                if pair_classes(document):
                    kept += 1
                    self.assertTrue(any("kept the locked value" in w for w in document["_meta"]["warnings"]))
            with self.subTest(pack=pack.slug):
                self.assertLessEqual(kept, 1)

    def test_no_act_is_both_a_getaway_and_helpless(self) -> None:
        """One rule asked for "vanishing mid-step" and another refused it, until the pass limit."""
        for module in (SCIFI, FANTASY, HORROR):
            with self.subTest(module=module.__name__):
                self.assertEqual(
                    module._FLIGHT_ACTS & {*module._HELPLESS_ACTS, *module._BUSY_ACTS}, set()
                )

    def test_a_locked_relation_picks_subjects_that_can_do_it(self) -> None:
        """The place was drawn first, so most locked "docked at" scenes had nothing to dock."""
        for pack, relation in ((FANTASY_PACK, "riding"), (FANTASY_PACK, "healing"), (SCIFI_PACK, "docked at")):
            needs, bad = pack.relation_roles[relation], []
            for seed in range(200):
                _text, document = generate_scene(
                    seed, pack, widgets={relation_key(1, 2): relation}, wired_entities={}, entity_count=2
                )
                self.assertEqual([r["value"] for r in document["relations"]], [relation])
                kinds = [e["kind"] for e in document["entities"]]
                if any(not need <= pack.kind_capabilities[kind] for need, kind in zip(needs, kinds)):
                    bad.append((seed, kinds))
            with self.subTest(relation=relation):
                self.assertEqual(bad, [])
        # A kind the user chose stands.
        _text, document = generate_scene(
            3, FANTASY_PACK, wired_entities={}, entity_count=2,
            widgets={relation_key(1, 2): "riding", "entity2_kind": "undead"},
        )
        self.assertEqual(document["entities"][1]["kind"], "undead")

    def test_a_relation_names_a_subject_without_its_trailing_clause(self) -> None:
        """"Shadowing the hull-crawling robot clamped to the side of a huge starship"."""
        text, document = generate_scene(
            1, SCIFI_PACK, wired_entities={}, entity_count=2,
            widgets={"entity2_kind": "robot or mech", "entity2_subkind": "hull-crawler robot",
                     relation_key(1, 2): "facing"},
        )
        self.assertEqual(document["entities"][1]["subkind"], "hull-crawler robot")
        self.assertEqual(text.count("side of a huge starship"), 1)
        self.assertIn("is facing the hull-crawling robot.", text)

    def test_a_locked_flight_moves_the_act(self) -> None:
        """A medic sketched a fossil while fleeing. A state and an act that hold each other
        in place can still defeat the lock, rarely, and then the scene reports it."""
        for pack, relations in (
            (SCIFI_PACK, ("fleeing from",)), (FANTASY_PACK, ("fleeing from", "hiding from")),
            (HORROR_PACK, ("fleeing from", "hiding from")),
        ):
            for relation in relations:
                kept = 0
                for seed in range(200):
                    _text, document = generate_scene(
                        seed, pack, widgets={relation_key(1, 2): relation}, wired_entities={}, entity_count=2
                    )
                    warned = any("kept the locked value" in w for w in document["_meta"]["warnings"])
                    kept += warned
                    self.assertFalse(any("did not settle" in w for w in document["_meta"]["warnings"]), seed)
                    if pair_classes(document):
                        self.assertTrue(warned, (seed, relation))
                with self.subTest(pack=pack.slug, relation=relation):
                    self.assertLessEqual(kept, 2)

    def test_every_type_that_can_flee_has_an_act_for_it(self) -> None:
        """A doppelganger, a celestial guardian and a medical automaton had none, so a locked
        "fleeing from" left them doing something else."""
        for pack, acts, kinds in (
            (SCIFI_PACK, SCIFI._FLIGHT_ACTS, {
                "robot or mech": ("medical automaton", "hull-crawler robot", "bartender robot"),
            }),
            (FANTASY_PACK, FANTASY._FLIGHT_ACTS, {
                "spirit or elemental": ("celestial guardian", "djinn"), "construct": ("brass falcon",),
                "dragon": ("wyvern",), "giant-kin": ("cave troll",), "hybrid folk": ("werewolf", "lamia"),
                "folk": ("queen",),
            }),
            (HORROR_PACK, HORROR._FLIGHT_ACTS, {
                "cryptid": ("doppelganger",), "undead": ("headless horseman",), "mortal": ("sinister clown",),
                "eldritch horror": ("tentacled abomination",),
            }),
        ):
            for kind, subkinds in kinds.items():
                for subkind in subkinds:
                    with self.subTest(subkind=subkind):
                        for seed in range(15):
                            _text, document = generate_scene(
                                seed, pack, wired_entities={}, entity_count=2,
                                widgets={"entity1_kind": kind, "entity1_subkind": subkind,
                                         relation_key(1, 2): "fleeing from"},
                            )
                            self.assertEqual(document["entities"][0]["subkind"], subkind)
                            self.assertIn(document["entities"][0]["situation"], acts, seed)

    def test_a_rooted_growth_never_travels(self) -> None:
        """A fungal colony "escorting" a freighter, a thorn vine "hunting" a priest."""
        rooted = (
            (SCIFI_PACK, set(SCIFI._ROOTED_TYPES), ("pursuing", "escorting", "hailing", "fleeing from")),
            (HORROR_PACK, {"strangling thorn vine"}, ("hunting", "following", "fleeing from")),
        )
        for pack, types, relations in rooted:
            for relation in relations:
                for seed in range(150):
                    _text, document = generate_scene(
                        seed, pack, widgets={relation_key(1, 2): relation}, wired_entities={}, entity_count=2
                    )
                    self.assertNotIn(document["entities"][0]["subkind"], types, (relation, seed))

    def test_a_locked_act_is_kept_by_both_subjects(self) -> None:
        act = "standing powered down beside a gate"
        _text, document = generate_scene(
            3, SCIFI_PACK, wired_entities={}, entity_count=2,
            widgets={"entity1_kind": "robot or mech", "entity2_kind": "robot or mech",
                     "entity1_situation": act, "entity2_situation": act},
        )
        self.assertEqual([e["situation"] for e in document["entities"]], [act, act])

    def test_a_ruined_keep_is_never_new(self) -> None:
        """A "newly built ruined keep"."""
        new = {v for v, t in FANTASY_PACK.value_traits["condition"].items() if "pristine-state" in t}
        self.assertIn("newly built", new)
        drawn = set()
        for seed in range(400):
            _text, document = generate_scene(
                seed, FANTASY_PACK, wired_entities={}, entity_count=1,
                widgets={"entity1_kind": "structure", "entity1_subkind": "ruined keep"},
            )
            self.assertEqual(document["entities"][0]["subkind"], "ruined keep")
            drawn.add(document["entities"][0].get("condition"))
        self.assertGreater(len(drawn), 3)
        self.assertEqual(drawn & new, set())

    def test_a_silhouette_keeps_the_only_copy_of_its_parts(self) -> None:
        """A "wiry body with stubby horns" and then "a single stubby horn"."""
        for pack, kind, subkind, part in (
            (HORROR_PACK, "cryptid", "cackling imp", "horn"),
            (FANTASY_PACK, "beast", "manticore", "tail"),
        ):
            named = 0
            for seed in range(300):
                _text, document = generate_scene(
                    seed, pack, wired_entities={}, entity_count=1,
                    widgets={"entity1_kind": kind, "entity1_subkind": subkind},
                )
                entity = document["entities"][0]
                self.assertEqual(entity["subkind"], subkind)
                if part in entity["form"].partition(" with ")[2]:
                    named += 1
                    self.assertNotIn(part, entity.get("appendages") or "", (seed, entity["form"]))
            self.assertGreater(named, 40, subkind)


class ActPlaceTests(unittest.TestCase):
    """An act that names a thing needs a place that has it."""

    #: pack, act or condition as spoken, what the place must afford. Written out here on
    #: purpose: reading the pack's own needs table would only agree with it.
    ROWS: "tuple[tuple[GenrePack, str, str, set[str]], ...]" = (
        (FANTASY_PACK, "situation", "tearing the thatch from a roof", {"sky", "farmland"}),
        (FANTASY_PACK, "situation", "hurling a bolt of lightning at a tower", {"sky", "ground"}),
        (FANTASY_PACK, "situation", "vaulting over a fallen log", {"sky", "ground"}),
        (FANTASY_PACK, "situation", "throwing a wide rope net over a charging boar", {"sky", "floor"}),
        (FANTASY_PACK, "situation", "lifting a cloak from a washing line", {"sky", "farmland"}),
        (FANTASY_PACK, "situation", "wrestling a huge snapping crocodile", {"shoreline"}),
        (FANTASY_PACK, "situation", "rising from a fountain basin", {"floor"}),
        (FANTASY_PACK, "situation", "splitting with a crack of white light as a robed priest recoils", {"dry"}),
        (FANTASY_PACK, "situation", "sleeping on a mound of spilled coins", {"footing"}),
        (FANTASY_PACK, "situation", "limping from an old wound", {"footing"}),
        (FANTASY_PACK, "situation", "leading a horse by the reins", {"sky", "floor"}),
        (FANTASY_PACK, "situation", "tying knots in a horse's mane", {"sky", "floor"}),
        (FANTASY_PACK, "situation", "breaking up a cart for firewood", {"sky", "floor"}),
        (FANTASY_PACK, "situation", "whispering into a sultan's ear", {"dry", "footing"}),
        (FANTASY_PACK, "condition", "slumbering", {"footing"}),
        (FANTASY_PACK, "extras", "circle of trampled earth", {"air"}),
        (FANTASY_PACK, "subkind", "will-o'-wisp", {"dry"}),
        (HORROR_PACK, "surface_detail", "thick dust", {"air"}),
        (SCIFI_PACK, "armament", "flame projector", {"dry"}),
        (HORROR_PACK, "situation", "watching a lone hiker from far off", {"sky"}),
        (HORROR_PACK, "situation", "rushing at a cowering priest", {"air"}),
        (SCIFI_PACK, "situation", "cowering in the beam of a searchlight tower", {"sky"}),
        (SCIFI_PACK, "situation", "shattering under a stray meteoroid strike", {"vast"}),
        (SCIFI_PACK, "situation", "trading carved tokens across a low table", {"structure", "dry"}),
        (HORROR_PACK, "situation", "sitting across a table from a man with the same face", {"room"}),
    )

    def test_an_act_is_drawn_only_where_its_thing_is(self) -> None:
        for pack, name, value, needs in self.ROWS:
            with self.subTest(value=value):
                self.assertTrue(
                    any(value in values for values in pack.pools[name].values()),
                    "the value is gone: move this row to the value that replaced it",
                )
                drawn = 0
                for seed in range(60):
                    _text, document = generate_scene(
                        seed, pack, widgets={f"entity1_{name}": value}, wired_entities={}, entity_count=1
                    )
                    if document["entities"][0].get(name) != value:
                        continue
                    drawn += 1
                    self.assertLessEqual(needs, affordances_of(pack, document["environment"]), document["environment"])
                self.assertGreater(drawn, 30)

    def test_a_cutting_wheel_is_a_tool_and_not_a_drive(self) -> None:
        # Reading "wheel" in the form as a wheeled drive took an ice-boring rig's track acts away.
        acts = set()
        for seed in range(300):
            _text, document = generate_scene(
                seed, SCIFI_PACK, wired_entities={}, entity_count=1,
                widgets={"entity1_form": "low crawler carrying a huge toothed cutting wheel"},
            )
            acts.add(document["entities"][0]["situation"])
        self.assertIn("shearing a tread on a jagged edge", acts)

    def test_open_sky_offers_no_footing_and_the_deep_no_dry_witness(self) -> None:
        sky = affordances_of(FANTASY_PACK, "sea of clouds")
        deep = affordances_of(FANTASY_PACK, "coral reef grotto")
        self.assertNotIn("footing", sky)
        self.assertIn("dry", sky)
        self.assertIn("footing", deep)
        self.assertNotIn("dry", deep)

    def test_night_falls_on_open_air_places_only(self) -> None:
        for pack, night in ((FANTASY_PACK, FANTASY._ASP_NIGHT), (HORROR_PACK, HORROR._ASP_NIGHT)):
            drawn = 0
            for seed in range(500):
                _text, document = generate_scene(seed, pack, widgets={}, wired_entities={}, entity_count=1)
                if document["aspect"] in night:
                    drawn += 1
                    self.assertIn("sky", affordances_of(pack, document["environment"]))
                    self.assertNotIn(document["environment"], {"bustling night market", "realm of endless night"})
            with self.subTest(pack=pack.slug):
                self.assertGreater(drawn, 10)
            for seed in range(60):  # A lock picks the place, and nothing is reported.
                _text, document = generate_scene(
                    seed, pack, widgets={"aspect": "at night"}, wired_entities={}, entity_count=1
                )
                self.assertEqual(document["aspect"], "at night")
                self.assertIn("sky", affordances_of(pack, document["environment"]))
                self.assertEqual(document["_meta"]["warnings"], [])

    def test_no_rain_or_snow_in_a_desert_or_a_place_of_fire(self) -> None:
        """"Set in a red sandstone canyon, in a thin cold drizzle": a later entry of the same
        table replaced the rain trait."""
        wet = {"in driving rain", "in a thin cold drizzle", "at night in the rain", "in swirling snow"}
        traits = FANTASY_PACK.value_traits["environment"]
        places = [v for v, t in traits.items() if {"arid-place", "hot-place"} & set(t)]
        self.assertGreater(len(places), 4)
        for place in places:
            for seed in range(40):
                _text, document = generate_scene(
                    seed, FANTASY_PACK, widgets={"environment": place}, wired_entities={}, entity_count=1
                )
                self.assertNotIn(document["aspect"], wet, (place, seed))

    def test_only_a_chariot_charges_into_battle(self) -> None:
        act = "charging headlong across a battlefield behind armoured horses"
        for seed in range(60):
            _text, document = generate_scene(
                seed, FANTASY_PACK, widgets={"entity1_situation": act}, wired_entities={}, entity_count=1
            )
            self.assertEqual(document["entities"][0]["subkind"], "war chariot")

    def test_a_world_wears_what_its_type_can(self) -> None:
        """A "cloud-banded comet" was drawn as a planet; a gas giant has no crust to crater."""
        wrong = {
            "gas giant": {"cratered", "tectonic-scarred", "eroded", "dust-caked"},
            "comet": {"cloud-banded", "tectonic-scarred"},
            "asteroid": {"cloud-banded", "tectonic-scarred"},
        }
        for subkind, banned in wrong.items():
            drawn = set()
            for seed in range(200):
                _text, document = generate_scene(
                    seed, SCIFI_PACK, wired_entities={}, entity_count=1,
                    widgets={"entity1_kind": "celestial body", "entity1_subkind": subkind},
                )
                self.assertEqual(document["entities"][0]["subkind"], subkind)
                drawn.add(document["entities"][0].get("condition"))
            with self.subTest(subkind=subkind):
                self.assertGreater(len(drawn), 5)
                self.assertEqual(drawn & banned, set())

    def test_a_type_is_made_of_what_its_name_says(self) -> None:
        """A clay golem "made of riveted cast iron", an ice moon of basalt, a rusted water
        tower of whitewashed stone, an ocean world of dust and gravel."""
        for pack, kind, subkind, word in (
            (FANTASY_PACK, "construct", "clay golem", r"clay"),
            (FANTASY_PACK, "construct", "stone golem", r"stone|granite|basalt"),
            (SCIFI_PACK, "celestial body", "ice moon", r"\bice\b"),
            (SCIFI_PACK, "celestial body", "ocean world", r"\bsea\b"),
        ):
            drawn = set()
            for seed in range(120):
                _text, document = generate_scene(
                    seed, pack, wired_entities={}, entity_count=1,
                    widgets={"entity1_kind": kind, "entity1_subkind": subkind},
                )
                self.assertEqual(document["entities"][0]["subkind"], subkind)
                drawn.add(document["entities"][0]["material"])
            with self.subTest(subkind=subkind):
                self.assertGreater(len(drawn), 3)
                self.assertEqual({m for m in drawn if not re.search(word, m)}, set())

    def test_no_woodland_act_in_a_desert(self) -> None:
        """A stone giant heaved a fallen log aside among shifting dunes."""
        for place in ("desert of shifting dunes", "salt-crusted wasteland"):
            for seed in range(250):
                _text, document = generate_scene(
                    seed, FANTASY_PACK, wired_entities={}, entity_count=1, widgets={"environment": place},
                )
                self.assertNotRegex(
                    document["entities"][0].get("situation") or "",
                    r"fallen log|mossy|marsh|undergrowth|meadow|pine tree|tree trunk",
                )

    def test_a_sea_is_a_sea_colour(self) -> None:
        """A "sand-beige shallow sea" drew a desert; clay was "sandstone", and so was basalt."""
        sand = {"sand beige", "pale sand", "burnt orange", "rust brown", "olive drab", "umber"}
        self.assertEqual(sand & set(SCIFI_PACK.pools["primary_color"]["ocean world"]), set())
        for pool in FANTASY_PACK.pools["primary_color"].values():
            self.assertNotIn("sandstone", pool)

    def test_a_place_acts_with_the_parts_it_has(self) -> None:
        """A carnival ride "banging its shutters", a stone circle smoking "from its roof"."""
        glass, smoke = r"\b(panes?|shutters)\b", r"\bchimneys?\b"
        for pack, kind, subkind, banned in (
            (HORROR_PACK, "haunted place", "rusted carnival ride", rf"{glass}|{smoke}|\broof\b"),
            (HORROR_PACK, "haunted place", "family mausoleum",
             rf"{glass}|{smoke}|\b(bell|altar|choir|frame|lawn|drive|rust|corner)\b"),
            (HORROR_PACK, "haunted place", "lonely lighthouse", smoke),
            (FANTASY_PACK, "structure", "standing stone circle", rf"{smoke}|\broof\b"),
            (FANTASY_PACK, "structure", "lighthouse", smoke),
            (FANTASY_PACK, "structure", "dwarven stronghold gate", rf"{smoke}|\b(roof|shingles|eaves|washing)\b"),
        ):
            drawn = set()
            for seed in range(200):
                _text, document = generate_scene(
                    seed, pack, wired_entities={}, entity_count=1,
                    widgets={"entity1_kind": kind, "entity1_subkind": subkind},
                )
                self.assertEqual(document["entities"][0]["subkind"], subkind)
                drawn.add(document["entities"][0]["situation"])
            with self.subTest(subkind=subkind):
                self.assertGreater(len(drawn), 15)
                self.assertEqual({a for a in drawn if re.search(banned, a)}, set())

    def test_a_place_shows_the_parts_it_has(self) -> None:
        """A carnival ride bore "shattered windows"; a stone circle had an oak door."""
        for pack, kind, subkind, banned in (
            (HORROR_PACK, "haunted place", "rusted carnival ride", r"\b(windows?|pane|gutters)\b"),
            (HORROR_PACK, "haunted place", "family mausoleum",
             r"\b(windows?|pane|timber|spire|paint|gutters|cellar|front door|picket|garden)\b"),
            (FANTASY_PACK, "structure", "standing stone circle", r"\b(windows?|doors?|gate|walls|battlements|whitewash)\b"),
            (FANTASY_PACK, "structure", "wayside shrine", r"\b(windows?|doors?|gate|walls|battlements|whitewash)\b"),
            (FANTASY_PACK, "structure", "dwarven stronghold gate", r"\b(window|oak)\b"),
        ):
            for seed in range(200):
                _text, document = generate_scene(
                    seed, pack, wired_entities={}, entity_count=1,
                    widgets={"entity1_kind": kind, "entity1_subkind": subkind},
                )
                entity = document["entities"][0]
                for name in ("aperture", "emitters", "surface_detail", "markings", "material", "appendages", "extras"):
                    self.assertNotRegex(entity.get(name) or "", banned, (subkind, name, seed))

    def test_a_cart_never_dwarfs_and_a_building_is_never_dwarfed(self) -> None:
        """A windmill "dwarfed by" a painted travelling wagon."""
        for pack, first_kind, second in (
            (FANTASY_PACK, "structure", None), (FANTASY_PACK, "beast", "painted travelling wagon"),
            (HORROR_PACK, "haunted place", None), (SCIFI_PACK, "space station", None),
        ):
            widgets = {relation_key(1, 2): RANDOM, "entity1_kind": first_kind}
            if second:
                widgets["entity2_subkind"] = second
            seen = 0
            for seed in range(150):
                _text, document = generate_scene(seed, pack, widgets=widgets, wired_entities={}, entity_count=2)
                for relation in document["relations"]:
                    seen += 1
                    self.assertNotEqual(relation["value"], "dwarfed by", (pack.slug, seed))
            with self.subTest(pack=pack.slug, first=first_kind):
                self.assertGreater(seen, 60)


if __name__ == "__main__":
    unittest.main()
