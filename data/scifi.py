"""The sci-fi ``GenrePack``.

The only module in the repo that knows what "sci-fi" means. Nothing under
``nodes/`` or ``engine/`` imports it; the repo-root ``__init__.py`` does, and
hands the pack to the node factories.

**Pools are empty here by design.** Todo 3 declares the *schema* -- the 21
entity fields in widget order, the three scene fields, the count pairings and
the clause order. Todos 4-12 fill ``pools``, ``labels``, ``tags`` and
``constraints``. Every such gap is marked below with the todo that closes it, so
a later session can find its work without re-reading the plan.

Authoring rules for whoever fills those pools:

* Values are **bare, article-less noun phrases**, singular where a count field
  partners them. The engine composes articles, counts and plurals.
* **Never negate.** An eyeless alien is "a smooth sensory dome where a face
  would be", never "no eyes".
* Subject-intrinsic colour is allowed and wanted (hull colour, engine glow);
  *rendering* colour is not (palettes, grades, "lit by", time of day).
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import replace

try:
    from .genre import (
        NONE,
        CONTEXT_FIELD,
        ConstraintRule,
        ENVIRONMENT_FIELD,
        FieldSpec,
        GenrePack,
        far_placement_traits,
        HeadPhrase,
        KIND_FIELD,
        POOL_DEFAULT_KEY,
        Archetype,
        ProseSpec,
        Sentence,
        RELATION_FIELD,
        RELATION_POSITION_FIELD,
        RELATION_ANY,
        RELATION_ANY_POSITION,
        RULE_EXCLUDE,
        SITUATION_FIELD,
        TAG_CONFLICT_ONLY,
        TAG_NEUTRAL,
        TAG_PEACEFUL_ONLY,
    )
except ImportError:  # pragma: no cover -- standalone/test context
    from data.genre import (
        NONE,
        CONTEXT_FIELD,
        ConstraintRule,
        ENVIRONMENT_FIELD,
        FieldSpec,
        GenrePack,
        far_placement_traits,
        HeadPhrase,
        KIND_FIELD,
        POOL_DEFAULT_KEY,
        Archetype,
        ProseSpec,
        Sentence,
        RELATION_FIELD,
        RELATION_POSITION_FIELD,
        RELATION_ANY,
        RELATION_ANY_POSITION,
        RULE_EXCLUDE,
        SITUATION_FIELD,
        TAG_CONFLICT_ONLY,
        TAG_NEUTRAL,
        TAG_PEACEFUL_ONLY,
    )

# Group names. These order the node face and key the ``prompt_json`` grouping,
# so they are part of the contract with the frontend, not free text.
_IDENTITY = "Identity"
_FORM = "Form & Material"
_SURFACE = "Surface & Colour"
_COMPONENTS = "Components"
_SCENE = "Scene"
_RELATIONS = "Relations"


# ---------------------------------------------------------------------------
# Todo 9 -- scale weighting
# ---------------------------------------------------------------------------
#
# Declared up here because ``ENTITY_FIELDS`` below carries it on the ``scale``
# spec. A flat draw over a seven-value ladder makes "colossal" or "planetary"
# the size of nearly a third of all entities, and a scene where everything is
# enormous has no sense of scale at all -- scale reads by *contrast*. These
# weights are relative, not probabilities; the engine normalizes them.
#
# ``identity-forge-family-weight-rule`` is the reason this is a weight map and
# not a shortened list: culling the extremes would concentrate the weight that
# was on them onto whatever survived, which is the same bug wearing a hat.

SCALE_WEIGHTS: dict[str, float] = {
    "tiny": 1.0,
    "small": 2.0,
    "large": 2.0,
    "massive": 1.2,
    "colossal": 0.6,
    "planetary": 0.3,
}

#: Small counts are the common case and the readable one. Without weights a
#: third of every count was a collective, and an entity read as an inventory.
#: The numerals are not weighted against each other -- engine count and eye
#: count being visibly different across seeds is a thing the pack is measured
#: on, and a distribution that favours "a pair of" works against it.
COUNT_WEIGHTS: dict[str, float] = {
    "a dozen": 0.35,
    "rows of": 0.35,
    "banks of": 0.35,
    "a constellation of": 0.35,
    "a ring of": 0.6,
    "a cluster of": 0.6,
    "a fan of": 0.6,
}

#: Which subjects a scene is most often about. Measured, not guessed: stations
#: and artifacts were 32% of a 225-image batch and produced most of its dull
#: frames, while creatures -- the strongest output the pack has -- were 7%.
#: Worlds are offered in deep space alone, so their weight is spent there only.
KIND_WEIGHTS: dict[str, float] = {
    "alien creature": 1.1, "starship": 1.5, "spacefarer": 1.3,
    "robot or mech": 1.1, "surface vehicle": 1.1, "wreck": 1.0,
    "celestial body": 2.0, "space station": 0.7, "alien artifact": 0.6,
}

# ---------------------------------------------------------------------------
# The 21 entity fields -- IN WIDGET ORDER. Never reorder; only ever append.
# ---------------------------------------------------------------------------
#
# Field names are generic so the schema stays genre-portable; the readable name
# comes from ``labels`` per kind ("Engines" on a vessel, "Bioluminescence" on a
# creature), which the frontend swaps in when ``kind`` changes.
#
# The five ``renders_with`` fields head no clause of their own -- a count is
# composed into the noun it counts, a glow colour into the emitter it belongs
# to -- which is why ``entity_clause_order`` below lists sixteen, not twenty-one.

ENTITY_FIELDS: "OrderedDict[str, FieldSpec]" = OrderedDict([
    ("kind", FieldSpec(
        group=_IDENTITY,
        label="Kind",
        tooltip="What this entity fundamentally is. Scopes every other field on "
                "this slot -- its options and its labels. Set to None to leave "
                "the slot empty.",
        brief=True,
        scope=(ENVIRONMENT_FIELD,),
        weights=KIND_WEIGHTS,
    )),
    ("subkind", FieldSpec(
        group=_IDENTITY,
        label="Type",
        tooltip="The specific type within the kind -- a ship class, a creature type.",
        kind_scoped=True,
        tag_scoped=True,
        brief=True,
    )),
    ("scale", FieldSpec(
        group=_IDENTITY,
        label="Scale",
        tooltip="How big it is relative to a person.",
        brief=True,
        scope=(KIND_FIELD,),
        weights=SCALE_WEIGHTS,
        #: A size word on every entity stops meaning anything; scale is absent
        #: about half the time (calibrated so no more than ~45% of entities
        #: carry one).
        omission_weight=8.7,
    )),
    ("condition", FieldSpec(
        group=_IDENTITY,
        label="Condition",
        tooltip="What shape it is in -- pristine, battle-scarred, derelict.",
        brief=True,
        scope=("subkind", KIND_FIELD),
        #: Condition stays most of the time; it is only occasionally the
        #: absence of information.
        omission_weight=0.6,
    )),
    ("variant", FieldSpec(
        group=_IDENTITY,
        label="Variant",
        tooltip="A hidden draw: the make or strain of this type -- a junk-built combat "
                "mech, a long-necked grazer. It picks which of the type's looks go together.",
        widget="hidden",
        scope=("subkind", KIND_FIELD),
        omission_weight=1.0,
    )),
    ("form", FieldSpec(
        group=_FORM,
        label="Form",
        tooltip="The silhouette: a hull shape, or a body plan. This is the field "
                "that makes two ships actually look different.",
        scope=("subkind", "kind"),
    )),
    ("material", FieldSpec(
        group=_FORM,
        label="Material",
        tooltip="What it is made of, or covered in.",
        scope=("subkind", "kind"),
    )),
    ("primary_color", FieldSpec(
        group=_SURFACE,
        label="Primary colour",
        tooltip="The colour of the thing itself -- hull, skin, integument. This "
                "describes the subject, not the lighting or the grade.",
        scope=("subkind", KIND_FIELD),
    )),
    ("accent_color", FieldSpec(
        group=_SURFACE,
        label="Accent colour",
        tooltip="A secondary colour: trim, panelling, banding. On a built subject "
                "this competes for a rotating detail slot; lock it to always speak it.",
    )),
    ("markings", FieldSpec(
        group=_SURFACE,
        label="Markings",
        tooltip="Livery, insignia, patterning. Carries no readable lettering or "
                "numerals -- models garble text. On a built subject this competes for a "
                "rotating detail slot; lock it to always speak it.",
        scope=("subkind", KIND_FIELD),
    )),
    ("surface_detail", FieldSpec(
        group=_SURFACE,
        label="Surface detail",
        tooltip="Finish and wear at close range -- pitting, seams, scaling. On a "
                "built subject this competes for a rotating detail slot; lock it to "
                "always speak it.",
        scope=("subkind", "kind"),
    )),
    ("appendages", FieldSpec(
        group=_COMPONENTS,
        label="Appendages",
        tooltip="What sticks out: pylons and fins, or limbs and tentacles. On a "
                "built subject this competes for a rotating detail slot; lock it to "
                "always speak it.",
        scope=("subkind", KIND_FIELD),
        count_partner="appendage_count",
    )),
    ("appendage_count", FieldSpec(
        group=_COMPONENTS,
        label="Appendage count",
        tooltip="How many. Composed into the appendage phrase, so it is only "
                "voiced when there are appendages to count.",
        scope=("appendages", KIND_FIELD),
        weights=COUNT_WEIGHTS,
        count_partner="appendages",
        renders_with="appendages",
    )),
    ("emitters", FieldSpec(
        group=_COMPONENTS,
        label="Emitters",
        tooltip="What glows or thrusts: engines, vents, bioluminescent organs.",
        scope=("subkind", KIND_FIELD),
        count_partner="emitter_count",
    )),
    ("emitter_count", FieldSpec(
        group=_COMPONENTS,
        label="Emitter count",
        tooltip="How many emitters.",
        scope=("emitters", KIND_FIELD),
        weights=COUNT_WEIGHTS,
        count_partner="emitters",
        renders_with="emitters",
    )),
    ("emitter_color", FieldSpec(
        group=_COMPONENTS,
        label="Emitter colour",
        tooltip="The colour of the glow itself. Emissive colour belongs to the "
                "subject; it is not a lighting instruction.",
        renders_with="emitters",
        scope=("subkind", KIND_FIELD),
    )),
    ("armament", FieldSpec(
        group=_COMPONENTS,
        label="Armament",
        tooltip="Weapons, mounted or grown. A Peaceful scene simply leaves this "
                "out rather than saying the thing is unarmed.",
        scope=("subkind", KIND_FIELD),
        tag_scoped=True,
        count_partner="armament_count",
    )),
    ("armament_count", FieldSpec(
        group=_COMPONENTS,
        label="Armament count",
        tooltip="How many weapons.",
        scope=("armament", KIND_FIELD),
        weights=COUNT_WEIGHTS,
        count_partner="armament",
        renders_with="armament",
    )),
    ("sensors", FieldSpec(
        group=_COMPONENTS,
        label="Sensors",
        tooltip="How it perceives: arrays and dishes, or eyes and sensory pits.",
        scope=("subkind", KIND_FIELD),
        count_partner="sensor_count",
    )),
    ("sensor_count", FieldSpec(
        group=_COMPONENTS,
        label="Sensor count",
        tooltip="How many. Four eyes and one eye are different creatures.",
        scope=("sensors", KIND_FIELD),
        weights=COUNT_WEIGHTS,
        count_partner="sensors",
        renders_with="sensors",
    )),
    ("aperture", FieldSpec(
        group=_COMPONENTS,
        label="Aperture",
        tooltip="The opening: a launch bay or viewport, or a mouth and its teeth. "
                "On a built subject this competes for a rotating detail slot; lock it "
                "to always speak it.",
        scope=("subkind", "kind"),
        tag_scoped=True,
    )),
    ("extras", FieldSpec(
        group=_COMPONENTS,
        label="Extras",
        tooltip="One more distinguishing component -- a cargo pod, a dorsal crest. "
                "On a built subject this competes for a rotating detail slot; lock it "
                "to always speak it.",
        scope=("subkind", KIND_FIELD),
    )),
])


# ---------------------------------------------------------------------------
# Scene fields -- owned by the Scene Weaver node, not by an entity
# ---------------------------------------------------------------------------

SCENE_FIELDS: "OrderedDict[str, FieldSpec]" = OrderedDict([
    (ENVIRONMENT_FIELD, FieldSpec(
        group=_SCENE,
        label="Environment",
        tooltip="Where the scene is: deep space through orbit and atmosphere to a "
                "planetary surface or an interior.",
    )),
    (SITUATION_FIELD, FieldSpec(
        group=_SCENE,
        label="Situation",
        tooltip="What this entity is doing -- an event in progress, not a pose.",
        scope=("subkind", KIND_FIELD),
        tag_scoped=True,
    )),
    (RELATION_FIELD, FieldSpec(
        group=_RELATIONS,
        label="Relation",
        # The quiet pairings; an inert subject has little else, so they stay occasional.
        weights={"side by side with": 0.3, "just out of reach of": 0.6, "lying in the path of": 0.6},
        tooltip="How two slots relate. Rendered only when both of its entities "
                "exist. Defaults to None: six random relations between four "
                "random entities reads as noise, so this is opt-in.",
        kind_scoped=False,
        tag_scoped=True,
        default=NONE,
    )),
    (RELATION_POSITION_FIELD, FieldSpec(
        group=_RELATIONS,
        label="Position",
        tooltip="Where the first entity sits relative to the second: the spatial "
                "framing of the relation. Rendered only when the relation itself "
                "exists. Not tag-scoped: position is neutral, the action carries "
                "the peace/conflict meaning.",
        kind_scoped=False,
        tag_scoped=False,
        default=NONE,
    )),
    (CONTEXT_FIELD, FieldSpec(
        group=_SCENE,
        label="Context",
        tooltip="What else is in the shot besides the subject -- a secondary, "
                "architectural detail for scale and story. Drawn once per scene "
                "and spoken after the entities. Always a thing in the world, "
                "never a lighting or framing instruction.",
        scope=(ENVIRONMENT_FIELD,),
        # About a quarter of scenes have no context sentence: a device in every
        # single prompt stops being a device, but at half (0.7.0) the scene read
        # empty. The weight competes with the sum of the pool's value weights,
        # so it is tuned against a typical pool size, not set to 1.0.
        omission_weight=3.5,
    )),
    ("staging", FieldSpec(
        group=_SCENE,
        label="Placement",
        tooltip="Where the first subject is in the place -- far off across the dust plain, "
                "at the far end of the compartment. Said of the place, never of the picture.",
        scope=(ENVIRONMENT_FIELD,),
        omission_weight=3.0,
    )),
    ("aspect", FieldSpec(
        group=_SCENE,
        label="Place state",
        tooltip="What is happening to the place -- a dust storm, fresh meteor craters, a hull "
                "breach. Weather and state; never the time or the light.",
        scope=(ENVIRONMENT_FIELD,),
        omission_weight=5.0,
    )),
])


# ---------------------------------------------------------------------------
# Count pairings -- the four fields whose noun the engine pluralizes
# ---------------------------------------------------------------------------

COUNTS: dict[str, str] = {
    "appendages": "appendage_count",
    "emitters": "emitter_count",
    "armament": "armament_count",
    "sensors": "sensor_count",
}


# ===========================================================================
# POOLS
# ===========================================================================
#
# ``{field: {kind or "_default": (values, ...)}}``. ``_default`` is the
# documented fall-through for a kind-scoped field that needs no override; a
# field that is not kind-scoped carries ``_default`` alone.
#
# Authoring rules, enforced by ``tests/validate_data.py`` (Todo 21):
#
# * Bare, article-less noun phrases. Singular wherever a count field partners
#   the pool -- the engine composes "a pair of ion thrusters" from "ion
#   thruster", so an authored plural would double-pluralize.
# * Subject-intrinsic description only. Hull colour, emissive colour, material,
#   finish, shape, scale and count are the subject; palettes, grades, lighting
#   colour and direction, time of day, atmosphere, medium, film stock, framing,
#   shot type, lens and depth of field are the *rendering* and belong to a style
#   pack, never to this one.
# * Never negate. An eyeless alien is "smooth sensory dome", never "no eyes".

#: A deliberately empty pool: this kind has no analogue of this feature at all.
#: Spelled as a named marker so the source says "decided", not "forgotten"; the
#: engine then resolves the field to ``None`` and the prose simply omits it,
#: which is omission, never negation.
_OMITTED: tuple[str, ...] = ()

#: Every ``(field, kind)`` whose pool is ``_OMITTED``, and why. A test asserts
#: this set and the actual empties match exactly in both directions, so neither
#: an undeclared hole nor a stale declaration can survive.
OMITTED_POOLS: frozenset[tuple[str, str]] = frozenset({
    # A planet has no organ of perception. Every other kind-scoped field has
    # something true to say about a celestial body; this one does not, and a
    # ``_default`` fall-through would bolt an antenna dish onto a gas giant.
    ("sensors", "celestial body"),
    # A black hole has no hull colour; the empty pool is how the field
    # resolves to ``None`` for the singularity subkind group.
    ("primary_color", "singularity"),
    # A hand-sized drone carries its arm, its weapon and its optics; no more.
    ("extras", "small drone"),
})

#: Field groups that draw from **one** vocabulary on purpose, so a value
#: appearing in two of them is authoring, not an accident.
#:
#: ``tests/validate_data.py`` otherwise reports a value shared by two
#: clause-heading fields, because a shared value lets one entity draw the same
#: string twice ("carved concentric grooves, marked with carved concentric
#: grooves") and the engine then has to silence a clause the pool paid for. The
#: three colour fields are the one place where that sharing is the point: a hull,
#: its trim and its exhaust are three *roles* over a single palette of pigment
#: words, and forcing them apart would mean inventing a second word for copper.
#: The engine's own repeat guard still stops "an oxide red hull, oxide red
#: accents" reaching a prompt; this only says the pools may overlap.
#: The four counts must differ within one entity. They share one vocabulary by
#: design, and without this an entity draws "a dozen exhaust plumes, a dozen
#: spinal railguns, a constellation of mast-mounted arrays" -- a quantifier used
#: as a verbal tic rather than as a count, which is one of the first things
#: reported about the output. The engine's own repeat guard skips composed
#: companions on purpose ("six thrusters ... six eyes" is how English counts two
#: things), so this is declared rather than inferred.
DISTINCT_COUNTS: tuple[frozenset[str], ...] = (
    frozenset({"appendage_count", "emitter_count", "armament_count", "sensor_count"}),
)

SHARED_VOCABULARY: tuple[frozenset[str], ...] = (
    frozenset({"primary_color", "accent_color", "emitter_color"}),
)


# ---------------------------------------------------------------------------
# Todo 4 -- environment: the viewpoint ladder
# ---------------------------------------------------------------------------
#
# Five bands, coarse to close: deep space, orbit, cloud layer (the "upper
# atmosphere" rung, named without the banned word), planetary surface, and
# interior. Randomizing across the ladder is what stops every scene being a
# ship against a starfield.
#
# **The dual-role decision, carried forward from the previous plan and kept
# deliberately:** a spacecraft, an alien world and a space station each appear
# here as *backdrop* as well as in ``kind`` as *subject*. That is what lets the
# same node express a pure-setting scene (every entity slot None), a
# single-subject scene (one entity, a matching backdrop) and a mixed one (a
# creature aboard a derelict) without a mode switch. Values below marked with a
# trailing comment are the load-bearing half of that pairing.

_ENVIRONMENT_DEEP_SPACE = (
    "deep interstellar void",
    "dense star field",
    "emission nebula",
    "absorption dust nebula",
    "globular star cluster",
    "asteroid field",
    "cometary debris stream",
    "accretion disc of a black hole",
    "binary star system",
    "supernova remnant shell",
    "galactic core star swarm",
    "interstellar dust lane",
    "derelict fleet drift",
    "collapsing molecular cloud",
    "emission shell remnant",
    "twin sun binary",
    "protostar nursery",
    "scattered asteroid cluster",
    "frozen comet belt",
)

_ENVIRONMENT_ORBIT = (
    "low orbit above a blue world",
    "high orbit above a gas giant",
    "gas giant ring system",
    "planetary ring shepherd gap",
    "geosynchronous orbital lane",
    "orbital shipyard scaffold",
    "orbital debris belt",
    "lagrange point station cluster",
    "orbital elevator tether",
    "polar orbit above an ice world",
    "ring station docking approach",
    "derelict shipyard orbit",
    "high polar orbit",
    "derelict disposal orbit",
    "equatorial transfer lane",
    "lunar far-side orbit",
    "station approach corridor",
)

_ENVIRONMENT_CLOUD_LAYER = (
    "upper cloud deck of a gas giant",
    "stratospheric cloud canyon",
    "storm band of a gas giant",
    "ammonia cloud layer",
    "floating cloud city platform",
    "ash plume above a volcanic world",
    "ionospheric charge layer",
    "dense vapour deck",
    "acid cloud deck",
    "thunderhead band",
    "dust storm front",
    "floating gas-harvester platform",
    "frozen cirrus ice-crystal band",
    "methane rainstorm layer",
    "high-altitude collector mooring deck",
)

_ENVIRONMENT_SURFACE = (
    "barren alien wilderness",
    "red dust plain of a dead world",
    "orange sand dune sea",
    "black igneous lava field",
    "glacier plain of an ice world",
    "frozen methane flats",
    "crystalline flora spires",
    "bioluminescent fungal floor",
    "alien fungal growth",
    "deep ocean trench of a water world",
    "subglacial ocean of an ice moon",
    "hydrothermal vent field of a water world",
    "rocky extraterrestrial shore",
    "cracked salt flat",
    "basalt mesa badlands",
    "terraforming processor field",
    "asteroid mining pit",
    "subsurface ice cavern",
    "toxic seep basin",
    "overgrown ruin field of an abandoned colony",
    "domed colony concourse",
    "hollowed geode cavern",
    "glass plain",
    "geyser field",
    "floating-rock plateau",
    "methane sea shore",
    "crater basin",
    "obsidian canyon",
    "spore basin",
    "frozen sea ice",
    "black sand tidal flat",
    "fossil megafauna ridge",
    "grove of glass-bladed spires",
    "spore basin of a fungal world",
    "plain of luminous gas-vent flora",
    "crust field of lithophyte mats",
    "frontier spaceport landing pad",
    "temperate belt of a tidally locked world",
    "megacity thoroughfare",
    "megacity tower rooftop",
    "crowded alien bazaar",
    "prison colony yard",
    "giant frond thicket",
    "ruined alien temple complex",
    "starship breaking yard",
    "field of fallen war mechs",
    "megacity back alley",
    "sinkhole cenote of a karst world",
    "geothermal silica terraces",
)

_ENVIRONMENT_INTERIOR = (
    "spacecraft interior",  # dual role: also a subject, as a vessel
    "space station interior",  # dual role: also a subject, as a station
    "spacecraft bridge",
    "spacecraft corridor",
    "spacecraft engine room",
    "spacecraft hangar deck",
    "cockpit interior",
    "airlock chamber",
    "cryogenic stasis bay",
    "hydroponics bay",
    "medical bay",
    "observation cupola",
    "station docking ring interior",
    "rotating habitat ring with curving ground",
    "alien hive resin chamber",
    "reactor hall",
    "subterranean moon base corridor",
    "crew commons",
    "brig",
    "cargo hold",
    "armoury",
    "chapel",
    "data vault",
    "maintenance crawlway",
    "crew quarters",
    "cargo airlock",
    "genetics laboratory",
    "living bioship corridor",
    "terraced arboretum dome",
    "dockside spacer cantina",
    "cloning vat chamber",
    "undersea habitat gallery",
    "hydroponic kelp-tank gallery",
    "orbital elevator counterweight shaft",
)

ENVIRONMENT_POOL: tuple[str, ...] = (
    _ENVIRONMENT_DEEP_SPACE
    + _ENVIRONMENT_ORBIT
    + _ENVIRONMENT_CLOUD_LAYER
    + _ENVIRONMENT_SURFACE
    + _ENVIRONMENT_INTERIOR
)

#: Band membership, so a validator (and a later distribution sweep) can assert
#: the ladder still has every rung rather than trusting the comment above.
ENVIRONMENT_BANDS: dict[str, tuple[str, ...]] = {
    "deep space": _ENVIRONMENT_DEEP_SPACE,
    "orbit": _ENVIRONMENT_ORBIT,
    "cloud layer": _ENVIRONMENT_CLOUD_LAYER,
    "planetary surface": _ENVIRONMENT_SURFACE,
    "interior": _ENVIRONMENT_INTERIOR,
}

#: ``{band: (context values,)}`` -- what else is in the shot, per place. Always
#: secondary and plural or architectural, never a second described subject: it
#: is given no form, material or components of its own, and the same affordance
#: machinery excludes it from a place that cannot hold it.
CONTEXT_POOLS: dict[str, tuple[str, ...]] = {
    # Round XXXIII
    "field of fallen war mechs": (
        "fallen war mech sprawled on its back", "severed mech arm half-buried in the soil",
        "row of rusted mech hulks", "headless war mech slumped on its knees", "crater strewn with torn armour plate",
    ),
    "megacity back alley": (
        "wall of holographic alien signs", "stack of dented refuse containers", "tangle of dripping conduits",
        "flight of metal stairs to a locked door", "row of humming vent fans",
    ),
    "cloning vat chamber": (
        "drained vat with its glass hatch hanging open", "wall of coiled nutrient hoses",
        "robotic arm gliding along an overhead rail", "bank of vat control consoles", "rack of sealed sample tubes",
    ),
    "undersea habitat gallery": (
        "huge many-finned pelagic drifter gliding past the glass", "swarm of luminous pelagic drifters outside the glass",
        "field of vent chimneys on the sea bed outside", "round pressure door in a ribbed wall",
        "submersible moored outside the glass",
    ),
    # Round XXXII
    "megacity thoroughfare": (
        "wall of holographic sign panels", "stream of hovering delivery drones", "row of steaming food stalls",
        "elevated transit rail", "tangle of overhead conduits",
    ),
    "megacity tower rooftop": (
        "skyline of tapering alien towers", "cluster of antenna masts", "row of squat vent stacks",
        "stream of flying traffic between the towers", "railed rooftop landing pad",
    ),
    "crowded alien bazaar": (
        "row of awning-covered stalls", "heap of spiny alien fruit", "rack of caged alien songbirds",
        "stall of salvaged machine parts", "table of stoppered glass vials",
    ),
    "prison colony yard": (
        "perimeter wall topped with laser emitters", "watchtower with a sweeping searchlight",
        "row of sealed cell blocks", "line of hovering sentry drones", "heavy armoured gate",
    ),
    "giant frond thicket": (
        "curtain of hanging fronds", "fallen giant stalk furred with lichen", "cluster of pitcher-shaped blooms",
        "tangle of arching roots", "slope of broad ribbed leaves",
    ),
    "ruined alien temple complex": (
        "toppled colossal idol", "flight of cracked stone steps", "row of leaning carved pillars",
        "half-collapsed stone archway", "vine-swallowed altar stone",
    ),
    "starship breaking yard": (
        "row of stripped starship hulls", "heap of cut hull plate", "towering cutting frame",
        "stack of salvaged engine bells", "line of stripped hull frames",
    ),
    "dockside spacer cantina": (
        "long curved bar counter", "row of padded booths", "wall of strange bottles",
        "round gaming table strewn with chips", "small stage of alien instruments",
    ),
    "subsurface ice cavern": (
        "column of blue ice pillars", "frozen cascade of methane ice",
        "scatter of survey beacons across the cavern wall",
        "scatter of survey drones over the ice ledges",
        "wall of blue glacial ice",
    ),
    "hollowed geode cavern": (
        "wall of giant violet crystals", "scatter of survey drones among the crystal ledges",
        "field of shattered crystal columns", "scatter of survey beacons across the cavern wall",
    ),
    "deep ocean trench of a water world": (
        "field of mineral vent chimneys", "drifting veil of luminous ribbon-drifters",
        "fossil shell of something enormous", "trench wall dropping away into the dark",
    ),
    "subglacial ocean of an ice moon": (
        "sheet of dark ice far overhead", "field of mineral vent chimneys",
        "drifting veil of luminous ribbon-drifters",
        "scatter of survey beacons across the ice wall",
    ),
    "hydrothermal vent field of a water world": (
        "field of mineral vent chimneys", "column of rising vent bubbles",
        "fossil shell of something enormous", "drifting veil of luminous ribbon-drifters",
    ),
    "domed colony concourse": (
        "row of pressurised habitat blocks", "curve of the dome lattice overhead",
        "row of pressurised colony airlocks", "line of parked cargo hover-haulers",
    ),
    "frontier spaceport landing pad": (
        "row of squat fuel tanks", "stack of cargo containers", "tall antenna mast with a beacon",
        "cluster of low prefab cargo sheds",
    ),
    "deep space": (
        "scatter of dead hulls",
        "field of slow-tumbling debris",
        "distant station with a row of lights",
        "swarm of escort drones at a safe distance",
        "split hull of a vast wrecked starship",
        "scatter of navigation beacons",
        "distant formation holding station",
        "curtain of dust across the stars",
        "distant wrecked starship turning end over end",
        "faint smear of a distant galaxy",
    ),
    "orbit": (
        "distant orbital refinery",
        "half-built orbital ring segment",
        "scatter of landers holding near a docking arm",
        "drifting cloud of hull fragments",
        "row of docking lights along a station arm",
        "curve of navigation lights",
        "distant planet's terminator",
        "distant shipyard hub",
        "column of cargo starships moving out",
        "scatter of tumbling empty fuel tanks",
    ),
    "cloud layer": (
        "bank of cloud stacked to the horizon",
        "lightning front below",
        "spire of a distant cloud city",
        "line of drifting survey aerostats",
        "drift of luminous aerial filter-organisms",
        "distant platform on the horizon",
        "towering wall of storm cloud",
        "cloud of drifting spores",
    ),
    "planetary surface": (
        "row of pressurised habitat domes",
        "wreck of something larger",
        "pressurised skybridge between habitat domes",
        "landing pad walled in blast shields",
        "low ridge of broken rock",
        "column of dust on the horizon",
        "circle of landing beacons around a pad",
        "line of distant ore crawlers on the horizon",
        "terraforming processor tower on the horizon",
        "frame of a fallen structure",
        "stand of glass-bladed spires",
        "thicket of glassy spore-towers",
        "slope of lithophyte crusts",
        "swarm of drifting luminous spore-motes",
        "grove of bulbous tube-flora",
        "stand of tall luminous crystal spires",
        "grove of chitin-plated fan-spires",
        "field of light-drinking crystal fronds",
    ),
    "interior": (
        "bay door standing open on the dark",
        "row of suit lockers along one wall",
        "maintenance drone working at the far end",
        "service gantry above the deck",
        "stack of sealed cargo pods",
        "bank of status displays along the wall",
        "lattice of coolant conduits overhead",
        "ladder rising into the dark",
        "line of parked maintenance frames",
        "hatch standing open at the far end",
    ),
    # Round XXIX -- grown and growing places.
    "genetics laboratory": (
        "row of tall glass specimen tanks", "specimen suspended in a tank of green fluid",
        "robotic arm poised over a dissection table", "rack of sealed sample tubes",
    ),
    "living bioship corridor": (
        "membrane hatch puckered shut", "tangle of fleshy conduits overhead",
        "cluster of translucent spawn sacs", "pool of clear fluid on the deck",
    ),
    "terraced arboretum dome": (
        "stepped terrace of flowering plants", "waterfall tumbling over a terrace edge",
        "footbridge over an irrigation channel", "curving lattice of glass panes overhead",
    ),
    "floating gas-harvester platform": (
        "row of towering intake funnels", "bank of spherical gas tanks",
        "lattice docking arm jutting out over the clouds", "warning strobe mast at the platform corner",
    ),
    "frozen cirrus ice-crystal band": (
        "sheet of glittering ice crystals drifting past", "curtain of high-altitude rime cloud",
        "shearing ribbon of ice-crystal cloud", "far-off cloud wall streaked with frost",
    ),
    "methane rainstorm layer": (
        "vertical wall of dark storm cloud", "dark slanting curtain of methane rain",
        "shearing funnel of condensing vapour", "ragged lower fringe of swirling cloud",
    ),
    "high-altitude collector mooring deck": (
        "row of folded collector panels along the deck", "mast topped with a rotating docking beacon",
        "array of mooring clamps bolted to the outer rim", "curving wind-deflector wall at the deck edge",
    ),
    "hydroponic kelp-tank gallery": (
        "row of floor-to-ceiling glass kelp tanks", "bundle of thick coolant pipes overhead",
        "tray of pale seedling frames beside a tank", "damp service grate running down the centre",
    ),
    "orbital elevator counterweight shaft": (
        "sheer fluted shaft wall disappearing upward", "massive vertical guide rail running past",
        "bank of recessed emergency hatches", "clamped structural collar bracing the shaft wall",
    ),
    "sinkhole cenote of a karst world": (
        "thin waterfall pouring over the sinkhole rim", "curtain of hanging alien vines above dark water",
        "steep stepped sinkhole rim rising skyward", "pool of deep mineral water at the basin floor",
    ),
    "geothermal silica terraces": (
        "stepped rim of pale steaming silica pools", "tall geyser erupting in the distance",
        "venting fumarole spitting white steam", "shallow turquoise pool edged with salt deposits",
    ),
}


# ---------------------------------------------------------------------------
# Todo 5 -- kinds and subkinds
# ---------------------------------------------------------------------------
#
# ``kind`` is the control token: it scopes every other pool on the slot *and*
# every widget label. The nine below are deliberately broad and mutually
# exclusive, because a slot picks exactly one and every kind-scoped pool has to
# have something sensible to say for each.
#
# Two of them pair with an ``environment`` value of the same thing -- a vessel
# and "spacecraft interior", and a station and "space station interior". That
# pairing is the dual-role decision: the same concept can be the subject or
# the backdrop, so a scene can be about a ship, set inside one, or both. A
# world used to pair the same way with "barren alien wilderness"; it no longer
# does, because an entity is described but never *placed*, so a world in a
# ground-level scene was put on the sand (see docs/architecture.md).
#
# Subkinds are authored as **noun phrases**, not as the bare adjectives the plan
# sketched ("insectoid", "fungal", "energy-based"). "an energy-based" cannot head
# a clause and "a fungal" is not English; the renderer would have to bolt a kind
# noun onto every one of them, and "an energy-based creature or being" is not a
# sentence anybody wants. Authoring "energy being" and "fungal colony" keeps the
# flavour and lets a bare ``{subkind}`` template already read correctly.

KINDS: tuple[str, ...] = (
    "starship",
    "celestial body",
    "space station",
    "alien creature",
    "spacefarer",
    "robot or mech",
    "alien artifact",
    "surface vehicle",
    "wreck",
)

#: Which kinds a place can hold. The environment is drawn before every slot, so
#: ``kind`` scopes on it: a room cannot hold a starship, deep space cannot hold
#: a rover. The tight interiors are written out longhand rather than spread
#: from ``_TIGHT_INTERIORS`` so ``scripts/builtin_options.py``'s literal-only
#: evaluator can read the pool; a raw environment key beats its band.
KIND_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: KINDS,
    "deep space": ("starship", "space station", "wreck", "celestial body",
                    "alien artifact", "alien creature", "robot or mech"),
    # A world is no longer the subject while the camera is already at a world --
    # the "planet plopped on the ground" report. Worlds stay in deep space.
    "orbit": ("starship", "space station", "wreck",
              "alien artifact", "spacefarer", "robot or mech", "alien creature"),
    "cloud layer": ("starship", "space station", "wreck",
                    "alien creature", "robot or mech", "surface vehicle"),
    "planetary surface": ("starship", "alien creature", "spacefarer",
                          "robot or mech", "alien artifact", "surface vehicle", "wreck"),
    # A colony street is a place with ground, a roof overhead and no room for a
    # ship: it holds the same kinds as an interior, not the whole surface band.
    "domed colony concourse": ("spacefarer", "alien creature", "robot or mech",
                            "alien artifact", "surface vehicle", "wreck"),
    "megacity thoroughfare": ("spacefarer", "alien creature", "robot or mech",
                              "alien artifact", "surface vehicle", "wreck"),
    "megacity tower rooftop": ("spacefarer", "alien creature", "robot or mech", "alien artifact"),
    "crowded alien bazaar": ("spacefarer", "alien creature", "robot or mech", "alien artifact"),
    "prison colony yard": ("spacefarer", "alien creature", "robot or mech", "surface vehicle"),
    "dockside spacer cantina": ("spacefarer", "alien creature", "robot or mech", "alien artifact"),
    "megacity back alley": ("spacefarer", "alien creature", "robot or mech", "alien artifact"),
    # A tight interior holds people, creatures, machines and artifacts. A
    # vehicle or a wreck appears only where the place is built to hold one.
    "interior": ("spacefarer", "alien creature", "robot or mech", "alien artifact"),
    "spacecraft hangar deck": ("spacefarer", "alien creature", "robot or mech",
                               "alien artifact", "surface vehicle", "wreck"),
    "station docking ring interior": ("spacefarer", "alien creature", "robot or mech",
                                      "alien artifact", "surface vehicle", "wreck"),
    "cargo airlock": ("spacefarer", "alien creature", "robot or mech",
                      "alien artifact", "surface vehicle", "wreck"),
    "spacecraft bridge": ("spacefarer", "alien creature", "robot or mech", "alien artifact"),
    "spacecraft corridor": ("spacefarer", "alien creature", "robot or mech", "alien artifact"),
    "spacecraft engine room": ("spacefarer", "alien creature", "robot or mech", "alien artifact"),
    # A cockpit holds a pilot; an alien creature filled it wall to wall.
    "cockpit interior": ("spacefarer", "robot or mech", "alien artifact"),
    "airlock chamber": ("spacefarer", "alien creature", "robot or mech", "alien artifact"),
    "cryogenic stasis bay": ("spacefarer", "alien creature", "robot or mech", "alien artifact"),
    "hydroponics bay": ("spacefarer", "alien creature", "robot or mech", "alien artifact"),
    "genetics laboratory": ("spacefarer", "alien creature", "robot or mech", "alien artifact"),
    "living bioship corridor": ("spacefarer", "alien creature", "robot or mech", "alien artifact"),
    "terraced arboretum dome": ("spacefarer", "alien creature", "robot or mech", "alien artifact"),
    "hydroponic kelp-tank gallery": ("spacefarer", "alien creature", "robot or mech", "alien artifact"),
    "orbital elevator counterweight shaft": ("spacefarer", "alien creature", "robot or mech", "alien artifact"),
    "medical bay": ("spacefarer", "alien creature", "robot or mech", "alien artifact"),
    "observation cupola": ("spacefarer", "alien creature", "robot or mech", "alien artifact"),
    "alien hive resin chamber": ("spacefarer", "alien creature", "robot or mech", "alien artifact"),
    "reactor hall": ("spacefarer", "alien creature", "robot or mech", "alien artifact"),
    "subterranean moon base corridor": ("spacefarer", "alien creature", "robot or mech", "alien artifact"),
    "subsurface ice cavern": (
        "alien creature", "spacefarer", "robot or mech", "alien artifact", "surface vehicle", "wreck"
    ),
    "hollowed geode cavern": (
        "alien creature", "spacefarer", "robot or mech", "alien artifact", "surface vehicle", "wreck"
    ),
    "deep ocean trench of a water world": (
        "alien creature", "spacefarer", "robot or mech", "alien artifact", "surface vehicle", "wreck"
    ),
    "subglacial ocean of an ice moon": (
        "alien creature", "spacefarer", "robot or mech", "alien artifact", "surface vehicle", "wreck"
    ),
    "hydrothermal vent field of a water world": (
        "alien creature", "spacefarer", "robot or mech", "alien artifact", "surface vehicle", "wreck"
    ),
}

SUBKIND_POOLS: dict[str, tuple[str, ...]] = {
    "starship": (
        "scout ship", "heavy freighter", "warship", "bioship", "salvage hauler",
        "colony ship", "courier", "dreadnought", "strike carrier",
        "survey vessel", "ore hauler", "troop transport", "starliner",
        "interceptor", "generation ship", "hospital ship", "smuggler runner",
        "supply ship",
        "corvette", "survey cutter", "prison transport",
    ),
    "celestial body": (
        "rocky planet", "gas giant", "ice moon", "ringed world", "asteroid",
        "comet", "dwarf planet", "star", "neutron star", "black hole",
        "nebula cloud", "rogue planet", "volcanic moon", "ocean world",
        "binary star pair", "ring system",
        "ice giant", "lava world", "carbon planet", "shattered planet",
    ),
    "space station": (
        "ring station", "torus habitat", "orbital shipyard", "mining platform",
        "listening post", "trade hub", "defence platform",
        "space elevator anchor", "research outpost", "refuelling depot",
        "prison station", "void monastery", "terraforming tower",
        "arcology tower", "drydock cradle", "relay array",
        "refinery platform", "observation station", "salvage yard",
        "stellar collector array", "hollowed moon fortress",
        "seed-vault conservatory",
    ),
    "alien creature": (
        "insectoid", "arachnoid", "cephalopod", "avian analogue",
        "aquatic swimmer", "fungal colony", "crystalline growth",
        "energy being", "colonial swarm", "reptilian grazer",
        "gelatinous mass", "plant-form", "silicate browser",
        "parasitic brood", "marauder", "gaseous drifter", "burrowing worm-form",
        "void grazer", "lithovore", "hive caste", "spore-caste drone",
        "mimic form", "radial hunter", "filter-swarm", "symbiont pair",
        "sessile brooder", "vacuum drifter",
        "crystal grazer", "plasma drifter", "burrowing horror",
        "membrane-winged hunter", "cloud-grazing soarer", "abyssal hunter", "shell-backed reef grazer",
    ),
    "spacefarer": (
        "pilot", "engineer", "captain", "marine", "scientist", "medic",
        "smuggler", "colonist", "navigator", "salvager", "diplomat",
        "mercenary", "raider", "xenobiologist", "crew technician", "prospector",
        "void order priest",
        "quartermaster", "archaeologist", "cartographer", "cyborg operative",
        "amphibian admiral", "mandibled envoy", "reptilian bounty hunter",
        "grey-skinned archivist", "tusked mercenary", "tendril-faced navigator",
        "crested pilot", "four-armed quartermaster", "horned warlord",
        "translucent medic",
    ),
    "robot or mech": (
        "labour droid", "combat mech", "repair drone", "survey drone",
        "android", "exosuit walker", "mining loader", "cargo hauler unit",
        "security automaton", "medical automaton", "swarm drone",
        "sentry unit", "terraforming walker", "courier drone",
        "welding drone", "siege mech", "scout walker",
        "hound unit", "serpent unit", "scarab unit",
        "void combat mech", "hull-crawler robot", "salvage construction mech", "bartender robot",
    ),
    "alien artifact": (
        "monolith", "obelisk", "beacon", "data core", "containment vault",
        "alien engine", "relic sphere", "gate ring", "sarcophagus pod",
        "resonant lattice spire", "drifting cargo pod", "sealed reliquary",
        "power cell array", "navigation marker pylon",
        "memory shard", "gravity anchor", "sealed gateway",
        "celestial astrolabe", "prismatic crystal pylon",
    ),
    "surface vehicle": (
        "rover", "hovercraft", "crawler", "skimmer", "ground transport",
        "walker", "submersible", "bathyscaphe", "seabed crawler", "high-altitude glider", "tracked hauler",
        "hover bike", "landing shuttlecraft", "drop pod", "sand crawler", "ice cutter",
        "amphibious crawler", "cargo sled", "survey glider",
        "hover skiff", "maglev train", "racing pod",
        "ice-boring rig",
    ),
    "wreck": (
        "crashed hull", "burnt-out star cruiser", "drifting hulk",
        "stripped void freighter", "ghost starliner", "collapsed station spar",
        "shattered interceptor", "abandoned mining rig", "half-salvaged star carrier",
        "buried lander", "torn-open habitat module", "gutted engine section",
        "sunken submersible", "fossilised bioship",
        "beached hulk", "buried frigate",
    ),
}


#: Subkind groups -- the second control token. ``kind`` says which dropdown a
#: subject came from; a subkind group says what shape of thing it is, which is
#: what ``form``, ``material``, ``aperture`` and ``surface_detail`` actually
#: depend on. Authored as a dict literal so scripts/builtin_options.py's
#: literal-only evaluator can read it, same as _COUNT_BY_KIND.
SUBKIND_GROUPS: dict[str, tuple[str, ...]] = {
    # celestial body
    "solid world":   ("rocky planet", "ice moon", "ringed world", "dwarf planet",
                      "ocean world", "rogue planet", "volcanic moon",
                      "lava world", "carbon planet", "shattered planet"),
    "gas world":     ("gas giant", "ice giant"),
    "small body":    ("asteroid", "comet"),
    "star body":     ("star", "neutron star"),
    "singularity":   ("black hole",),
    "diffuse cloud": ("nebula cloud",),
    "binary system": ("binary star pair",),
    "disc system":   ("ring system",),

    # alien artifact
    "slab relic":     ("monolith", "obelisk"),
    "ring relic":     ("gate ring", "sealed gateway"),
    "vessel relic":   ("containment vault", "sarcophagus pod", "sealed reliquary",
                       "drifting cargo pod"),
    "core relic":     ("data core", "alien engine", "power cell array",
                       "memory shard", "gravity anchor", "celestial astrolabe"),
    "sphere relic":   ("relic sphere",),
    "antenna relic":  ("beacon", "navigation marker pylon", "resonant lattice spire",
                       "prismatic crystal pylon"),

    # alien creature -- the body-plan classes
    "tentacular":     ("cephalopod",),
    "segmented":      ("insectoid", "arachnoid", "parasitic brood"),
    "vermiform":      ("burrowing worm-form", "burrowing horror"),
    "winged":         ("avian analogue", "membrane-winged hunter", "cloud-grazing soarer"),
    "aquatic":        ("aquatic swimmer", "abyssal hunter", "shell-backed reef grazer"),
    "amorphous":      ("gelatinous mass", "colonial swarm"),
    "sessile growth": ("fungal colony", "crystalline growth", "plant-form"),
    "quadrupedal":    ("reptilian grazer", "silicate browser", "crystal grazer"),
    "upright hunter": ("marauder",),
    "diffuse being":  ("energy being", "gaseous drifter", "plasma drifter"),
    # alien creature -- the non-analogue body plans. The Earth clades above are
    # kept; these give the draw somewhere else to go.
    "void dweller":    ("void grazer", "vacuum drifter"),
    "radial form":     ("radial hunter",),
    "stone feeder":    ("lithovore",),
    "caste swarm":     ("hive caste", "spore-caste drone"),
    "mimic body":      ("mimic form",),
    "filter swarm":    ("filter-swarm",),
    "symbiotic body":  ("symbiont pair",),
    "brooding colony": ("sessile brooder",),

    # robot or mech
    "humanoid unit":  ("android", "exosuit walker", "medical automaton", "bartender robot"),
    "small drone":    ("swarm drone", "courier drone", "repair drone", "survey drone",
                       "welding drone"),
    "heavy chassis":  ("labour droid", "combat mech", "mining loader",
                       "cargo hauler unit", "terraforming walker", "siege mech",
                       "scout walker"),
    "static unit":    ("security automaton", "sentry unit"),
    "beast machine":  ("hound unit", "serpent unit", "scarab unit"),
    "void frame":     ("void combat mech", "hull-crawler robot", "salvage construction mech"),

    # wreck -- what the wreck used to be
    "hull wreck":     ("crashed hull", "burnt-out star cruiser", "drifting hulk",
                       "stripped void freighter", "ghost starliner", "shattered interceptor",
                       "half-salvaged star carrier", "buried lander", "fossilised bioship",
                       "beached hulk", "buried frigate"),
    "structure wreck":("collapsed station spar", "abandoned mining rig",
                       "torn-open habitat module"),
    "fragment wreck": ("gutted engine section", "sunken submersible"),

    # surface vehicle
    "wheeled/tracked":("rover", "crawler", "sand crawler", "tracked hauler",
                       "ground transport", "ice cutter", "amphibious crawler",
                       "ice-boring rig"),
    "hovering":       ("hovercraft", "skimmer", "hover bike", "cargo sled", "hover skiff", "racing pod"),
    "rail craft":     ("maglev train",),
    "flying":         ("high-altitude glider", "survey glider"),
    "lander":         ("landing shuttlecraft", "drop pod"),
    # Round XXVI: a hover skimmer no longer goes under the sea (#1318), so the deep
    # keeps three craft of its own.
    "underwater":     ("submersible", "bathyscaphe", "seabed crawler"),
    "legged":         ("walker",),

    # spacefarer
    "alien people":   ("amphibian admiral", "mandibled envoy", "reptilian bounty hunter",
                       "grey-skinned archivist", "tusked mercenary", "tendril-faced navigator",
                       "crested pilot", "four-armed quartermaster", "horned warlord",
                       "translucent medic"),
    "warship class": ("warship", "dreadnought", "strike carrier", "interceptor", "corvette",),
    "hauler class": ("heavy freighter", "salvage hauler", "ore hauler", "supply ship",),
    "passenger class": ("colony ship", "starliner", "generation ship", "troop transport", "hospital ship", "prison transport",),
    "survey class": ("scout ship", "survey vessel", "survey cutter",),
    "runner class": ("courier", "smuggler runner",),
    "megastructure": ("stellar collector array", "hollowed moon fortress",),
    "habitat station": ("ring station", "torus habitat", "arcology tower", "trade hub",
                        "void monastery", "seed-vault conservatory",),
    "industrial station": ("orbital shipyard", "mining platform", "refuelling depot", "drydock cradle", "refinery platform", "salvage yard",),
    "military station": ("listening post", "defence platform", "prison station", "relay array",),
    "science station": ("research outpost", "terraforming tower", "observation station",
                        "space elevator anchor",),
    "command crew": ("captain", "diplomat", "quartermaster",),
    "flight crew": ("pilot", "navigator", "engineer", "crew technician",),
    "soldier": ("marine", "mercenary", "raider", "cyborg operative",),
    "scholar": ("scientist", "xenobiologist", "archaeologist", "cartographer", "medic",),
    "frontier folk": ("smuggler", "colonist", "salvager", "prospector",),
}


# ---------------------------------------------------------------------------
# Todo 6 -- form and material
# ---------------------------------------------------------------------------
#
# ``form`` is the load-bearing field of the whole pack. Everything else --
# colour, count, weapon type -- decorates a shape; this *is* the shape. Two
# ships that differ only in hull colour are the same ship, so every value here
# is a **silhouette noun**: something you could pick out as a black cutout
# against a star field. Adjective-only values ("sleek", "angular") are what a
# weak pool looks like and are excluded on purpose.
#
# Every value is a noun phrase, including the body plans, because a creature's
# ``form`` clause is the *subject* of its sentence (see ``subject_leading_kinds``
# below): "a segmented worm body, chitinous ..." works; a bare adjective cannot
# head a sentence and would force the renderer to bolt a noun on afterwards.
#
# Every one of the nine kinds carries its own override -- no ``_default``
# fall-through for ``form``, because a fall-through here is exactly the weak-pool
# failure this todo exists to prevent.

# ---------------------------------------------------------------------------
# Variants -- the make or strain of a type (0.8.0)
# ---------------------------------------------------------------------------

#: A variant is a hidden draw that picks which of a type's own looks go together:
#: a junk-built combat mech wears mismatched salvaged plating, a corporate one
#: glossy enamelled panels. The looks it owns are authored into the type's pools
#: and named here; ``VALUE_VARIANTS`` says who owns what.
VARIANT_POOLS: dict[str, tuple[str, ...]] = {
    # A kind with no variants of its own has an empty key of its own, declared in
    # OMITTED_POOLS.
    "celestial body": (), "alien creature": (), "robot or mech": (),
    # Made things vary by who built or ran them, never by where they stand.
    "starship": ("naval-pattern", "free-trader", "luxury-class", "pirate-refitted",
                 "deep-recon", "quarantine-sealed", "monastic-order"),
    "bioship": ("hive-bred", "void-hardened", "brood-bearing"),
    "space station": ("corporate-owned", "military-held", "frontier-built", "pilgrim-built",
                      "quarantine-sealed", "scrap-welded", "survey-chartered"),
    "spacefarer": ("fleet-issue", "corporate-contracted", "frontier-born", "dockside"),
    "alien people": ("court-ranked", "clan-marked", "exiled"),
    "alien artifact": ("forerunner-made", "hive-grown", "star-forged", "tomb-built",
                       "crystalline-grown", "obsidian-carved", "brass-inlaid", "abyssal-sunk"),
    "celestial astrolabe": ("forerunner-made", "tomb-built", "star-forged"),
    "prismatic crystal pylon": ("forerunner-made", "tomb-built", "star-forged"),
    "ice-boring rig": ("colony-issue", "prospector-built", "expedition-fitted", "arctic-rigged"),
    "surface vehicle": ("colony-issue", "military-spec", "prospector-built", "expedition-fitted",
                        "arctic-rigged", "dune-rigged"),
    "wreck": ("war-lost", "pirate-looted", "reactor-blown", "colony-era", "quarantine-sealed"),
    "fossilised bioship": ("hive-bred", "void-hardened", "brood-bearing"),
    "heavy chassis": ("junk-built", "military-pattern", "corporate-liveried", "frontier-rigged",
                      "bastion-plated"),
    "humanoid unit": ("combat-model", "luxury-model", "salvaged", "prototype"),
    "bartender robot": ("chrome-plated", "secondhand", "casino-owned"),
    "racing pod": ("factory-team", "junkyard-built", "outlaw"),
    "small drone": ("racing-tuned", "militarised", "hobbyist-built"),
    "static unit": ("corporate-owned", "military-surplus", "prison-grade"),
    "beast machine": ("guard-pattern", "scout-pattern", "palace-built"),
    "void frame": ("fleet-pattern", "yard-built", "deserter-rigged"),
    "segmented": ("cave-dwelling", "dune-scoured", "jewelled", "spined"),
    "quadrupedal": ("canopy-grazing", "carapaced", "plains-dwelling"),
    "amorphous": ("acidic", "crystal-studded", "parasite-ridden"),
    "tentacular": ("deep-trench", "reef-dwelling", "venom-barbed"),
    "vermiform": ("acid-spitting", "segment-banded", "rock-boring"),
    "void dweller": ("light-feeding", "comet-feeding", "spore-bearing"),
    "caste swarm": ("queen-guard", "forager-caste", "nursery-caste"),
    "winged": ("crested", "carrion-feeding", "migratory"),
    "aquatic": ("deep-trench", "lure-bearing", "armoured"),
    "cloud-grazing soarer": ("crested", "migratory", "storm-riding"),
    "shell-backed reef grazer": ("deep-trench", "armoured", "shallow-water"),
    "fungal colony": ("spore-heavy", "rot-feeding", "parasitic"),
    "crystalline growth": ("smoke-cored", "fracture-healed", "metal-veined"),
    "plant-form": ("carnivorous", "thorned", "bloom-crowned"),
    "upright hunter": ("pack-hunting", "ambush-stalking", "venomous"),
    "stone feeder": ("ore-eating", "gem-gorged", "salt-licking"),
    "mimic body": ("flower-mimicking", "glass-skinned", "eye-spotted"),
    "radial form": ("spined", "stinging", "glass-boned"),
    "filter swarm": ("plankton-gorged", "silt-caked", "stinging"),
    "symbiotic body": ("fungus-bonded", "crystal-bonded", "parasite-bound"),
    "brooding colony": ("hatching", "spore-seeded", "resin-sealed"),
}
_VARIANT_MATERIAL: dict[str, tuple[str, ...]] = {
    "heavy chassis": (
        "mismatched salvaged plating", "stencilled matte armour plate", "glossy enamelled body panels",
        "plating mended with welded sheet", "layered slab armour with spaced plates",
    ),
    "humanoid unit": (
        "heavy armoured battle plating", "pearlescent synthetic skin panels", "mismatched scavenged parts",
        "half-finished test-unit casing",
    ),
    "bartender robot": ("mirror-polished chrome casing", "dented tarnished casing", "lacquered casing edged in filigree"),
    "racing pod": ("lacquered racing enamel", "hammered scrap-metal cowling", "smooth ceramic cowling"),
    "small drone": ("lightweight carbon speed shell", "armoured gun-drone casing", "hand-printed polymer shell"),
    "beast machine": ("overlapping armoured neck and flank plates", "matte sound-deadened composite skin",
                      "filigreed ceremonial brass casing"),
    "void frame": ("scorched ablative armour plate", "bare primer-grade plating", "crudely bolted hull scrap"),
    # Round XIV still holds: an alien skin, never an Earth one.
    "segmented": (
        "pale translucent glass-shell", "sand-polished silicate plating", "faceted gemstone shell",
        "shell bristling with crystal spines",
    ),
    "amorphous": (
        "corrosive weeping membrane", "gel speckled with mineral crystals", "membrane teeming with tiny parasites",
    ),
    "tentacular": ("pale pressure-hardened flesh", "mottled weed-camouflaged flesh", "barb-studded flesh"),
    "quadrupedal": ("thin bark-textured hide", "heavy overlapping shell plates", "sleek short-bristled hide"),
    "starship": (
        "stencilled slab-sided armour plate", "dented cargo-grade hull plate",
        "lacquered liner-grade enamel", "bolted-on scavenged armour plating",
        "matte sensor-baffled alloy plating", "hazard-banded sealed alloy hull plate",
        "hull plate engraved with prayer lines",
    ),
    "bioship": ("honeycombed hive resin", "vacuum-glazed carapace", "membrane studded with brood sacs"),
    "space station": (
        "uniform prefabricated hull panel", "blast-shielded armour cladding",
        "riveted scrap-iron sheeting", "hand-cut regolith blockwork",
        "hazard-banded sealed bulkhead cladding",
        "mismatched welded donor hull plate", "white thermal foil composite cladding",
    ),
    # Open garments: each needs air, like the flight suits it sits beside.
    "spacefarer": (
        "pressed regulation jumpsuit", "tailored company coverall", "hide-lined work coat",
        "oil-stained work coverall",
    ),
    "alien people": ("jewelled court mantle", "ritually scarred hide harness", "threadbare travel cloak"),
    "alien artifact": (
        "seamless jointless alloy", "grown resin-and-chitin weave", "neutron-dense metal",
        "funerary basalt", "grown facet-cut crystal matrix", "carved black volcanic obsidian",
        "smooth alloy inlaid with brass lines", "silt-crusted sea-worn alloy",
    ),
    "celestial astrolabe": ("seamless star-engraved alloy", "tarnished funerary bronze",
                            "meteoric metal etched with constellations"),
    "prismatic crystal pylon": ("flawless glassy crystal", "smoke-veined funerary crystal",
                                "crystal flecked with luminous sparks"),
    "ice-boring rig": ("standard-pattern utility shell", "home-welded scrap plating",
                       "insulated foam-cored panelling", "insulated cold-weather composite cladding"),
    "surface vehicle": (
        "standard-pattern utility shell", "blast-hardened armour plate", "home-welded scrap plating",
        "insulated foam-cored panelling",
        "insulated cold-weather composite cladding", "dust-sealed ceramic composite cladding",
    ),
    "wreck": (
        "blast-holed armour plate", "torch-cut hull plate", "radiation-blistered plating",
        "primitive riveted alloy", "hazard-banded breached alloy plate",
    ),
    "fossilised bioship": ("honeycombed fossil resin", "glassy petrified carapace", "fossil membrane pocked with brood cavities"),
    "static unit": ("smooth-moulded corporate casing", "chipped surplus armour casing", "riot-dented security casing"),
    "vermiform": ("acid-scarred membrane", "ridged annular skin", "grit-armoured hide"),
    "void dweller": ("mirror-thin foil skin", "frost-crusted film", "spore-dusted film"),
    "caste swarm": ("thick lacquered war-chitin", "dust-dulled chitin", "soft unhardened chitin"),
    "winged": ("plumed filament coat", "bare scabbed hide", "wind-polished scale"),
    "aquatic": ("pressure-thickened hide", "lure-spotted hide", "plated scute armour"),
    "cloud-grazing soarer": ("plumed filament coat", "wind-polished scale", "slick wind-scoured hide"),
    "shell-backed reef grazer": ("pressure-thickened hide", "plated scute armour", "algae-streaked hide"),
    "fungal colony": ("spore-caked tissue", "slick decaying tissue", "vein-threaded tissue"),
    "crystalline growth": ("smoke-cored silicate", "seam-healed silicate shell", "metal-veined silicate"),
    "plant-form": ("sticky glandular bark-skin", "thorn-studded bark-skin", "petal-sheathed skin"),
    "upright hunter": ("quill-backed hide", "mottled ambush hide", "venom-slick scales"),
    "stone feeder": ("ore-flecked mineral hide", "gem-studded hide", "salt-crusted mineral hide"),
    "mimic body": ("petal-patterned film", "clear glassy resin", "eye-spotted scale"),
    "radial form": ("spine-fringed shell", "nettle-celled lace", "glassy calcified lace"),
    "filter swarm": ("swollen cloudy flesh", "silt-dulled membrane", "nettle-celled membrane"),
    "symbiotic body": ("fungus-laced flesh", "crystal-grown resin", "parasite-veined flesh"),
    "brooding colony": ("split brittle carapace", "spore-pitted silicate", "resin-glazed carapace"),
}
_VARIANT_FORM: dict[str, tuple[str, ...]] = {}
#: ``{field: {value: variants that own it}}``, read off the tables above in order.
VALUE_VARIANTS: dict[str, dict[str, frozenset[str]]] = {
    field: {
        value: frozenset({variant})
        for key, values in table.items()
        for variant, value in zip(VARIANT_POOLS[key], values)
    }
    for field, table in (("material", _VARIANT_MATERIAL), ("form", _VARIANT_FORM))
}


FORM_POOLS: dict[str, tuple[str, ...]] = {
    "starship": (
        "needle hull", "broad disc hull", "torus-braced hull", "asymmetric spar frame",
        "arrowhead hull", "tall tiered spire hull", "modular boxy cargo hull",
        "segmented carapace hull", "twin-hulled frame", "disc-and-boom hull",
        "wedge hull", "delta-wing hull", "cylindrical pressure hull",
        "spindle hull", "forked twin-prow hull", "crescent hull",
        "flat wide-winged hull", "lattice truss frame", "sphere-and-spar hull",
        "T-shaped prow hull", "stacked-deck tower hull", "broad blunt-nosed hull",
        "dart hull", "crescent-wing hull", "layered terrace hull",
        "three-pod gravlift hull", "vertical spire lander hull",
        "armoured teardrop hull", "hexagonal gravlift hull", "twin-pylon thruster hull",
    ),
    "celestial body": (
        "oblate sphere", "cratered sphere", "banded sphere", "belted sphere",
        "irregular lumpy mass", "elongated ovoid",
        "shattered fragment cluster", "twin-lobed asteroid",
        "disc of dust and rock", "spiral coil of gas",
        "expanding gas shell", "jagged shard",
        "ridged ellipsoid", "fractured shell", "banded disc",
        "rift-scarred sphere", "storm-streaked sphere", "roiling plasma sphere",
        "flare-wreathed sphere", "accretion disc around a dark core",
        "warped ring of infalling gas", "towering pillar of dust and gas",
        "plasma-bridged double star", "broad sheet of banded rings",
        "tilted ring disc parted by a dark gap", "narrow clumped ring set",
    ),
    # The subkind names the shape: a "torus habitat" was a cross-braced cruciform (#1253).
    "torus habitat": ("torus", "spoke-and-hub wheel", "trussed wheel", "stacked torus spindle"),
    "ring station": ("torus", "spoke-and-hub wheel", "trussed wheel", "stacked torus spindle"),
    "seed-vault conservatory": ("cluster of glass garden domes on a central spine",
                                "long ribbed greenhouse cylinder with end caps",
                                "pair of glass garden spheres joined by a truss",
                                "ring of glass garden domes around a hub",
                                ),
    "stellar collector array": ("vast swarm of hexagonal mirrors", "curved lattice of collector panels",
                                "open shell of overlapping mirrors", "fan of linked solar sails"),
    # Clad in plating it was drawn as a metal ball: the fortress is bare rock with a city inside.
    "hollowed moon fortress": ("grey cratered moon with one vast round hangar mouth in its face",
                               "cracked grey moon with a city of lights visible inside",
                               "grey cratered moon banded with deep trenches full of tiny lights",
                               "grey cratered moon studded with clusters of tiny gun towers",
                               "split grey moon with its two halves joined by a blazing core",
                               "pitted dark moon with rows of tiny windows ringing every crater"),
    # A "power cell array" was drawn as a stone macaron (#1252): its shape says what it is.
    "power cell array": ("rack of luminous energy cells", "stacked column of luminous energy cells") + ("ring of luminous energy cells", "lattice of luminous energy cells",),
    "space station": (
        "torus", "spindle", "cluster of docked modules", "hollowed asteroid",
        "stacked disc tiers", "cross-braced cruciform", "geodesic sphere",
        "paired modules on a long truss boom", "radial truss framework",
        "cylinder with radiator fins", "long spindle with a domed cap",
        "spoke-and-hub wheel", "tapered module cluster", "pair of long habitat cylinders on a central spine",
        "trussed wheel", "stacked torus spindle", "spindle with outriggers",
    ),
    "alien creature": (
        "hexapodal frame", "serpentine coil", "star-shaped radial body",
        "towering column of crackling plasma", "drifting veil of luminous gas",
        "spiralling ribbon of charged vapour", "elongated bipedal torso", "arachnoid body",
        "sprawling colonial body", "quivering gel body", "low-slung quadrupedal body", "tentacled bell-body",
        "segmented worm body", "hollow-boned winged frame",
        "branching crystalline lattice", "flattened ray-body",
        "coiled spiral shell", "four-armed bilateral body", "tripodal frame",
        "stalked polyp column", "broad-backed grazer frame",
        "flat frilled disc body", "tall ridged segmented body",
        "long finned ribbon body", "inverted funnel body",
        "tessellated plate column", "nested shell cluster",
        "broad flat winged body", "vast translucent drifting membrane",
        "crystalline spoke cluster", "curled armour-plated body",
        "translucent jellyfish-like body", "long translucent streamer body",
        "plated serpent body", "feathered raptor frame", "segmented burrower body",
        "fused twin-bodied frame", "fan-gilled drifting body",
    ),
    "spacefarer": (
        "tall and lean frame", "broad heavyset frame", "compact wiry frame",
        "armoured bulk", "long-limbed frame", "stooped frame",
        "squat powerful frame", "slight narrow frame",
        "augmented frame with one heavy limb", "hard-suited silhouette",
        "barrel-chested frame", "rangy loose-jointed frame",
        "compact athletic frame", "tall angular frame", "heavy-set armoured frame",
    ),
    # D15: humanoid alien people -- a person whose body says it is not from here.
    "alien people": (
        "tall gaunt bipedal frame", "hunched broad-shouldered frame",
        "slender long-necked frame", "stocky scaled frame",
        "lanky four-armed frame", "heavy horned frame", "narrow crested frame",
    ),
    "robot or mech": (
        "bipedal walker chassis", "quadrupedal walker chassis",
        "tracked chassis", "spherical drone body", "insectile six-legged chassis",
        "humanoid android frame", "twin-armed hauler frame",
        "serpentine segmented chassis", "hovering disc chassis",
        "tripod strider chassis", "boxy utility chassis",
        "eight-legged crawler chassis",
        "wheeled drone body", "multi-legged strider chassis", "armoured humanoid frame",
    ),
    "alien artifact": (
        "monolithic slab", "tapering obelisk", "faceted polyhedron",
        "smooth torus", "nested concentric shells", "radial finned orb",
        "spiral helix column", "smooth ovoid", "fluted spindle",
        "branching antenna lattice", "stacked disc column", "hollow open hoop",
        "faceted shard", "sheared polyhedral shard", "spiralling column",
        "folded geometric ribbon", "looped torque ring", "woven lattice orb",
        "shattered obelisk fragment", "harmonic resonator array",
        "fluted spindle", "split ovoid shell", "twisted triangular prism",
        "hollow tetrahedral frame", "seamed orb", "helical double spire",
        "floating circle of shards",
    ),
    "surface vehicle": (
        "boxy tracked hull", "six-wheeled rover chassis", "low skimmer hull",
        "bulbous pressurised cabin", "articulated two-section body",
        "walker leg frame", "teardrop hover hull", "articulated cargo crawler chassis",
        "blunt gravlift wedge", "cylindrical submersible hull",
        "open-frame six-wheeled rover chassis", "articulated segmented crawler",
        "twin-hull hauler frame", "low wedge chassis", "six-legged walker frame",
        "blunt re-entry capsule", "squat lander with splayed legs", "flat underslung gravlift hull",
    ),
    "wreck": (
        "hull snapped in two behind its engine pods", "collapsed girder frame", "half-buried hull with its cockpit canopy still intact",
        "split-open pressure hull", "flattened impact hull", "exposed girder frame",
        "torn disc-shaped hull section", "crumpled forward hull section", "sheared drive-core housing",
        "peeled-back plating shell", "stripped girder frame",
        "burst pressure sphere",
        "torn truss section", "bent frame lattice", "scattered plate cluster",
        "torn-open hull section", "broken length of twisted girders",
    ),
    # Group keys -- a subkind's shape class, added alongside the kind keys so a
    # subkind set to None still falls through to its kind.
    "solid world":   ("oblate sphere", "cratered sphere", "ridged ellipsoid", "rift-scarred sphere"),
    "shattered planet": ("broken globe with its molten core laid bare", "half globe trailing continent-sized fragments",
                         "split globe held apart by a molten core", "globe with one whole hemisphere blown away"),
    "gas world":     ("banded sphere", "belted sphere", "storm-streaked sphere") + ("ringed banded sphere", "vortex-scarred sphere",),
    "small body":    ("irregular lumpy mass", "elongated ovoid", "jagged shard",
                      "twin-lobed rubble pile", "cratered sphere", "shattered fragment cluster",
                      "twin-lobed asteroid", "fractured shell"),
    "star body":     ("roiling plasma sphere", "flare-wreathed sphere") + ("sunspot-mottled sphere", "swollen pulsing sphere",),
    "singularity":   ("accretion disc around a dark core", "warped ring of infalling gas") + ("dark core with twin polar plumes", "flattened spiral of infalling gas",),
    "diffuse cloud": ("spiral coil of gas", "expanding gas shell", "towering pillar of dust and gas") + ("ragged sprawl of dust and gas",),
    "binary system": ("close-orbiting star core", "plasma-bridged double star") + ("double star touching at its edges", "giant star shedding gas onto a small companion",),
    "disc system":   ("broad sheet of banded rings", "tilted ring disc parted by a dark gap",
                      "narrow clumped ring set", "disc of dust and rock", "banded disc"),

    "slab relic":    ("monolithic slab", "tapering obelisk", "fluted spindle",
                      "shattered obelisk fragment"),
    "ring relic":    ("smooth torus", "hollow open hoop", "floating circle of shards",
                      "looped torque ring"),
    "vessel relic":  ("smooth ovoid", "split ovoid shell", "radial finned orb",
                      "nested concentric shells", "monolithic slab"),
    "celestial astrolabe": ("globe caged inside nested engraved hoops", "tilted cluster of interlocking orbit rings",
                            "engraved star-map disc ringed with pivoting arcs",
                            "towering stack of concentric hoops around a small sphere"),
    "prismatic crystal pylon": ("tall six-sided crystal spire", "leaning cluster of fused crystal columns",
                                "twisted crystal column with a split tip", "broad-based faceted crystal needle"),
    "core relic":    ("faceted polyhedron", "hollow tetrahedral frame",
                      "nested concentric shells", "stacked disc column", "spiral helix column",
                      "faceted shard", "sheared polyhedral shard", "twisted triangular prism"),
    "sphere relic":  ("smooth ovoid", "nested concentric shells", "seamed orb",
                      "woven lattice orb"),
    "antenna relic": ("branching antenna lattice", "spiral helix column", "stacked disc column",
                      "helical double spire",
                      "tapering obelisk", "smooth ovoid", "folded geometric ribbon",
                      "harmonic resonator array", "spiralling column"),

    # alien creature -- the body-plan classes
    "tentacular":     ("tentacled bell-body", "star-shaped radial body",
                       "long-mantled tentacled body", "many-armed crawling body"),
    "segmented":      ("hexapodal frame", "arachnoid body", "long many-segmented frame",
                       "squat dome-backed frame", "tall stilt-legged frame"),
    "vermiform":      ("serpentine coil", "segmented worm body", "plated serpent body",
                       "segmented burrower body"),
    "winged":         ("hollow-boned winged frame", "long-tailed gliding frame",
                       "broad-winged soaring frame", "four-winged darting frame"),
    "aquatic":        ("flattened ray-body", "coiled spiral shell") + ("streamlined fin-tailed body", "broad-paddled swimming body"),
    "cloud-grazing soarer": ("vast ray-winged gliding frame", "long-tailed gliding frame",
                             "broad-winged soaring frame", "hollow-boned winged frame"),
    "shell-backed reef grazer": ("domed shell over paddling flippers", "coiled spiral shell",
                                 "broad ridged shell with a blunt snout", "flat shell with a long neck"),
    "amorphous":      ("quivering gel body", "sprawling colonial body", "towering pillar of gel",
                       "low spreading slime sheet"),
    "sessile growth": ("branching crystalline lattice", "stalked polyp column"),
    # A crystal lattice that was also a fungal colony wearing bark and scales.
    "fungal colony":  ("stalked polyp column", "cluster of domed fungal caps") + ("tiered bracket-shelf body", "puffball mound"),
    "crystalline growth": ("branching crystalline lattice", "tessellated plate column") + ("jagged crystal spire cluster", "faceted crystal mound"),
    "plant-form":     ("fan of fleshy fronds on a stalk", "stalked polyp column") + ("bulbous pitcher-like trap", "climbing vine-like tangle"),
    "quadrupedal":    ("low-slung quadrupedal body", "broad-backed grazer frame",
                       "long-necked browsing body", "squat armour-plated body", "lean long-legged running body"),
    "upright hunter": ("elongated bipedal torso", "four-armed bilateral body", "tripodal frame",
                       "feathered raptor frame"),
    # One "amorphous mass" drew a formless blob (#1259).
    "diffuse being":  ("towering column of crackling plasma", "drifting veil of luminous gas",
                       "spiralling ribbon of charged vapour") + ("crackling sphere of plasma",),
    "void dweller":    ("vast translucent drifting membrane", "long finned ribbon body",
                        "translucent jellyfish-like body", "long translucent streamer body"),
    "radial form":     ("flat frilled disc body", "inverted funnel body",
                        "curled armour-plated body") + ("five-rayed creeping body",),
    # A rock-eater walks to its rock: a rooted column with legs lashed out (#684).
    "stone feeder":    ("hunched boulder-backed body", "squat plated rock-crusher body") + ("low slab-shouldered body", "broad-footed grinding body"),
    "caste swarm":     ("tall ridged segmented body", "broad flat winged body",
                        "squat heavy-jawed armoured body", "small many-legged scuttling body"),
    "mimic body":      ("broad flat winged body", "nested shell cluster") + ("lumpy stone-like body", "flat leaf-like body"),
    "filter swarm":    ("inverted funnel body", "fan-gilled drifting body") + ("trailing veil-like body", "sieve-mouthed sac body"),
    "symbiotic body":  ("crystalline spoke cluster", "fused twin-bodied frame") + ("rider-and-host body", "shell-housed paired body"),
    "brooding colony": ("nested shell cluster", "flat frilled disc body") + ("cyst-heaped mound", "domed brood chamber"),

    # robot or mech
    "humanoid unit":  ("humanoid android frame", "bipedal walker chassis",
                       "armoured humanoid frame", "slender humanoid frame",
                       "heavyset humanoid frame"),
    "small drone":    ("spherical drone body", "hovering disc chassis", "quad-rotor drone body",
                       "teardrop drone body", "hoop-framed drone body"),
    "heavy chassis":  ("quadrupedal walker chassis", "tracked chassis",
                       "twin-armed hauler frame", "tripod strider chassis",
                       "eight-legged crawler chassis", "boxy utility chassis",
                       "insectile six-legged chassis", "serpentine segmented chassis",
                       "multi-legged strider chassis"),
    "static unit":    ("boxy utility chassis", "tracked chassis", "wheeled drone body") + ("squat pillar chassis",),
    "bartender robot": ("slender humanoid frame", "heavyset humanoid frame", "dome-headed humanoid frame with four slender arms",
                       "round-bodied humanoid frame with long jointed arms"),
    "hound unit":     ("lean long-snouted hound body on four jointed legs", "broad-chested long-snouted hound body",
                       "long-legged coursing hound body", "low prowling hound body"),
    "serpent unit":   ("serpentine segmented chassis", "coiling many-jointed chassis",
                       "cobra-necked segmented chassis", "ribbed tubular chassis"),
    "scarab unit":    ("domed six-legged chassis", "insectile six-legged chassis",
                       "split-cased six-legged chassis", "horned six-legged chassis"),
    "void frame":     ("broad-shouldered zero-gravity frame", "four-armed zero-gravity frame",
                       "long-limbed spaceborne frame", "splay-clawed clamping chassis",
                       "squat many-armed spaceborne frame"),
    # A humanoid "frame" was drawn standing on nothing: one flies, the other clamps.
    "void combat mech": ("broad-shouldered war frame with booster engines for legs",
                         "four-armed war frame with a bank of thrusters on its back",
                         "lean war frame with swept thruster wings",
                         "hunched war frame slung between two booster pods"),
    "hull-crawler robot": ("flat eight-limbed clamping chassis", "low many-limbed hull-gripping chassis",
                           "insectile magnetic-footed chassis", "segmented hull-hugging chassis"),

    # wreck -- what the wreck used to be
    "hull wreck":     ("hull snapped in two behind its engine pods", "split-open pressure hull", "flattened impact hull",
                       "torn disc-shaped hull section", "crumpled forward hull section",
                       "peeled-back plating shell", "half-buried hull with its cockpit canopy still intact"),
    "structure wreck":("collapsed girder frame", "exposed girder frame", "stripped girder frame",
                       "burst pressure sphere", "bent frame lattice", "torn truss section"),
    "fragment wreck": ("sheared drive-core housing", "scattered plate cluster") + ("torn-open hull section", "broken length of twisted girders",),

    # surface vehicle
    "ice-boring rig": ("tracked hull behind a huge spiral drill head", "tracked hull under a tall drilling mast",
                       "long armoured crawler with a toothed boring head",
                       "low crawler carrying a huge toothed cutting wheel"),
    "wheeled/tracked":("boxy tracked hull", "six-wheeled rover chassis",
                       "articulated cargo crawler chassis", "open-frame six-wheeled rover chassis",
                       "articulated segmented crawler", "articulated two-section body",
                       "low wedge chassis", "twin-hull hauler frame"),
    # Round XVI: only two of these read as unambiguously futuristic (skimmer,
    # gravlift/re-entry forms), so the ground-vehicle silhouette leaned
    # present-day. Three more repulsor forms added here and to "flying" --
    # not to "wheeled/tracked", since a tracked vehicle is not itself an
    # anachronism, only the automotive *parts* elsewhere in the pool were.
    "hovering":       ("low skimmer hull", "teardrop hover hull", "twin-pod repulsor hull",
                       "articulated repulsor-skirt hull", "plated hover-pallet chassis"),
    "racing pod":     ("small open cockpit slung behind two huge engines", "needle-nosed hull slung between two engine cylinders",
                       "bubble-canopied cockpit hung between two long engines", "flat wedge hull with engines on long outrigger arms"),
    "hover skiff":    ("low skimmer hull", "flat open hull with a raised nose", "long narrow open hull",
                       "broad open hull with side rails"),
    "rail craft":     ("long segmented streamlined hull", "bullet-nosed string of carriages",
                       "double-decked string of carriages", "wedge-nosed armoured locomotive hull"),
    "flying":         ("blunt gravlift wedge", "flat underslung gravlift hull",
                       "faceted anti-grav wedge") + ("swept delta hull", "long narrow-spanned hull",),
    "lander":         ("blunt re-entry capsule", "squat lander with splayed legs",
                       "bulbous pressurised cabin") + ("wide-footed lander on four struts",),
    "underwater":     ("cylindrical submersible hull", "bulbous observation sphere under a float hull",
                       "low six-legged seabed crawler hull") + ("teardrop-shaped submersible hull",),
    "legged":         ("walker leg frame", "six-legged walker frame") + ("four-legged walker frame", "long-legged stilt walker frame",),
}


# ``material`` is what that silhouette is made of, at arm's length: substance
# and finish, both subject-intrinsic. ``_default`` is the industrial baseline a
# kind with nothing distinctive to say falls through to; every kind whose
# substance genuinely differs from fabricated hull plate overrides it. All nine
# override it today, so the fall-through exists for a *future* kind rather than
# for a current gap -- it is the documented safety net, not a shortcut.

_MATERIAL_DEFAULT = (
    "titanium alloy", "carbon composite", "ceramic ablative shell",
    "brushed aluminium", "rolled alloy plate", "polymer panelling",
    "sintered regolith", "cast iron-nickel", "woven fibre laminate",
    "anodised alloy",
)

_MAT_MACHINE = (
    "brushed alloy plate", "matte polymer shell",
    "ceramic armour plate",
    "chrome-finished casing", "carbon fibre shell", "welded scrap plate",
    "anodised alloy panel", "gasket-sealed alloy plating",
    "segmented alloy plating", "armoured ceramic plating", "composite armour shell",
)

MATERIAL_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: _MATERIAL_DEFAULT,
    "starship": (
        "titanium alloy", "carbon composite", "bioorganic hull plate",
        "ceramic ablative shell", "layered ablative tile",
        "cold-forged alloy plate", "polished chrome plate",
        "matte polymer panelling", "obsidian-black composite",
        "gold foil thermal blanket", "woven ceramic laminate",
        "salvaged mismatched plate", "crystalline lattice hull",
        "ferro-ceramic sheathed plate",
        "ceramic-matrix composite", "reactive armour plate", "matte carbon-composite skin",
    ) + _VARIANT_MATERIAL["starship"],
    "celestial body": (
        "basalt crust", "iron-nickel rock", "water ice", "methane ice",
        "silicate regolith", "hydrogen and helium cloud",
        "sulphur-crusted rock", "carbonaceous chondrite", "molten rock",
        "ammonia ice", "dust and gravel", "fused glass slag",
        "ice-and-dust mantle", "iron sulphide crust", "crystal-veined rock",
    ),
    "space station": (
        "rolled alloy plate", "ferro-ceramic hull panel", "sintered regolith shell",
        "carbon composite truss", "aluminium honeycomb panel",
        "glazed alloy hull panel", "salvaged hull plate",
        "cast basalt armour tile", "ceramic radiator plate", "woven carbon lattice",
        "modular truss panel", "printed regolith panel", "layered ceramic shell",
    ) + _VARIANT_MATERIAL["space station"],
    "alien creature": (
        "chitinous carapace", "translucent flesh", "crystalline lattice",
        "mineral hide", "leathery hide", "plated bone", "waxy cuticle",
        "fibrous bark-skin", "gelatinous membrane",
        "scaled hide", "silicate shell", "resinous secretion",
        "fungal tissue",
        "photonic scale", "ferrofluid skin", "calcified lace",
        "spun silicate floss", "self-annealing resin", "iridescent film",
        "keratinous plate", "gel-sheathed membrane", "silicate fibre mat",
        "crystallised shell",
    ),
    "spacefarer": (
        "canvas-weave vac suit", "woven thermal-weave suit", "mail-weave undersuit",
        "armour-composite hardsuit", "cracked polymer flight suit",
        "reinforced flight suit", "quilted insulation suit", "ceramic hardsuit",
        "polymer soft-suit", "much-repaired vac suit",
        "thermal-lined pressure suit", "impact-gel armour suit", "woven meta-aramid suit",
    ) + _VARIANT_MATERIAL["spacefarer"],
    # D15: a soft-suit keeps a bubble helmet, so an alien face stays visible.
    "alien people": (
        "polymer soft-suit", "woven thermal-weave suit", "mail-weave undersuit",
        "reinforced flight suit", "woven meta-aramid suit", "high-collared ceremonial command tunic",
        "layered envoy robes", "scaled flight harness",
    ) + _VARIANT_MATERIAL["alien people"],
    "robot or mech": _MAT_MACHINE,
    "heavy chassis": _MAT_MACHINE + _VARIANT_MATERIAL["heavy chassis"],
    "humanoid unit": _MAT_MACHINE + _VARIANT_MATERIAL["humanoid unit"],
    "bartender robot": ("brushed alloy plate", "matte polymer shell", "chrome-finished casing") + _VARIANT_MATERIAL["bartender robot"],
    "racing pod": ("sealed alloy shell", "anodised alloy shell", "ceramic underbelly plate") + _VARIANT_MATERIAL["racing pod"],
    "small drone": _MAT_MACHINE + _VARIANT_MATERIAL["small drone"],
    "static unit": _MAT_MACHINE + _VARIANT_MATERIAL["static unit"],
    "beast machine": _MAT_MACHINE + _VARIANT_MATERIAL["beast machine"],
    "void frame": _MAT_MACHINE + _VARIANT_MATERIAL["void frame"],
    "alien artifact": (
        "black stone", "unknown dense alloy", "faceted crystal", "fused glass",
        "polished obsidian", "corroded bronze", "self-repairing ceramic",
        "gold-veined stone", "resin-cast composite", "meteoric iron",
        "vitrified glass", "engineered crystal", "carbon-weave composite",
    ) + _VARIANT_MATERIAL["alien artifact"],
    "celestial astrolabe": ("star-chart engraved metal", "polished brass-toned alloy", "corroded bronze")
    + _VARIANT_MATERIAL["celestial astrolabe"],
    "prismatic crystal pylon": ("facet-cut translucent crystal", "banded milky crystal", "rainbow-flecked crystal")
    + _VARIANT_MATERIAL["prismatic crystal pylon"],
    "ice-boring rig": ("grit-scoured alloy plate", "sealed alloy shell") + _VARIANT_MATERIAL["ice-boring rig"],
    "surface vehicle": (
        "rolled alloy plate", "dust-caked composite",
        "ceramic underbelly plate", "moulded polymer shell",
        "sealed ceramic-alloy plate", "sealed pressure alloy",
        "mismatched salvaged panelling", "anodised alloy shell",
        "impact-resistant composite plate",
        "reinforced composite hull", "abrasion-resistant plate", "sealed alloy shell",
    ) + _VARIANT_MATERIAL["surface vehicle"],
    "wreck": (
        "oxidised steel plate", "delaminated composite",
        "scorched ceramic tile", "corroded alloy", "salt-crusted plate",
        "sand-scoured panel", "fungus-grown plating",
        "bleached brittle polymer", "frost-shattered hull plate",
        "slag-fused metal",
        "corroded frame alloy", "cracked ceramic plate", "rusted composite panel",
    ) + _VARIANT_MATERIAL["wreck"],
    # Celestial subkind groups -- what a world is made of depends on what kind
    # of world it is. A solid world keeps the whole celestial pool; the diffuse
    # subkinds are omitted by the phenomenon archetype and need no key here.
    "gas world":  ("hydrogen and helium cloud bands", "ammonia ice clouds",
                   "water vapour cloud decks"),
    "small body": ("iron-nickel rock", "carbonaceous chondrite", "dust and gravel",
                   "silicate regolith", "water ice", "fused glass slag"),
    "disc system": ("water ice and dust", "dark carbon rubble",
                    "ice-coated boulders"),
    "star body":  ("molten rock",),
    # An "ice moon" of basalt, and an "ocean world" of dust and gravel.
    "ice moon": ("water ice", "methane ice", "ammonia ice", "ice-and-dust mantle", "nitrogen ice"),
    "ocean world": (
        "open sea broken by scattered islands", "wind-streaked open sea",
        "open sea edged with pack ice", "shallow sea over pale reefs",
    ),
    "solid world": (
        "basalt crust", "iron-nickel rock", "water ice", "methane ice",
        "silicate regolith",
        "sulphur-crusted rock", "carbonaceous chondrite", "molten rock",
        "ammonia ice", "dust and gravel", "fused glass slag",
    ),
    # A gelatinous mass has no hide, pelt or shell.
    "amorphous": ("translucent flesh", "gelatinous membrane", "resinous secretion", "waxy cuticle")
    + _VARIANT_MATERIAL["amorphous"],
    "tentacular": ("gelatinous membrane", "translucent flesh") + _VARIANT_MATERIAL["tentacular"],
    # Round XIV: an Earth body plan in an Earth integument is the Earth animal.
    # A chitin-plated arachnoid rendered as a tarantula and a leathery serpent as
    # a snake; the plan stays, the skin is what makes it alien.
    "segmented": ("crystallised shell", "silicate shell", "photonic scale", "calcified lace")
    + _VARIANT_MATERIAL["segmented"],
    "vermiform": ("ferrofluid skin", "gelatinous membrane", "gel-sheathed membrane") + _VARIANT_MATERIAL["vermiform"],
    "winged": ("photonic scale", "iridescent film", "plated bone") + _VARIANT_MATERIAL["winged"],
    "cloud-grazing soarer": ("photonic scale", "iridescent film", "plated bone") + _VARIANT_MATERIAL["cloud-grazing soarer"],
    "shell-backed reef grazer": ("scaled hide", "gel-sheathed membrane") + _VARIANT_MATERIAL["shell-backed reef grazer"],
    "aquatic": ("scaled hide", "gel-sheathed membrane") + _VARIANT_MATERIAL["aquatic"],
    "sessile growth": ("fungal tissue", "fibrous bark-skin", "waxy cuticle"),
    "fungal colony": ("fungal tissue", "waxy cuticle") + _VARIANT_MATERIAL["fungal colony"],
    "crystalline growth": ("crystallised shell", "silicate shell") + _VARIANT_MATERIAL["crystalline growth"],
    "plant-form": ("fibrous bark-skin", "waxy cuticle") + _VARIANT_MATERIAL["plant-form"],
    "quadrupedal": ("scaled hide", "leathery hide", "mineral hide", "plated bone")
    + _VARIANT_MATERIAL["quadrupedal"],
    "upright hunter": ("leathery hide", "scaled hide") + _VARIANT_MATERIAL["upright hunter"],
    "diffuse being": ("photonic scale", "ferrofluid skin", "iridescent film"),
    "void dweller": ("crystallised shell", "iridescent film") + _VARIANT_MATERIAL["void dweller"],
    "radial form": ("silicate shell", "calcified lace") + _VARIANT_MATERIAL["radial form"],
    "stone feeder": ("mineral hide", "silicate shell", "calcified lace",
                     "crystalline lattice") + _VARIANT_MATERIAL["stone feeder"],
    "caste swarm": ("chitinous carapace", "keratinous plate") + _VARIANT_MATERIAL["caste swarm"],
    "mimic body": ("gelatinous membrane", "photonic scale", "self-annealing resin") + _VARIANT_MATERIAL["mimic body"],
    "filter swarm": ("gel-sheathed membrane", "translucent flesh") + _VARIANT_MATERIAL["filter swarm"],
    "symbiotic body": ("translucent flesh", "fungal tissue", "resinous secretion",
                       "spun silicate floss") + _VARIANT_MATERIAL["symbiotic body"],
    "brooding colony": ("chitinous carapace", "silicate shell", "silicate fibre mat") + _VARIANT_MATERIAL["brooding colony"],
    # A grown hull is organic all the way through. A metal word on one is the
    # render trap the batch showed, so the subkind keys are declared rather than
    # left to the starship pool.
    "bioship": (
        "bioorganic hull plate", "chitin-plated hull", "resin-grown hull shell",
        "veined membrane sheath", "calcified shell plating", "crystalline lattice hull",
    ) + _VARIANT_MATERIAL["bioship"],
    "fossilised bioship": (
        "calcified shell plating", "petrified chitin plate", "fossil resin shell",
    ) + _VARIANT_MATERIAL["fossilised bioship"],
}

# ---------------------------------------------------------------------------
# Todo 7 -- colour and markings: the split-colour rule
# ---------------------------------------------------------------------------
#
# **The rule, stated once.** A style pack owns how a picture is *rendered*: its
# palette, its grade, the colour and direction of its light, the time of day,
# the atmosphere, the film stock. This pack owns what the subject *is*, and a
# hull is red the way it is titanium -- a property of the object, true before
# anyone points a light at it. So "oxide red" is a legal value and "teal-and-
# orange grade" is not; "cyan" as the colour a thruster emits is legal and "lit
# by cyan light" is not. Both halves are enforced, in both directions: a planted
# "cinematic lighting" must fail the boundary test and a planted "crimson hull"
# must pass it, or the rule has collapsed into a blanket ban on colour and the
# pack can no longer describe a ship.
#
# The three colour fields are **not** kind-scoped. A colour is a colour whether
# it is on a hull, a hide or a moon, and nine near-identical copies of the same
# list would be nine places for the pools to drift apart. ``markings`` *is*
# kind-scoped -- squadron insignia and moulted banding have nothing in common.

#: What the thing itself is: hull, skin, integument, crust. Muted and material
#: first, because a random draw over saturated primaries makes every scene look
#: like a toy shelf; the accent pool below is where the bright colours live.
_PRIMARY_COLOR_DEFAULT: tuple[str, ...] = (
    "gunmetal grey", "oxide red", "off-white", "matte black",
    "brushed silver", "dull bronze", "olive drab", "sand beige",
    "rust brown", "deep navy", "hull grey", "ochre yellow", "slate blue",
    "charcoal", "zinc white", "copper", "pewter", "burnt orange", "viridian green",
    "matte white", "umber", "cobalt blue", "manganese violet", "cadmium yellow",
    "pale teal", "obsidian black", "titanium white", "brass gold",
    "carmine red", "ash grey", "verdigris", "pale sand", "deep teal",
    "warm taupe", "cool grey", "chromium green", "burnt sienna", "deep indigo",
    "dusty pink", "platinum grey",
)

#: The colour of a thing's own body. Scoped on ``subkind`` because a star's
#: colour is not a hull's: a stellar body takes stellar colours, a black hole
#: takes none at all (its entry is empty and the field resolves to ``None``),
#: and a nebula takes emission hues. ``_default`` is the hull palette.
PRIMARY_COLOR_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: _PRIMARY_COLOR_DEFAULT,
    "star body": ("blue-white", "white", "golden yellow", "deep orange", "dull red"),
    "binary system": ("blue-white", "white", "golden yellow", "deep orange", "dull red"),
    "singularity": (),
    # A "sand-beige shallow sea" drew a desert.
    "ocean world": (
        "deep teal", "pale teal", "deep navy", "cobalt blue", "slate blue", "viridian green", "deep indigo",
    ),
    "ice moon": (
        "pale teal", "titanium white", "zinc white", "off-white", "cool grey", "ash grey", "slate blue",
        "dusty pink", "matte black",
    ),
    "celestial astrolabe": ("brass gold", "dull bronze", "copper", "brushed silver", "verdigris", "obsidian black"),
    "prismatic crystal pylon": ("pale teal", "cobalt blue", "manganese violet", "carmine red", "chromium green",
                                "zinc white", "dusty pink"),
    "diffuse cloud": ("red-violet", "teal", "amber", "crimson", "electric blue"),
    "diffuse being": ("emissive violet", "radiant gold", "electric blue", "pale green", "hot white"),
}

#: The union, for the trait map and the spoken forms.
PRIMARY_COLOR_POOL: tuple[str, ...] = tuple(
    dict.fromkeys(v for values in PRIMARY_COLOR_POOLS.values() for v in values)
)

#: Trim, banding, panel edges and piping -- the second colour, in small areas,
#: which is where a strong colour reads as livery instead of as a paint job.
ACCENT_COLOR_POOL: tuple[str, ...] = (
    "hazard yellow", "warning orange", "signal red", "arctic white",
    "obsidian black", "chrome silver", "brass gold", "cobalt blue", "lime green",
    "magenta", "deep purple", "turquoise", "carmine red", "copper", "gunmetal",
    "cream", "pale grey", "safety orange", "electric blue", "bronze",
    "verdigris green", "pink gold", "sulphur yellow", "ink blue", "oxide red",
    "vermilion orange", "pale viridian", "ultramarine blue", "pale vermilion", "acid yellow",
    "safety green", "copper pink",
)

#: The colour of what the subject *emits* -- exhaust, bioluminescence, a reactor
#: seam. Emissive colour belongs to the object, not to the lighting rig, and it
#: is the single field that most changes how a ship reads at a glance.
EMITTER_COLOR_POOL: tuple[str, ...] = (
    "cyan", "deep blue", "violet", "magenta", "emerald green", "amber",
    "sodium orange", "crimson", "ultraviolet white", "pale cyan", "acid green",
    "deep gold", "soft magenta", "deep orange", "pale lilac", "arc white",
    "aquamarine", "sulphur yellow", "plasma pink", "indigo",
    "scarlet", "hot pink", "signal green", "reactor blue", "amber gold",
    "violet blue", "pale gold", "deep violet",
)
EMITTER_COLOR_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: EMITTER_COLOR_POOL,
    "star body": ("blue-white", "golden yellow", "deep orange", "dull red", "arc white"),
    "binary system": ("blue-white", "golden yellow", "deep orange", "dull red", "arc white"),
    "singularity": ("violet", "ultraviolet white", "pale cyan", "amber gold"),
    "diffuse cloud": ("soft magenta", "aquamarine", "crimson", "deep violet", "emerald green"),
    "gas world": ("pale gold", "pale cyan", "aquamarine", "violet blue"),
    "solid world": ("deep orange", "deep gold", "pale cyan", "sulphur yellow", "crimson"),
    "small body": ("pale cyan", "pale gold", "arc white"),
}


# ``markings`` carries **no readable text in v1** -- no lettering, numerals,
# registry codes, callsigns, glyphs or runes. Diffusion models garble text and
# the usual base negative fights it, so a value naming any of those trades a
# reliable shape for an unreliable smear. Insignia, chevrons, discs and stencil
# *blocks* are shapes and stay. Recorded in ``docs/architecture.md`` as a
# decision, not as a gap; ``tests/validate_data.py`` enforces it.

_MARKINGS_DEFAULT = (
    "hazard chevrons", "weathered stencil blocks", "dazzle patterning",
    "banded striping", "painted hexagonal faction emblem", "contrasting panel blocking",
    "blast scoring streaks", "chipped hazard striping",
    "etched fractal panelling",
)

MARKINGS_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: _MARKINGS_DEFAULT,
    "starship": (
        "hazard chevrons", "angular faction emblem", "weathered stencil blocks",
        "dazzle patterning", "stern sigils", "banded stern markings",
        "painted hexagonal faction emblem", "contrasting panel blocking",
        "blast scoring streaks", "chipped hazard striping",
        "etched fractal panelling", "faded house livery",
        "chequered docking bands", "stern flash striping",
        "worn docking scars", "faded warning bands", "scored panel edges",
    ),
    "celestial body": (
        "cloud belt banding", "swirling storm ovals", "crater ray splashes",
        "dust streak lanes", "polar cap contrast", "fracture line tracery",
        "mottled ice sheeting", "sulphur staining", "gap banding",
        "lava vein tracery", "impact scar clustering",
        "cloud band striping", "frost patch mottling", "crater floor contrast",
    ),
    # Round XII (D12): a world-scale marking, keyed by the body it belongs to.
    "gas world": ("cloud belt banding", "swirling storm ovals", "cloud band striping",
                  "polar cap contrast"),
    "solid world": ("crater ray splashes", "dust streak lanes", "polar cap contrast",
                    "fracture line tracery", "mottled ice sheeting", "sulphur staining",
                    "lava vein tracery", "impact scar clustering", "frost patch mottling",
                    "crater floor contrast"),
    "small body": ("crater ray splashes", "impact scar clustering", "dust streak lanes"),
    "disc system": ("gap banding", "dust streak lanes"),
    "space station": (
        "hazard chevrons", "docking guide striping", "sectional colour blocking",
        "house sigils", "reactor warning bands",
        "weathered stencil blocks", "dazzle patterning",
        "panel-line contrast", "rust bleed streaks", "bay-mouth outline striping",
        "sectional paint blocking", "worn hazard banding", "stained panel edges",
    ),
    "alien creature": (
        "moulted banding", "spotted dappling", "countershaded gradient",
        # "eyespot" (a camouflage marking, like a moth wing's false eye) reads
        # as a literal extra eye on the creature -- render-trap-word class.
        "warning chevron patterning", "concentric-banded rosettes", "ripple striping",
        "mottled camouflage blotching", "iridescent scale sheen",
        "veined tracery", "brindled patterning", "rosette clustering",
        "chevron-scaled flanks",
        "banded dorsal striping", "spotted flank dappling", "iridescent banding",
    ),
    # A rooted growth has no scales or flanks to mark.
    "sessile growth": (
        "veined tracery", "mottled camouflage blotching", "spotted dappling",
        "iridescent banding", "concentric-banded rosettes",
    ),
    "spacefarer": (
        "colony sigil emblems", "rank chevrons", "shoulder hazard striping",
        "painted arm stripes", "scorch-marked chest plates",
        "ceremonial suit striping", "luminous seam piping",
        "sectional colour blocking", "worn guild sigil emblems",
        "luminous hazard piping",
        "faded crew sigil emblems", "worn rank chevrons", "contrast seam piping",
    ),
    "robot or mech": (
        "hazard chevrons", "unit sigils", "sectional colour blocking",
        "weathered stencil blocks", "reactor warning bands",
        "panel-line contrast", "scuffed paint chipping", "dazzle patterning",
        "warning striping", "oil-streak staining",
        "faded unit sigils", "scuffed warning bands", "contrast joint striping",
    ),
    "alien artifact": (
        "banded relief collars", "inlaid metal tracery",
        "spiral relief carvings", "faceted lattice reliefs",
        "polished and matte contrast banding", "verdigris staining",
        "radial fluting", "chevron relief bands", "wind-scour mottling",
        "inlaid crystal studding",
        "relief spiral carvings", "inlaid geometric tracery", "contrast relief banding",
    ),
    "surface vehicle": (
        "hazard chevrons", "dust-caked striping", "contrasting panel blocking",
        "dust-splashed mottling", "warning striping", "frame colour banding",
        "weathered stencil blocks", "painted hexagonal faction emblem",
        "reflective corner tape banding", "scorch streaks",
        "faded contrast stripes", "dust-scoured livery", "contrast panel edging",
    ),
    "wreck": (
        "faded livery remnants", "patchy oxidation", "blast scoring",
        "torn paint flaking", "salt-crust blooming", "fungal growth mottling",
        "scorched banding", "sand-scour polishing", "ice-rime crusting",
        "mismatched repair panels",
        "faded hull banding", "oxidation streak tracery", "stripped livery outlines",
    ),
    # A phenomenon has no crust to crater or scar: its markings are banding and
    # filament, so the celestial pool's crater rays and lava veins must not reach it.
    "star body":     ("granulation mottling", "sunspot clustering", "spectral banding"),
    "singularity":   ("accretion banding", "tidal stream striping", "jet knotting"),
    "diffuse cloud": ("filamentary banding", "dust lane striping", "ionisation front contrast"),
    "binary system": ("tidal stream striping", "accretion banding", "spectral banding"),
    "diffuse being": ("shimmer banding", "energy veining", "luminous mottling"),
}

# ---------------------------------------------------------------------------
# Todo 8 -- the six component pools
# ---------------------------------------------------------------------------
#
# These are the fields that make an entity a *specific* one rather than a class:
# how many engines, what they are, what is bolted to the hull, how it perceives,
# what opening it has. Four of the six take a count partner.
#
# **Singular, always.** ``appendages``, ``emitters``, ``armament`` and
# ``sensors`` are pluralized by the engine ("a pair of ion thrusters" from "ion
# thruster"), so an authored plural double-pluralizes. ``aperture`` and
# ``extras`` take no count and are still authored singular for consistency.
#
# ``armament`` deliberately has *no* override for ``celestial body`` or
# ``artifact or object``: both fall through to ``_default`` so that Todo 12's
# "a celestial body carries no armament" rule has a real value to exclude and
# therefore actually fires. A rule that can never fire is a rule to delete.

_APPENDAGES_DEFAULT = (
    "strut", "spar", "boom arm", "folding vane", "fin",
)

APPENDAGE_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: _APPENDAGES_DEFAULT,
    # Round XV: every part that stood off the hull on a boom, a spar or an arm
    # left this pool -- solar vanes drew detached solar panels, outrigger pods
    # drew airliner turbofans, grapple arms and towed arrays drew cranes and
    # cables. A starship's parts are integrated into its silhouette.
    "starship": (
        "engine pylon", "swept fin", "sponson pod", "canard fin", "dorsal armour ridge",
        "ventral stabiliser fin", "stepped command tower", "ventral armour fin",
        "hull-flush turret blister", "stern stabiliser vane", "angled heat-sink fin",
        "armoured sensor mast",
    ),
    # No moonlets here. ``appendages`` is the counted "it bears N of them" slot,
    # and a model draws "four orbiting moonlets" as four spheres stuck to the
    # planet's surface -- the "moons attached to another planet" report, and the
    # single most common complaint about world subjects. A world keeps its moon
    # through ``extras``, which has no count partner and so is always singular:
    # "a shepherd moon" reads as a moon, "six shepherd moonlets" never does.
    "solid world": (
        "debris streamer", "thin orbiting debris ring", "cryovolcanic plume", "tidal ridge",
    ),
    "small body": (
        "dust tail", "ion tail", "debris streamer",
        "ejecta ray", "rock spire", "ice plume",
    ),
    "disc system": (
        "clumped ringlet", "dust spoke",
    ),
    "celestial body": (
        "sweeping arc", "debris streamer", "thin orbiting debris ring",
        "ejecta ray", "dust lane", "ice plume", "rock spire",
        "cryovolcanic plume", "tidal ridge",
    ),
    "space station": (
        "docking spar", "mooring arm",
        "antenna mast", "rotating spoke", "gantry arm", "docking boom",
        "pressurised connector tube", "service gantry arm",
        "drydock cradle arm", "spin counterweight module",
        "pressurised observation blister", "docking collar ring",
    ),
    "alien creature": (
        "jointed limb", "prehensile tentacle", "hooked claw arm",
        "membranous wing", "chitinous scythe arm", "grasping pincer",
        "feathered wing", "muscular flipper", "spindly leg",
        "gripping foot pad", "whip tail", "sucker-lined arm",
        "swivelling sensory stalk", "ciliated ribbon", "folding fin membrane",
        "articulated arm",
        "prehensile tongue", "spined tail club", "barbed tentacle",
        "paddle fin",
        "spore vent frond",
        "rooted frond cluster",
        "filter stalk",
    ),
    "spacefarer": (
        "prosthetic arm", "articulated exo-limb", "gauntleted hand", "cybernetic arm",
        "magnetic boot", "utility manipulator arm", "backpack thruster pod",
        "magnetic safety clamp", "shoulder optic boom",
        "tool harness arm", "grapple line spool", "marker pouch",
    ),
    "robot or mech": (
        "hydraulic limb", "articulated manipulator arm", "telescoping manipulator",
        "stabiliser outrigger", "tool turret arm", "folding tool arm",
        "sampling probe arm", "welding torch arm", "shield mount arm",
        "rock-cutting claw arm", "plasma welding head",
    ),
    "small drone": (
        "articulated manipulator arm", "sampling probe arm", "telescoping manipulator",
        "tool turret arm", "plasma welding head",
    ),
    "heavy chassis": (
        "hydraulic limb", "articulated manipulator arm", "stabiliser outrigger",
        "telescoping manipulator", "welding torch arm", "jointed crawler leg",
        "rock-cutting claw arm", "folding tool arm", "plasma welding head",
    ),
    "humanoid unit": (
        "hydraulic limb", "articulated manipulator arm", "shield mount arm",
        "tool turret arm",
    ),
    "bartender robot": ("articulated manipulator arm",),
    "static unit": (
        "telescoping manipulator", "tool turret arm", "shield mount arm",
        "stabiliser outrigger",
    ),
    "beast machine": ("segmented balancing tail", "grasping foreclaw", "sampling probe arm"),
    "serpent unit": ("segmented balancing tail", "sampling probe arm"),
    "void frame": ("articulated manipulator arm", "hydraulic limb", "welding torch arm", "shield mount arm",
                   "plasma welding head"),
    "alien artifact": (
        "projecting spar", "radial fin", "hinged panel wing",
        "suspended orbiting shell", "spiral fluke", "jutting crystal fin",
        "folded petal plate", "anchoring base flange",
        "hovering fragment", "orbiting shell segment", "projecting vane",
    ),
    "surface vehicle": (
        "articulated arm", "folding ramp", "roof sensor pod",
        "heavy drill arm", "stabiliser fin", "hinged fin panel",
        "regolith scraper plate", "sample drill arm", "angled deflector plate",
        "rear engine cowling", "repulsor stabiliser vane",
    ),
    "wheeled/tracked": (
        "articulated arm", "folding ramp", "heavy drill arm",
        "regolith scraper plate", "angled deflector plate", "rear engine cowling",
        "sample drill arm", "roof sensor pod",
    ),
    "hovering": ("stabiliser fin", "hinged fin panel", "rear engine cowling",
                 "roof sensor pod", "repulsor stabiliser vane"),
    "flying": ("stabiliser fin", "hinged fin panel", "roof sensor pod",
               "repulsor stabiliser vane"),
    "rail craft": ("roof sensor pod", "angled deflector plate", "stabiliser fin"),
    "lander": ("folding ramp", "angled deflector plate", "articulated arm",
               "roof sensor pod"),
    "underwater": ("articulated arm", "stabiliser fin", "sample drill arm",
                   "ballast tank blister"),
    "legged": ("articulated arm", "heavy drill arm", "roof sensor pod",
               "angled deflector plate", "sample drill arm"),
    "wreck": (
        "snapped hull girder", "peeled hull-skin strip", "torn hull flap",
        "torn engine mount", "sheared fin", "exposed hull frame",
        "drifting debris cluster", "twisted hull girder",
        "bent frame girder", "peeled-back armour plate", "collapsed hull girder",
    ),
    # A body without limbs must not grow legs or wings.
    "amorphous":      ("prehensile tentacle", "sucker-lined arm", "whip tail"),
    "sessile growth": ("spore vent frond", "rooted frond cluster", "filter stalk"),
    # A body without a solid surface has arcs, tails and filaments -- never rock
    # spires, ejecta rays or orbiting moonlets. The phenomenon archetype keeps
    # ``appendages``, so these subkinds need their own vocabulary.
    "star body":     ("coronal streamer", "prominence loop", "flare ribbon",
                      "solar wind tail"),
    "singularity":   ("sweeping arc", "thin orbiting debris ring", "dust lane", "accretion spiral arm"),
    "binary system": ("tidal stream", "accretion arc", "dust lane"),
    "diffuse cloud": ("filamentary tendril", "dust lane", "ionisation front"),
    "diffuse being": ("trailing plasma tendril", "drifting filament", "energy wisp"),
    "gas world":     ("sweeping arc", "equatorial band", "storm band filament"),
    "tentacular": ("prehensile tentacle", "sucker-lined arm", "barbed tentacle", "prehensile tongue"),
    "segmented": ("chitinous scythe arm", "grasping pincer", "jointed limb", "hooked claw arm", "articulated arm"),
    "vermiform": ("ciliated ribbon", "whip tail"),
    "winged": ("membranous wing", "feathered wing", "folding fin membrane"),
    # Its name says membrane; "a pair of feathered wings" contradicted it.
    "membrane-winged hunter": ("membranous wing", "folding fin membrane"),
    "aquatic": ("muscular flipper", "paddle fin"),
    "quadrupedal": ("spindly leg", "gripping foot pad", "articulated arm",
                    "spined tail club"),
    "upright hunter": ("articulated arm", "prehensile tongue", "jointed limb"),
    "void dweller": ("trailing plasma tendril", "drifting filament", "folding fin membrane"),
    "radial form": ("ciliated ribbon", "swivelling sensory stalk", "barbed tentacle"),
    "stone feeder": ("gripping foot pad", "spindly leg", "swivelling sensory stalk"),
    "caste swarm": ("jointed limb", "spindly leg", "hooked claw arm"),
    "mimic body": ("prehensile tentacle", "ciliated ribbon", "gripping foot pad"),
    "filter swarm": ("ciliated ribbon", "muscular flipper", "swivelling sensory stalk"),
    "symbiotic body": ("prehensile tentacle", "sucker-lined arm", "jointed limb"),
    "brooding colony": ("swivelling sensory stalk", "ciliated ribbon", "prehensile tentacle"),
}


# ``emitters`` are what the thing thrusts, vents or shines *with*. The emissive
# colour is a separate field composed into this clause, so the values here name
# the fitting and never its colour or its brightness.

_EMITTERS_DEFAULT = (
    "vent port", "exhaust nozzle", "seam strip", "discharge coil",
    "radiator panel",
)

EMITTER_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: _EMITTERS_DEFAULT,
    "starship": (
        "ion thruster", "fusion torch nozzle", "plasma vent",
        "manoeuvring thruster", "reactor exhaust port", "drive pod",
        "luminous hull seam", "beacon strip", "heat radiator panel",
        "arc discharge coil", "flush-set drive coil band", "exhaust nozzle",
        "manoeuvring vent", "radiator seam", "drive plume nozzle",
    ),
    "solid world": (
        "volcanic vent", "lava fissure", "geyser vent", "cryovolcanic plume vent",
        "auroral band", "auroral curtain", "dust plume vent",
    ),
    # A bare asteroid/comet is not volcanically active -- it fell through to
    # "celestial body"'s planet-scale vocabulary below and grew "volcanic
    # vent"/"lava fissure"/"geyser vent", which read as engine ports punched
    # in a rock. This is its own pool now: outgassing and sublimation only,
    # and "vent" itself is dropped from the plain dust plume, which is the one
    # value most often mistaken for a drive exhaust.
    "small body": (
        "dust plume", "sublimating ice fissure", "outgassing plume", "sunward tail streamer",
    ),
    "celestial body": (
        "volcanic vent", "plasma jet", "auroral band", "lava fissure",
        "geyser vent", "storm discharge arc", "accretion streamer",
        "radiant polar jet",
        "cryovolcanic plume vent", "dust plume vent", "auroral curtain",
    ),
    # Round XIV: lights only. A station's heat vents, welding bay lights and
    # station-keeping thrusters rendered as glowing eyes, a red plume and a
    # purple exhaust fan on a thing that should read as parked in space.
    "space station": (
        "docking beacon", "luminous window band",
        "signal mast beacon", "beacon strobe",
        "navigation light", "docking guide light", "antenna tip beacon",
        "hangar mouth light bar", "observation deck window strip", "running light",
    ),
    "alien creature": (
        "bioluminescent organ", "vent pore", "photophore", "luminous sac",
        "luminous stripe", "radiant frill", "incandescent eye-spot",
        "phosphorescent tendril", "spiracle vent", "ember-hot fissure",
        "luminous flank slit", "luminous ventral patch", "heat-pit organ",
    ),
    "spacefarer": (
        "helmet visor strip", "suit seam piping", "chest indicator panel",
        "shoulder beacon", "cutting tool emitter", "backpack thruster vent",
        "wrist console panel", "collar light strip",
        "suit status strip", "glove beacon", "helmet beacon",
    ),
    "robot or mech": (
        "optic emitter", "joint seam strip", "heat sink grille",
        "reactor core window", "status indicator band",
        "arc welding emitter", "cooling vent slot",
        "joint seam beacon", "power core window", "running beacon",
    ),
    "small drone": ("optic emitter", "joint seam strip", "thruster nozzle",
                    "status indicator band", "cooling vent slot",
                    "power core window"),
    "beast machine": ("optic emitter", "joint seam strip", "status indicator band", "power core window",
                      "heat sink grille"),
    "void frame": ("optic emitter", "reactor core window", "heat sink grille", "joint seam strip",
                   "thruster nozzle"),
    # Clamped to a hull or worked by hand, a thruster reads as a jet on a grounded body.
    "hull-crawler robot": ("optic emitter", "reactor core window", "heat sink grille", "joint seam strip"),
    "salvage construction mech": ("optic emitter", "reactor core window", "heat sink grille", "joint seam strip"),
    "alien artifact": (
        "luminous inlay vein", "radiant core aperture", "emissive fracture line",
        "pulsing node", "discharge spire", "halo band", "resonance filament",
        "seam beacon", "pulsing aura", "emissive glyph band",
    ),
    # "front/tail beacon bar" read as a headlight/tail-light light bar -- the
    # single most literal automotive tell in the pool. Renamed to an energy
    # trace rather than a lamp.
    "surface vehicle": (
        "forward light strip", "aft light strip", "beacon strip",
        "battery cell window", "reactor vent", "arc discharge coil",
        "arc welding port", "hover skirt emitter",
    ),
    "wheeled/tracked": ("forward light strip", "aft light strip", "beacon strip",
                        "battery cell window", "reactor vent",
                        "arc discharge coil", "arc welding port"),
    "legged": ("forward light strip", "beacon strip", "battery cell window",
               "reactor vent", "arc discharge coil"),
    "rail craft": ("forward light strip", "aft light strip", "beacon strip", "arc discharge coil"),
    "racing pod": ("thruster vent", "forward light strip", "beacon strip"),
    "bartender robot": ("optic emitter", "joint seam strip", "status indicator band", "power core window"),
    "hovering": ("hover skirt emitter", "thruster vent", "forward light strip",
                 "beacon strip", "battery cell window"),
    "flying": ("drive thruster nozzle", "thruster vent", "drive plume vent",
               "beacon strip", "reactor vent"),
    "lander": ("drive thruster nozzle", "drive plume vent", "thruster vent",
               "beacon strip", "battery cell window"),
    "underwater": ("forward light strip", "beacon strip", "battery cell window",
                   "propulsor ring vent"),
    # Same five bodies: plasma jets and auroral bands, never volcanic vents, lava
    # fissures or geyser vents.
    "star body":     ("plasma jet", "radiant polar jet", "auroral band",
                      "coronal discharge arc"),
    "singularity":   ("accretion streamer", "plasma jet", "radiant polar jet"),
    "binary system": ("coronal discharge arc", "accretion streamer", "plasma jet"),
    "diffuse cloud": ("ionisation front", "embedded star cluster",
                      "radiant gas filament"),
    "diffuse being": ("radiant core", "crackling discharge arc", "emissive wisp"),
    "gas world":     ("storm discharge arc", "auroral band", "lightning band"),
    "disc system":   ("accretion streamer", "dust plume vent"),
}


# ``armament`` -- see the note above about the two kinds with no override. Under
# a Peaceful ``scene_filter`` this whole field simply resolves to nothing and
# the prose says nothing about weapons; it never says the thing is *unarmed*.

_ARMAMENT_DEFAULT = (
    "mounted cannon", "missile rack", "defence turret", "beam emitter",
    "kinetic launcher", "blade mount", "projectile battery",
    "energy projector",
)

ARMAMENT_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: _ARMAMENT_DEFAULT,
    "starship": (
        "spinal railgun", "turreted beam cannon", "missile cell",
        "point-defence turret", "missile pod", "particle beam cannon",
        "mass driver", "plasma cannon", "weapon pod", "mine dispenser",
        "kinetic gatling mount", "boarding tube launcher",
    ),
    "space station": (
        "defence turret", "missile battery", "railgun emplacement",
        "beam projector", "mine field launcher", "point-defence cluster",
        "missile array", "shield pylon",
    ),
    "alien creature": (
        "serrated mandible", "venom spine", "barbed stinger", "raking talon",
        "crushing pincer", "acid spray gland", "bone club tail",
        "quilled ridge", "gripping fang", "whip lash tendril",
        "acid spore sac",
        "irritant spore sac",
        "energy discharge",
        "hooked beak", "venom barb",
        "mineral shard burst",
        "stinging filament",
    ),
    # Every head noun here is a device, not a firearm. "sidearm", "carbine",
    # "rifle", "launcher" and "bandolier" each name a present-day weapon, and a
    # model draws the present-day weapon: the reported symptom was astronauts on
    # a moon pointing what read as service pistols at each other. The pack's own
    # rule -- the qualifier has to be in the head noun, not in front of it --
    # says "energy carbine" cannot work, because the head is still a carbine.
    "spacefarer": (
        "holstered plasma caster", "shoulder-braced arc lance",
        "magnetic slug thrower", "vibro-blade",
        "back-slung plasma lance", "neural stun rod",
        "plasma charge harness", "gauntlet-mounted arc emitter",
    ),
    "robot or mech": (
        "shoulder cannon", "arm-mounted repeater", "missile pod",
        "gauss rifle mount", "flame projector", "rotary plasma repeater",
    ),
    "small drone": ("stun emitter", "micro-missile cell", "needle gun mount"),
    "humanoid unit": ("arm-mounted repeater", "shoulder cannon", "stun emitter", "wrist blade"),
    "bartender robot": ("stun emitter",),
    "heavy chassis": ("shoulder cannon", "missile pod", "gauss rifle mount",
                      "flame projector", "rotary plasma repeater"),
    "static unit": ("arm-mounted repeater", "shoulder cannon", "stun emitter",
                    "needle gun mount", "wrist blade"),
    "beast machine": ("needle gun mount", "stun emitter", "micro-missile cell"),
    "void frame": ("shoulder cannon", "missile pod", "arm-mounted repeater", "rotary plasma repeater"),
    # "particle repeater mount" names a specific real mounting hardware with no
    # futuristic reading at all; the pool otherwise had no energy weapon.
    "surface vehicle": (
        "particle repeater mount", "roof turret", "rocket rack",
        "forward autocannon", "mine-clearing roller", "armoured ram plate",
        "hull-mounted repeater", "grenade launcher", "rail-driver turret",
        "plasma coil cannon",
    ),
    "hovering": ("particle repeater mount", "hull-mounted repeater", "grenade launcher",
                 "rocket rack"),
    "legged": ("roof turret", "rocket rack", "forward autocannon",
               "hull-mounted repeater", "grenade launcher", "plasma coil cannon"),
    "rail craft": ("roof turret", "hull-mounted repeater", "plasma coil cannon"),
    "wreck": (
        "burst cannon muzzle", "empty missile cradle", "fused weapon blister",
        "jammed turret mount", "sheared cannon mount",
        "cracked missile cell", "warped railgun housing",
    ),
    "tentacular": ("hooked beak", "venom barb", "whip lash tendril"),
    "segmented": ("serrated mandible", "crushing pincer"),
    "vermiform": ("venom spine", "barbed stinger"),
    "winged": ("raking talon", "gripping fang"),
    "aquatic": ("venom spine", "barbed stinger"),
    "amorphous": ("acid spray gland", "venom spine"),
    "sessile growth": ("acid spore sac", "irritant spore sac"),
    "quadrupedal": ("raking talon", "quilled ridge", "bone club tail"),
    "upright hunter": ("raking talon", "gripping fang"),
    "diffuse being": ("energy discharge",),
    "void dweller": ("energy discharge", "stinging filament"),
    "radial form": ("quilled ridge", "venom spine"),
    "stone feeder": ("mineral shard burst", "quilled ridge"),
    "caste swarm": ("barbed stinger", "gripping fang"),
    "mimic body": ("venom spine", "acid spray gland"),
    "filter swarm": ("stinging filament", "venom spine"),
    "symbiotic body": ("acid spray gland", "gripping fang"),
    "brooding colony": ("irritant spore sac", "quilled ridge"),
}


# ``sensors`` -- how it perceives. ``celestial body`` is the one kind with no
# analogue at all: a planet does not look back. Its pool is ``_OMITTED`` rather
# than a fall-through, so the field resolves to nothing and the prose omits it.
# That is omission, not negation -- nothing anywhere says a world "has no eyes".

_SENSORS_DEFAULT = (
    "sensor blister", "antenna dish", "array panel", "scanner dome",
    "antenna mast",
)

SENSOR_POOLS: dict[str, tuple[str, ...]] = {
    "racing pod": ("antenna dish", "forward lidar blister"),
    "bartender robot": ("optic dome", "multispectral optic", "acoustic pickup grille"),
    POOL_DEFAULT_KEY: _SENSORS_DEFAULT,
    "starship": (
        "phased array panel", "antenna dish", "sensor blister",
        "forward scanner dome", "mast-mounted array", "lidar pod",
        "optical telescope tube", "sensor fin",
        "passive sensor pod", "gravimetric detector", "telescope array panel",
    ),
    "celestial body": _OMITTED,
    "space station": (
        "phased array panel", "antenna dish", "telescope tube", "sensor mast",
        "radar plate", "observation blister", "interferometer boom",
        "listening horn",
        "gravimetric detector", "deep-field array", "signal decoder dish",
    ),
    "alien creature": (
        "compound eye", "stalked eye", "sensory pit", "branching feeler",
        "whisker filament", "tympanic membrane", "chemoreceptor frond",
        "pinhole eye", "slit pupil eye", "smooth sensory dome",
        "polarisation vane", "magnetite node", "echo dish",
        "lateral line groove", "pit membrane array",
        "heat-pit eye", "vibration-sensing pad", "chemical probe frond",
        "light-sensing patch",
        "field-sensing node",
    ),
    "spacefarer": (
        "wrist scanner", "optical implant", "optic goggle", "shoulder optic pod",
        "targeting monocle", "cybernetic eye", "neural-link eyepiece",
        "sensor gauntlet",
        "forearm data-pad scanner", "bioscanner cuff", "signal locator",
    ),
    "robot or mech": (
        "optic dome", "optic stalk", "sensor crown", "antenna whisker",
        "thermal pickup plate", "acoustic pickup grille", "targeting monocle",
        "flat scanner panel",
        "multispectral optic", "proximity sensor fin", "audio pickup horn",
    ),
    # A dome for a head is a tank, not an animal.
    "beast machine": ("long sensor snout", "proximity sensor fin", "acoustic pickup grille"),
    # A hand-sized drone looks through its shell, not on stalks.
    "small drone": ("optic dome", "multispectral optic", "flat scanner panel"),
    "alien artifact": (
        "recessed optic", "scanning aperture", "receiver dish",
        "antenna vane", "watching facet", "listening slot",
        "surveying prism", "resonance detector", "glyph-reading facet",
    ),
    "surface vehicle": (
        "roof scanner dome", "antenna dish", "forward lidar blister", "lidar pod",
        "roof-mounted sensor pod", "roof optic turret",
        "forward radar plate",
        "gas-detection intake", "seismic probe plate",
    ),
    "wreck": (
        "shattered antenna dish", "dead sensor blister", "bent sensor boom",
        "cracked scanner dome", "stripped antenna stub", "fouled lidar pod",
        "snapped periscope tube",
        "crushed sensor fairing", "fouled sensor pod", "split detector fairing",
    ),
    "tentacular": ("chemoreceptor frond", "sensory pit"),
    "segmented": ("compound eye", "stalked eye"),
    "vermiform": ("sensory pit", "vibration-sensing pad", "pit membrane array"),
    "winged": ("slit pupil eye", "heat-pit eye", "echo dish"),
    "aquatic": ("lateral line groove", "chemoreceptor frond"),
    "amorphous": ("chemical probe frond", "smooth sensory dome"),
    "sessile growth": ("light-sensing patch", "chemoreceptor frond"),
    "quadrupedal": ("compound eye", "whisker filament"),
    "upright hunter": ("slit pupil eye", "compound eye"),
    "diffuse being": ("field-sensing node", "polarisation vane"),
    "void dweller": ("field-sensing node", "magnetite node"),
    "radial form": ("compound eye", "polarisation vane"),
    "stone feeder": ("vibration-sensing pad", "magnetite node"),
    "caste swarm": ("compound eye", "branching feeler"),
    "mimic body": ("smooth sensory dome", "pinhole eye"),
    "filter swarm": ("lateral line groove", "chemical probe frond"),
    "symbiotic body": ("chemoreceptor frond", "tympanic membrane"),
    "brooding colony": ("chemoreceptor frond", "sensory pit"),
}


# ``aperture`` -- the opening. A bay or viewport on a made thing, a mouth and
# its dentition on a grown one. No count partner: one mouth is the interesting
# case and four are the interesting *creature*, which ``form`` already says.

_APERTURE_DEFAULT = (
    "access hatch", "open portal", "viewport", "intake mouth", "service port",
)

APERTURE_POOLS: dict[str, tuple[str, ...]] = {
    "racing pod": ("cabin canopy", "intake vane", "engine intake port"),
    "bartender robot": ("vocal grille", "chest access panel", "optic shutter"),
    POOL_DEFAULT_KEY: _APERTURE_DEFAULT,
    "starship": (
        "launch bay", "armoured viewport", "cargo maw", "docking collar",
        "forward canopy", "missile hatch", "boarding ramp mouth",
        "engine intake mouth", "blast door portal", "observation cupola",
        "docking port iris", "escape pod hatch", "sensor bay door",
    ),
    "celestial body": (
        "caldera mouth", "rift canyon", "impact crater basin",
        "storm eye", "chasm",
        "equatorial rift valley", "vast impact basin",
    ),
    "space station": (
        "docking bay mouth", "airlock portal", "observation window band",
        "cargo maw", "hangar door", "service hatch", "viewport gallery",
        "launch tube mouth",
        "lander bay mouth", "maintenance airlock", "observation portal",
    ),
    "alien creature": (
        "circular toothed maw", "beaked mouth", "sieve-plated feeding slit",
        "distensible gullet", "mandibled jaw", "proboscis",
        "vertical slit mouth", "suckered mouth", "fanged jaw",
        "filter-frond mouth",
        "shutter of interlocking plates", "radial feeding rosette", "sphincter vent",
        "segmented maw", "pharyngeal slit", "gullet opening",
        "energy intake vent",
        "rock-crushing mineral maw",
    ),
    "spacefarer": (
        "helmet faceplate", "respirator grille", "open visor",
        "breathing mask vent", "hood opening", "sealed collar",
        "collar gasket", "faceplate seam", "neck seal port",
    ),
    # D15: an alien face is the point, so the aperture names the mouth or a seal.
    "alien people": (
        "tusked jaw", "beaked mouth", "tendril-fringed mouth", "wide lipless mouth",
        "mandibled mouth", "sealed collar",
    ),
    # A face the subkind names keeps its own mouth: a tendril-faced navigator
    # with a mandibled mouth has two faces to draw.
    "tendril-faced navigator": ("tendril-fringed mouth", "sealed collar"),
    "mandibled envoy": ("mandibled mouth", "sealed collar"),
    "tusked mercenary": ("tusked jaw", "sealed collar"),
    "robot or mech": (
        "vocal grille", "intake vent maw",
        "chest access panel", "optic shutter", "service port",
        "ammunition port",
        "coolant port", "tool socket", "hatch cover",
    ),
    # Round XIV: only a piloted frame has a cockpit; an android bore one in its
    # chest. ``PART_KEYWORDS["cockpit"]`` keeps it here.
    "heavy chassis": (
        "cockpit hatch", "vocal grille", "intake vent maw",
        "chest access panel", "optic shutter", "service port",
        "ammunition port",
        "coolant port", "tool socket", "hatch cover",
    ),
    "alien artifact": (
        "recessed portal", "open gate", "shutter valve",
        "slotted vent mouth", "hollow core opening", "keyed socket",
        "yawning fissure",
        "keyed opening", "radial vent slot", "hollow aperture",
    ),
    # "driver hatch" (a person named "driver" is an automotive role), "intake
    # grille" (a car radiator grille) and "rear cargo door" (a delivery-van
    # part) read as present-day; renamed without changing what they mean.
    "surface vehicle": (
        "cabin canopy", "rear ramp", "pilot hatch", "cargo maw",
        "intake vane", "gun port", "glazed viewport band", "side hull hatch",
        "roof hatch", "engine intake port", "aft cargo hatch",
    ),
    "wreck": (
        "torn hull breach", "gaping bay door", "shattered viewport",
        "split seam gap", "blown airlock", "peeled hull rent",
        "exposed engine throat",
        "torn hull mouth", "opened cargo bay", "cracked access port",
    ),
    # A gas giant has no lava tube and no crater; the solid groups fall through
    # to the kind pool, declared in scope_fallthrough.
    "gas world": ("storm eye", "chasm"),
    "tentacular": ("beaked mouth", "suckered mouth"),
    "segmented": ("mandibled jaw", "segmented maw"),
    "vermiform": ("circular toothed maw", "pharyngeal slit"),
    "winged": ("beaked mouth", "fanged jaw"),
    "aquatic": ("filter-frond mouth", "gullet opening"),
    "amorphous": ("distensible gullet", "sphincter vent"),
    "sessile growth": ("filter-frond mouth", "sieve-plated feeding slit"),
    "quadrupedal": ("fanged jaw", "vertical slit mouth"),
    "upright hunter": ("fanged jaw", "mandibled jaw"),
    "diffuse being": ("energy intake vent",),
    "void dweller": ("energy intake vent", "sphincter vent"),
    "radial form": ("radial feeding rosette", "circular toothed maw",
                    "shutter of interlocking plates"),
    "stone feeder": ("rock-crushing mineral maw", "sieve-plated feeding slit"),
    "caste swarm": ("mandibled jaw", "proboscis"),
    "mimic body": ("suckered mouth", "distensible gullet"),
    "filter swarm": ("filter-frond mouth", "sieve-plated feeding slit"),
    "symbiotic body": ("proboscis", "suckered mouth"),
    "brooding colony": ("sieve-plated feeding slit", "sphincter vent"),
}


# ``extras`` -- one more distinguishing component, the thing a viewer notices
# second. No count partner and no tag: an extra is never a weapon.

_EXTRAS_DEFAULT = (
    "cargo pod", "antenna mast", "access ladder", "mounting cradle",
    "magnetic grapple clamp",
)
# Round XV: the native pools below lost every boxed-cargo, clamp, mast and arm
# extra. A model hung a cargo pod or a cradle off the hull on cables, and bolted
# a mast or a grapple well clear of the body. ``_default`` keeps its words: it
# is only the stranger's vocabulary (validator check 32).

EXTRAS_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: _EXTRAS_DEFAULT,
    "starship": (
        "escape pod cluster", "ablative shield plate", "fuel scoop", "recessed hangar bay",
        "armoured command dome", "hull-flush sensor blister", "point-defence blister",
        "ventral drone launch bay", "reinforced hull spur", "dorsal comms spine",
    ),
    "celestial body": (
        "shepherd arc", "moonlet", "storm oval", "ice cap", "dust halo",
        "orbital debris belt", "tidal bulge", "canyon network",
        "shepherd moon", "crater row", "polar vortex",
    ),
    # Round XII (D12): a world-scale feature, keyed by the body it belongs to.
    "gas world": ("storm oval", "polar vortex", "dust halo", "shepherd moon",
                  "moonlet", "orbital debris belt"),
    "small body": ("moonlet", "crater row", "dust halo"),
    "solid world": ("ice cap", "canyon network", "crater row", "polar vortex",
                    "moonlet", "shepherd moon", "orbital debris belt", "dust halo",
                    "tidal bulge"),
    "space station": (
        "escape pod cluster", "antenna array cluster",
        "drone cradle", "greenhouse blister", "observation pod", "docking collar",
        "shielded reactor sphere", "hydroponics dome",
    ),
    "alien creature": (
        "dorsal crest", "tail", "luminous brood cyst", "mane of filaments",
        "symbiont growth", "spore vent", "barbed hide ridge", "gill ruff",
        "brood pouch", "dewlap", "root-like foot mass",
        "twin crest", "lure stalk", "scent gland",
    ),
    "void dweller": ("trailing light filament", "drifting spore sac", "gliding membrane"),
    # A rooted growth has no tail, dewlap or mane.
    "sessile growth": ("luminous brood cyst", "symbiont growth", "spore vent", "root-like foot mass",
                       "lure stalk"),
    "spacefarer": (
        "tool harness", "oxygen tank", "magnetic anchor piton", "holstered scanner",
        "sealed sample case", "insulated thermal shroud", "data slate", "rebreather pack",
        "magnetic grapple", "power cell belt",
        "ration pack", "climbing harness", "signal beacon", "neural interface jack",
    ),
    "robot or mech": (
        "tool rack", "cooling fin bank",
        "antenna whip", "spare limb mount", "drone bay",
        "welding rig", "armoured shoulder cowl", "back-mounted power cell",
    ),
    # A shoulder cowl or a drone bay on a hand-sized drone was one protrusion too many.
    "small drone": (),
    "beast machine": ("cooling fin bank", "antenna whip", "back-mounted power cell"),
    "alien artifact": (
        "jagged crystal crown", "mounting cradle",
        "containment field shell", "embedded crystal", "cluster of drifting crystal shards",
        "dust shroud", "worn pedestal", "orbiting fragment",
        "hovering plinth", "engraved band", "orbiting shell",
    ),
    "surface vehicle": (
        "roof sensor dome", "cargo pallet mount", "dust filter intake", "fuel cell pack",
        "armoured crew cab", "sample collection hatch", "external air scrubber",
        "rooftop antenna fin", "sonar dome", "drill rig",
    ),
    "wheeled/tracked": ("roof sensor dome", "cargo pallet mount", "fuel cell pack",
                        "dust filter intake", "armoured crew cab", "drill rig",
                        "sample collection hatch", "external air scrubber"),
    "hovering": ("roof sensor dome", "cargo pallet mount", "fuel cell pack",
                 "rooftop antenna fin", "armoured crew cab"),
    "flying": ("roof sensor dome", "fuel cell pack", "rooftop antenna fin",
               "dust filter intake", "armoured crew cab"),
    "rail craft": ("roof sensor dome", "rooftop antenna fin", "armoured crew cab"),
    "racing pod": ("fuel cell pack", "rooftop antenna fin"),
    "bartender robot": ("back-mounted rack of glasses", "chest-mounted drink dispenser", "back-mounted power cell"),
    "lander": ("fuel cell pack", "roof sensor dome", "cargo pallet mount",
               "sample collection hatch", "external air scrubber"),
    "underwater": ("sample collection hatch", "fuel cell pack", "sonar dome",
                   "external air scrubber"),
    "legged": ("drill rig", "cargo pallet mount", "roof sensor dome", "fuel cell pack",
               "sample collection hatch"),
    "wreck": (
        "spilled cargo scatter", "torn bulkhead section", "half-buried engine bell",
        "snapped antenna array lying across the hull", "salvage cutting scar",
        "opened escape pod bay", "drifting debris cloud",
        "buckled hull plating",
        "scattered debris trail", "torn cargo bay door", "bent frame section",
    ),
}

# ---------------------------------------------------------------------------
# Todo 9 -- condition, scale, surface detail and the shared count vocabulary
# ---------------------------------------------------------------------------

# ``condition`` and ``scale`` are the two fields with no per-kind override at
# all. A derelict is derelict whether it is a ship, a station or a mech, and a
# thing is large in exactly one sense; nine copies of one list would only be
# nine chances to drift.

CONDITION_POOL: tuple[str, ...] = (
    "pristine", "battle-scarred", "overgrown", "unfinished", "corroded",
    "half-built", "weathered", "freshly commissioned", "hastily repaired",
    "mothballed", "scorched", "ice-encrusted", "dust-caked", "immaculate",
    "well-worn", "rebuilt", "sun-bleached", "soot-blackened", "vacuum-pitted",
    "field-repaired", "newly repainted", "radiation-stained", "half-disassembled",
    "dust-streaked", "frost-rimed", "sunburnt",
)

#: A made thing is never drawn mid-construction or freshly out of a yard.
_CONDITION_MADE: tuple[str, ...] = (
    "pristine", "battle-scarred", "overgrown", "corroded",
    "weathered", "freshly commissioned", "hastily repaired",
    "scorched", "ice-encrusted", "dust-caked", "immaculate",
    "well-worn", "rebuilt", "sun-bleached", "soot-blackened", "vacuum-pitted",
    "field-repaired", "newly repainted", "radiation-stained",
    "heavily modified", "tarnished",
    # Round XIV: "abandoned", "derelict", "breached" and "crashed" left this
    # pool. Round XII had added them so a noun that states no condition could
    # still be dead, and the 0916 batch showed what that bought: a crashed colony
    # ship riding a re-entry sheath in orbit, an abandoned troop carrier holding
    # station, a derelict walker crouching to inspect wreckage. A dead ship is
    # the ``wreck`` kind, whose every situation is dormant by construction.
    "dust-streaked", "frost-rimed",
)

#: Ordered smallest to largest. ``tiny`` is load-bearing: Todo 12's rule that a
#: celestial body is never tiny needs a real option to exclude.
SCALE_POOL: tuple[str, ...] = (
    "tiny", "small", "large", "massive", "colossal", "planetary",
)


#: ``condition`` is kind-scoped: what is a plausible state of being differs
#: by what the thing is. A wreck is derelict or breached; a living thing is
#: weathered or scorched but never mothballed or decommissioned; a celestial
#: body is never under construction. ``_default`` serves craft, structure,
#: machine and vehicle. The wreck states (crashed, derelict, abandoned,
#: breached) live only on the ``wreck`` kind -- a crashed strike carrier is a
#: wreck pretending to be a ship.
CONDITION_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: _CONDITION_MADE,
    # Declared rather than fallen through to: ``_default`` is also what a
    # foreign-genre entity is spoken with (validator check 32).
    "starship": _CONDITION_MADE,
    "robot or mech": _CONDITION_MADE,
    "surface vehicle": _CONDITION_MADE,
    "space station": _CONDITION_MADE + ("unfinished", "half-built", "mothballed"),
    "wreck": (
        "corroded",
        "weathered", "scorched", "ice-encrusted", "dust-caked", "overgrown",
        "battle-scarred", "sun-bleached", "soot-blackened", "vacuum-pitted",
        "radiation-stained", "half-disassembled", "crushed",
    ),
    "celestial body": (
        "pristine", "weathered", "scorched", "ice-encrusted",
        "dust-caked", "sun-bleached",
        "vacuum-pitted", "radiation-stained", "cratered", "tectonic-scarred",
        "cloud-banded", "eroded",
    ),
    # A gas giant has no crust to crater and a comet no sky to band with cloud: a
    # "cloud-banded comet" was drawn as a planet.
    "gas world": (
        "pristine", "cloud-banded", "vapour-shrouded", "storm-lashed", "storm-scarred",
        "lightning-laced", "radiation-stained", "sun-bleached",
    ),
    "small body": (
        "pristine", "weathered", "scorched", "ice-encrusted", "dust-caked", "sun-bleached",
        "vacuum-pitted", "radiation-stained", "cratered", "eroded", "impact-scarred",
        "boulder-strewn",
    ),
    "alien artifact": (
        "pristine", "immaculate", "weathered", "corroded", "overgrown",
        "dust-caked", "ice-encrusted", "scorched", "battle-scarred",
        "sun-bleached", "soot-blackened", "vacuum-pitted", "radiation-stained",
        "half-disassembled", "inscribed", "fractured",
    ),
    "spacefarer": (
        "battle-weary", "grime-streaked", "freshly outfitted", "travel-worn",
        "exhausted", "soot-smudged", "veteran", "frost-rimed", "dust-streaked",
        "sunburnt", "scarred", "alert", "cybernetically augmented",
    ),
    "alien creature": (
        "battle-scarred", "weathered", "scorched", "sleek", "glossy", "gaunt",
        "heavily scarred", "ancient", "juvenile", "dust-caked", "frost-rimed",
        "overgrown", "sun-bleached", "moulting", "cybernetically grafted",
    ),
}


#: ``scale`` is kind-scoped for the same reason: a celestial body is never tiny
#: (the smallest is still an asteroid), a person is never colossal, and a tiny
#: starship is a toy. ``tiny`` is removed from every made thing larger than a
#: person.
SCALE_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY:  ("tiny", "small", "large", "massive"),
    "celestial body":  ("small", "large", "massive", "colossal", "planetary"),
    "space station":   ("small", "large", "massive", "colossal"),
    "starship":        ("small", "large", "massive", "colossal"),
    "wreck":           ("small", "large", "massive", "colossal"),
    "alien creature":  ("tiny", "small", "large", "massive", "colossal"),
    "alien artifact":  ("tiny", "small", "large", "massive"),
    "robot or mech":   ("tiny", "small", "large", "massive"),
    "surface vehicle": ("small", "large", "massive"),
    "spacefarer":      ("small", "large", "massive"),
}


# ``surface_detail`` is what you see at arm's length once ``material`` has said
# what the thing is made of: wear, seams, texture. Kind-scoped, because pitting
# on a hull and moulting on a hide are different observations.

_SURFACE_DETAIL_DEFAULT = (
    "pitted and scarred", "hairline seam tracery", "flaking plate",
    "panel-line grid", "welded repair seam", "dust-caked film",
)

SURFACE_DETAIL_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: _SURFACE_DETAIL_DEFAULT,
    "starship": (
        "pitted and scarred", "radiant hairline seams", "flaking ablative plate",
        "panel-line grid", "micrometeorite cratering", "welded repair plating",
        "heat-bloom staining", "riveted plate overlap", "exposed frame ribs",
        "sun-bleached plating", "layered greeble clutter",
        "polished mirror finish",
        "scored ablation streaks", "cracked ceramic seams", "fouled sensor lattice",
    ),
    "celestial body": (
        "crater pocking", "continent-wide dune seas", "fracture crazing",
        "banded strata layering", "glassy impact melt sheets",
        "sulphur crust flaking", "ice fissure networks",
        "dark basalt plains",
        "wind-scoured ridges", "layered ash bands", "fractured ice sheets",
    ),
    "space station": (
        "panel-line grid", "welded repair plating", "radiator fin ribbing",
        "micrometeorite cratering", "exposed frame ribs", "dust-caked film",
        "greeble clutter", "rust bleed streaking", "sun-bleached plating",
        "modular seam banding",
        "scuffed dock plating", "scored radiator fins", "stained panel joints",
    ),
    "alien creature": (
        "iridescent scaling", "fine bristled fuzz", "waxy sheen",
        "pebbled hide texture", "translucent veining", "moulting flake patches",
        "ridged chitin plating", "damp mucous film", "cracked mineral crust",
        "downy filament pelt", "barbed micro-spines", "honeycomb pore texture",
        "tessellated plating", "prismatic banding", "fractal branching veins",
        "oil-slick iridescence",
        "chitinous ridging", "mottled scale banding", "damp pore texture",
    ),
    "spacefarer": (
        "scuffed suit fabric",
        "dust-ingrained creasing", "worn glove leather",
        "scratched visor coating", "quilted padding ribbing",
        "frayed harness straps", "oil-stained cuffs",
        "scuffed knee panels", "cracked seal seams", "visible cybernetic implants",
    ),
    "robot or mech": (
        "brushed alloy grain", "chipped paint edges", "exposed hydraulic lines",
        "oil-weeping joints", "panel-line grid", "dented armour plating",
        "raised panel ribbing", "scuffed contact surfaces",
        "scored armour edges", "grease-streaked joints", "dented panel corners",
    ),
    "alien artifact": (
        "mirror-smooth finish", "carved concentric grooves", "pitted erosion",
        "crystalline inclusions", "weathered mineral patina", "fine fractal etching",
        "worn-soft edges", "hairline fracture crazing",
        "weathered relief banding", "chipped inlay edges", "fractal vein tracery",
    ),
    "surface vehicle": (
        "mud-caked underbody", "chipped paint edges", "dented panel work",
        "scratched canopy", "grit-worn surfaces", "welded repair plating",
        "dust film", "exposed frame tubing",
        "scored underbody plating", "mud-packed undercarriage seams", "chipped edge trim",
    ),
    "wreck": (
        "flaking ablative plate", "corrosion blooming",
        "overgrown with alien flora", "torn plate curling", "soot scoring",
        "salt crust encrustation", "fungal mat growth", "sand-scoured polish",
        "ice fracture crazing", "stripped frame exposure",
        "corroded seam lines", "flaking paint layers", "fractured panel edges",
    ),
    # A gas giant has no crater pocking; the solid groups fall through to the
    # kind pool, declared in scope_fallthrough.
    "gas world": ("banded strata layering",),
}


# ``COUNT_POOL`` is the one vocabulary all four count fields share -- appendages,
# emitters, armament and sensors. It is the only pool whose values carry a
# leading article, and deliberately so: these are not noun phrases, they are the
# engine's **composition** vocabulary, the left-hand half of "a pair of ion
# thrusters". Every validator that rejects a leading article must exempt the
# count fields, which it can detect from ``FieldSpec.renders_with``.
#
# Word tokens, never digits: "6 engines" is a caption, "six engines" is a
# description, and only one of those gets drawn.
#
# Uniform weights on purpose. Engine count and eye count are two of the five
# things the F5 gate wants visibly different across twenty seeds, so a
# distribution that favours "a pair of" is working against the point of the pack.

COUNT_POOL: tuple[str, ...] = (
    "a single",
    "a pair of",
    "three",
    "four",
    "six",
    "eight",
    "a dozen",
    "rows of",
    "banks of",
    "a ring of",
    "a cluster of",
    "a fan of",
    "a constellation of",
)

# ``COUNT_POOL`` above is the full vocabulary. It is not what any single field
# draws from, and treating it as one flat pool for all four count fields was a
# real defect rather than a simplification. The reported symptoms:
#
#   "banks of targeting monocles"    -- a person, wearing banks of anything
#   "a dozen spinal railguns"        -- spinal means there is one spine
#   "a fan of energy carbines"       -- a person holding a fan of rifles
#   "a dozen ..., a dozen ..., a constellation of ..."  -- all in one entity
#
# Two things were wrong. The **collective** quantifiers ("banks of", "rows of",
# "a constellation of") describe an industrial array and are false of anything
# person-sized, whatever is being counted. And **weapons** are counted small in
# every register: a warship has four spinal railguns or it has a battery, never
# a dozen of an item whose name says there is one.
#
# So the vocabulary is split by what is being counted *and* by what is carrying
# it. Nothing is added to the pools; the values are the same words, allotted.
# The last symptom -- the same quantifier twice in one entity -- is
# ``distinct_within_entity`` below, not a pool question.

#: Plain numerals. True of anything, at any scale.
_COUNT_FEW: tuple[str, ...] = ("a single", "a pair of", "three", "four", "six")

#: The numerals plus the shapes a *body* makes: a ring of eyes, a cluster of
#: spines, a fan of fronds. No "banks of" or "rows of" -- those are racking.
_COUNT_ORGANIC: tuple[str, ...] = _COUNT_FEW + (
    "eight", "a cluster of", "a fan of",
)

#: The organic count vocabulary plus a ring, which is a real and good image on
#: an emitter ("a ring of ion thrusters") and a tic on an eye or a limb.
_COUNT_EMITTER_ORGANIC: tuple[str, ...] = _COUNT_ORGANIC + ("a ring of",)

#: Everything, including the industrial arrays. For hulls, stations and worlds:
#: things big enough that a constellation of anything is plausible.
_COUNT_ARRAY: tuple[str, ...] = COUNT_POOL

#: ``_COUNT_ARRAY`` without the ring. A ring of thrusters is a real image; a
#: ring of limbs or eyes is the tic the ring motif measures.
_COUNT_ARRAY_NO_RING: tuple[str, ...] = (
    "a single", "a pair of", "three", "four", "six", "eight",
    "a dozen", "rows of", "banks of", "a cluster of", "a fan of",
    "a constellation of",
)

#: What a weapons fit is counted in, for every kind. A battery is expressed by
#: naming the battery, never by putting a dozen in front of a spinal mount.
_COUNT_WEAPONS: tuple[str, ...] = ("a single", "a pair of", "three", "four", "six", "eight")

#: Which vocabulary each kind counts in. A **dict literal, not a comprehension
#: or a helper call**: ``scripts/builtin_options.py`` reads these pools by
#: parsing this file rather than importing it -- which is what keeps a
#: maintainer's private local additions out of any committed document -- and
#: its evaluator understands literals and earlier names and deliberately
#: nothing else. A tidier helper here is unreadable there, and that script's
#: own error message says to widen the evaluator only as a last resort.
_COUNT_BY_KIND: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: _COUNT_FEW,
    "starship": _COUNT_ARRAY,
    "space station": _COUNT_ARRAY,
    "celestial body": _COUNT_ORGANIC,
    "wreck": _COUNT_ARRAY,
    "alien creature": _COUNT_ORGANIC,
    "spacefarer": _COUNT_FEW,
    "robot or mech": _COUNT_FEW,
    "alien artifact": _COUNT_FEW,
    "surface vehicle": _COUNT_FEW,
}

#: How a *count* is spoken depends on what is being counted. A matched pair of
#: boots is never "eight"; a worn fitting is never "six". The kind keys below
#: survive as the **stranger path** only: every noun this pack authors carries a
#: cardinality class, so its own group always wins the scope chain, and a kind
#: key is reached only by a foreign-genre noun this pack has never heard of.
_COUNT_PAIR = ("a single", "a pair of")
_COUNT_WORN = ("a single", "a pair of")

#: What each cardinality class may draw. Spread into all four count pools below,
#: and named by ``value_cardinality`` on the noun side, so the class exists in
#: both tables or in neither. Declared here rather than derived at construction
#: because ``scripts/builtin_options.py`` reads these pools by *parsing* this
#: file: a key that only appears once the pack is built is a key it cannot see,
#: and the reader has to agree with the pack field for field.
#:
#: Each class is a statement about the world, not a size band:
#:
#:   a lone part      -- there is one. A prow, a tail, an ion tail, a halo.
#:   a matched pair   -- bilateral. Wings, hands, boots, flippers, sponsons.
#:   a worn fitting   -- carried on a suit; a person wears one or two of anything.
#:   a drive unit     -- propulsion, and therefore directional: above four, the
#:                       thrust ends up on more than one face of the hull.
#:   a small set      -- a handful, bolted on where there is room.
#:   a limb set       -- limbs, which is where a high count is the point.
#:   a body row       -- repeated down a body: photophores, spines, eye-spots.
#:   an array fitting -- panelling, seams, strips, windows. Genuinely many.
#:   a ringed array   -- an array fitting that also reads well as a ring.
#:   a satellite      -- in orbit around the subject. Past two it stops reading
#:                       as orbit and starts reading as decoration stuck on.
CARDINALITY_COUNTS: dict[str, tuple[str, ...]] = {
    "a lone part": ("a single",),
    "a matched pair": _COUNT_PAIR,
    # "It has a single membranous wing": a living body's wings and flippers come in twos.
    "a body pair": ("a pair of",),
    "a worn fitting": _COUNT_WORN,
    "a drive unit": ("a single", "a pair of", "three", "four"),
    "a small set": ("a single", "a pair of", "three", "four", "six"),
    "a limb set": ("a single", "a pair of", "three", "four", "six", "eight"),
    # A walking body on "a single spindly leg" (#684's lithovore).
    "a leg set": ("a pair of", "three", "four", "six", "eight"),
    "a body row": ("a single", "a pair of", "three", "four", "six", "eight",
                   "a cluster of", "a fan of"),
    "an array fitting": ("a single", "a pair of", "three", "four", "six", "eight",
                         "a dozen", "rows of", "banks of", "a cluster of", "a fan of",
                         "a constellation of"),
    "a ringed array": ("a single", "a pair of", "three", "four", "six", "eight",
                       "a dozen", "rows of", "banks of", "a ring of", "a cluster of",
                       "a fan of", "a constellation of"),
    "a satellite": ("a single", "a pair of"),
    "a long arm": ("a single",),
    "a hand weapon": ("a single",),
    "a spinal mount": ("a single",),
}

APPENDAGE_COUNT_POOLS: dict[str, tuple[str, ...]] = {
    **_COUNT_BY_KIND,
    **CARDINALITY_COUNTS,
    "starship": _COUNT_ARRAY_NO_RING,
    "space station": _COUNT_ARRAY_NO_RING,
    "celestial body": _COUNT_ORGANIC,
    "wreck": _COUNT_ARRAY_NO_RING,
}
SENSOR_COUNT_POOLS: dict[str, tuple[str, ...]] = {
    **_COUNT_BY_KIND,
    **CARDINALITY_COUNTS,
    # A figure has two hands: armament and sensors each cap at one, so the
    # pair together can never put more than two objects in them.
    "spacefarer": ("a single",),
    "starship": _COUNT_ARRAY_NO_RING,
    "space station": _COUNT_ARRAY_NO_RING,
    "celestial body": _COUNT_ORGANIC,
    "wreck": _COUNT_ARRAY_NO_RING,
}
EMITTER_COUNT_POOLS: dict[str, tuple[str, ...]] = {
    **_COUNT_BY_KIND,
    **CARDINALITY_COUNTS,
    "alien creature": _COUNT_EMITTER_ORGANIC,
    "wreck": ("a single", "a pair of", "three"),
}
#: Weapons are counted small everywhere, so one pool serves every kind; the
#: kind keys stop a mech carrying eight of anything.
ARMAMENT_COUNT_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: _COUNT_WEAPONS,
    **CARDINALITY_COUNTS,
    "robot or mech": ("a single", "a pair of"),
    "surface vehicle": ("a single", "a pair of"),
    "alien creature": ("a single", "a pair of", "three", "four"),
    "spacefarer": ("a single",),
}


# ---------------------------------------------------------------------------
# Cardinality -- how many of a thing there can be, decided by the thing
# ---------------------------------------------------------------------------
#
# A count field's scope chain asks its noun before it asks the kind, so the
# machinery to let a noun answer this has always been here. What was missing was
# the answer: with the nouns unclassified the question fell through to the kind,
# and a kind cannot answer it. "drive pod" and "luminous hull seam" are both
# ``emitters`` on a ``starship``, so both could draw "a dozen" -- and a model
# draws a dozen nacelles as engine bells at *both ends* of the hull, which is the
# "it would fly backwards" report. "six shepherd moonlets" is drawn as six balls
# stuck to the planet; "six halo crowns" as a shrub of rings.
#
# Every class is a real statement about the world, not a size band:
#
#   a lone part      -- there is one. A prow, a tail, an ion tail, a halo.
#   a matched pair   -- bilateral. Wings, hands, boots, flippers, sponsons.
#   a worn fitting   -- carried on a suit; a person wears one or two of anything.
#   a drive unit     -- propulsion. Directional, so a count above four puts
#                       thrust on more than one face of the hull.
#   a small set      -- a handful, bolted on where there is room.
#   a limb set       -- limbs, which is where a high count is the *point*.
#   a body row       -- repeated down a body: photophores, spines, eye-spots.
#   an array fitting -- panelling, seams, strips, windows. Genuinely many.
#   a ringed array   -- an array fitting that also reads well as a ring.
#   a satellite      -- something in orbit around the subject. At most two read
#                       as moons; more read as decoration stuck to the surface.
#
# ``a long arm``/``a hand weapon``/``a spinal mount`` are the weapon classes: a
# figure has two hands and a spine is singular by definition.


def _cardinality(*groups: tuple[str, tuple[str, ...]]) -> dict[str, str]:
    """Invert ``(class, values)`` pairs into the ``{value: class}`` map.

    Authored by class because that is how the judgement is actually made -- you
    decide "these are all bilateral" once -- and stored by value because that is
    what the expansion and the validator both need to look up.
    """
    out: dict[str, str] = {}
    for class_name, values in groups:
        for value in values:
            if value in out:
                raise ValueError(
                    f"{value!r} is in two cardinality classes "
                    f"({out[value]!r} and {class_name!r}); a value has one"
                )
            out[value] = class_name
    return out


_CARDINALITY_APPENDAGES = _cardinality(
    ("a lone part", (
        "stepped command tower", "ventral armour fin", "armoured sensor mast",
        "angled deflector plate", "rear engine cowling", "docking collar ring",
        "accretion arc", "anchoring base flange", "dorsal armour ridge",
        "drifting debris cluster", "dust lane", "dust tail", "equatorial band",
        "filter stalk", "folding ramp", "grapple line spool", "ion tail",
        "ionisation front", "prehensile tongue", "regolith scraper plate",
        "rooted frond cluster", "solar wind tail", "spined tail club",
        "storm band filament", "sweeping arc", "tidal ridge", "tidal stream",
        "thin orbiting debris ring", "torn engine mount", "torn hull flap", "whip tail",
        "segmented balancing tail",
    )),
    ("a matched pair", (
        "stern stabiliser vane", "ballast tank blister",
        "accretion spiral arm", "canard fin", "spin counterweight module", "heavy drill arm",
        "gauntleted hand", "grasping pincer",
        "hinged fin panel", "hinged panel wing", "rock-cutting claw arm",
        "magnetic boot", "engine pylon",
        "plasma welding head", "sample drill arm", "sampling probe arm", "shield mount arm",
        "spiral fluke",
        "repulsor stabiliser vane",
        "sponson pod", "stabiliser fin", "stabiliser outrigger", "swept fin",
        "telescoping manipulator", "tool harness arm", "tool turret arm",
        "ventral stabiliser fin", "welding torch arm",
    )),
    ("a body pair", ("feathered wing", "folding fin membrane", "membranous wing", "muscular flipper", "paddle fin")),
    ("a worn fitting", (
        "cybernetic arm",
        "articulated exo-limb", "backpack thruster pod", "magnetic safety clamp",
        "marker pouch", "prosthetic arm", "shoulder optic boom",
        "utility manipulator arm",
    )),
    ("a small set", (
        "hull-flush turret blister", "angled heat-sink fin", "pressurised observation blister",
        "antenna mast", "boom arm",
        "cryovolcanic plume", "debris streamer", "docking boom", "drydock cradle arm",
        "fin", "folding tool arm", "folding vane", "gantry arm", "ice plume", "mooring arm",
        "pressurised connector tube",
        "prominence loop", "rock spire", "roof sensor pod",
        "service gantry arm", "sheared fin",
    )),
    ("a limb set", (
        "articulated arm", "articulated manipulator arm", "barbed tentacle",
        "chitinous scythe arm", "swivelling sensory stalk", "gripping foot pad",
        "hooked claw arm", "hydraulic limb", "jointed limb",
        "prehensile tentacle", "sucker-lined arm", "grasping foreclaw",
    )),
    ("a leg set", ("jointed crawler leg", "spindly leg")),
    ("a body row", (
        "ciliated ribbon", "coronal streamer", "drifting filament", "dust spoke",
        "ejecta ray", "energy wisp", "filamentary tendril", "flare ribbon",
        "folded petal plate", "jutting crystal fin", "radial fin", "rotating spoke",
        "spore vent frond", "trailing plasma tendril",
    )),
    ("an array fitting", (
        "bent frame girder", "collapsed hull girder", "peeled hull-skin strip",
        "docking spar", "exposed hull frame", "projecting spar", "projecting vane",
        "snapped hull girder", "spar",
        "strut", "peeled-back armour plate", "twisted hull girder",
    )),
    ("a satellite", (
        "clumped ringlet", "hovering fragment",
        "orbiting shell segment", "suspended orbiting shell",
    )),
)

_CARDINALITY_EMITTERS = _cardinality(
    ("a lone part", (
        "embedded star cluster", "halo band", "ionisation front", "pulsing aura",
        "crackling discharge arc", "radiant core", "radiant core aperture",
    )),
    ("a matched pair", (
        "auroral band", "auroral curtain", "forward light strip", "lightning band",
        "plasma jet", "radiant polar jet", "aft light strip",
    )),
    ("a worn fitting", (
        "backpack thruster vent", "collar light strip", "chest indicator panel",
        "glove beacon", "helmet beacon", "helmet visor strip", "shoulder beacon",
        "suit seam piping", "suit status strip", "cutting tool emitter",
        "wrist console panel",
    )),
    ("a drive unit", (
        "drive pod", "drive plume nozzle", "drive plume vent",
        "drive thruster nozzle", "exhaust nozzle", "fusion torch nozzle",
        "propulsor ring vent", "reactor exhaust port", "thruster nozzle",
        "thruster vent", "flush-set drive coil band",
    )),
    ("a small set", (
        "accretion streamer", "arc welding emitter", "arc welding port",
        "beacon strobe", "coronal discharge arc",
        "cryovolcanic plume vent", "discharge spire",
        "dust plume vent", "geyser vent",
        "optic emitter", "plasma vent", "power core window",
        "reactor core window",
        "reactor vent",
        "signal mast beacon", "docking guide light", "antenna tip beacon",
        "hangar mouth light bar",
        "storm discharge arc", "sublimating ice fissure",
        "volcanic vent", "dust plume", "outgassing plume", "sunward tail streamer",
    )),
    ("a body row", (
        "bioluminescent organ", "ember-hot fissure",
        "emissive fracture line", "emissive glyph band", "emissive wisp",
        "heat-pit organ", "incandescent eye-spot", "lava fissure",
        "luminous flank slit", "luminous inlay vein", "luminous sac",
        "luminous stripe", "luminous ventral patch", "phosphorescent tendril",
        "photophore", "pulsing node", "radiant frill", "radiant gas filament",
        "resonance filament", "spiracle vent", "vent pore",
    )),
    ("an array fitting", (
        "arc discharge coil",
        "battery cell window", "beacon strip", "cooling vent slot", "discharge coil",
        "docking beacon", "heat radiator panel",
        "heat sink grille", "joint seam beacon", "joint seam strip",
        "luminous hull seam", "luminous window band", "navigation light",
        "observation deck window strip", "running light",
        "radiator panel", "radiator seam",
        "running beacon", "seam beacon", "seam strip",
        "status indicator band", "vent port",
    )),
    ("a ringed array", (
        "hover skirt emitter", "ion thruster", "manoeuvring thruster",
        "manoeuvring vent",
    )),
)

_CARDINALITY_ARMAMENT = _cardinality(
    ("a lone part", (
        "armoured ram plate", "barbed stinger", "bone club tail", "hooked beak",
        "mine-clearing roller", "roof turret", "venom barb", "warped railgun housing",
    )),
    ("a matched pair", (
        "acid spray gland", "arm-mounted repeater", "blade mount", "crushing pincer",
        "flame projector", "forward autocannon", "gauss rifle mount",
        "grenade launcher", "hull-mounted repeater", "micro-missile cell",
        "mine dispenser", "missile pod",
        "missile rack", "mounted cannon", "needle gun mount", "particle beam cannon",
        "particle repeater mount", "plasma cannon", "plasma coil cannon",
        "rail-driver turret", "raking talon", "rocket rack",
        "serrated mandible", "shoulder cannon", "stun emitter", "rotary plasma repeater",
        "weapon pod", "whip lash tendril", "wrist blade",
    )),
    ("a small set", (
        "fused weapon blister",
        "acid spore sac", "beam emitter", "beam projector", "boarding tube launcher",
        "burst cannon muzzle", "cracked missile cell", "defence turret",
        "empty missile cradle", "energy discharge", "energy projector",
        "irritant spore sac", "jammed turret mount", "kinetic gatling mount",
        "kinetic launcher",
        "mine field launcher", "mineral shard burst", "missile array",
        "missile battery", "missile cell", "point-defence cluster",
        "point-defence turret", "projectile battery", "railgun emplacement",
        "sheared cannon mount", "shield pylon",
        "turreted beam cannon",
    )),
    ("a body row", (
        "gripping fang", "quilled ridge", "stinging filament", "venom spine",
    )),
    ("a long arm", (
        "shoulder-braced arc lance", "plasma charge harness",
        "magnetic slug thrower", "back-slung plasma lance",
    )),
    ("a hand weapon", (
        "holstered plasma caster", "neural stun rod", "vibro-blade",
        "gauntlet-mounted arc emitter",
    )),
    ("a spinal mount", ("mass driver", "spinal railgun")),
)

_CARDINALITY_SENSORS = _cardinality(
    ("a lone part", (
        "forward lidar blister", "roof optic turret",
        "bent sensor boom", "split detector fairing", "cracked scanner dome",
        "crushed sensor fairing", "forward radar plate", "forward scanner dome",
        "fouled lidar pod", "fouled sensor pod", "optic dome", "long sensor snout",
        "optical telescope tube", "roof-mounted sensor pod", "roof scanner dome",
        "scanner dome", "sensor crown", "sensor mast", "shattered antenna dish",
        "smooth sensory dome", "snapped periscope tube", "telescope tube",
    )),
    ("a matched pair", (
        "antenna whisker", "audio pickup horn", "compound eye", "cybernetic eye",
        "echo dish", "branching feeler", "gas-detection intake", "heat-pit eye",
        "interferometer boom", "lateral line groove", "lidar pod", "listening horn",
        "multispectral optic", "optic stalk", "optical implant", "sensor fin",
        "slit pupil eye", "tympanic membrane",
    )),
    ("a worn fitting", (
        "neural-link eyepiece",
        "bioscanner cuff", "optic goggle", "forearm data-pad scanner",
        "sensor gauntlet", "shoulder optic pod", "signal locator", "targeting monocle",
        "wrist scanner",
    )),
    ("a small set", (
        "acoustic pickup grille", "antenna dish", "antenna mast", "antenna vane",
        "dead sensor blister", "deep-field array", "gravimetric detector", "mast-mounted array",
        "observation blister",
        "passive sensor pod", "proximity sensor fin", "radar plate", "receiver dish",
        "resonance detector", "flat scanner panel", "seismic probe plate", "sensor blister",
        "signal decoder dish", "stripped antenna stub", "telescope array panel",
        "thermal pickup plate",
    )),
    ("a body row", (
        "chemical probe frond", "chemoreceptor frond", "field-sensing node",
        "glyph-reading facet", "light-sensing patch", "listening slot",
        "magnetite node", "pinhole eye", "pit membrane array", "polarisation vane",
        "recessed optic", "scanning aperture", "sensory pit", "stalked eye",
        "surveying prism", "vibration-sensing pad", "watching facet",
        "whisker filament",
    )),
    ("an array fitting", ("array panel", "phased array panel")),
)

CARDINALITY: dict[str, dict[str, str]] = {
    "appendages": _CARDINALITY_APPENDAGES,
    "emitters": _CARDINALITY_EMITTERS,
    "armament": _CARDINALITY_ARMAMENT,
    "sensors": _CARDINALITY_SENSORS,
}


#: Every control field's groups. The four count-noun fields are absent on
#: purpose: their groups ARE their cardinality classes, and ``GenrePack``
#: expands ``value_cardinality`` into them. Declaring a count noun's group here
#: as well would put a value in two groups, which the scope validator rejects --
#: which is the point, because two tables of the same fact drift.
POOL_GROUPS: dict[str, dict[str, tuple[str, ...]]] = {
    "subkind": SUBKIND_GROUPS,
    "environment": ENVIRONMENT_BANDS,
}


# ---------------------------------------------------------------------------
# Todo 10 -- situations and relations: the action layer
# ---------------------------------------------------------------------------
#
# ``situation`` is what an entity is *doing*. Every value is an **action in
# progress**, authored as a participial phrase that can be appended to the
# entity's clause: not "docked" and not
# "damaged". A static state is already covered twice over by ``condition`` and
# ``surface_detail``; what neither of those can do is make a picture look like a
# moment rather than a museum exhibit.
#
# **Every value opens with a gerund**, without exception, and a test enforces
# it. That is both the authoring rule that keeps a state from being smuggled in
# as an action ("under boarding assault" became "repelling a boarding assault")
# and the renderer's guarantee: one comma and the phrase attaches to any entity
# reference, in any slot, with no per-value special casing.
#
# Kind-scoped, because the verb has to fit the noun: a station cannot flee and a
# planet cannot board anything. A ``_default`` fall-through is authored as well,
# and it is not decoration -- it is the **cross-genre path**. The scene node owns
# situations, so a fantasy entity wired into a sci-fi scene gets its situation
# from this pack under a kind this pack has never heard of; ``pool_for`` reads
# through to ``_default`` and the entity acts instead of standing still.
#
# Two wording traps, both hit while authoring:
#
# * "venting atmosphere from a torn flank" is the plan's own example and it
#   cannot be authored as written -- ``atmosphere`` is on the rendering denylist
#   (it bans atmospheric haze, but a substring scan cannot tell the two apart).
#   The ship vents *vapour*, which is also what actually gets drawn.
# * Negation slips in through the back door in an action phrase: "with no lights
#   showing", "seams that were not there". Both were caught and rewritten to
#   name what *is* there. See ``prompt-data-never-negate``.
#
# **A situation must be legible in one still frame, from outside the subject,
# without an actor the scene has not described.** Three tests, all of which must
# pass:
#
# 1. *Camera* -- is there something to see? Sound, radio, temperature, intent and
#    elapsed process are not visible. "humming at a pitch that carries through the
#    deck" is a sentence about a deck nobody can see.
# 2. *Actor* -- does it need someone the prompt has not described? A small,
#    plural, incidental actor is fine, because a model draws it as background:
#    "being mined by a swarm of salvage drones" renders. A large, singular,
#    off-frame one is not: "being bombarded from orbit" renders as nothing, or as
#    an invented fleet.
# 3. *Frame* -- does it fit in one shot? "running a supply line between domes" is
#    a journey; "pulling up beside a supply dome" is a shot.
#
# The gerund rule still holds and is still tested; this is the rule about *what*
# the gerund may be. Only the frame-meta half is mechanical --
# ``tests/validate_data.py`` rejects a value naming its own invisibility, and the
# other two tests are enforced by review.

_SITUATION_DEFAULT = (
    # The cross-genre fall-through: true of anything that can be in a scene at
    # all, so a foreign-genre entity still acts.
    "drifting slowly through the void",
    "coming apart along one long seam",
    "advancing across open ground",
    "ducking low and backing away",
    "crossing the open ground",
    "being examined by a survey drone",
    "standing over the smoking wreckage of a downed skiff",
    "rising from a low crouch",
    "unfolding from a resting pose",
    "leaning into the wind",
    "hanging motionless in the open",
    "waiting at the edge of the clearing",
    "breaking apart after a stray meteoroid strike",
    "shattering under a stray meteoroid strike",
    "fleeing in a hard turn",
    "flaring in a single hard pulse",
    "tearing loose from a docking clamp",
    "moving out into the open",
)

#: The **needs-free core** of a kind's action pool. Every value here is true in
#: any place, so a subkind-group key that points at the core survives the band
#: floor in every environment the group can be drawn in. A value that names a
#: place it needs belongs in the specific tail instead, where ``value_needs``
#: can gate it.
_SITUATION_STARSHIP_COMMON = (
    "running dark past a derelict",
    "matching course with a slower cargo starship",
    "sweeping a searchlight across a hull",
    "rolling to present its armoured flank",
    "opening its forward launch bay doors",
    "passing in front of a banded amber moon",
    "crossing a star field in silhouette",
    "holding formation with two escorts",
    "drifting with its engines cold",
    "flashing a signal beacon in a slow pattern",
    "trailing a thin wake of particles",
    "turning its flank to a banded world",
    "sweeping the terrain below with a scanning beam",
    "settling into a parking orbit",
    "sweeping the dark ahead with a pale scanning beam",
    "launching a probe from a nose bay",
    "decelerating on a long plume",
    "running a course through a debris field",
    "holding position over a landing pad",
    "breaking up under a barrage along its central hull",
    "slewing hard as a hull section tears away",
    "punching through a debris curtain at speed",
    "cracking open along a seam in the hull",
    "spinning out with a thruster stuck open",
    "spinning down out of the sky with a thruster stuck open",
    "slewing low over the ground as a hull section tears away",
    "dumping fuel in a spreading cloud",
    "breaking in half across a failing frame",
    "shuddering under a direct hit",
)

_SITUATION_CELESTIAL_CORE = (
    "drifting across a star field",
    "hanging at a steep angle against the stars",
    "wearing a faint halo",
    "dimming behind a dust lane",
    # Round XII: needs-free world actions, so a rare world still has a pool to
    # draw from and the group floor holds.
    "swelling in slow pulses across its face",
    "settling into a slower spin",
    "rotating through a slow cycle",
    "tilting slowly on its axis",
    "turning its night side toward a distant sun",
    "paling along one flank",
    "flickering across its whole disc",
    "shedding a thin veil of gas",
    "darkening slowly along one edge",
)
_SITUATION_WORLD_SHARED = (
    "eclipsing a smaller companion",
    "breaking apart under tidal stress",
    "casting a curved terminator across its face",
    "towing a tiny lumpy moonlet",
    "standing in silhouette against a nebula",
    "trailing a captured asteroid in a long arc",
    "drawing debris into a slow orbit around itself",
    "shimmering faintly at its poles",
)
_SITUATION_SOLID = (
    "erupting a plume from a polar rift",
    "cracking open along a widening rift",
    "capping its poles in frost",
    "splitting into two drifting halves",
    "hurling a debris plume into orbit",
    "splitting along a molten rift that runs across its whole face",
    "losing a vast plume of vapour into space",
    "erupting a column of lava that arcs out into space",
    "erupting in a vast plume of molten rock from a fresh impact",
    "throwing a ring of ejecta into orbit after a giant impact",
    "cracking apart as a rust-red companion moon grazes it",
    "shedding its outer crust in a spreading debris ring",
    "being torn into a stream of debris by a passing star",
)
_SITUATION_GAS = (
    # A giant captures comets too (Shoemaker-Levy 9); a black hole alone was
    # too rare a subject for the act to be drawn at the gate's sample size.
    "capturing a comet into a tightening spiral",
    "flaring an aurora over the pole",
    "crossing its disc with a dark band",
    "being mined by a swarm of salvage drones",
    "flickering with lightning across a whole hemisphere",
    "swallowing a small ochre moon in a single pass",
    "trailing an infalling comet across its face",
    "churning a storm oval wider than a moon",
    "swallowing a comet in a flash across its cloud tops",
    "shedding a ring of ice from its equator",
    "bursting a new storm up through its cloud bands",
    "crackling with lightning storms along its cloud bands",
    "venting a plume of ice crystals from a polar storm",
    "rippling with spiral storms after a comet strike",
    "drawing a pale-violet moon apart into a new ring",
    "flaring vast auroras over both poles",
    "shedding a long tail of gas toward a nearby star",
    "herding a scatter of small moons across its face",
    "carrying the dark disc of a transiting moon across its cloud bands",
)
_SITUATION_SMALL = (
    "splitting along a deep fissure system",
    "venting geysers along a fracture line",
    "trailing a band of debris",
    "trailing an ion tail across the void",
    "drifting through a debris field",
    "shedding plates into a slow debris trail",
    "trailing a sharp-edged band of debris",
    "splitting open as it spins too fast",
    "spraying chunks of ice from a fresh impact",
    "breaking into a string of fragments along its orbit",
    "shattering under a mining charge",
    "tumbling end over end past a larger world",
    "outgassing plumes of vapour from a sunward crack",
    "trailing a long twin tail of dust and gas",
    "flaring into a coma of dust as it warms",
    "being bored into by automated drill rigs",
)
_SITUATION_STELLAR = (
    "shedding its outer shell in a slow detonation",
    "collapsing into a spreading shock front",
    "detonating in a shell of expanding gas",
    "brightening along one hemisphere",
    "throwing off a corona of charged particles",
    "trailing a veil of ionised gas",
    "hurling a looping prominence far off its surface",
    "tearing a stream of plasma from a companion star",
    "swelling as its outer layers boil away",
    "blasting a coronal mass ejection toward a nearby world",
    "flaring hard enough to scour a nearby ochre moon",
    "consuming an orbiting planet in a long streamer of fire",
    "sweeping a pulsar beam across the dust around it",
    "shedding a ring of gas from its equator",
    "erupting in a storm of sunspots across its face",
)
_SITUATION_STELLAR_POLAR = (
    "pulsing in a slow rhythm",
    "projecting a beam from its pole",
    "flinging a jet from its poles",
)
_SITUATION_SINGULARITY = (
    "drawing a spiral of infalling dust",
    "warping the star field around its rim",
    "projecting a beam from its pole",
    "flinging a jet from its poles",
    "tearing a passing star into a long spiral stream",
    "swallowing a starship caught in its accretion disc",
    "shredding a wandering planet into its disc",
    "firing twin plasma beams from its poles",
    "flaring as a cloud of debris spirals in",
    "flickering as a shattered moon crosses its event horizon",
    "wrapping a torn nebula into its disc",
    "capturing a comet into a tightening spiral",
)
_SITUATION_BINARY = (
    "flaring as its two cores spiral closer",
    "merging its two cores in a single detonation",
    "trading a bridge of plasma between its two stars",
)
_SITUATION_NEBULA = (
    "collapsing into a spreading shock front",
    "trailing a veil of ionised gas",
    "collapsing into a ring of newborn stars",
    "igniting a cluster of new stars along its edge",
    "flaring as a star detonates inside it",
    "rippling as a shock wave crosses it",
    "being torn apart by a supernova shock front",
    "being scattered by a passing black hole",
    "streaming a long filament toward another cloud",
    # Round XII: the reach floor needs one more event worth looking at.
    "collapsing into a dense knot of newborn stars",
)
_SITUATION_DISC = (
    "drawing a spiral of infalling dust",
    "being mined by a swarm of salvage drones",
    "trailing a sharp-edged band of debris",
    "scattering into a spray of ice after an impact",
    "being gouged by a rust-brown moon plunging through its rings",
    "tearing a starship apart in a spray of ring ice",
    "raining ring debris down onto a nearby blue-green moon",
    "shedding a spray of ice fragments into space",
    "colliding two ring bands in a shower of ice",
    "splitting its rings around a shepherd moon",
    "spiralling ring particles into a gap",
    "sparkling with ice crystals where a comet crossed it",
    "twisting into a kinked ringlet",
    "rippling with spiral waves from a passing moon",
)

#: What any body can do, whatever it is made of.
_CREATURE_ANY = (
    "signalling with waves of colour along its flank",
    "tracking something overhead",
    "feeding on a wreck's power core",
    "brooding over a clutch of luminous cysts",
)
#: What a body does with its own substance: moult, uncurl, shake something off.
_CREATURE_BODILY = (
    "flaring its body wide in a threat display",
    "flexing a freshly moulted outer skin",
    "extending a cluster of feelers",
    "flattening itself against a rock",
    "shaking flakes of hardened resin from its back",
    "slamming its whole bulk down",
    "shaking off a cloud of stinging motes",
    "grazing on radiant foliage",
    "guarding a nest",
    "unfolding from a resting pose",
    "stretching after a long rest",
    "shivering along its length",
    "twitching in its sleep",
)
#: What a body does by moving through a place. A rooted or diffuse body cannot.
_CREATURE_MOBILE = (
    "breaking out of a containment field with a single lunge",
    "smashing out of a cracked specimen tank in a flood of green fluid",
    "stalking prey through the corridors",
    "dropping down out of an open ceiling vent",
    "striking at a fleeing courier starship",
    "weaving through a stand of stalks",
    "bursting through a sealed door",
    "ducking low and backing away",
    "fleeing in a hard turn",
)
#: What a body does with limbs it actually has.
_CREATURE_LIMBED = (
    "spinning a resin nest between girders",
    "rearing up on its hind limbs",
    "lashing out with a hooked limb",
    "crawling up a vertical face",
)

_SITUATION_ROBOT_COMMON = (
    "staggering as a plasma bolt scores its chassis",
    "extending a tool turret",
    "hoisting a beam into place",
    "welding a cracked hull plate back into place",
    "cutting a panel free",
    "scanning a doorway",
    "climbing over a low wall",
    "prying open a hatch",
    "raising a heavy rock drill",
    "steadying a load with an outrigger",
    "sweeping a red scanning laser across the room",
    "crouching to inspect wreckage",
    "sidestepping a rockslide pouring down a slope",
    "locking up mid-motion with a seized joint",
    "going down under a swarm of small scavenger drones",
)

_SITUATION_VEHICLE_COMMON = (
    "jolting to a halt as a stray beast bolts past",
    "lurching as one side loses power",
    "swerving as a courier drone cuts across its path",
    "rocking as a plasma bolt scores its flank",
    "cresting a rise in a cloud of dust",
    "clawing up a rocky slope",
    "sliding sideways on loose gravel",
    "parking beside a rock outcrop",
    "lowering a ramp onto sand",
    "raising a cloud of grit",
    "crawling over a field of boulders",
    "crossing a dry riverbed",
    "nosing into a cave mouth",
    "circling a landing site",
    "idling with its lights on",
    "rocking over a boulder",
    "spraying mud from its tracks",
    "braking hard at a cliff edge",
    "following a set of wheel ruts",
    "backing up to a cargo pod",
    "extending a sampling boom",
    "turning to face a dust storm",
    "churning up a spray of grit",
    "flipping onto its back on a hard turn",
    "throwing a track at speed",
    "bursting a hub against an obstacle",
    "losing a wheel at full throttle",
    "spinning out at full throttle",
    "snapping an axle on a hard landing",
    "shearing a tread on a jagged edge",
)

_SITUATION_STARSHIP = _SITUATION_STARSHIP_COMMON + (
    "emerging from a nebula",
    "fleeing through an asteroid field",
    "venting white vapour from a torn flank",
    "firing a full weapons array at a closing formation",
    "unloading cargo onto a docking arm",
    "taking on fuel from a refuelling starship's boom",
    "breaking orbit on a long burn",
    "hauling a stripped hulk in a tractor beam",
    "deploying survey drones in a spreading fan",
    "trailing smoke from one dead engine pod",
    "launching interceptors from an open bay",
    "holding station beside a survey beacon",
    "standing guard over a column of civilian starships",
    "driving through a blockade line",
    "flaring its drive coils for a jump",
    "venting a silver stream of frozen coolant into vacuum",
    "scraping a shower of sparks along a docking cradle",
    "lowering a heavy cargo frame onto flat ground beneath its belly",
    "sweeping hard through a dense storm band",
    "landing hard with its gear folding",
    "ploughing a trench through the ground on impact",
    "settling onto the water on its belly",
    "scraping along a canyon wall",
    # Shared-core actions a starship takes anywhere.
    "fleeing in a hard turn",
    "breaking apart after a stray meteoroid strike",
    "drifting slowly through the void",
)


_SITUATION_STATION = (
    "extending a long docking arm out over open space",
    "spraying a fan of glittering coolant crystals from a ruptured line",
    "extending a new module on assembly arms",
    "repelling a boarding assault at the main lock",
    "venting vapour from a ruptured central truss",
    "strobing a red beacon from its mast",
    "being stripped by a swarm of salvage drones",
    "shuttering its docks against an incoming barrage",
    "berthing rows of small spacecraft along its central truss",
    "firing point-defence into a swarm",
    "handing a cargo container across to a docked starship on a long transfer arm",
    "carrying a cage of refit scaffolding",
    "listing badly with half its hull gone",
    "turning its long truss against the light",
    "unfolding a solar array wing",
    "unfolding a vast petal array of solar mirrors",
    "releasing a volley of escape pods into the void",
    "catching a tumbling cargo starship with grappling arms",
    "extending a docking arm",
    "cycling a lock with a burst of vapour",
    "welding a new spar in place",
    "passing across the face of a planet",
    "rotating slowly with its radiators aglow",
    "opening a bank of bay doors",
    "retracting a docking boom",
    "venting a slow white plume from a stack",
    "holding a small starship in a docking cradle",
    "angling its mirrors toward a star",
    "running a cargo gantry along a rail",
    "extending a docking boom between modules",
    "drifting with its bays sealed",
    "swinging a beacon through the dark",
    "unfolding vast dull-red radiator wings",
    "lowering a maintenance platform",
    "flaring a docking guide light",
    "turning a cupola toward a nebula",
    "shearing in half along its central truss",
    "being swarmed by small starships at every docking arm",
    "tumbling out of its rotation",
    "cracking open along a docking arm",
    "breaking apart as whole modules tear away from its central core",
    "venting a faint plume of vapour from a ruptured hull seam",
    "breaking apart after a stray meteoroid strike",
)

_CREATURE_SWARMING = (
    "swarming across a hull in a moving carpet",
    "flowing across a hull as one body",
    "swarming up a docking spar",
)
_CREATURE_BURROWING = (
    "burrowing up through fractured rock",
)
_CREATURE_SOARING = (
    "wheeling in slow circles high overhead",
)

_SITUATION_SPACEFARER = (
    "kicking hard away through a cloud of stirred-up silt",
    "making first contact with open hands",
    "sealing a hull breach with a foam sprayer",
    "beckoning urgently toward an open airlock",
    "running a diagnostic on an open panel",
    "hauling a stretcher through a smoking corridor",
    "levelling their weapon at something off to one side",
    "studying a holographic star map that hangs in the air before them",
    "climbing a hull on magnetic boots",
    "taking cover behind a buckled bulkhead",
    "planting a survey marker in red dust",
    "sealing a cracked visor with tape",
    "studying a projected chart with a frown",
    "leading a boarding party through a cut hatch",
    "waking from cryo with frost still on the suit",
    "signalling a descending lander with a flare",
    "kneeling to study a fresh bootprint",
    "clamping a magnetic beacon to a deck plate",
    "welding a seam with an arc welder",
    "planting a beacon on a ridge",
    "hauling a cargo pod up a ramp",
    "keying a sequence into a console",
    "scanning a wall with a handheld",
    "strapping into a seat",
    "pushing a cart of supplies",
    "tightening a coupling with a wrench",
    "crouching behind a cargo pod",
    "chalking a mark on a wall",
    "pulling a tool from a wall rack",
    "forcing a jammed hatch open with a pry bar",
    "tying a bandage around their own forearm",
    "steadying a swaying ladder",
    "hauling a jammed hatch open",
    "cutting through a jammed airlock with a plasma cutter",
    "shouldering a buckling bulkhead back into place",
    "severing a snarl of cabling",
    "carrying a child through a smoke-filled corridor",
    "welding a torn hull seam shut in a shower of sparks",
    "running through a collapsing gantry",
    "flinching from a burst of steam from a split pipe",
    "holding an airlock door shut against boarders",
    "grabbing a handhold as the deck lurches",
    "fighting a flooding compartment",
    "straining to seal a hatch against a howling decompression",
    "clamping a cracked specimen tank shut as green fluid sprays out",
    # Round XXI: the interior acts above now need a built place, so the open
    # surface and the deep water each get acts of their own.
    "stumbling as the ground gives way underfoot",
    "skidding down a loose slope on their heels",
    "diving flat as something streaks low overhead",
    "cowering in the beam of a searchlight tower",
    "being dragged sideways by a surging current",
    "kicking back from a sudden eruption of silt",
    "prying a clinging tentacle off their helmet",
    "losing their grip on a guideline in the current",
    "shining a helmet light into the murk",
    "hauling themselves along a guideline",
    "clipping a sample bag to their belt",
    "checking a depth readout on their wrist",
    "following a trail of rising bubbles",
    "pushing off a rock ledge with one boot",
    "pressing a sensor plate against the seabed",
    # Shared-core actions a person takes anywhere.
    "ducking low and backing away",
    "advancing across open ground",
    "standing over the smoking wreckage of a downed skiff",
    "leaning into the wind",
)

_SITUATION_ROBOT = _SITUATION_ROBOT_COMMON + (
    "welding a seam along a hull plate",
    "striding through waist-deep drifts",
    "powering down into a maintenance cradle",
    "sweeping a corridor with its optics",
    "boring into rock with a heavy rock drill",
    "trading shots across an open bay",
    "planting sensor stakes in a grid",
    "rising from a half-buried crouch",
    "clearing debris from a blocked hatch",
    "hunting through the rubble for movement",
    "drilling into a wall",
    "crossing cracked ground",
    "righting itself after a fall",
    "picking itself up beside a collapsed gantry",
    # Shared-core actions a machine takes anywhere, so a limbless unit in a
    # trench still has a pool to draw from.
    "ducking low and backing away",
    "advancing across open ground",
    "unfolding from a resting pose",
    "moving out into the open",
    # Round XII: the actions below need a limb or a leg. They live in the kind
    # pool so a combat machine can take them; the stance check keeps them off a
    # tracked chassis, and the role conflicts keep them off a civil one.
    "levelling its shoulder cannon",
    "pulling a damaged unit to cover",
)

_SITUATION_ARTIFACT = (
    # An artifact doing something quiet read as boring; these are loud (924 batch).
    "firing a beam of white light straight up into the sky",
    "hurling a survey rover through the air",
    "opening a shimmering rift beside it",
    "raising the dust around it into a spinning funnel",
    "shedding a crust of dust as it moves",
    "projecting a chart of unmapped space",
    "drawing debris into a slow orbit around itself",
    "lifting a halo of loose boulders to circle slowly around itself",
    "casting a crisp geometric grid across the surrounding stone",
    "splitting open to bathe a kneeling xenoarchaeologist in light",
    "pulsing light through its veins as a survey drone scans it",
    "being uncovered by a lone prospector brushing away the dust",
    "spilling light from a widening crack as a suited explorer recoils from it",
    "hanging above a perfectly round crater it has carved into the ground",
    "drifting through a debris field",
    "being circled by scanning drones",
    "throwing arcs of lightning at an approaching survey rover",
    "pulsing in slow waves that ripple across the ground around it",
    "hurling back a suited salvager who tried to cut into it",
    "sinking into the dust it rests on",
    "being guarded by a flight of sentry drones",
    "hovering just above a plinth",
    "brightening seam by seam as a survey drone sweeps it with light",
    "unfolding into a ring of thin crystal petals",
    "sitting inside a cordon of flashing quarantine beacons",
    "drawing a spiral of dust into orbit",
    "pulsing in a slow rhythm",
    "floating above a ruined floor",
    "projecting a column of light that a suited explorer stares up into",
    "lying cracked open beside a dead survey drone",
    "throwing a pattern of alien glyphs across everything around it",
    "hovering above a fallen plinth",
    "shedding flakes of light over a kneeling explorer",
    "standing amid a circle of stones",
    "unfolding its panels as a suited explorer lays a gloved hand on it",
    "spinning up a cloud of fragments",
    "settling onto a stone plinth",
    "rising out of the ground beneath a startled prospector's feet",
    "tearing open along a line of light",
    "pulling a spiral of loose rubble toward its base",
    "standing amid rubble drifting slowly upward around its base",
    "snuffing out the work lights set up around it one by one",
    "bursting in a wave of light",
    "collapsing into a singularity",
    "drawing loose debris through the air toward itself",
    "pulling a survey drone toward itself in a crackle of force",
    "cracking the ground beneath it",
    "pulling a descending lander out of the sky",
    # Shared-core actions an artifact takes anywhere.
    "flaring in a single hard pulse",
    "shattering under a stray meteoroid strike",
    "hanging motionless in the open",
)

_SITUATION_VEHICLE = _SITUATION_VEHICLE_COMMON + (
    "towing a string of cargo pods over rough ground",
    "pulling up beside a supply dome",
    "fording a shallow methane channel",
    "dropping a line of cargo pods off its rear ramp",
    "spinning a track in loose scree",
    "racing a storm front toward shelter",
    "charging across open ground with its ramp raised",
    "nosing through a cloud of stirred-up silt",
    "edging down a crater wall at a steep angle",
    "drilling a core sample from the bedrock",
    "hovering low over broken ground",
    "waiting with its ramp down and cabin open",
    "climbing a dune ridge at full throttle",
    "kicking up a long dust plume",
    "taking hits from a ridge line",
    "churning through a muddy flat",
    "sliding down a scree slope",
    "nosing over a sharp crest",
    "reversing out of a gully",
    "dropping toward a landing pad on its belly thrusters",
    "cutting through a dust storm at low altitude",
    "plunging through a sheet of thin ice",
    "rolling down a slope out of control",
    "ramming a barricade at full speed",
    "skimming low over a cloud bank at full speed",
    # Shared-core actions a vehicle takes anywhere.
    "advancing across open ground",
    "ducking low and backing away",
    "moving out into the open",
    "crossing the open ground",
)

_SITUATION_WRECK = (
    "settling deeper into the sand",
    "breaking up as it falls",
    "being stripped by a swarm of salvage drones",
    "hanging at a steep angle against the stars",
    "sheltering a nest of hull-borers",
    "scraping against the rock it landed on",
    "shedding plates into a slow debris trail",
    "being sliced open by the cutting beams of small drones",
    "disappearing under a creeping fungal mat",
    "being surveyed by a drifting inspection drone",
    "leaking a slick across the water",
    "collapsing under its own weight",
    "spilling its contents across the ground",
    "spilling a fan of debris down a slope",
    "catching the light along a torn edge",
    "slumping as a spar gives way",
    "breaking apart in a slow avalanche",
    "shedding a slab of plating as it settles",
    "spilling a wave of debris across the ground",
    "resting deep in the crater it gouged",
    "tearing open along a rusted seam",
    "pinning a salvage drone beneath a buckled plate",
    "giving way under a salvage drone's cutting beam",
    "sending a slide of rubble and debris down the slope below it",
    "buckling as its main girder gives way",
    "splitting down its length as a hull plate tears away",
    "tearing open along a frost-welded seam",
    "crumbling into a field of drifting debris",
    # Shared-core actions a wreck takes anywhere.
    "coming apart along one long seam",
    "shattering under a stray meteoroid strike",
    "being examined by a survey drone",
)

# --- Task 4 situation families ---
_SITUATION_EVA = (
    "tumbling away from a hull after a suit-thruster failure",
    "firing suit thrusters to halt a slow spin",
    "clinging to a spinning hull plate",
    "tumbling end over end after a snapped safety line",
    "shielding a cracked visor from a spray of debris",
    "manoeuvring through a debris field on suit thrusters",
    "tumbling end over end with a thruster pack jammed open",
    "carrying an unconscious crewmate in a sealed suit",
    "being struck by a tumbling fragment of hull",
    "cutting a boarding grapple loose in open vacuum",
    "clinging to the outside of a tumbling escape pod",
    "sealing a hull breach from the outside",
    "planting a magnetic beacon on a drifting asteroid",
    "pushing off from a hull toward a drifting cargo pod",
    "catching a drifting survey drone in both arms",
    "sweeping a helmet beam across a derelict hull",
    "signalling a distant rescue lander with a flare",
    "grabbing a spinning toolkit before it drifts away",
    "bracing against the kick of a rivet driver",
    "watching a starship burn past at close range",
    "letting a damaged survey drone tumble away into the dark",
    "drifting beside a shattered viewport",
)
_SITUATION_DRONE_SPACE = (
    "dodging a tumbling hull fragment",
    "tumbling into a debris cloud after a glancing collision",
    "wrenching loose from a magnetic clamp",
    "shielding a stranded spacewalker from a spray of debris",
    "spinning up a cutting beam against a derelict hull",
    "scanning a drifting wreck with a fan of sensor beams",
    "guiding a cargo pod in a tractor beam",
    "latching onto a hull with magnetic grapples",
    "welding a plate over a hull breach",
    "deploying a spread of smaller sensor drones",
    "shepherding a drifting survey drone back to its bay",
    "sweeping a sensor beam across a field of debris",
    "sealing a cracked viewport with a foam spray",
    "chasing a spinning fragment through the debris",
    "firing a short thruster burst to hold position",
)
_SITUATION_WRECK_FALL = (
    "breaking up as it falls through the cloud tops",
    "shedding burning plates as it falls",
    "spinning down through a lightning front",
    "dropping through the cloud tops in two pieces",
    "trailing smoke as it drops through a storm band",
    "tumbling end over end through the clouds",
)
_SITUATION_VEHICLE_SKY = (
    "punching through the top of a storm band",
    "weaving through towering cloud columns at speed",
    "diving through a break in the cloud tops",
    "racing a lightning front across the cloud tops",
    "fighting a crosswind above the cloud tops",
    "punching through a curtain of rain",
    "skimming the top of a storm band",
)
_SITUATION_VEHICLE_FLOOR = (
    "settling onto a landing pad on its thrusters",
    "lowering its ramp onto a deck",
    "rolling to a stop in a hangar bay",
    "idling beside a cargo stack",
    "parking between two cargo containers",
    "resting on a maintenance cradle",
)
_SITUATION_DRONE_SKY = (
    "sweeping a sensor beam through a storm band",
    "riding a thermal column above the cloud tops",
    "losing altitude in a downdraft",
    "being struck by a lightning discharge",
    "sheltering in the lee of a cloud bank",
)
_SITUATION_DRONE_GROUND = (
    "driving a survey stake into the ground",
    "crawling across a cracked plain",
    "scanning a fresh borehole over broken ground",
    "anchoring itself against a dust storm",
)


_SITUATION_DRONE_TRENCH = (
    "passing a vent chimney",
    "running a sonar sweep along the trench floor",
    "collecting samples from a mineral chimney",
)
_SITUATION_WRECK_SPACE = (
    "drifting end over end through the void",
    "trailing a slow cloud of hull fragments",
    # A drone pinned under a plate needs a floor to be pinned against (#694).
    "turning slowly to show a gaping hole torn in its side",
    "venting a last glittering plume of frozen air",
)



_CREATURE_JAWED = (
    "clamping its jaws shut with a crack",
    "snapping at a passing spark",
    "spitting a stream of caustic bile",
    "lowering its jaws to drink",
    "pressing its jaws to the ground",
    "dragging a kill toward its burrow",
    "feeding on a torn carcass",
    "snapping at the air in a sudden strike",
    "lunging with its jaws flung wide",
    "dragging a survivor into the dark",
    "spreading a hood of skin",
    "tearing into a fallen hull",
)
_CREATURE_SPINED = (
    "spreading a fan of spines",
    "raising a crest of quills",
)
_CREATURE_GILLED = (
    "fanning a set of gill frills",
)
#: A swimmer under an ice moon's crust breaks through it, as a submersible does.
_CREATURE_UNDER_ICE = ("surfacing through a sheet of ice",)
_CREATURE_SPORING = (
    "shedding spores in a slow cloud",
    "releasing a slow drift of spores",
    "shaking loose a cloud of spores",
)
_CREATURE_COILED = (
    "coiling its body into a tight spiral",
    "curling into a defensive coil",
)
#: A body with no jaw still engulfs, splits and surges: the event floor for the
#: jawless creature groups, which cannot take the jawed actions.
_CREATURE_ENGULFING = (
    "swelling to twice its size",
    "thrashing violently in place",
    "surging over a barricade in one wave",
    "spreading its membranes wide in a flat fan",
    "spreading across a landing platform",
)


#: A diffuse or void body drifts, streams and pulses; it has no limb to reach with.
_CREATURE_DRIFTING = (
    "curling into a tight knot of light",
    "streaming away in a long luminous ribbon",
    "enveloping a drifting hull plate",
    "pulsing in slow waves of light",
    "spreading into a thin luminous veil",
    "drawing a thread of light out of a passing comet",
    "shifting through a spectrum of colours",
    "folding its body inward in a slow pulse",
    "seeping through a bulkhead in slow tendrils",
    "trailing a long ribbon of ionised gas",
    "paling to a soft sheen",
    "gathering itself out of a drifting veil",
    "sweeping a wide arc of light across a hull",
    "reaching a thin strand of light toward a drifting survey probe",
    "wrapping around a derelict's hull",
    "flickering across a whole hull",
)
#: A rooted body reaches, snaps and engulfs; it cannot stalk, burrow or flee.
_CREATURE_ROOTED = (
    "unfurling a ring of luminous fronds",
    "snapping shut in a sudden spasm",
    "lashing out with stinging fronds",
    "curling its fronds inward around its prey",
    "reaching out a ring of tendrils",
    "snapping shut around a small struggling creature",
    "unfurling into a broad fan",
    "drawing its tendrils tight around itself",
    "spreading into a broad mat",
    "unfurling a snare of sticky filaments",
    "settling into a slow pulse",
)
_SITUATION_ROBOT_LIMBED = (
    "shielding a crouching colonist from falling debris",
    "hauling a jammed blast door open",
    "holding a collapsing wall up with its shoulders",
    "burying its fist in a bulkhead",
    "tearing a hatch off its hinges",
    "carrying an injured crewmember",
    "lifting a cargo container overhead",
    "rising from a low crouch",
)


_SITUATION_DRONE_SKY2 = (
    "tumbling out of control after a lightning strike",
    "being flung into a cloud bank by a gust",
    "sweeping a sensor beam across the cloud tops",
    "riding a thermal updraft over a storm band",
    "holding station against a crosswind",
)
_SITUATION_DRONE_TRENCH2 = (
    "losing buoyancy and settling into the silt",
    # The cargo-arm act went indoors; the trench keeps its event floor.
    "tumbling end over end in a surge from a vent chimney",
    "drifting between vent chimneys",
    "hovering to draw a sample with a probe",
)
_SITUATION_DRONE_EVENT2 = (
    "being crushed in a rockfall",
    # A cavern keeps an event of its own now the cargo arm needs a hangar (#1183).
    "veering away from a rockslide pouring down the slope",
    "digging itself out of a drift",
)
_SITUATION_VEHICLE_SKY2 = (
    "stalling nose-up in a violent crosswind",
    "pulling up hard out of a canyon dive",
    "burning through re-entry in a sheath of plasma",
)
_SITUATION_VEHICLE_FLOOR2 = (
    "settling onto a landing platform",
    "rolling to a stop inside a hangar",
    "extending a boarding ramp onto a deck",
    "opening its cargo bay onto a loading pad",
    "waiting on a launch platform",
    "holding position beside a docking cradle",
)


_SITUATION_VEHICLE_FLYING = (
    "banking hard away from a toppling rock spire",
    "losing a lift-pod panel in a violent gust",
    "breaking up in a violent gust",
    "crash-landing on its belly in a spray of dust",
    "soaring above a canyon on its gravlift pods",
    "releasing a spread of survey probes over the plain",
    "tipping one lift pod over a volcanic vent",
    "shaking in the turbulence above a storm",
    "skimming through an ash plume to take samples",
    "gliding in to land beside a supply dome",
    "riding a rising thermal in a slow spiral",
)
_SITUATION_DRONE_INDOOR = (
    "rolling along a corridor on a maintenance run",
    "ascending a maintenance shaft",
    "waiting beside a sealed hatch",
    "sweeping a corridor with its optics",
    "docking at a charging cradle",
)
_SITUATION_ROBOT_TRENCH = (
    "rolling along a trench floor",
)
_SITUATION_VEHICLE_SUBMERGED = (
    "cracking its hull under crushing pressure",
    "trailing a stream of bubbles from a breach",
    "being gripped by a tentacled creature",
    "surfacing through a sheet of ice",
    "recovering a probe from the seabed",
    # Round XIII: the aqueous/combustion rule took a burning situation out of
    # every submerged place, which dropped this pool under the event floor.
    # Replaced with events that belong down here rather than by relaxing it.
    "blowing ballast in a rush of silt",
    "cutting a snarl of cable away with a manipulator",
    "tilting hard as a vent plume slams into its flank",
    "punching through a curtain of rising bubbles",
)


_SITUATION_DRONE_INDOOR2 = (
    "being crushed by a closing hatch",
    "being knocked from its cradle by a swinging cargo arm",
)
_SITUATION_VEHICLE_FLOOR3 = (
    "slamming into a landing platform in a burst of dust",
    "folding its landing struts on contact",
    "skidding to a stop against a bulkhead",
    "tearing loose from a tie-down clamp",
)


_SITUATION_SINGULARITY_EXTRA = (
    "pulling a stream of gas into a tight knot",
    "spitting a stream of particles from its poles",
    # Round XII: the reach floor needs one more event worth looking at.
    "swallowing a nearby star in a single gulp",
)
_SITUATION_DISC_EXTRA = (
    "sweeping a gap clean of ring particles",
    # Round XII: the reach floor needs one more event worth looking at.
    "rippling in slow waves across its bands",
)


# Round XIV additions. Declared as named tuples ahead of the literal below,
# never appended to the dict afterwards: ``scripts/builtin_options.py`` reads
# pools with ``ast`` and cannot see a later subscript assignment.
#: Replacements for the acts this round deleted. A machine that "loses a tool
#: arm in a hard strike" or "collapses in a shower of parts" had no cause in the
#: frame and read as a droid falling apart on its own; a wreck that was
#: "sparking" or "burning" read as live. These keep each pool above its floor
#: with events a single frame can show.
_MACHINE_EVENTS = (
    "swerving hard around a sudden obstacle",
    "slipping through a closing gap at full speed",
    "recoiling from a sudden burst of light",
)
_DRONE_ACTS = _MACHINE_EVENTS + (
    "turning a slow circle to map its surroundings",
    "swerving around a startled courier",
    "chirping an alarm at a sleeping mechanic",
)
_ROBOT_RETREAT = ("recoiling from a snapping arc of electricity",)
_ROBOT_ACTS = _ROBOT_RETREAT + (
    "shoving through a heap of fallen rubble",
    "turning to follow a sudden movement",
)
_WRECK_ACTS = (
    "rolling slowly to show a torn-open flank",
    "turning slowly inside a halo of its own debris",
    "being cut apart by a lone salvager in a hardsuit",
    "resting on its side against a ridge",
    "being picked over by a pair of salvage drones",
    "lying half-buried under drifted dust",
    "turning slowly to show its gutted interior",
    "lying in two pieces across a shallow valley",
    "settling slowly onto its side",
)
#: A wreck in mid-air only falls: round XXIII gated its resting acts out of the
#: cloud layers, and these keep the sky from repeating itself.
_WRECK_FALL_ACTS = (
    "plunging toward the surface in a long smoking arc",
    "shedding a trail of torn wiring as it falls",
    "spiralling slowly as it falls",
    "breaking in half as it falls",
    "trailing a long plume of black smoke as it falls",
    "venting sparks from a torn seam as it falls",
    "rolling slowly onto its back as it falls",
    "plunging toward the surface bow-first",
    "scattering loose debris as it falls",
    "dragging a torn-off hull plate behind it as it falls",
    "tumbling slowly as it falls through thin air",
    "shedding its last intact spar as it falls",
    "coming apart in slow pieces as it falls",
)
#: Variety kept by adding: the deletions above cost the station, starship and
#: wreck pools measurable entropy against ``main``, so each gets legible acts
#: with a cause in the frame and no second plume.
_STATION_ACTS = (
    "extending a boarding bridge to a docked starship",
    "releasing a string of cargo pods on a slow drift",
    "rotating a sensor array toward the far stars",
    "guiding a small starship into an open docking bay",
    "spreading a swarm of repair drones across its hull",
    "spinning its habitat ring up to speed",
    "trailing a long plume of escaping air from a ruptured module",
)
_STARSHIP_ACTS = (
    "towing a crippled courier starship in a tractor beam",
    "recovering a probe into a side bay",
    "passing close along a derelict's flank",
    "arriving out of a jump in a ripple of distortion",
    "swinging hard around a tumbling asteroid",
)
#: A rooted creature and a diffuse being indoors lost their drone-snaring and
#: hull-crossing acts to the rules below, so each gets acts it can have in any
#: room -- variety is kept by adding, never by relaxing a floor.
_ROOTED_ACTS = ("snapping every frond open at once",)
#: What a rooted body does with its own substance: a crystal lattice was
#: "shaking flakes of hardened resin from its back".
_CREATURE_ROOTED_BODILY = (
    "extending a cluster of feelers", "shivering along its length",
    "unfolding from a resting pose", "flaring its body wide in a threat display",
    "twitching in its sleep",
)
_DIFFUSE_ACTS = (
    "scattering into a swarm of drifting motes",
    "reforming out of a scatter of drifting motes",
    "pouring through a narrow gap like a liquid",
    "wrapping itself around a flickering light fitting",
    "swelling to twice its size in a single pulse",
)

#: Round XV: what a starship does at a planet's surface. The fleet manoeuvres
#: below need open space, so these keep a grounded ship something to be doing.
_STARSHIP_SURFACE_ACTS = (
    "lifting off in a blast of kicked-up grit",
    "skimming low over broken ground at speed",
    "descending onto a cleared landing site",
    "idling on the ground with its ramp lowered",
    "kicking up a wake of dust on a low pass",
    "firing its braking thrusters above a landing site",
    "waiting on a scorched landing apron",
    "powering up on a cracked landing apron",
    "climbing hard under flak from a ground battery",
    "venting coolant steam onto the ground after landing",
    "rising slowly on vertical thrusters",
    "touching down hard in a spray of loose rock",
    "banking low over a ridge line",
    "swinging its nose round to face a rising storm front",
)

#: Round XXIX: a void-order priest had a chapel and a monastery but no rite. Each
#: rite names who it is for, so the priest is never just standing in a chapel.
_SITUATION_VOID_RITES = (
    "sliding a shrouded body into an open airlock as mourners kneel",
    "swinging a smoking censer over a kneeling crew",
    "anointing a kneeling marine's helmet with oil",
    "blessing a docked starship with both arms raised",
    "kneeling to give last rites to a wounded crewman",
)

_OWN_WARSHIP_CLASS = (
    "running out its gun batteries",
    "swinging its main battery onto a distant target",
    "holding station at the head of a battle line",
    "taking a volley that blows plating from its flank",
    "launching a screen of decoy flares",
    "limping out of a battle trailing torn debris",
)

_OWN_HAULER_CLASS = (
    "hauling a string of cargo containers behind it",
    "swinging a loaded container clear on a cargo arm",
    "venting spent coolant in a long white stream",
    "easing a heavy load out of its open cargo bay",
    "shedding a loose container that tumbles away",
    "lumbering under the weight of its cargo racks",
)

_OWN_PASSENGER_CLASS = (
    "extending a long boarding gantry",
    "turning slowly with crowds at its promenade windows",
    "launching a string of small round escape pods from its flank",
    "unfolding a broad sunshield over its passenger decks",
    "shepherding a pair of escort fighters alongside",
    "drawing in its docking arms before departure",
)

_OWN_SURVEY_CLASS = (
    "unfurling a sensor array as long as its hull",
    "launching a marker beacon onto an asteroid",
    "mapping a cratered surface below with a fan of scanning beams",
    "trailing a line of sampling probes",
    "swinging its dish array toward a faint signal",
    "pulling back from a sudden debris storm",
)

_OWN_RUNNER_CLASS = (
    "thrusting hard with every engine at full",
    "slipping quietly out of a crowded dock",
    "jinking between two pursuing patrol cutters",
    "jettisoning its cargo to gain speed",
    "hiding in the lee of a tumbling asteroid",
    "swapping its transponder plate in a hurried refit",
)

_OWN_COURIER = (
)

_OWN_BIOSHIP = (
    "flexing its hull ribs with a slow pulse",
    "sealing a hull wound with fresh resin",
    "shedding a curl of old hull skin",
    "opening a mouth-like bay to swallow a smaller vessel",
    "trailing long feeding filaments behind it",
    "spawning a cluster of small seed pods",
)

_OWN_HABITAT_STATION = (
    "spinning its residential ring as a ferry docks",
    "opening its arboretum shutters to the sun",
    "taking in a pilgrim transport at its central dock",
    "running a festival ribbon of lights along its spokes",
    "sealing a breached ring section behind blast doors",
    "launching a stream of escape pods from one ring",
)

_OWN_INDUSTRIAL_STATION = (
    "swinging a heavy gantry arm over a half-built hull",
    "pouring molten ore into a slag shield",
    "feeding a refuelling line to a docked fuel hauler",
    "spitting sparks from a row of welding arms",
    "cutting a scrapped hull into sections",
    "suffering a refinery blast that tears open a tank farm",
)

_OWN_MILITARY_STATION = (
    "training its gun turrets on an approaching vessel",
    "launching a patrol flight from its hangar bays",
    "sweeping the void with a cluster of sensor dishes",
    "running its searchlights along a prison block",
    "loosing a warning salvo across an intruder's bow",
    "going to alert with its blast shutters closing",
)

_OWN_SCIENCE_STATION = (
    "aiming a great telescope mirror at a far star",
    "releasing a weather probe on a slow descent",
    "launching a sampling probe into a planet's upper air",
    "running a test burst through a field coil",
    "lowering a climber pod along its elevator spine",
    "venting a seeded cloud from a row of nozzles",
)

_OWN_COMMAND_CREW = (
    "giving orders over a crackling comm channel",
    "signing a cargo manifest on a datapad",
    "presenting sealed credentials to an envoy",
    "studying a tactical display with folded arms",
    "saluting a departing honour guard",
    "tallying stacked supply cases with a hand scanner",
)

_OWN_FLIGHT_CREW = (
    "running a pre-flight check on a docked lander",
    "plotting a course over a holographic star chart",
    "patching a sparking power coupling",
    "climbing down from a cockpit hatch",
    "coaxing a stalled engine back to life",
    "swapping a burnt-out circuit board",
)

_OWN_SOLDIER = (
    "advancing behind a deployable shield",
    "kicking open a jammed bulkhead door",
    "pinning down attackers from behind a barricade",
    "checking a fallen comrade for a pulse",
    "stripping and cleaning a service weapon",
    "counting off a squad at a boarding hatch",
)

_OWN_SCHOLAR = (
    "bagging a sample with gloved care",
    "sketching a strange fossil in a notebook",
    "brushing dust from a carved alien glyph",
    "peering into a specimen jar",
    "dressing a wound on an injured comrade",
    "unrolling a hand-drawn map of an alien valley",
)

_OWN_FRONTIER_FOLK = (
    "haggling over a heap of salvage",
    "panning a stream of grit for ore",
    "hauling a tarp off a stash of contraband",
    "pegging out a homestead claim with marker posts",
    "prying a valuable panel off a derelict hull",
    "stacking supply tanks beside a prefab hut",
)

_OWN_ALIEN_PEOPLE = (
    "performing a greeting rite with raised palms",
    "chanting before a carved ancestral pillar",
    "trading carved tokens across a low table",
    "daubing clan sigils onto a carved pillar",
    "sounding a long curled horn",
    "inspecting a stranger's landed vessel from a cautious distance",
)

_OWN_VOID_ORDER_PRIEST = (
    "blessing a departing vessel with a lifted hand",
)

_OWN_TENTACULAR = (
    "prying open a sealed container with its tentacles",
    "tasting the air with a curled tentacle tip",
    "changing colour in slow ripples along its skin",
    "wrapping a tentacle around a jutting rock",
    "squeezing its body through a narrow gap in the rocks",
    "dragging itself forward by its tentacles",
)

_OWN_SEGMENTED = (
    "grooming its antennae with its forelegs",
    "snapping its mandibles in warning",
    "sealing a clutch of brood sacs into a crevice",
    "rearing up with its forelegs spread",
    "moulting out of a split old shell",
    "stringing silk lines between two rocks",
)

_OWN_VERMIFORM = (
    "bursting up through the ground in a spray of rock",
    "looping itself into a defensive circle",
    "swallowing loose stones as it moves",
)

_OWN_WINGED = (
    "preening its wing membranes",
    "mantling its wings over a fresh kill",
    "diving on prey with its wings folded",
    "riding a thermal in slow circles",
    "shrieking a long territorial call",
    "landing on a jagged outcrop",
)

_OWN_CLOUD_GRAZER = (
    "scooping up a swarm of tiny fliers in its gaping mouth",
    "wheeling away as a smaller hunter snaps at its wing",
    "bursting up through a bank of cloud",
    "folding both wings and plunging through a bank of cloud",
    "sheltering a calf beneath one outspread wing",
    "gliding at the head of a small flock of its own kind",
    "drifting asleep on outspread wings",
)

_OWN_REEF_GRAZER = (
    "pulling its head into its shell as a hunter strikes",
    "ramming a rival with the rim of its shell",
    "bursting up out of the silt in a brown cloud",
    "ripping up a clump of luminous weed in its mouth",
    "nibbling a stalk of luminous weed",
    "carrying a garden of luminous polyps on its shell",
    "rowing itself over the sea floor with its flippers",
    "resting half buried in silt with its eyes showing",
)

_OWN_AQUATIC = (
    "herding a swarm of tiny swimmers into a tight ball",
    "spiralling up out of the depths after a fleeing swimmer",
    "sifting the silt with its snout",
    "hanging motionless in the current",
    "flaring its fins in a threat display",
    "darting into a crevice in the rocks",
)

_OWN_AMORPHOUS = (
    "oozing over a fallen cargo container",
    "splitting into two quivering masses",
    "dissolving a scrap of metal inside itself",
    "pulling itself up a wall in a slow sheet",
    "pooling flat to slide under a door",
    "sprouting a dozen probing pseudopods",
)

_OWN_SESSILE_GROWTH = (
    "unfurling a new frond toward the sun",
    "releasing a burst of spores",
    "closing its petals around a trapped scuttler",
    "creeping a tendril across the ground",
    "cracking a rock with a swelling root",
    "budding a cluster of glassy new shoots",
)

_OWN_QUADRUPEDAL = (
    "grazing on a patch of lichen",
    "snorting and tossing its head in warning",
    "leading a calf across open ground",
    "rolling in the dust to scratch its back",
    "locking horns with a rival",
    "settling down to rest on its belly",
)

_OWN_UPRIGHT_HUNTER = (
    "stalking low through tall growth",
    "sniffing a fresh trail on the ground",
    "dragging a kill back toward its den",
    "leaping onto a cargo container with its claws spread",
    "standing over a fallen rover with its jaws open",
    "sharpening its claws on a rock",
)

_OWN_VOID_DWELLER = (
    "grazing on a drifting ice cloud",
    "spreading a gauzy membrane as wide as a hangar",
    "drifting alongside a passing hull",
    "curling into a ball as a debris storm passes",
    "calving a small bud from its side",
    "engulfing a tumbling escape pod whole",
    "veering away as a starship's engines flare",
)

_OWN_RADIAL_FORM = (
    "creeping across a rock on its many arms",
    "prying a shell open with its arms",
    "regrowing a severed spine",
    "spinning on its axis to face a threat",
    "clamping itself flat against a boulder",
    "everting its stomach over its prey",
)

_OWN_STONE_FEEDER = (
    "grinding a boulder down in its jaws",
    "licking a vein of salt from a cliff",
    "swallowing a fist-sized gemstone",
    "chewing through a girder",
    "spitting out a stream of chewed rubble",
)

_OWN_CASTE_SWARM = (
    "passing thick nectar mouth to mouth along a line",
    "building a resin tower grain by grain",
    "forming a living bridge across a gap",
    "guarding the mouth of its nest in ranks",
    "swarming over an intruding rival",
    "carrying larvae to a deeper chamber",
)

_OWN_MIMIC_BODY = (
    "shifting its skin to match the rock beside it",
    "unfolding from what looked like a cargo container",
    "luring prey with a flower-like frond",
    "holding perfectly still among the debris",
    "peeling away from a wall it was mimicking",
    "copying the outline of a nearby suited figure",
)

_OWN_FILTER_SWARM = (
    "straining a cloud of drifting motes",
    "closing into a tight sphere",
    "streaming through a broken vent",
    "thinning into a wide feeding veil",
    "clotting around a leaking pipe",
    "swirling around a startled technician",
    "closing over a struggling crewman's helmet",
)

_OWN_SYMBIOTIC_BODY = (
    "recoiling from a sudden burst of light",
    "passing a nutrient bulb from rider to host",
    "separating briefly into two bodies",
    "turning its two heads in opposite directions",
    "shielding its smaller partner with its shell",
    "rejoining its partner with a wet click",
    "feeding its partner a strip of lichen",
)

_OWN_BROODING_COLONY = (
    "splitting a cyst to free a hatchling",
    "pulsing as a new brood ripens inside",
    "sealing a brood chamber with fresh resin",
    "releasing a cloud of tiny larvae",
    "swelling over a trapped scavenger",
    "warming its brood with a slow shiver",
)

_OWN_DIFFUSE_BEING = (
    "condensing into a shape that mimics a figure",
)

_OWN_HEAVY_CHASSIS = (
    "lifting a cargo container in both arms",
    "bracing itself to discharge its shoulder cannon",
    "shouldering aside a wrecked vehicle",
    "venting heat from its back radiators",
    "stomping deep prints into soft ground",
    "hammering a support pylon into the ground",
)

_OWN_STATIC_UNIT = (
    "sweeping a doorway with a scanning beam",
    "sounding a shrill alarm",
    "swivelling its sensor head toward a sound",
    "deploying a pair of armoured shutters",
    "projecting a flickering warning glyph",
    "standing powered down beside a gate",
)

# Round XXXII
_OWN_BEAST_MACHINE = (
    "lunging at an armoured raider",
    "snarling over a fallen armoured raider",
    "biting a small survey drone in half",
    "lowering its head to scan a trail",
    "standing guard over a wounded salvager",
    "pulling a trapped miner out of fallen rubble",
    "shaking a cloud of dust from its plating",
    "curling up around a heat vent to recharge",
    "shoving a metal supply case twice its size",
    "leaping over a wide crack in the ground",
)

_OWN_VOID_FRAME = (
    "wrenching open the hull of a crippled starship",
    "bolting a hull plate onto a half-built starship",
    "lifting a dead engine block out of a wreck",
    "crossing a starship's hull on magnetic clamps",
    "catching a tumbling escape pod in both hands",
    "launching off a hull on a burst of plasma",
    "slicing a wrecked hull apart with a plasma cutter",
    "boosting through tumbling wreckage with its thrusters flaring",
)

#: It lives on a hull, so every act of it has one underfoot.
_OWN_HULL_CRAWLER = (
    "clamping itself flat as debris streaks past",
    "clinging on as plasma bolts streak past",
    "crawling out of a jagged hole in the plating",
    "chasing a smaller robot across the plating",
    "pulling a stranded spacewalker back to the hull",
    "prying a blinking mine off the plating",
    "gripping the plating as the engines flare",
    "peeling back a buckled hull plate",
    "welding a seam in the plating with a blinding arc",
    "climbing over the rim of a starship's engine bell",
    "sweeping a sensor beam along the plating",
    "carrying a spare hull plate on its back",
    "scraping frost off a viewport",
    "bolting an antenna mast onto the plating",
    "clamping down a loose cargo container",
    "scanning a jagged impact crater in the plating",
    "unbolting a cracked sensor dome from the plating",
    "clinging motionless with its lights dimmed",
    "shielding a spacewalker from streaking debris",
    "plugging a split seam as vapour pours out of it",
)
_HULL_CRAWLER_SHARED = (
    "welding a plate over a hull breach",
    "sealing a cracked viewport with a foam spray",
)

_OWN_WAR_MECH = (
    "slicing through a wrecked starship with a long energy blade",
    "bracing behind a battered shield as plasma bolts burst against it",
    "streaking through wreckage with its back thrusters blazing",
    "firing twin arm cannons at an attacking starship",
    "tearing the engine off an attacking starship",
    "bursting out through the side of an exploding starship",
    "twisting aside as a missile streaks past its shoulder",
    "firing a volley of missiles from its shoulder launchers",
    "punching through the armour of an attacking starship",
    "shielding a small starship from a storm of debris",
    "cutting a spinning asteroid in half with an energy blade",
    "diving head first toward a burning starship",
    "charging forward with an energy lance levelled",
    "pushing a crippled starship clear of a debris field",
    "drawing a long energy blade from its back",
    "levelling a long rifle at a distant starship",
    "kicking off a drifting asteroid",
    "carrying a rescued escape pod against its chest",
    "flying at the head of a wedge of small fighter starships",
    "drifting lifeless among wreckage with its eyes dark",
    "floating guard beside a huge starship",
)

_OWN_MOON_FORTRESS = (
    "firing one enormous beam of light out of its largest crater",
    "firing its gun towers at a swarm of tiny attacking starships",
    "shuddering as explosions ripple across its craters",
    "launching a stream of tiny starships like specks of light",
    "swallowing a tiny captured starship into its hangar mouth",
    "breaking open along a molten crack that splits it in two",
    "blasting itself out of orbit on a cluster of colossal engines",
    "being struck by a huge tumbling asteroid",
    "pouring a river of molten rock out of a broken crater",
    "flaring every one of its windows alight at once",
    "dwarfing a passing fleet of tiny starships",
    "drawing in a long line of tiny cargo starships",
    "sweeping a searchlight beam across a tiny drifting starship",
    "shedding a long stream of grey dust and broken rock",
    "opening a pair of vast armoured gates in its surface",
    "raising a shimmering energy shield around itself",
    "bleeding a plume of white vapour from a punctured crater",
    "towing a tiny wrecked starship on a tractor beam",
    "eclipsing a blazing star",
    "hanging dark and silent with a single window alight",
    "turning slowly to show the city hollowed into its far side",
)

_OWN_MEGASTRUCTURE = (
    "trailing a slow stream of broken plating",
    "turning slowly around a small white star",
    "being swarmed by tiny construction starships",
    "dwarfing a passing fleet of starships",
    "venting a plume of molten rock from a breached section",
    "splitting open along a seam of molten metal",
    "powering up section by section after a long silence",
    "casting its outline across the face of a star",
    "drawing a stream of plasma off a nearby star",
)

_OWN_RAIL_CRAFT = (
    "easing to a stop beside a crowded platform",
    "racing along an elevated guideway",
    "fending off raiders climbing over its roof",
    "throwing up a curtain of grit as it brakes",
    "leaping a gap blown in its guideway",
    "punching through a barricade across its guideway",
    "leaning into a long curve at full speed",
    "letting a stream of passengers down onto the platform",
    "jolting as its rear carriage breaks loose",
    "pulling a string of sealed freight wagons",
    "being looked over by a flight of repair drones",
    "braking hard as a signal beacon flashes red",
    "waiting with its boarding steps lowered",
    "shuddering as an explosion rips through its rear carriage",
    "hauling a stalled engine behind it",
    "hurtling past a burning signal mast",
    "venting coolant steam along the platform",
    "standing cold and silent with its windows smashed",
    "crackling with arcs along its guide coils",
    "outrunning a pursuing patrol drone",
)

#: What a machine beast can do with no hands: the robot core minus its lifting and welding.
_SITUATION_BEAST_MACHINE = (
    "staggering as a plasma bolt scores its chassis",
    "scanning a doorway",
    "climbing over a low wall",
    "sidestepping a rockslide pouring down a slope",
    "locking up mid-motion with a seized joint",
    "going down under a swarm of small scavenger drones",
    "hunting through the rubble for movement",
    "crossing cracked ground",
    "righting itself after a fall",
    "ducking low and backing away",
    "advancing across open ground",
    "unfolding from a resting pose",
    "moving out into the open",
    "powering down into a maintenance cradle",
    "sweeping a corridor with its optics",
    "digging itself out of a drift",
    "being crushed in a rockfall",
)

# Round XXXIII
_OWN_SHATTERED_PLANET_EV = (
    "bleeding molten rock from its exposed core",
    "shedding vast slabs of crust into space",
    "flinging a long arc of burning rubble into space",
    "grinding its broken halves together in a shower of molten rock",
    "swallowing one of its own fragments in a burst of molten rock",
)
_OWN_SHATTERED_PLANET_ACT = (
    "dragging a long belt of its own rubble behind it",
    "burning from within through a maze of molten cracks",
    "dwarfing a tiny salvage fleet picking over its rubble",
)
_OWN_RACING_POD_EV = (
    "swinging wide around a rock spire",
    "overtaking a rival racer on the inside of a turn",
    "scraping flanks with a rival racer at full speed",
    "clipping a marker pylon in a shower of sparks",
    "skidding sideways as one engine flames out",
    "leaping off a ridge at full throttle",
    "tumbling end over end across open ground",
    "threading a narrow gap between two rock spires",
    "trailing black smoke from a burning engine",
    "bursting through a curtain of blown dust",
    "streaking past a line of holographic course markers",
    "losing a stabiliser fin at full speed",
    "swerving around the burning wreck of a rival racer",
)
_OWN_RACING_POD_ACT = (
    "hugging the ground at full throttle",
    "throwing up a long wall of grit behind it",
    "waiting on the start line with its engines rumbling",
    "being swarmed by small repair drones at a pit stop",
    "venting a cloud of coolant steam",
    "easing across a finish line strung with lights",
    "settling onto its landing skids",
    "coasting to a halt with one engine dead",
    "rising off its skids as its engines spool up",
)
_OWN_BARTENDER_EV = (
    "setting a drink alight with a spark from its finger",
    "catching a thrown flask before it lands",
    "hoisting a brawling alien off the floor by the collar",
    "ducking as plasma bolts smash the flasks behind it",
    "saving a swaying tower of glasses",
    "locking up mid-pour with a drink overflowing",
)
_OWN_BARTENDER_ACT = (
    "pouring a luminous blue drink into a tall glass",
    "sliding a full glass along a counter",
    "juggling three metal flasks",
    "carrying a tray of drinks at shoulder height",
    "polishing a tall glass with a cloth",
    "stirring a layered drink with a long spoon",
    "dropping smoking ice into a row of glasses",
    "stacking glasses into a tall pyramid",
    "shaking a drink over its shoulder",
    "balancing a full tray on one hand",
    "leaning over a counter to hear an order",
    "lining up a row of tiny glasses",
    "wiping down a long counter",
    "pouring from two bottles at once into one tall glass",
)

_OWN_WHEELED_TRACKED = (
    "grinding up a steep scree slope",
    "fording a shallow stream in a spray of water",
    "towing a stalled rover behind it",
    "churning its wheels deep in mud",
    "laying a line of survey stakes behind it",
    "cresting a dune with its wheels spinning",
)

_OWN_ICE_RIG = (
    "boring into a solid ice face in a burst of white chips",
    "bursting out of a solid ice face nose first",
    "reversing out of a freshly bored ice tunnel",
    "cutting a deep trench through solid ice",
)

_OWN_HOVERING = (
    "skating across a frozen plain",
    "blasting a ring of dust out from under its skirt",
    "swerving hard around a rock pillar",
    "skimming over a river in a sheet of spray",
    "settling onto its landing pads",
    "racing a rival skimmer across a salt flat",
)

_OWN_LANDER = (
    "firing its retro-rockets above a landing site",
    "deploying a parachute cluster",
    "unfolding a solar array after touchdown",
    "blowing its hatch open with explosive bolts",
    "sitting scorched and smoking after a hard landing",
    "unfolding its boarding steps to the ground",
)

_OWN_LEGGED = (
    "picking its way across a boulder field",
    "stepping over a crevasse",
    "crouching low on its folded walker struts",
    "wading a fast river on its long legs",
    "climbing a terraced slope one leg at a time",
    "losing its footing on loose shale",
)

_OWN_UNDERWATER = (
    "sweeping the seabed with a sonar pulse",
    "lowering a sampling probe toward a vent",
    "venting a stream of ballast bubbles",
    "nosing along a sunken pipeline",
    "sending a marker beacon up to the surface",
    "drifting nose-down over a trench edge",
)

_OWN_HULL_WRECK = (
    "bleeding air from a slow hull breach",
    "flapping a loose hull plate on one bolt",
    "showing a faded hull name beneath scorch marks",
    "venting a thin spray of frozen coolant",
    "shedding a cloud of frozen cargo",
    "sagging under a heap of scavenged plating",
)

_OWN_STRUCTURE_WRECK = (
    "spilling torn insulation from a sheared section",
    "leaning on a buckled support strut",
    "dangling a broken drill string",
    "leaking coolant from a cracked tank",
    "creaking as a girder gives way",
    "showing rows of empty bunks through a split wall",
)

_OWN_FRAGMENT_WRECK = (
    "spinning slowly end over end",
    "trailing a cloud of glittering shards",
    "settling into a crater it made",
    "scraping along a rock as it drifts",
    "trailing a twisted strip of hull skin",
    "showing a twisted fin bent back on itself",
)

_OWN_SLAB_RELIC = (
    "humming a low note through the ground",
    "revealing a carved star map along one face",
    "standing perfectly upright in a tilted landscape",
    "shedding an old crust of dust in a sudden shiver",
    "holding a perfect reflection of distant stars",
    "sinking an inch into the ground with a boom",
)

_OWN_RING_RELIC = (
    "opening onto a field of unfamiliar stars",
    "rotating its inner ring with a deep grinding",
    "swallowing a drifting probe",
    "rippling its open surface like a pond",
    "locking its rotating sections with a clang",
    "sliding its rim symbols into a new order",
)

_OWN_VESSEL_RELIC = (
    "unsealing a seam with a hiss of ancient air",
    "frosting over as its contents cool",
    "knocking faintly from the inside",
    "sliding a lid aside by itself",
    "revealing a sleeping figure through a clearing pane",
    "tumbling slowly with its cargo locks intact",
)

_OWN_CORE_RELIC = (
    "spinning up with a rising whine",
    "projecting a slowly rotating diagram",
    "warping the dust around it into spirals",
    "drawing power from a nearby reactor in crackling arcs",
    "unfolding a shell of nested plates",
    "leaking a thin trickle of silvery fluid",
)

_OWN_SPHERE_RELIC = (
    "rolling uphill against the slope",
    "opening a ring of tiny ports across its surface",
    "hanging perfectly still at head height",
    "showing a distant world in its mirrored skin",
    "splitting along its equator",
    "chiming at a pitch that rattles loose stones",
)

_OWN_ANTENNA_RELIC = (
    "transmitting a repeating pulse into the heavens",
    "turning its crown toward a rising star",
    "singing in a rising wind",
    "throwing out a fan of sparks from its tip",
    "extending a new segment with a heavy shudder",
    "answering a passing vessel's signal in a burst of static",
)
SITUATION_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: _SITUATION_DEFAULT,
    "starship": _SITUATION_STARSHIP + _STARSHIP_ACTS + _STARSHIP_SURFACE_ACTS,
    "celestial body": _SITUATION_CELESTIAL_CORE + _SITUATION_WORLD_SHARED + _SITUATION_STELLAR,
    "space station": _SITUATION_STATION + _STATION_ACTS,
    "alien creature": _CREATURE_ANY + _CREATURE_BODILY + _CREATURE_MOBILE + _CREATURE_LIMBED + _CREATURE_JAWED,
    "spacefarer": _SITUATION_SPACEFARER + _SITUATION_EVA,
    "void order priest": _SITUATION_SPACEFARER + _SITUATION_EVA + _SITUATION_VOID_RITES + _OWN_VOID_ORDER_PRIEST,
    "robot or mech": _SITUATION_ROBOT + _SITUATION_ROBOT_TRENCH + _ROBOT_ACTS,
    "humanoid unit": _SITUATION_ROBOT + _SITUATION_ROBOT_LIMBED + _SITUATION_ROBOT_TRENCH + _ROBOT_ACTS,
    "alien artifact": _SITUATION_ARTIFACT,
    "surface vehicle": _SITUATION_VEHICLE + _SITUATION_VEHICLE_SKY + _SITUATION_VEHICLE_FLOOR + _SITUATION_VEHICLE_SKY2 + _SITUATION_VEHICLE_FLOOR2 + _SITUATION_VEHICLE_SUBMERGED + _SITUATION_VEHICLE_FLOOR3,
    "wreck": _SITUATION_WRECK + _SITUATION_WRECK_FALL + _SITUATION_WRECK_SPACE + _WRECK_ACTS + _WRECK_FALL_ACTS,
    # A subkind-group key points at the needs-free core, so it survives the band
    # floor in every place the group can be drawn. Group-specific actions that
    # need a place belong in ``value_needs`` and a specific tail, not here.
    "solid world": _SITUATION_CELESTIAL_CORE + _SITUATION_WORLD_SHARED + _SITUATION_SOLID,
    "gas world": _SITUATION_CELESTIAL_CORE + _SITUATION_WORLD_SHARED + _SITUATION_GAS,
    "small body": _SITUATION_CELESTIAL_CORE + _SITUATION_SMALL,
    "star body": _SITUATION_CELESTIAL_CORE + _SITUATION_STELLAR + _SITUATION_STELLAR_POLAR,
    "binary system": _SITUATION_CELESTIAL_CORE + _SITUATION_STELLAR + _SITUATION_BINARY,
    "singularity": _SITUATION_CELESTIAL_CORE + _SITUATION_SINGULARITY + _SITUATION_SINGULARITY_EXTRA,
    "diffuse cloud": _SITUATION_CELESTIAL_CORE + _SITUATION_NEBULA,
    "disc system": _SITUATION_CELESTIAL_CORE + _SITUATION_DISC + _SITUATION_DISC_EXTRA,
    "diffuse being": _CREATURE_ANY + _CREATURE_DRIFTING + _CREATURE_ENGULFING + _DIFFUSE_ACTS + _OWN_DIFFUSE_BEING,
    "tentacular": _CREATURE_ANY + _CREATURE_BODILY + _CREATURE_MOBILE + _CREATURE_LIMBED + _CREATURE_JAWED + _OWN_TENTACULAR,
    "segmented": _CREATURE_ANY + _CREATURE_BODILY + _CREATURE_MOBILE + _CREATURE_LIMBED + _CREATURE_JAWED + _CREATURE_SPINED + _OWN_SEGMENTED,
    "vermiform": _CREATURE_ANY + _CREATURE_BODILY + _CREATURE_MOBILE + _CREATURE_BURROWING + _CREATURE_JAWED + _CREATURE_COILED + _OWN_VERMIFORM,
    "winged": _CREATURE_ANY + _CREATURE_BODILY + _CREATURE_MOBILE + _CREATURE_SOARING + _CREATURE_JAWED + _OWN_WINGED,
    "aquatic": _CREATURE_ANY + _CREATURE_BODILY + _CREATURE_MOBILE + _CREATURE_JAWED + _CREATURE_GILLED + _CREATURE_UNDER_ICE + _OWN_AQUATIC,
    # A grazer carries no kill: the jawed and hunting acts belong to its group's hunters.
    "cloud-grazing soarer": _CREATURE_ANY + _CREATURE_BODILY + _CREATURE_MOBILE + _CREATURE_SOARING + _OWN_CLOUD_GRAZER,
    "shell-backed reef grazer": _CREATURE_ANY + _CREATURE_BODILY + _CREATURE_MOBILE + _CREATURE_GILLED + _CREATURE_UNDER_ICE + _OWN_REEF_GRAZER,
    "amorphous": _CREATURE_ANY + _CREATURE_BODILY + _CREATURE_MOBILE + _CREATURE_SWARMING + _CREATURE_ENGULFING + _OWN_AMORPHOUS,
    "sessile growth": _CREATURE_ANY + _CREATURE_ROOTED_BODILY + _CREATURE_ROOTED + _CREATURE_SPORING + _ROOTED_ACTS + _OWN_SESSILE_GROWTH,
    "quadrupedal": _CREATURE_ANY + _CREATURE_BODILY + _CREATURE_MOBILE + _CREATURE_LIMBED + _CREATURE_JAWED + _CREATURE_SPINED + _OWN_QUADRUPEDAL,
    "upright hunter": _CREATURE_ANY + _CREATURE_BODILY + _CREATURE_MOBILE + _CREATURE_LIMBED + _CREATURE_JAWED + _OWN_UPRIGHT_HUNTER,
    "void dweller": _CREATURE_ANY + _CREATURE_DRIFTING + _CREATURE_SOARING + _CREATURE_ENGULFING + _OWN_VOID_DWELLER,
    "radial form": _CREATURE_ANY + _CREATURE_BODILY + _CREATURE_MOBILE + _CREATURE_JAWED + _CREATURE_SPINED + _OWN_RADIAL_FORM,
    "stone feeder": _CREATURE_ANY + _CREATURE_BODILY + _CREATURE_MOBILE + _CREATURE_LIMBED + _CREATURE_JAWED + _CREATURE_SPINED + _CREATURE_BURROWING + _OWN_STONE_FEEDER,
    "caste swarm": _CREATURE_ANY + _CREATURE_BODILY + _CREATURE_MOBILE + _CREATURE_LIMBED + _CREATURE_JAWED + _CREATURE_SWARMING + _OWN_CASTE_SWARM,
    "mimic body": _CREATURE_ANY + _CREATURE_BODILY + _CREATURE_MOBILE + _CREATURE_ENGULFING + _OWN_MIMIC_BODY,
    "filter swarm": _CREATURE_ANY + _CREATURE_BODILY + _CREATURE_MOBILE + _CREATURE_SWARMING + _CREATURE_ENGULFING + _CREATURE_GILLED + _OWN_FILTER_SWARM,
    "symbiotic body": _CREATURE_ANY + _CREATURE_ROOTED_BODILY + _CREATURE_ROOTED + _CREATURE_SPORING + _ROOTED_ACTS + _OWN_SYMBIOTIC_BODY,
    "brooding colony": _CREATURE_ANY + _CREATURE_ROOTED_BODILY + _CREATURE_ROOTED + _CREATURE_SPORING + _CREATURE_SPINED + _ROOTED_ACTS + _OWN_BROODING_COLONY,
    "flying": _SITUATION_VEHICLE_COMMON + _SITUATION_VEHICLE_SKY + _SITUATION_VEHICLE_FLOOR + _SITUATION_VEHICLE_SKY2 + _SITUATION_VEHICLE_FLOOR2 + _SITUATION_VEHICLE_FLYING + _SITUATION_VEHICLE_FLOOR3,
    "small drone": _SITUATION_ROBOT_COMMON + _SITUATION_DRONE_SPACE + _SITUATION_DRONE_SKY + _SITUATION_DRONE_GROUND + _SITUATION_DRONE_TRENCH + _SITUATION_DRONE_SKY2 + _SITUATION_DRONE_TRENCH2 + _SITUATION_DRONE_EVENT2 + _SITUATION_DRONE_INDOOR + _SITUATION_DRONE_INDOOR2 + _DRONE_ACTS,
    "courier": _SITUATION_STARSHIP_COMMON + _STARSHIP_SURFACE_ACTS + _OWN_COURIER + _OWN_RUNNER_CLASS,
    "warship class": _SITUATION_STARSHIP + _STARSHIP_ACTS + _STARSHIP_SURFACE_ACTS + _OWN_WARSHIP_CLASS,
    "hauler class": _SITUATION_STARSHIP + _STARSHIP_ACTS + _STARSHIP_SURFACE_ACTS + _OWN_HAULER_CLASS,
    "passenger class": _SITUATION_STARSHIP + _STARSHIP_ACTS + _STARSHIP_SURFACE_ACTS + _OWN_PASSENGER_CLASS,
    "survey class": _SITUATION_STARSHIP + _STARSHIP_ACTS + _STARSHIP_SURFACE_ACTS + _OWN_SURVEY_CLASS,
    "runner class": _SITUATION_STARSHIP + _STARSHIP_ACTS + _STARSHIP_SURFACE_ACTS + _OWN_RUNNER_CLASS,
    "bioship": _SITUATION_STARSHIP + _STARSHIP_ACTS + _STARSHIP_SURFACE_ACTS + _OWN_BIOSHIP,
    "habitat station": _SITUATION_STATION + _STATION_ACTS + _OWN_HABITAT_STATION,
    "industrial station": _SITUATION_STATION + _STATION_ACTS + _OWN_INDUSTRIAL_STATION,
    "military station": _SITUATION_STATION + _STATION_ACTS + _OWN_MILITARY_STATION,
    "science station": _SITUATION_STATION + _STATION_ACTS + _OWN_SCIENCE_STATION,
    "command crew": _SITUATION_SPACEFARER + _SITUATION_EVA + _OWN_COMMAND_CREW,
    "flight crew": _SITUATION_SPACEFARER + _SITUATION_EVA + _OWN_FLIGHT_CREW,
    "soldier": _SITUATION_SPACEFARER + _SITUATION_EVA + _OWN_SOLDIER,
    "scholar": _SITUATION_SPACEFARER + _SITUATION_EVA + _OWN_SCHOLAR,
    "frontier folk": _SITUATION_SPACEFARER + _SITUATION_EVA + _OWN_FRONTIER_FOLK,
    "alien people": _SITUATION_SPACEFARER + _SITUATION_EVA + _OWN_ALIEN_PEOPLE,
    "heavy chassis": _SITUATION_ROBOT + _SITUATION_ROBOT_TRENCH + _ROBOT_ACTS + _OWN_HEAVY_CHASSIS,
    "beast machine": _SITUATION_BEAST_MACHINE + _MACHINE_EVENTS + _ROBOT_ACTS + _OWN_BEAST_MACHINE,
    "void frame": _SITUATION_DRONE_SPACE + _MACHINE_EVENTS + _OWN_VOID_FRAME,
    "hull-crawler robot": _ROBOT_RETREAT + _OWN_HULL_CRAWLER + _HULL_CRAWLER_SHARED,
    "megastructure": _SITUATION_STATION + _STATION_ACTS + _OWN_MEGASTRUCTURE,
    "hollowed moon fortress": _OWN_MOON_FORTRESS,
    "void combat mech": _OWN_WAR_MECH,
    "shattered planet": (_SITUATION_CELESTIAL_CORE + _SITUATION_WORLD_SHARED
                         + _OWN_SHATTERED_PLANET_EV + _OWN_SHATTERED_PLANET_ACT),
    "racing pod": _OWN_RACING_POD_EV + _OWN_RACING_POD_ACT,
    "bartender robot": _ROBOT_RETREAT + _OWN_BARTENDER_EV + _OWN_BARTENDER_ACT,
    "rail craft": ("idling with its lights on", "slipping through a closing gap at full speed") + _OWN_RAIL_CRAFT,
    "static unit": _SITUATION_ROBOT + _SITUATION_ROBOT_TRENCH + _ROBOT_ACTS + _OWN_STATIC_UNIT,
    # The drill is the whole point of it, so its acts are drilling and hard ground.
    "ice-boring rig": _OWN_ICE_RIG + (
        "lurching as one side loses power", "rocking as a plasma bolt scores its flank",
        "clawing up a rocky slope", "crawling over a field of boulders", "idling with its lights on",
        "rocking over a boulder", "braking hard at a cliff edge", "throwing a track at speed",
        "shearing a tread on a jagged edge", "racing a storm front toward shelter",
        "drilling a core sample from the bedrock", "plunging through a sheet of thin ice",
        "grinding up a steep scree slope", "towing a stalled rover behind it",
        "laying a line of survey stakes behind it", "sliding down a scree slope",
        "extending a sampling boom", "reversing out of a gully", "nosing over a sharp crest",
    ),
    "wheeled/tracked": _SITUATION_VEHICLE + _SITUATION_VEHICLE_SKY + _SITUATION_VEHICLE_FLOOR + _SITUATION_VEHICLE_SKY2 + _SITUATION_VEHICLE_FLOOR2 + _SITUATION_VEHICLE_SUBMERGED + _SITUATION_VEHICLE_FLOOR3 + _OWN_WHEELED_TRACKED,
    "hovering": _SITUATION_VEHICLE + _SITUATION_VEHICLE_SKY + _SITUATION_VEHICLE_FLOOR + _SITUATION_VEHICLE_SKY2 + _SITUATION_VEHICLE_FLOOR2 + _SITUATION_VEHICLE_SUBMERGED + _SITUATION_VEHICLE_FLOOR3 + _OWN_HOVERING,
    "lander": _SITUATION_VEHICLE + _SITUATION_VEHICLE_SKY + _SITUATION_VEHICLE_FLOOR + _SITUATION_VEHICLE_SKY2 + _SITUATION_VEHICLE_FLOOR2 + _SITUATION_VEHICLE_SUBMERGED + _SITUATION_VEHICLE_FLOOR3 + _OWN_LANDER,
    "legged": _SITUATION_VEHICLE + _SITUATION_VEHICLE_SKY + _SITUATION_VEHICLE_FLOOR + _SITUATION_VEHICLE_SKY2 + _SITUATION_VEHICLE_FLOOR2 + _SITUATION_VEHICLE_SUBMERGED + _SITUATION_VEHICLE_FLOOR3 + _OWN_LEGGED,
    "underwater": _SITUATION_VEHICLE + _SITUATION_VEHICLE_SKY + _SITUATION_VEHICLE_FLOOR + _SITUATION_VEHICLE_SKY2 + _SITUATION_VEHICLE_FLOOR2 + _SITUATION_VEHICLE_SUBMERGED + _SITUATION_VEHICLE_FLOOR3 + _OWN_UNDERWATER,
    "hull wreck": _SITUATION_WRECK + _SITUATION_WRECK_FALL + _SITUATION_WRECK_SPACE + _WRECK_ACTS + _WRECK_FALL_ACTS + _OWN_HULL_WRECK,
    "structure wreck": _SITUATION_WRECK + _SITUATION_WRECK_FALL + _SITUATION_WRECK_SPACE + _WRECK_ACTS + _WRECK_FALL_ACTS + _OWN_STRUCTURE_WRECK,
    "fragment wreck": _SITUATION_WRECK + _SITUATION_WRECK_FALL + _SITUATION_WRECK_SPACE + _WRECK_ACTS + _WRECK_FALL_ACTS + _OWN_FRAGMENT_WRECK,
    "slab relic": _SITUATION_ARTIFACT + _OWN_SLAB_RELIC,
    "ring relic": _SITUATION_ARTIFACT + _OWN_RING_RELIC,
    "vessel relic": _SITUATION_ARTIFACT + _OWN_VESSEL_RELIC,
    "core relic": _SITUATION_ARTIFACT + _OWN_CORE_RELIC,
    "sphere relic": _SITUATION_ARTIFACT + _OWN_SPHERE_RELIC,
    "antenna relic": _SITUATION_ARTIFACT + _OWN_ANTENNA_RELIC,
}

#: How much a situation is worth looking at.
#:
#: "event"    -- something is happening with stakes or a change of state:
#:               firing, breaking apart, launching, fleeing, venting, cracking
#:               open, being boarded, erupting, going down.
#: "activity" -- purposeful work with visible motion: welding, hauling,
#:               drilling, docking, unloading, dragging something clear.
#: "idle"     -- a pose or a micro-gesture: pivoting at the waist, showing its
#:               windows in a grid, glinting as it turns. Real, occasionally
#:               wanted, and never what a scene should mostly be.
SITUATION_TIERS: dict[str, str] = {
    'drifting slowly through the void': 'activity',
    'coming apart along one long seam': 'activity',
    'advancing across open ground': 'event',
    'ducking low and backing away': 'event',
    'crossing the open ground': 'activity',
    'being examined by a survey drone': 'idle',
    "standing over the smoking wreckage of a downed skiff": 'event',
    'rising from a low crouch': 'activity',
    'unfolding from a resting pose': 'activity',
    'leaning into the wind': 'idle',
    'hanging motionless in the open': 'idle',
    'waiting at the edge of the clearing': 'idle',
    'breaking apart after a stray meteoroid strike': 'event',
    'shattering under a stray meteoroid strike': 'event',
    'fleeing in a hard turn': 'event',
    'flaring in a single hard pulse': 'event',
    'tearing loose from a docking clamp': 'event',
    'moving out into the open': 'activity',
    'running dark past a derelict': 'activity',
    'matching course with a slower cargo starship': 'activity',
    'sweeping a searchlight across a hull': 'activity',
    'rolling to present its armoured flank': 'activity',
    'opening its forward launch bay doors': 'activity',
    'passing in front of a banded amber moon': 'activity',
    'crossing a star field in silhouette': 'activity',
    'holding formation with two escorts': 'activity',
    'drifting with its engines cold': 'idle',
    'flashing a signal beacon in a slow pattern': 'activity',
    'trailing a thin wake of particles': 'activity',
    'turning its flank to a banded world': 'activity',
    'sweeping the terrain below with a scanning beam': 'activity',
    'settling into a parking orbit': 'activity',
    'sweeping the dark ahead with a pale scanning beam': 'activity',
    'launching a probe from a nose bay': 'activity',
    'decelerating on a long plume': 'activity',
    'running a course through a debris field': 'activity',
    'holding position over a landing pad': 'idle',
    'breaking up under a barrage along its central hull': 'event',
    'slewing hard as a hull section tears away': 'event',
    'punching through a debris curtain at speed': 'event',
    'cracking open along a seam in the hull': 'event',
    'spinning out with a thruster stuck open': 'event',
    'dumping fuel in a spreading cloud': 'event',
    'breaking in half across a failing frame': 'event',
    'shuddering under a direct hit': 'event',
    'emerging from a nebula': 'activity',
    'fleeing through an asteroid field': 'event',
    'venting white vapour from a torn flank': 'event',
    'firing a full weapons array at a closing formation': 'event',
    'unloading cargo onto a docking arm': 'activity',
    "taking on fuel from a refuelling starship's boom": 'activity',
    'breaking orbit on a long burn': 'event',
    'hauling a stripped hulk in a tractor beam': 'activity',
    'deploying survey drones in a spreading fan': 'activity',
    'trailing smoke from one dead engine pod': 'activity',
    'launching interceptors from an open bay': 'event',
    'holding station beside a survey beacon': 'activity',
    'standing guard over a column of civilian starships': 'activity',
    'driving through a blockade line': 'event',
    'flaring its drive coils for a jump': 'event',
    'landing hard with its gear folding': 'event',
    'ploughing a trench through the ground on impact': 'event',
    'settling onto the water on its belly': 'activity',
    'scraping along a canyon wall': 'event',
    'eclipsing a smaller companion': 'activity',
    'erupting a plume from a polar rift': 'event',
    'breaking apart under tidal stress': 'event',
    'cracking open along a widening rift': 'event',
    'drawing a spiral of infalling dust': 'activity',
    'flaring an aurora over the pole': 'event',
    'trailing a sharp-edged band of debris': 'activity',
    'venting geysers along a fracture line': 'event',
    'being mined by a swarm of salvage drones': 'activity',
    'shedding its outer shell in a slow detonation': 'event',
    'casting a curved terminator across its face': 'activity',
    'capping its poles in frost': 'idle',
    'splitting along a deep fissure system': 'event',
    'wearing a faint halo': 'idle',
    'towing a tiny lumpy moonlet': 'activity',
    'trailing a band of debris': 'activity',
    'standing in silhouette against a nebula': 'idle',
    'splitting into two drifting halves': 'event',
    'hurling a debris plume into orbit': 'event',
    'collapsing into a spreading shock front': 'event',
    'flickering with lightning across a whole hemisphere': 'event',
    'swallowing a small ochre moon in a single pass': 'event',
    'detonating in a shell of expanding gas': 'event',
    'trailing an ion tail across the void': 'activity',
    'trailing a captured asteroid in a long arc': 'activity',
    'trailing an infalling comet across its face': 'activity',
    'drawing debris into a slow orbit around itself': 'activity',
    'drifting through a debris field': 'idle',
    'shedding plates into a slow debris trail': 'event',
    'hanging at a steep angle against the stars': 'idle',
    'crossing its disc with a dark band': 'activity',
    'dimming behind a dust lane': 'idle',
    'shimmering faintly at its poles': 'idle',
    'brightening along one hemisphere': 'activity',
    'trailing a veil of ionised gas': 'activity',
    'pulsing in a slow rhythm': 'idle',
    'throwing off a corona of charged particles': 'activity',
    'projecting a beam from its pole': 'activity',
    'warping the star field around its rim': 'activity',
    'flinging a jet from its poles': 'activity',
    'drifting across a star field': 'idle',
    'extending a long docking arm out over open space': 'activity',
    'spraying a fan of glittering coolant crystals from a ruptured line': 'activity',
    'extending a new module on assembly arms': 'activity',
    'repelling a boarding assault at the main lock': 'event',
    'venting vapour from a ruptured central truss': 'activity',
    'strobing a red beacon from its mast': 'activity',
    'being stripped by a swarm of salvage drones': 'idle',
    'shuttering its docks against an incoming barrage': 'event',
    'berthing rows of small spacecraft along its central truss': 'activity',
    'firing point-defence into a swarm': 'event',
    'handing a cargo container across to a docked starship on a long transfer arm': 'activity',
    'carrying a cage of refit scaffolding': 'activity',
    'listing badly with half its hull gone': 'activity',
    'turning its long truss against the light': 'idle',
    'unfolding a solar array wing': 'activity',
    'extending a docking arm': 'activity',
    'cycling a lock with a burst of vapour': 'activity',
    'welding a new spar in place': 'activity',
    'passing across the face of a planet': 'activity',
    'rotating slowly with its radiators aglow': 'idle',
    'opening a bank of bay doors': 'activity',
    'retracting a docking boom': 'activity',
    'venting a slow white plume from a stack': 'activity',
    'holding a small starship in a docking cradle': 'activity',
    'angling its mirrors toward a star': 'idle',
    'running a cargo gantry along a rail': 'activity',
    'extending a docking boom between modules': 'activity',
    'drifting with its bays sealed': 'idle',
    'swinging a beacon through the dark': 'activity',
    'unfolding vast dull-red radiator wings': 'activity',
    'lowering a maintenance platform': 'activity',
    'flaring a docking guide light': 'activity',
    'turning a cupola toward a nebula': 'idle',
    'shearing in half along its central truss': 'event',
    'being swarmed by small starships at every docking arm': 'event',
    'tumbling out of its rotation': 'event',
    'cracking open along a docking arm': 'event',
    'breaking apart as whole modules tear away from its central core': 'event',
    'venting a faint plume of vapour from a ruptured hull seam': 'event',
    'flaring its body wide in a threat display': 'event',
    'flexing a freshly moulted outer skin': 'activity',
    'signalling with waves of colour along its flank': 'activity',
    'shedding spores in a slow cloud': 'event',
    'spreading a hood of skin': 'activity',
    'extending a cluster of feelers': 'activity',
    'snapping at a passing spark': 'activity',
    'spreading a fan of spines': 'activity',
    'flattening itself against a rock': 'activity',
    'raising a crest of quills': 'activity',
    'fanning a set of gill frills': 'activity',
    'curling into a defensive coil': 'activity',
    'tracking something overhead': 'activity',
    'shaking flakes of hardened resin from its back': 'event',
    'tearing into a fallen hull': 'event',
    'spitting a stream of caustic bile': 'event',
    'clamping its jaws shut with a crack': 'event',
    'slamming its whole bulk down': 'event',
    'breaking out of a containment field with a single lunge': 'event',
    'shaking off a cloud of stinging motes': 'event',
    "feeding on a wreck's power core": 'activity',
    'stalking prey through the corridors': 'event',
    "dropping down out of an open ceiling vent": 'event',
    'brooding over a clutch of luminous cysts': 'activity',
    'grazing on radiant foliage': 'activity',
    'guarding a nest': 'activity',
    'swarming across a hull in a moving carpet': 'activity',
    'striking at a fleeing courier starship': 'event',
    'spinning a resin nest between girders': 'activity',
    'wheeling in slow circles high overhead': 'activity',
    'burrowing up through fractured rock': 'activity',
    'dragging a kill toward its burrow': 'event',
    'coiling its body into a tight spiral': 'event',
    'rearing up on its hind limbs': 'activity',
    'feeding on a torn carcass': 'activity',
    'lashing out with a hooked limb': 'event',
    'lowering its jaws to drink': 'activity',
    'weaving through a stand of stalks': 'activity',
    'pressing its jaws to the ground': 'activity',
    'crawling up a vertical face': 'activity',
    'bursting through a sealed door': 'event',
    'snapping at the air in a sudden strike': 'event',
    'lunging with its jaws flung wide': 'event',
    'dragging a survivor into the dark': 'event',
    'making first contact with open hands': 'activity',
    'sealing a hull breach with a foam sprayer': 'event',
    'beckoning urgently toward an open airlock': 'activity',
    'running a diagnostic on an open panel': 'activity',
    'hauling a stretcher through a smoking corridor': 'event',
    'levelling their weapon at something off to one side': 'event',
    'studying a holographic star map that hangs in the air before them': 'activity',
    'climbing a hull on magnetic boots': 'activity',
    'taking cover behind a buckled bulkhead': 'event',
    'planting a survey marker in red dust': 'activity',
    'sealing a cracked visor with tape': 'activity',
    'studying a projected chart with a frown': 'activity',
    'leading a boarding party through a cut hatch': 'event',
    'waking from cryo with frost still on the suit': 'event',
    'signalling a descending lander with a flare': 'activity',
    "kneeling to study a fresh bootprint": 'activity',
    'clamping a magnetic beacon to a deck plate': 'activity',
    'welding a seam with an arc welder': 'activity',
    'planting a beacon on a ridge': 'activity',
    'hauling a cargo pod up a ramp': 'activity',
    'keying a sequence into a console': 'activity',
    'scanning a wall with a handheld': 'activity',
    'strapping into a seat': 'activity',
    'pushing a cart of supplies': 'activity',
    'tightening a coupling with a wrench': 'activity',
    'crouching behind a cargo pod': 'activity',
    'chalking a mark on a wall': 'activity',
    'pulling a tool from a wall rack': 'activity',
    'forcing a jammed hatch open with a pry bar': 'activity',
    'tying a bandage around their own forearm': 'activity',
    'steadying a swaying ladder': 'activity',
    'hauling a jammed hatch open': 'activity',
    'cutting through a jammed airlock with a plasma cutter': 'event',
    'shouldering a buckling bulkhead back into place': 'event',
    'severing a snarl of cabling': 'event',
    'carrying a child through a smoke-filled corridor': 'event',
    "welding a torn hull seam shut in a shower of sparks": 'event',
    'running through a collapsing gantry': 'event',
    'flinching from a burst of steam from a split pipe': 'event',
    'holding an airlock door shut against boarders': 'event',
    'grabbing a handhold as the deck lurches': 'event',
    'straining to seal a hatch against a howling decompression': 'event',
    'extending a tool turret': 'activity',
    'hoisting a beam into place': 'activity',
    'welding a cracked hull plate back into place': 'activity',
    'cutting a panel free': 'activity',
    'scanning a doorway': 'activity',
    'climbing over a low wall': 'activity',
    'prying open a hatch': 'activity',
    'raising a heavy rock drill': 'activity',
    'steadying a load with an outrigger': 'activity',
    'sweeping a red scanning laser across the room': 'activity',
    'crouching to inspect wreckage': 'activity',
    'sidestepping a rockslide pouring down a slope': 'event',
    'locking up mid-motion with a seized joint': 'event',
    "going down under a swarm of small scavenger drones": 'event',
    'welding a seam along a hull plate': 'activity',
    'striding through waist-deep drifts': 'activity',
    'levelling its shoulder cannon': 'event',
    'powering down into a maintenance cradle': 'activity',
    'sweeping a corridor with its optics': 'activity',
    'pulling a damaged unit to cover': 'event',
    'boring into rock with a heavy rock drill': 'activity',
    'trading shots across an open bay': 'event',
    'carrying an injured crewmember': 'activity',
    'planting sensor stakes in a grid': 'activity',
    'rising from a half-buried crouch': 'activity',
    'clearing debris from a blocked hatch': 'activity',
    'hunting through the rubble for movement': 'event',
    'lifting a cargo container overhead': 'activity',
    'drilling into a wall': 'activity',
    'crossing cracked ground': 'activity',
    'righting itself after a fall': 'activity',
    'tearing a hatch off its hinges': 'event',
    'picking itself up beside a collapsed gantry': 'event',
    'holding a collapsing wall up with its shoulders': 'event',
    'burying its fist in a bulkhead': 'event',
    'shedding a crust of dust as it moves': 'activity',
    'projecting a chart of unmapped space': 'activity',
    'splitting open to bathe a kneeling xenoarchaeologist in light': 'event',
    'pulsing light through its veins as a survey drone scans it': 'activity',
    'being uncovered by a lone prospector brushing away the dust': 'idle',
    "spilling light from a widening crack as a suited explorer recoils from it": 'event',
    'hanging above a perfectly round crater it has carved into the ground': 'activity',
    'being circled by scanning drones': 'idle',
    'throwing arcs of lightning at an approaching survey rover': 'event',
    'pulsing in slow waves that ripple across the ground around it': 'event',
    'hurling back a suited salvager who tried to cut into it': 'event',
    'sinking into the dust it rests on': 'activity',
    'being guarded by a flight of sentry drones': 'event',
    'hovering just above a plinth': 'idle',
    'brightening seam by seam as a survey drone sweeps it with light': 'idle',
    'unfolding into a ring of thin crystal petals': 'activity',
    'sitting inside a cordon of flashing quarantine beacons': 'idle',
    'drawing a spiral of dust into orbit': 'activity',
    'floating above a ruined floor': 'idle',
    'projecting a column of light that a suited explorer stares up into': 'activity',
    'lying cracked open beside a dead survey drone': 'activity',
    'throwing a pattern of alien glyphs across everything around it': 'idle',
    'hovering above a fallen plinth': 'idle',
    'shedding flakes of light over a kneeling explorer': 'activity',
    'standing amid a circle of stones': 'idle',
    'unfolding its panels as a suited explorer lays a gloved hand on it': 'activity',
    'spinning up a cloud of fragments': 'activity',
    'settling onto a stone plinth': 'idle',
    "rising out of the ground beneath a startled prospector's feet": 'event',
    'tearing open along a line of light': 'event',
    'pulling a spiral of loose rubble toward its base': 'event',
    'standing amid rubble drifting slowly upward around its base': 'event',
    'snuffing out the work lights set up around it one by one': 'event',
    'bursting in a wave of light': 'event',
    'collapsing into a singularity': 'event',
    'drawing loose debris through the air toward itself': 'event',
    "pulling a survey drone toward itself in a crackle of force": 'event',
    'cracking the ground beneath it': 'event',
    'pulling a descending lander out of the sky': 'event',
    'cresting a rise in a cloud of dust': 'activity',
    "clawing up a rocky slope": 'activity',
    'sliding sideways on loose gravel': 'activity',
    'parking beside a rock outcrop': 'idle',
    'lowering a ramp onto sand': 'activity',
    'raising a cloud of grit': 'activity',
    'crawling over a field of boulders': 'activity',
    'crossing a dry riverbed': 'activity',
    'nosing into a cave mouth': 'activity',
    'circling a landing site': 'activity',
    'idling with its lights on': 'idle',
    'rocking over a boulder': 'activity',
    'spraying mud from its tracks': 'activity',
    'braking hard at a cliff edge': 'activity',
    'following a set of wheel ruts': 'activity',
    'backing up to a cargo pod': 'activity',
    'extending a sampling boom': 'activity',
    'turning to face a dust storm': 'idle',
    'churning up a spray of grit': 'activity',
    'flipping onto its back on a hard turn': 'event',
    'throwing a track at speed': 'event',
    'bursting a hub against an obstacle': 'event',
    'losing a wheel at full throttle': 'event',
    'spinning out at full throttle': 'event',
    'snapping an axle on a hard landing': 'event',
    'shearing a tread on a jagged edge': 'event',
    'towing a string of cargo pods over rough ground': 'activity',
    'pulling up beside a supply dome': 'activity',
    'fording a shallow methane channel': 'activity',
    'dropping a line of cargo pods off its rear ramp': 'activity',
    'spinning a track in loose scree': 'activity',
    'racing a storm front toward shelter': 'activity',
    'charging across open ground with its ramp raised': 'event',
    'nosing through a cloud of stirred-up silt': 'activity',
    'edging down a crater wall at a steep angle': 'activity',
    'drilling a core sample from the bedrock': 'activity',
    'hovering low over broken ground': 'activity',
    'waiting with its ramp down and cabin open': 'idle',
    'climbing a dune ridge at full throttle': 'activity',
    'kicking up a long dust plume': 'activity',
    'taking hits from a ridge line': 'event',
    'churning through a muddy flat': 'activity',
    'sliding down a scree slope': 'activity',
    'nosing over a sharp crest': 'activity',
    'reversing out of a gully': 'activity',
    'dropping toward a landing pad on its belly thrusters': 'activity',
    'cutting through a dust storm at low altitude': 'activity',
    'plunging through a sheet of thin ice': 'event',
    'rolling down a slope out of control': 'event',
    'ramming a barricade at full speed': 'event',
    'settling deeper into the sand': 'activity',
    'breaking up as it falls': 'event',
    'sheltering a nest of hull-borers': 'activity',
    "scraping against the rock it landed on": 'activity',
    'being sliced open by the cutting beams of small drones': 'event',
    'disappearing under a creeping fungal mat': 'idle',
    'being surveyed by a drifting inspection drone': 'idle',
    'leaking a slick across the water': 'activity',
    'collapsing under its own weight': 'event',
    'spilling its contents across the ground': 'event',
    'spilling a fan of debris down a slope': 'activity',
    'catching the light along a torn edge': 'idle',
    'slumping as a spar gives way': 'event',
    'breaking apart in a slow avalanche': 'event',
    'shedding a slab of plating as it settles': 'event',
    'spilling a wave of debris across the ground': 'event',
    'resting deep in the crater it gouged': 'event',
    'tearing open along a rusted seam': 'event',
    'pinning a salvage drone beneath a buckled plate': 'event',
    "giving way under a salvage drone's cutting beam": "event",
    'sending a slide of rubble and debris down the slope below it': 'event',
    "buckling as its main girder gives way": "event",
    "splitting down its length as a hull plate tears away": "event",
    "tearing open along a frost-welded seam": "event",
    "crumbling into a field of drifting debris": "event",
    "venting a silver stream of frozen coolant into vacuum": "event",
    "scraping a shower of sparks along a docking cradle": "event",
    "lowering a heavy cargo frame onto flat ground beneath its belly": "event",
    "sweeping hard through a dense storm band": "event",
    "unfolding a vast petal array of solar mirrors": "event",
    "releasing a volley of escape pods into the void": "event",
    "catching a tumbling cargo starship with grappling arms": "event",
    "lifting a halo of loose boulders to circle slowly around itself": "event",
    "casting a crisp geometric grid across the surrounding stone": "event",
    "boring into a solid ice face in a burst of white chips": "event",
    "bursting out of a solid ice face nose first": "event",
    "reversing out of a freshly bored ice tunnel": "activity",
    "cutting a deep trench through solid ice": "activity",
}

#: ``{tier: relative draw weight}``. Multiplied into the pool's own weights.
TIER_WEIGHTS: dict[str, float] = {"event": 3.0, "activity": 1.0, "idle": 0.25}


# ``relation`` is the other half of the action layer: what one slot is doing
# *about* another. Exactly the nine the plan names, and deliberately no more --
# six relation widgets over four slots is already the busiest part of the node,
# and a longer list would push the user toward reading a menu instead of a
# scene.
#
# These are the one pool that is **not** a noun phrase: each is a preposition-
# shaped fragment the renderer sets between two entity references ("the scout
# ship, docked at the ring station"). They are not kind-scoped -- "orbiting"
# means the same thing whichever pair it joins -- and the renderer only voices
# one when *both* endpoints exist.

RELATION_POOL: tuple[str, ...] = (
    "attacking",
    "pursuing",
    "fleeing from",
    "orbiting",
    "docked at",
    "facing",
    "observing",
    "ignoring",
    "escorting",
    "creeping toward",
    "looming over",
    "towering over",
    "drifting beside",
    "dwarfing",
    "half-hidden behind",
    "lying in the path of",
    "dwarfed by", "side by side with", "just out of reach of",
    "flanking",
    "trailing",
    "shadowing",
    "closing on",
    "hailing",
    "signalling",
    "towing",
    "holding station near",
    "guarding",
    "repairing",
    "rescuing",
    "riding",
    "salvaging",
)


RELATION_POSITION_POOL: tuple[str, ...] = (
    "from behind",
    "from above",
    "from below",
    "in the background",
    "in the foreground",
    "at a distance",
    "directly ahead",
    "alongside",
    "to one side",
    "dead ahead",
    "directly above",
    "directly below",
    "in the middle distance",
    "close alongside",
)


# ---------------------------------------------------------------------------
# Per-kind widget labels
# ---------------------------------------------------------------------------
#
# ``{field: {kind: label}}``. The field *names* stay generic so the schema is
# genre-portable; these make them readable, and the frontend (Todo 19) rewrites
# a widget's label when its slot's ``kind`` changes. It rewrites labels and
# values only -- **never widget order**, which is positional in a saved
# workflow. A field with no entry here keeps its generic ``FieldSpec.label``.
#
# Each field's labels are authored next to that field's pool, in the todo that
# owns it, so the two cannot drift apart.

LABELS: dict[str, dict[str, str]] = {
    "subkind": {
        "starship": "Ship class",
        "celestial body": "Body type",
        "space station": "Structure type",
        "alien creature": "Creature type",
        "spacefarer": "Role",
        "robot or mech": "Unit type",
        "alien artifact": "Object type",
        "surface vehicle": "Vehicle type",
        "wreck": "Wreck type",
    },
    "scale": {
        "alien creature": "Size",
        "spacefarer": "Size",
        "robot or mech": "Size",
        "celestial body": "Size class",
    },
    "form": {
        "starship": "Hull silhouette",
        "celestial body": "Body shape",
        "space station": "Structure silhouette",
        "alien creature": "Body plan",
        "spacefarer": "Build",
        "robot or mech": "Chassis",
        "alien artifact": "Object shape",
        "surface vehicle": "Chassis silhouette",
        "wreck": "Wreck shape",
    },
    "material": {
        "starship": "Hull material",
        "celestial body": "Composition",
        "space station": "Structure material",
        "alien creature": "Integument",
        "spacefarer": "Suit material",
        "robot or mech": "Casing",
        "alien artifact": "Substance",
        "surface vehicle": "Body material",
        "wreck": "Hull material",
    },
    "primary_color": {
        "starship": "Hull colour",
        "celestial body": "Surface colour",
        "space station": "Hull colour",
        "alien creature": "Skin colour",
        "spacefarer": "Suit colour",
        "robot or mech": "Casing colour",
        "alien artifact": "Body colour",
        "surface vehicle": "Body colour",
        "wreck": "Hull colour",
    },
    "accent_color": {
        "starship": "Trim colour",
        "celestial body": "Banding colour",
        "space station": "Trim colour",
        "alien creature": "Accent colour",
        "spacefarer": "Trim colour",
        "robot or mech": "Trim colour",
        "alien artifact": "Inlay colour",
        "surface vehicle": "Trim colour",
        "wreck": "Trim colour",
    },
    "markings": {
        "starship": "Livery",
        "celestial body": "Surface patterning",
        "space station": "Livery",
        "alien creature": "Patterning",
        "spacefarer": "Insignia",
        "robot or mech": "Livery",
        "alien artifact": "Relief patterning",
        "surface vehicle": "Livery",
        "wreck": "Remaining livery",
    },
    "appendages": {
        "starship": "Hull appendages",
        "celestial body": "Attendant features",
        "space station": "Structure appendages",
        "alien creature": "Limbs",
        "spacefarer": "Worn appendages",
        "robot or mech": "Manipulators",
        "alien artifact": "Projections",
        "surface vehicle": "Attachments",
        "wreck": "Remaining appendages",
    },
    "appendage_count": {
        "starship": "Appendage count",
        "alien creature": "Limb count",
        "robot or mech": "Manipulator count",
    },
    "emitters": {
        "starship": "Engines",
        "celestial body": "Vents and jets",
        "space station": "Emitters",
        "alien creature": "Bioluminescence",
        "spacefarer": "Suit emitters",
        "robot or mech": "Emitters",
        "alien artifact": "Emissive features",
        "surface vehicle": "Drive emitters",
        "wreck": "Surviving emitters",
    },
    "emitter_count": {
        "starship": "Engine count",
        "celestial body": "Vent count",
        "alien creature": "Organ count",
    },
    "emitter_color": {
        "starship": "Engine glow",
        "celestial body": "Emission colour",
        "alien creature": "Glow colour",
        "robot or mech": "Emitter glow",
        "alien artifact": "Emission colour",
        "surface vehicle": "Drive glow",
    },
    "armament": {
        "starship": "Weapons",
        "space station": "Weapons",
        "alien creature": "Natural weapons",
        "spacefarer": "Carried weapons",
        "robot or mech": "Weapons",
        "surface vehicle": "Weapons",
        "wreck": "Wrecked weapons",
    },
    "armament_count": {
        "starship": "Weapon count",
        "alien creature": "Natural weapon count",
    },
    "sensors": {
        "starship": "Sensor arrays",
        "space station": "Sensor arrays",
        "alien creature": "Eyes",
        "spacefarer": "Optics",
        "robot or mech": "Optics",
        "alien artifact": "Sensory features",
        "surface vehicle": "Sensors",
        "wreck": "Wrecked sensors",
    },
    "sensor_count": {
        "starship": "Array count",
        "space station": "Array count",
        "alien creature": "Eye count",
        "robot or mech": "Optic count",
    },
    "aperture": {
        "starship": "Bay or viewport",
        "celestial body": "Opening",
        "space station": "Bay or viewport",
        "alien creature": "Mouth and dentition",
        "spacefarer": "Face opening",
        "robot or mech": "Hatch or grille",
        "alien artifact": "Opening",
        "surface vehicle": "Canopy or hatch",
        "wreck": "Breach",
    },
    "extras": {
        "starship": "Other components",
        "celestial body": "Other features",
        "space station": "Other components",
        "alien creature": "Other features",
        "spacefarer": "Carried gear",
        "robot or mech": "Other components",
        "alien artifact": "Other features",
        "surface vehicle": "Other components",
        "wreck": "Other remains",
    },
    "surface_detail": {
        "starship": "Hull detail",
        "celestial body": "Terrain detail",
        "space station": "Hull detail",
        "alien creature": "Surface detail",
        "spacefarer": "Suit detail",
        "robot or mech": "Casing detail",
        "alien artifact": "Surface detail",
        "surface vehicle": "Body detail",
        "wreck": "Hull detail",
    },
    "condition": {
        "alien creature": "Condition",
        "spacefarer": "Condition",
    },
    # ``situation`` and ``relation`` carry no per-kind label. "Situation" reads
    # correctly for a ship, a moon and a person alike, and a relation belongs to
    # a *pair* of slots -- there is no single kind to scope its label by, which
    # is also why the relation widgets sit in their own group.
}


# ---------------------------------------------------------------------------
# Placement and place state (0.8.0)
# ---------------------------------------------------------------------------

#: Placement says where the first subject is *in the place* -- how far off, beside
#: what -- and never where it sits in the picture. Pose and heading stay the act's.
_STG_SOME = ("some distance away",)
_STG_SPACE = _STG_SOME + (
    "far off against the stars", "far out in the open void", "between two drifting asteroids",
    "beside a tumbling chunk of rock",
)
_STG_ORBIT = _STG_SOME + (
    "far off against the stars", "high above the curve of the world", "far out along the orbital lane",
    "beside a docking gantry", "near a cluster of station modules",
)
_STG_CLOUD = _STG_SOME + (
    "far off between towering cloud walls", "well above the rolling clouds", "beside a towering column of cloud",
    "low over a broad bank of cloud",
)
_STG_SURFACE = _STG_SOME + (
    "far off across the open ground", "on a low rise a little way off", "at the foot of a jagged rock spire",
    "partway along a line of vehicle tracks", "on the far side of a shallow crater",
    "beside a half-buried survey beacon",
)
_STG_SHORE = _STG_SURFACE + ("at the water's edge", "far along the shoreline")
_STG_DEEP = _STG_SOME + (
    "far off across the sea floor", "at the edge of a deep drop-off", "beside a towering rock pinnacle",
)
_STG_CAVERN = _STG_SOME + ("at the far end of the cavern", "on a broad ledge above the floor")
_STG_INTERIOR = (
    "at the far end of the compartment", "in a far corner of the compartment", "against the back bulkhead",
    "just inside the hatch", "beside a bank of consoles",
)
_STG_HALL = _STG_SOME + _STG_INTERIOR + ("partway along a narrow gantry",)
_STG_GROWING = _STG_INTERIOR + ("between two rows of growing racks",)
STAGING_POOLS: dict[str, tuple[str, ...]] = {
    "deep space": _STG_SPACE,
    "derelict fleet drift": _STG_SPACE + ("well clear of a slowly turning wreck",),
    "orbit": _STG_ORBIT,
    "derelict shipyard orbit": _STG_ORBIT + ("well clear of a slowly turning wreck",),
    "cloud layer": _STG_CLOUD,
    "floating cloud city platform": _STG_CLOUD + (
        "at the far edge of the landing platform", "beside a stack of cargo containers",
    ),
    "floating gas-harvester platform": _STG_SOME + (
        "at the far edge of the landing platform", "beside a coiled fuelling hose", "beneath an overhead pipe gantry",
    ),
    "high-altitude collector mooring deck": _STG_SOME + (
        "at the far edge of the mooring deck", "beside a squat mooring bollard", "beside a drum of wound cable",
    ),
    "planetary surface": _STG_SURFACE,
    "rocky extraterrestrial shore": _STG_SHORE,
    "methane sea shore": _STG_SHORE,
    "black sand tidal flat": _STG_SHORE,
    "crater basin": _STG_SHORE,
    "toxic seep basin": _STG_SHORE,
    "spore basin": _STG_SHORE,
    "sinkhole cenote of a karst world": _STG_SHORE + ("on an overhanging limestone ledge",),
    "geothermal silica terraces": _STG_SHORE + ("on a crusted silica shelf",),
    "deep ocean trench of a water world": _STG_DEEP,
    "subglacial ocean of an ice moon": _STG_DEEP,
    "hydrothermal vent field of a water world": _STG_DEEP + ("beside a towering vent chimney",),
    "subsurface ice cavern": _STG_CAVERN + ("beside a thick ice column", "at the foot of a frozen cascade"),
    "hollowed geode cavern": _STG_CAVERN + ("beside a cluster of giant crystals", "at the foot of a crystal wall"),
    "domed colony concourse": _STG_SOME + (
        "at the far end of the concourse", "beside a planter of colony crops",
        "in front of a row of shuttered stalls", "partway up a broad ramp",
    ),
    "frontier spaceport landing pad": _STG_SURFACE + (
        "at the far edge of the landing pad", "beside a stack of cargo containers",
    ),
    "megacity thoroughfare": _STG_SOME + (
        "at the far end of the thoroughfare", "in front of a row of shuttered stalls",
        "beneath an elevated walkway", "beside a steaming vent grate",
    ),
    "megacity tower rooftop": _STG_SOME + (
        "at the far edge of the rooftop", "beside a cluster of antenna masts", "in front of a squat vent stack",
        "beside a stack of cargo containers",
    ),
    "crowded alien bazaar": _STG_SOME + (
        "at the far end of the market lane", "in front of a row of shuttered stalls",
        "beside a heaped market stall", "beneath a striped awning",
    ),
    "prison colony yard": _STG_SOME + (
        "at the foot of the perimeter wall", "out in the middle of the yard", "in front of a sealed cell block",
        "beneath a guard tower",
    ),
    "giant frond thicket": _STG_SOME + (
        "between two thick stalks", "at the foot of a towering frond", "between two arching roots",
        "in a trampled clearing",
    ),
    "ruined alien temple complex": _STG_SOME + (
        "on a flight of cracked stone steps", "between two leaning pillars", "at the foot of a toppled idol",
        "far off across the open ground",
    ),
    "starship breaking yard": _STG_SOME + (
        "beside a stack of stripped engine parts", "beneath a towering cutting frame", "in the lee of a stripped hull",
        "partway along a line of vehicle tracks", "far off across the open ground",
    ),
    "field of fallen war mechs": _STG_SOME + (
        "in the lee of a fallen war mech", "beside a torn-off mech arm", "on the rim of a blast crater",
        "partway along a line of vehicle tracks", "far off across the open ground",
    ),
    "megacity back alley": _STG_SOME + (
        "at the far end of the alley", "beneath a hanging holographic sign", "in front of a locked metal door",
        "beside a steaming vent grate",
    ),
    "cloning vat chamber": _STG_INTERIOR + ("between two rows of tall glass vats", "beside a drained vat"),
    "undersea habitat gallery": _STG_INTERIOR + (
        "in front of a broad curved window", "beside a round pressure door",
    ),
    "hydroponic kelp-tank gallery": _STG_INTERIOR + (
        "beside a rack of harvesting baskets", "on a wet steel walkway",
    ),
    "orbital elevator counterweight shaft": _STG_INTERIOR + (
        "beside a bundle of thick lift cables", "on a narrow maintenance catwalk",
    ),
    "interior": _STG_INTERIOR,
    "dockside spacer cantina": _STG_SOME + (
        "at the far end of the bar counter", "in a far corner of the room", "beside a round gaming table",
        "just inside the entrance",
    ),
    "spacecraft hangar deck": _STG_HALL,
    "reactor hall": _STG_HALL,
    "cargo hold": _STG_HALL,
    "spacecraft engine room": _STG_HALL,
    "hydroponics bay": _STG_GROWING,
    "terraced arboretum dome": _STG_GROWING,
}

#: Place state: weather and what has happened to the place. Never the time of day
#: and never the light -- those belong to Stylebook.
_ASP_SKY = (
    "in a gusting wind", "beneath a gathering storm", "in a howling dust storm", "under a fall of fine ash",
    "in driving rain", "in a warm drizzle", "in swirling methane snow", "in a fierce ice storm",
)
_ASP_GROUND = (
    "pocked with fresh meteor craters", "scored by the tracks of heavy vehicles",
    "littered with the wreckage of a crashed starship", "strewn with abandoned survey equipment",
    "scarred by a recent orbital bombardment", "rimed with fresh frost", "half-buried in drifted dust",
    "cracked by recent quakes",
)
_ASP_SPACE = (
    "crowded with drifting debris", "strewn with the wreckage of a recent battle", "swept by a solar storm",
    "scattered with spent missile casings", "studded with the clamps of salvage drones",
    "seeded with drifting ice shards",
)
_ASP_ORBIT = _ASP_SPACE + ("busy with orbital traffic", "under quarantine, cordoned off by warning beacons")
_ASP_CLOUD = (
    "torn by a passing storm", "in a howling wind", "crackling with static", "thick with driving hail",
    "racing with a fast upper-air current", "streaked with drifting ash", "crackling with forked blue discharges",
)
_ASP_DEEP = (
    "swept by a strong current", "strewn with wreckage from a sunken starship", "stirred by a slow swell",
    "littered with broken shells", "churned by a passing shoal", "shaken by a recent seaquake",
)
_ASP_ROOM = (
    "littered with debris after a hull breach", "freshly ransacked", "sealed off and barricaded",
    "strewn with spilled cargo", "under repair, with wall panels pulled open",
    "frosted over after a coolant leak", "partly flooded with coolant", "overgrown with creeping vines",
    "with broken cryogenic sleeper pods tipped across the floor", "veiled in rising coolant vapour",
)
_ASP_CROWD = (
    "decked with festival banners", "strewn with spilled cargo",
    "barricaded with stacked cargo pods", "littered with debris after a riot", "freshly ransacked",
)
_ASP_CONCOURSE = ("deserted after an evacuation",) + _ASP_CROWD
_ASP_OPEN_AIR = ("in a gusting wind", "beneath a gathering storm", "in a steady downpour", "slick with recent rain")
# A crowded place is never "deserted after an evacuation".
_ASP_STREET = _ASP_CROWD + ("in a steady downpour", "slick with recent rain")
_ASP_ROOFTOP = _ASP_OPEN_AIR + ("strewn with spilled cargo", "barricaded with stacked cargo pods")
_ASP_YARD = _ASP_OPEN_AIR + (
    "littered with debris after a riot", "barricaded with stacked cargo pods", "under lockdown, with every gate sealed",
)
ASPECT_POOLS: dict[str, tuple[str, ...]] = {
    "deep space": _ASP_SPACE,
    "orbit": _ASP_ORBIT,
    "cloud layer": _ASP_CLOUD,
    "planetary surface": _ASP_SKY + _ASP_GROUND,
    "deep ocean trench of a water world": _ASP_DEEP,
    "subglacial ocean of an ice moon": _ASP_DEEP,
    "hydrothermal vent field of a water world": _ASP_DEEP,
    "domed colony concourse": _ASP_CONCOURSE,
    "megacity thoroughfare": _ASP_STREET,
    "crowded alien bazaar": _ASP_STREET,
    "megacity tower rooftop": _ASP_ROOFTOP,
    # Said "rain-soaked": a state that dries it out or hangs bunting on it is another place.
    "megacity back alley": (
        "littered with debris after a riot", "strewn with spilled cargo", "barricaded with stacked cargo pods",
        "in a steady downpour", "strewn with sodden scraps of packaging", "shrouded in steam from its vents",
    ),
    "prison colony yard": _ASP_YARD,
    "dockside spacer cantina": _ASP_CROWD,
    "interior": _ASP_ROOM,
}


POOLS: dict[str, dict[str, tuple[str, ...]]] = {
    ENVIRONMENT_FIELD: {POOL_DEFAULT_KEY: ENVIRONMENT_POOL},
    CONTEXT_FIELD: CONTEXT_POOLS,
    "staging": STAGING_POOLS,
    "aspect": ASPECT_POOLS,
    "variant": VARIANT_POOLS,
    "kind": KIND_POOLS,
    "subkind": SUBKIND_POOLS,
    "form": FORM_POOLS,
    "material": MATERIAL_POOLS,
    "primary_color": PRIMARY_COLOR_POOLS,
    "accent_color": {POOL_DEFAULT_KEY: ACCENT_COLOR_POOL},
    "emitter_color": EMITTER_COLOR_POOLS,
    "markings": MARKINGS_POOLS,
    "appendages": APPENDAGE_POOLS,
    "emitters": EMITTER_POOLS,
    "armament": ARMAMENT_POOLS,
    "sensors": SENSOR_POOLS,
    "aperture": APERTURE_POOLS,
    "extras": EXTRAS_POOLS,
    "condition": CONDITION_POOLS,
    "scale": SCALE_POOLS,
    "surface_detail": SURFACE_DETAIL_POOLS,
    # The count fields draw from allotments of ``COUNT_POOL``, not from all of
    # it: see the note there on "banks of targeting monocles".
    "appendage_count": APPENDAGE_COUNT_POOLS,
    "emitter_count": EMITTER_COUNT_POOLS,
    "armament_count": ARMAMENT_COUNT_POOLS,
    "sensor_count": SENSOR_COUNT_POOLS,
    # The action layer. ``situation`` keeps a ``_default`` on purpose: it is the
    # pool a wired foreign-genre entity resolves through.
    SITUATION_FIELD: SITUATION_POOLS,
    RELATION_FIELD: {POOL_DEFAULT_KEY: RELATION_POOL},
    RELATION_POSITION_FIELD: {POOL_DEFAULT_KEY: RELATION_POSITION_POOL},
}

# ---------------------------------------------------------------------------
# Todo 12 -- constraint rules
# ---------------------------------------------------------------------------
#
# A rule removes *values* from a field's pool when another field holds a given
# value. It never adds anything and it never writes prose, so a constraint can
# only ever make a scene quieter, never make it say what is missing.
#
# ``reason`` is the exception to the never-negate rule, and the only one in the
# pack: it is the text of the warning a user sees when a value they locked wins
# over a rule, it never reaches the prompt, and a warning forbidden from saying
# "a star is not made of rock" is a worse warning. Pool values are where the
# rule bites.
#
# Addresses are ``environment`` or ``entity{N}.{field}``, with ``entity*.`` for
# "any slot". A wildcarded rule runs once per slot and a wildcard on the other
# side binds to the *same* slot -- see ``genre.bind_address``, which is the one
# place that semantics is defined.
#
# **Rules that cannot fire are deleted, not kept.** Two from the plan's starter
# set were dropped after checking them against the authored data, and both were
# dropped for the same reason -- the kind-scoped pools had already done the job,
# and a scope is stronger than a rule because it cannot be out-iterated:
#
# * *"creature or being excludes metallic hull materials"* -- the creature
#   ``material`` pool is chitin, hide, flesh and bone. There is no metal in it to
#   exclude, so the rule would have been a comment pretending to be code.
# * *"a celestial body requires an exterior environment"*, written as a
#   ``require`` rule -- ``requires_value`` is single-valued and "exterior" is
#   fifty-odd values. It is expressed below as one exclusion of the interior
#   band instead, which is the same statement and actually fires.
#
# That second substitution leaves this pack with **no ``require`` rule at all**.
# The rule type stays in the contract (a genre with a single-valued requirement
# will want it) and Todo 26's fixture pack is where it should be exercised.

#: Interior environments and the two scales that cannot be inside one. The list
#: is read from the viewpoint ladder rather than restated, so an interior added
#: to Todo 4's pool is covered by these rules the moment it is authored.
_INTERIOR_ENVIRONMENTS: tuple[str, ...] = ENVIRONMENT_BANDS["interior"]
_SCALES_THAT_DO_NOT_FIT_INDOORS: tuple[str, ...] = ("colossal", "planetary")

#: A generated ``reason`` quotes the triggering value rather than composing an
#: article in front of it: the a/an helper is Todo 13's, and "a energy being" in
#: a warning is exactly the kind of small wrongness that makes a user distrust
#: the rest of the message.
#:
#: Kinds whose armament pool exists only through the ``_default`` fall-through,
#: and which should not have one. Session 2 kept that fall-through deliberately
#: so these rules have real values to remove: a rule with nothing to exclude is
#: a rule that never fires.
_KINDS_WITH_NO_ARMAMENT: tuple[str, ...] = ("celestial body", "alien artifact")

#: Bodies with no solid surface. A star, a nebula and an energy being all draw
#: badly with "cracked mineral crust" bolted on, and the incoherence survives
#: into the image far more often than a subtler one would.
_DIFFUSE_CREATURE_SUBKINDS: tuple[str, ...] = SUBKIND_GROUPS["diffuse being"]
#: The diffuse celestial subkinds, written as their groups so the membership
#: has one source of truth rather than two tables.
_DIFFUSE_CELESTIAL_SUBKINDS: tuple[str, ...] = (
    SUBKIND_GROUPS["star body"] + SUBKIND_GROUPS["singularity"] + SUBKIND_GROUPS["diffuse cloud"]
    + SUBKIND_GROUPS["binary system"]
)


def _exclude(
    field: str, value: str, excludes_field: str, excludes_values: tuple[str, ...], reason: str
) -> ConstraintRule:
    return ConstraintRule(
        type=RULE_EXCLUDE,
        field=field,
        value=value,
        excludes_field=excludes_field,
        excludes_values=excludes_values,
        reason=reason,
    )


#: Scale coherence -- the highest-value rules in the set, and the ones the
#: previous plan missed entirely. Scale reads by *contrast*, so it is only
#: meaningful next to something that frames it; a colossal subject in a corridor
#: has nothing to be colossal against and the image loses both readings at once.
_SCALE_RULES: tuple[ConstraintRule, ...] = tuple(
    _exclude(
        ENVIRONMENT_FIELD, environment,
        "entity*.scale", _SCALES_THAT_DO_NOT_FIT_INDOORS,
        "an interior cannot contain something bigger than the structure around it",
    )
    for environment in _INTERIOR_ENVIRONMENTS
)

#: There is no ``_ARMAMENT_RULES`` any more, for the same reason there is no
#: ``_DIFFUSE_RULES``: the ``world`` and ``object`` archetypes omit ``armament``
#: outright, and the budget's orphan pass takes the count with it. The rules
#: also had to name the count pool explicitly, which made them a second place
#: that had to agree with what ``armament_count`` can draw -- and the first
#: time that pool was narrowed, they stopped matching. One declaration.


#: There is no ``_DIFFUSE_RULES`` any more, and its absence is the point.
#:
#: A star, a black hole, a nebula, an energy being and a gaseous drifter used to
#: be handled by a block of exclusion rules that stripped solid materials and
#: surface details from their pools. It half-worked: it covered two of the eight
#: fields that assume a surface, so a black hole still drew an impact crater
#: basin and an ice cap, and the two materials that survived the cull -- "molten
#: rock" and "hydrogen and helium cloud" -- were then fed through "clad in".
#:
#: The same subkinds are now the ``phenomenon`` archetype, which omits every
#: field that presumes a surface rather than pruning two of their pools. One
#: declaration, complete coverage, and the grammar moves with it. The subkind
#: tuples above are still the single source of the membership -- see
#: ``ARCHETYPE_OF_SUBKIND``.

#: What a kind of thing can do, read by ``relation_roles``. A capability is a
#: role or an ability, not a trait: it is what makes an endpoint fit for a
#: relation, and the engine only ever tests set membership.
KIND_CAPABILITIES: dict[str, frozenset[str]] = {
    "starship": frozenset({"agent", "mobile", "vessel", "made", "rescuer", "target"}),
    "surface vehicle": frozenset({"agent", "mobile", "made", "rescuer", "mount", "target"}),
    "robot or mech": frozenset({"agent", "mobile", "made", "rescuer", "mender", "target"}),
    "alien creature": frozenset({"agent", "mobile", "target"}),
    "spacefarer": frozenset({"agent", "mobile", "person", "rescuer", "mender", "rider", "target"}),
    "space station": frozenset({"agent", "dockable", "massive", "made", "target"}),
    "celestial body": frozenset({"massive"}),
    "alien artifact": frozenset({"target"}),
    "wreck": frozenset({"massive", "salvageable"}),
}

#: ``{relation value: (first endpoint needs, second endpoint needs)}``. The
#: expander keeps only the kinds whose capabilities cover a non-empty need set,
#: so "orbiting" needs a first endpoint that is mobile and says nothing about
#: the second. The two position exclusions below are not role rules -- they are
#: about a bearing that reads as absolute, not about what an endpoint can do.
RELATION_ROLES: dict[str, tuple[frozenset[str], frozenset[str]]] = {
    "attacking": (frozenset({"agent"}), frozenset({"target"})),
    "observing": (frozenset({"agent"}), frozenset()),
    "facing": (frozenset({"agent"}), frozenset()),
    "pursuing": (frozenset({"mobile"}), frozenset({"mobile"})),
    "escorting": (frozenset({"mobile"}), frozenset({"mobile"})),
    "fleeing from": (frozenset({"mobile"}), frozenset({"agent"})),
    "creeping toward": (frozenset({"mobile"}), frozenset()),
    "ignoring": (frozenset({"agent"}), frozenset({"agent"})),
    "orbiting": (frozenset({"mobile"}), frozenset({"massive"})),
    "docked at": (frozenset({"vessel"}), frozenset({"dockable"})),
    "looming over": (frozenset({"massive"}), frozenset()),
    "towering over": (frozenset({"massive"}), frozenset()),
    "drifting beside": (frozenset(), frozenset()),
    "dwarfing": (frozenset({"massive"}), frozenset()),
    "half-hidden behind": (frozenset(), frozenset({"massive"})),
    "lying in the path of": (frozenset(), frozenset({"mobile"})),
    "dwarfed by": (frozenset(), frozenset({"massive"})),
    "side by side with": (frozenset(), frozenset()),
    "just out of reach of": (frozenset(), frozenset({"agent"})),
    "flanking": (frozenset({"mobile"}), frozenset({"mobile"})),
    "trailing": (frozenset({"mobile"}), frozenset({"mobile"})),
    "shadowing": (frozenset({"mobile"}), frozenset({"mobile"})),
    "closing on": (frozenset({"mobile"}), frozenset({"mobile"})),
    "hailing": (frozenset({"agent"}), frozenset({"agent"})),
    "signalling": (frozenset({"agent"}), frozenset({"agent"})),
    "towing": (frozenset({"vessel"}), frozenset({"mobile"})),
    "holding station near": (frozenset({"mobile"}), frozenset()),
    "guarding": (frozenset({"agent"}), frozenset()),
    "repairing": (frozenset({"mender"}), frozenset({"made"})),
    "rescuing": (frozenset({"rescuer"}), frozenset({"person"})),
    # A creature is no mount here: the kind holds rooted growths and swarms too.
    "riding": (frozenset({"rider"}), frozenset({"mount"})),
    "salvaging": (frozenset({"mender"}), frozenset({"salvageable"})),
}

_RELATION_RULES: tuple[ConstraintRule, ...] = (
    ConstraintRule(
        type=RULE_EXCLUDE,
        field=RELATION_ANY,
        value="orbiting",
        excludes_field=RELATION_ANY_POSITION,
        excludes_values=("from behind",),
        reason="an orbiting body has no behind",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE,
        field=RELATION_ANY,
        value="docked at",
        excludes_field=RELATION_ANY_POSITION,
        excludes_values=("from behind",),
        reason="a docked ship faces its dock",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE,
        field=RELATION_ANY,
        value="riding",
        excludes_field=RELATION_ANY_POSITION,
        excludes_values=("from behind", "from below", "in the background", "at a distance", "directly ahead",
                         "to one side", "dead ahead", "directly below", "in the middle distance",
                         "in the foreground", "alongside", "close alongside"),
        reason="a rider sits on what they are riding",
    ),
)

# ---------------------------------------------------------------------------
# Environment bands -- tying the subject and the action to the place
# ---------------------------------------------------------------------------
#
# ``ENVIRONMENT_BANDS`` above has existed since the environment pool was
# authored and, until now, nothing read it. Every scene drew its environment,
# its entities and their situations independently, and the results said so:
#
#   "...set in a domed colony concourse. A massive corroded submersible ...
#    It is taking hits from a ridge line."
#   "...set in an upper cloud deck of a gas giant. A collapsed station spar..."
#   "...set in a globular star cluster ... It is burrowing up through
#    fractured rock."
#
# Each of those is three independently legal draws that cannot all be true at
# once. Nothing in the pack was wrong; nothing connected them either.
#
# **Only exceptions are authored.** A situation that is plausible anywhere --
# most of them -- appears in no list here. That is what keeps this maintainable:
# adding a situation costs nothing unless it needs ground under it or vacuum
# around it, and the validator reports a name that stops matching a real value.
#
# Written as a handful of multi-value rules rather than one rule per
# environment. The same idea as twenty rules is twenty chances to edit
# nineteen of them.

#: The place table: what each place *affords*. A raw environment value's entry
#: REPLACES its band's; a value with no entry takes its band's. The engine
#: compares these sets against each value's needs and never learns what any of
#: the words mean.
#:
#: ``ground`` natural terrain underfoot; ``floor`` anything to stand or nest
#: on, ground or deck; ``shoreline`` water present with air above it (a shore, a
#: lake, a marsh); ``submerged`` the camera and subject underwater, which grants
#: no sky, no sunlight and no room for something vast; ``sky`` an atmosphere to
#: fly in; ``open-space`` vacuum to drift and orbit; ``deep-space`` stellar
#: surroundings, where a star or a black hole is the subject; ``structure`` built
#: surroundings; ``dock`` somewhere to berth; ``vast`` room for something much
#: bigger than a building; ``vista`` a clear view with no field of rubble to set a
#: world on; ``gravity`` anything to stand on, fly in or sink
#: through; ``air`` an atmosphere a bare face or an open garment can meet, which is a
#: render claim and not chemistry, and which vacuum and open water are the two places
#: that cannot grant; ``cloud-deck`` a cloud layer with open sky above it, which a
#: surface place has not; ``sunlight``; ``cold``; ``dust``; ``life``.
PLACE_AFFORDANCES: dict[str, frozenset[str]] = {
    # --- bands ---
    "deep space": frozenset({"open-space", "deep-space", "vast", "vista"}),
    "orbit": frozenset({"open-space", "vast", "sunlight"}),
    "cloud layer": frozenset({"sky", "vast", "sunlight"}),
    "planetary surface": frozenset({"ground", "floor", "sky", "vast", "sunlight"}),
    "interior": frozenset({"floor", "structure"}),
    # --- deep space, place by place ---
    "binary star system": frozenset({"open-space", "deep-space", "vast", "sunlight", "vista"}),
    "globular star cluster": frozenset({"open-space", "deep-space", "vast", "sunlight", "vista"}),
    "galactic core star swarm": frozenset({"open-space", "deep-space", "vast", "sunlight", "vista"}),
    "interstellar dust lane": frozenset({"open-space", "deep-space", "vast", "dust", "vista"}),
    "absorption dust nebula": frozenset({"open-space", "deep-space", "vast", "dust", "vista"}),
    "asteroid field": frozenset({"open-space", "deep-space", "vast", "dust"}),
    "derelict fleet drift": frozenset({"open-space", "deep-space", "vast", "dust"}),
    "cometary debris stream": frozenset({"open-space", "deep-space", "vast", "cold", "dust"}),
    "deep interstellar void": frozenset({"open-space", "deep-space", "vast", "cold", "vista"}),
    # --- orbit ---
    "orbital shipyard scaffold": frozenset({"open-space", "vast", "sunlight", "dock", "structure"}),
    "lagrange point station cluster": frozenset({"open-space", "vast", "sunlight", "dock", "structure"}),
    "ring station docking approach": frozenset({"open-space", "vast", "sunlight", "dock", "structure"}),
    "orbital elevator tether": frozenset({"open-space", "vast", "sunlight", "dock", "structure"}),
    "polar orbit above an ice world": frozenset({"open-space", "vast", "sunlight", "cold"}),
    "orbital debris belt": frozenset({"open-space", "vast", "sunlight", "dust"}),
    # --- cloud layer ---
    "floating cloud city platform": frozenset({"sky", "vast", "sunlight", "floor", "structure", "dock"}),
    "floating gas-harvester platform": frozenset({"sky", "vast", "sunlight", "floor", "structure", "dock"}),
    "high-altitude collector mooring deck": frozenset({"sky", "vast", "sunlight", "floor", "structure", "dock"}),
    "frozen cirrus ice-crystal band": frozenset({"sky", "vast", "sunlight", "cold"}),
    "methane rainstorm layer": frozenset({"sky", "vast", "sunlight", "water"}),
    "ammonia cloud layer": frozenset({"sky", "vast", "sunlight", "cold"}),
    # --- planetary surface ---
    "deep ocean trench of a water world": frozenset({"submerged", "floor", "cold"}),
    "subglacial ocean of an ice moon": frozenset({"submerged", "floor", "cold"}),
    "hydrothermal vent field of a water world": frozenset({"submerged", "floor"}),
    "rocky extraterrestrial shore": frozenset({"ground", "floor", "sky", "vast", "sunlight", "shoreline"}),
    "toxic seep basin": frozenset({"ground", "floor", "sky", "vast", "sunlight", "shoreline", "life"}),
    "glacier plain of an ice world": frozenset({"ground", "floor", "sky", "vast", "sunlight", "cold"}),
    "frozen methane flats": frozenset({"ground", "floor", "sky", "vast", "sunlight", "cold"}),
    "subsurface ice cavern": frozenset({"ground", "floor", "cold"}),
    "hollowed geode cavern": frozenset({"ground", "floor"}),
    "red dust plain of a dead world": frozenset({"ground", "floor", "sky", "vast", "sunlight", "dust"}),
    "orange sand dune sea": frozenset({"ground", "floor", "sky", "vast", "sunlight", "dust"}),
    "basalt mesa badlands": frozenset({"ground", "floor", "sky", "vast", "sunlight", "dust"}),
    "cracked salt flat": frozenset({"ground", "floor", "sky", "vast", "sunlight", "dust"}),
    "asteroid mining pit": frozenset({"ground", "floor", "sky", "vast", "sunlight", "dust"}),
    "barren alien wilderness": frozenset({"ground", "floor", "sky", "vast", "sunlight", "dust"}),
    "terraforming processor field": frozenset({"ground", "floor", "sky", "vast", "sunlight", "dust"}),
    # Open ground, not a structure: a granted "structure" would admit every corridor act.
    "frontier spaceport landing pad": frozenset({"ground", "floor", "sky", "vast", "sunlight", "dust"}),
    "temperate belt of a tidally locked world": frozenset({"ground", "floor", "sky", "vast", "sunlight", "dust"}),
    "bioluminescent fungal floor": frozenset({"ground", "floor", "sky", "vast", "sunlight", "life"}),
    "alien fungal growth": frozenset({"ground", "floor", "sky", "vast", "sunlight", "life"}),
    "overgrown ruin field of an abandoned colony": frozenset({"ground", "floor", "sky", "vast", "sunlight", "life"}),
    "crystalline flora spires": frozenset({"ground", "floor", "sky", "vast", "sunlight", "life"}),
    "domed colony concourse": frozenset({"floor", "structure", "sunlight"}),
    # --- interior ---
    "spacecraft hangar deck": frozenset({"floor", "structure", "dock"}),
    "station docking ring interior": frozenset({"floor", "structure", "dock"}),
    "hydroponics bay": frozenset({"floor", "structure", "life"}),
    # ``lab``: specimen tanks to break out of and to seal.
    "genetics laboratory": frozenset({"floor", "structure", "lab"}),
    "living bioship corridor": frozenset({"floor", "structure", "life"}),
    "terraced arboretum dome": frozenset({"floor", "structure", "life", "sunlight"}),
    "alien hive resin chamber": frozenset({"floor", "structure", "life"}),
    "cryogenic stasis bay": frozenset({"floor", "structure", "cold"}),
    "cargo airlock": frozenset({"floor", "structure", "dock"}),
    # --- the widened places, where they differ from their band ---
    "frozen comet belt": frozenset({"open-space", "deep-space", "vast", "cold"}),
    "derelict shipyard orbit": frozenset({"open-space", "vast", "sunlight", "dock", "structure"}),
    "station approach corridor": frozenset({"open-space", "vast", "sunlight", "dock", "structure"}),
    "methane sea shore": frozenset({"ground", "floor", "sky", "vast", "sunlight", "shoreline", "cold"}),
    "crater basin": frozenset({"ground", "floor", "sky", "vast", "sunlight", "shoreline"}),
    "black sand tidal flat": frozenset({"ground", "floor", "sky", "vast", "sunlight", "shoreline"}),
    "spore basin": frozenset({"ground", "floor", "sky", "vast", "sunlight", "shoreline", "life"}),
    "frozen sea ice": frozenset({"ground", "floor", "sky", "vast", "sunlight", "cold"}),
    "scattered asteroid cluster": frozenset({"open-space", "deep-space", "vast", "dust"}),
    # --- Round XXXII: streets have a floor and walls but no bare ground and no room for a ship ---
    "megacity thoroughfare": frozenset({"floor", "structure", "sky"}),
    "megacity tower rooftop": frozenset({"floor", "structure", "sky", "sunlight"}),
    "crowded alien bazaar": frozenset({"floor", "structure", "sky"}),
    "prison colony yard": frozenset({"floor", "structure", "sky", "sunlight"}),
    "giant frond thicket": frozenset({"ground", "floor", "sky", "vast", "sunlight", "life"}),
    "ruined alien temple complex": frozenset({"ground", "floor", "sky", "vast", "sunlight", "life"}),
    "starship breaking yard": frozenset({"ground", "floor", "sky", "vast", "sunlight", "dust"}),
    "field of fallen war mechs": frozenset({"ground", "floor", "sky", "vast", "sunlight", "dust"}),
    "megacity back alley": frozenset({"floor", "structure", "sky"}),
    "cloning vat chamber": frozenset({"floor", "structure", "lab"}),
    "hydroponic kelp-tank gallery": frozenset({"floor", "structure", "life"}),
    "orbital elevator counterweight shaft": frozenset({"floor", "structure"}),
    "sinkhole cenote of a karst world": frozenset({"ground", "floor", "sky", "vast", "sunlight", "shoreline", "life"}),
    "geothermal silica terraces": frozenset({"ground", "floor", "sky", "vast", "sunlight", "shoreline"}),
}

#: Round XXXII: an act that names its own place ("along a canyon floor", "through the
#: corridors") is granted only where that place is the scene. A band's affordance put a
#: corridor chase in a chapel and a canyon dive over a salt flat.
_HATCHLESS_ROOMS = frozenset({
    "alien hive resin chamber", "living bioship corridor", "terraced arboretum dome",
    "rotating habitat ring with curving ground", "dockside spacer cantina",
})
#: A building-sized machine fills these wall to wall: a tracked mech was drawn parked in a bar.
_SMALL_ROOMS = frozenset({
    "cockpit interior", "spacecraft bridge", "spacecraft corridor", "spacecraft interior", "airlock chamber",
    "cryogenic stasis bay", "medical bay", "observation cupola", "subterranean moon base corridor",
    "crew commons", "brig", "armoury", "chapel", "data vault", "maintenance crawlway", "crew quarters",
    "genetics laboratory", "living bioship corridor", "dockside spacer cantina", "hydroponics bay",
    "cloning vat chamber", "undersea habitat gallery", "megacity back alley",
    "hydroponic kelp-tank gallery", "orbital elevator counterweight shaft",
})
_PLACE_TOKENS: dict[str, tuple[str, ...]] = {
    "headroom": tuple(p for p in _ENVIRONMENT_SURFACE + _ENVIRONMENT_INTERIOR if p not in _SMALL_ROOMS),
    "corridor": (
        "spacecraft corridor", "spacecraft interior", "space station interior", "maintenance crawlway",
        "subterranean moon base corridor", "living bioship corridor", "station docking ring interior",
    ),
    "bulkhead": tuple(p for p in _ENVIRONMENT_INTERIOR if p not in _HATCHLESS_ROOMS),
    "gantry": (
        "spacecraft hangar deck", "reactor hall", "cargo hold", "spacecraft engine room",
        "station docking ring interior",
    ),
    "asteroids": (
        "asteroid field", "scattered asteroid cluster", "orbital debris belt", "gas giant ring system",
        "cometary debris stream", "frozen comet belt",
    ),
    "nebula": (
        "emission nebula", "absorption dust nebula", "supernova remnant shell", "emission shell remnant",
        "collapsing molecular cloud", "protostar nursery", "interstellar dust lane",
    ),
    "canyon": ("obsidian canyon", "basalt mesa badlands"),
    "dune": (
        "orange sand dune sea", "red dust plain of a dead world", "barren alien wilderness",
        "black sand tidal flat",
    ),
    "salt": ("cracked salt flat",),
    "maglev": (
        "megacity thoroughfare", "domed colony concourse", "red dust plain of a dead world",
        "glacier plain of an ice world", "cracked salt flat", "temperate belt of a tidally locked world",
        "terraforming processor field", "asteroid mining pit", "frontier spaceport landing pad",
    ),
    "shrine": ("chapel", "ruined alien temple complex", "overgrown ruin field of an abandoned colony"),
    "bar": (
        "dockside spacer cantina", "crowded alien bazaar", "megacity thoroughfare", "megacity back alley",
        "domed colony concourse", "station docking ring interior", "crew commons",
    ),
}
for _token, _places in _PLACE_TOKENS.items():
    for _place in _places:
        _band = next(b for b, members in ENVIRONMENT_BANDS.items() if _place in members)
        PLACE_AFFORDANCES[_place] = PLACE_AFFORDANCES.get(_place, PLACE_AFFORDANCES[_band]) | {_token}

#: Anything to stand on, fly in or sink through has gravity; open space does not.
_GRAVITY_SOURCES = frozenset({"ground", "floor", "sky", "shoreline", "submerged"})
#: A bare face or an open garment can meet this place; a render claim, not chemistry.
_AIR_EXCLUDED = frozenset({"open-space", "submerged", "vacuum"})
#: ``aloft``: no surface under the camera -- open space, or above the cloud tops.
#: What a fleet manoeuvre needs; a planetary surface affords ``sky`` but is not aloft.
#: Open water at a shore or all around: what a body that only swims needs, since
#: needs are all-of and a swimmer is at home in either.
_WATER_SOURCES = frozenset({"shoreline", "submerged"})
#: Above the cloud tops; a surface has sky but no cloud deck below it.
_CLOUD_DECK_PLACES = frozenset({
    "cloud layer", "floating cloud city platform", "ammonia cloud layer",
    "floating gas-harvester platform",
    "frozen cirrus ice-crystal band", "methane rainstorm layer",
    "high-altitude collector mooring deck",
})
PLACE_AFFORDANCES = {
    place: (
        affordances
        | ({"gravity"} if affordances & _GRAVITY_SOURCES else set())
        | ({"air"} if not affordances & _AIR_EXCLUDED else set())
        | ({"cloud-deck"} if place in _CLOUD_DECK_PLACES else set())
        | ({"water"} if affordances & _WATER_SOURCES else set())
        | ({"aloft"} if affordances & {"open-space"} or place in _CLOUD_DECK_PLACES else set())
    )
    for place, affordances in PLACE_AFFORDANCES.items()
}

#: Actions that need something underneath them. A nest is built on a surface
#: or a deck; in open space there is nothing under it to guard.
_FLOOR_BOUND: tuple[str, ...] = (
    "guarding a nest",
    "brooding over a clutch of luminous cysts",
    "lifting a cargo container overhead",
    "carrying an injured crewmember",
    "pulling a damaged unit to cover",
)


#: Actions that need something solid underfoot.
_SURFACE_BOUND: tuple[str, ...] = (
    # spacefarer
    "planting a survey marker in red dust",
    "signalling a descending lander with a flare",
    # robot or mech
    "boring into rock with a heavy rock drill",
    "striding through waist-deep drifts",
    "planting sensor stakes in a grid",
    "rising from a half-buried crouch",
    # alien creature
    "burrowing up through fractured rock",
    "dragging a kill toward its burrow",
    "grazing on radiant foliage",
    # wreck
    "settling deeper into the sand",
    "scraping against the rock it landed on",
    "disappearing under a creeping fungal mat",
    # alien artifact
    "sinking into the dust it rests on",
    # surface vehicle -- kept even though the kind is already excluded off the
    # surface, because a wired foreign entity can occupy a slot this pack never
    # gave a kind to.
    "climbing a dune ridge at full throttle",
    "kicking up a long dust plume",
    "taking hits from a ridge line",
    "fording a shallow methane channel",
    "spinning a track in loose scree",
    "racing a storm front toward shelter",
    "edging down a crater wall at a steep angle",
    "hovering low over broken ground",
)

#: Actions that need liquid to wade, float or sink in.
_WATER_BOUND: tuple[str, ...] = (
    "leaking a slick across the water",
)

#: Actions that need open air *and* ground under them.
_SKY_BOUND: tuple[str, ...] = (
    "wheeling in slow circles high overhead",
)

#: Actions that need open space around them. Indoors and inside a gas giant
#: there is neither the room nor the vacuum.
_OPEN_SPACE_BOUND: tuple[str, ...] = (
    "drifting slowly through the void",
    "emerging from a nebula",
    "fleeing through an asteroid field",
    "breaking orbit on a long burn",
    "trailing an ion tail across the void",
    "trailing a captured asteroid in a long arc",
    "trailing an infalling comet across its face",
    "drawing debris into a slow orbit around itself",
    "drifting through a debris field",
    "shedding plates into a slow debris trail",
    "hanging at a steep angle against the stars",
    "deploying survey drones in a spreading fan",
)

#: Actions that only happen inside something. Voiced anywhere else they read as
#: a scene the viewer cannot see.
_INDOOR_BOUND: tuple[str, ...] = (
    "hauling a stretcher through a smoking corridor",
    "taking cover behind a buckled bulkhead",
    "stalking prey through the corridors",
    "dropping down out of an open ceiling vent",
    "sweeping a corridor with its optics",
    "spinning a resin nest between girders",
    "clearing debris from a blocked hatch",
    "powering down into a maintenance cradle",
    "beckoning urgently toward an open airlock",
    "leading a boarding party through a cut hatch",
)

#: Actions that need a dock to happen at. A ship unloading cargo onto a docking
#: arm on a dune sea is the same class of mismatch as one settling into sand in
#: orbit -- the action names a structure the setting does not have.
_DOCK_BOUND: tuple[str, ...] = (
    "unloading cargo onto a docking arm",
    "repelling a boarding assault at the main lock",
    "shuttering its docks against an incoming barrage",
    "taking on fuel from a refuelling starship's boom",
)


#: ``{field: {value: needs}}`` -- what each value requires of the place. The
#: engine excludes a value from every environment whose affordances lack ANY
#: of its needs. Built from the classes above so the membership has one source;
#: a new value declares its own need here, and the affordance lint fails the
#: one that forgets.
#: one that forgets.
_CONTEXT_NEEDS: dict[str, frozenset[str]] = {
    **{value: frozenset({"open-space"}) for value in CONTEXT_POOLS["deep space"]},
    **{value: frozenset({"open-space"}) for value in CONTEXT_POOLS["orbit"]},
    **{value: frozenset({"sky"}) for value in CONTEXT_POOLS["cloud layer"]},
    **{value: frozenset({"ground"}) for value in CONTEXT_POOLS["planetary surface"]},
    **{value: frozenset({"floor"}) for value in CONTEXT_POOLS["interior"]},    **{value: frozenset({"ground"}) for value in CONTEXT_POOLS["subsurface ice cavern"]},
    **{value: frozenset({"ground"}) for value in CONTEXT_POOLS["hollowed geode cavern"]},
    **{value: frozenset({"submerged"}) for value in CONTEXT_POOLS["deep ocean trench of a water world"]},
    **{value: frozenset({"submerged"}) for value in CONTEXT_POOLS["subglacial ocean of an ice moon"]},
    **{value: frozenset({"submerged"})
       for value in CONTEXT_POOLS["hydrothermal vent field of a water world"]},
    **{value: frozenset({"floor", "structure"}) for value in CONTEXT_POOLS["domed colony concourse"]},
    **{value: frozenset({"ground"}) for value in CONTEXT_POOLS["frontier spaceport landing pad"]},
    **{value: frozenset({"floor", "structure"}) for value in CONTEXT_POOLS["genetics laboratory"]},
    **{value: frozenset({"floor", "structure"}) for value in CONTEXT_POOLS["living bioship corridor"]},
    **{value: frozenset({"floor", "structure"}) for value in CONTEXT_POOLS["terraced arboretum dome"]},
    **{value: frozenset({"cloud-deck"})
       for place in ("floating gas-harvester platform",
                     "frozen cirrus ice-crystal band", "methane rainstorm layer",
                     "high-altitude collector mooring deck")
       for value in CONTEXT_POOLS[place]},
    "curtain of high-altitude rime cloud": frozenset({"cloud-deck", "sky"}),
    "dark slanting curtain of methane rain": frozenset({"cloud-deck", "gravity"}),
    "row of folded collector panels along the deck": frozenset({"cloud-deck", "floor"}),
    "array of mooring clamps bolted to the outer rim": frozenset({"cloud-deck", "dock"}),
    "curving wind-deflector wall at the deck edge": frozenset({"cloud-deck", "floor"}),
    **{value: frozenset({"floor", "structure"})
       for place in ("hydroponic kelp-tank gallery", "orbital elevator counterweight shaft")
       for value in CONTEXT_POOLS[place]},
    **{value: frozenset({"ground"})
       for place in ("sinkhole cenote of a karst world", "geothermal silica terraces")
       for value in CONTEXT_POOLS[place]},
    "curtain of hanging alien vines above dark water": frozenset({"ground", "shoreline"}),
    "pool of deep mineral water at the basin floor": frozenset({"ground", "shoreline"}),
    **{value: frozenset({"floor", "structure"})
       for place in ("megacity thoroughfare", "megacity tower rooftop", "crowded alien bazaar",
                     "prison colony yard", "dockside spacer cantina", "megacity back alley",
                     "cloning vat chamber", "undersea habitat gallery")
       for value in CONTEXT_POOLS[place]},
    **{value: frozenset({"ground"})
       for place in ("giant frond thicket", "ruined alien temple complex", "starship breaking yard",
                     "field of fallen war mechs")
       for value in CONTEXT_POOLS[place]},
}
VALUE_NEEDS: dict[str, dict[str, frozenset[str]]] = {
    CONTEXT_FIELD: _CONTEXT_NEEDS,
    "situation": {
        **{value: frozenset({"ground"}) for value in _SURFACE_BOUND},
        **{value: frozenset({"shoreline"}) for value in _WATER_BOUND},
        **{value: frozenset({"sky", "ground"}) for value in _SKY_BOUND},
        **{value: frozenset({"open-space"}) for value in _OPEN_SPACE_BOUND},
        **{value: frozenset({"structure"}) for value in _INDOOR_BOUND},
        **{value: frozenset({"dock"}) for value in _DOCK_BOUND},
        **{value: frozenset({"floor"}) for value in _FLOOR_BOUND},
    },
    # What a kind of subkind needs of the place. A submersible needs water, a
    # glider needs sky, a walker needs a floor, a star needs stellar
    # surroundings.
    "subkind": {
        "submersible": frozenset({"submerged"}),
        "bathyscaphe": frozenset({"submerged"}),
        "seabed crawler": frozenset({"submerged"}),
        "sunken submersible": frozenset({"submerged"}),
        "aquatic swimmer": frozenset({"submerged"}),
        "high-altitude glider": frozenset({"sky"}),
        # Its twin in the "flying" group, and it was missing this entry: with no
        # need of its own a glider was feasible at the bottom of an ocean trench,
        # which is also why the event floor was being asked about it there.
        "survey glider": frozenset({"sky"}),
        "avian analogue": frozenset({"sky"}),
        "membrane-winged hunter": frozenset({"sky"}),
        "cloud-grazing soarer": frozenset({"sky"}),
        "abyssal hunter": frozenset({"submerged"}),
        "shell-backed reef grazer": frozenset({"submerged"}),
        **{v: frozenset({"floor", "headroom"}) for v in (
            "combat mech", "mining loader", "siege mech", "terraforming walker", "scout walker",
            "cargo hauler unit",
        )},
        "hound unit": frozenset({"floor"}),
        "serpent unit": frozenset({"floor"}),
        "scarab unit": frozenset({"floor"}),
        "void combat mech": frozenset({"open-space"}),
        "hull-crawler robot": frozenset({"open-space"}),
        "salvage construction mech": frozenset({"open-space"}),
        "stellar collector array": frozenset({"deep-space", "vast"}),
        "hollowed moon fortress": frozenset({"deep-space", "vast"}),
        "hover skiff": frozenset({"shoreline"}),
        # A train needs its guideway: ``maglev`` is granted in _PLACE_TOKENS.
        "maglev train": frozenset({"maglev"}),
        "racing pod": frozenset({"ground", "sky", "vast"}),
        # It pours drinks, so there is a bar: ``bar`` is granted in _PLACE_TOKENS.
        "bartender robot": frozenset({"bar"}),
        "rover": frozenset({"floor"}),
        "crawler": frozenset({"floor"}),
        "sand crawler": frozenset({"floor"}),
        "tracked hauler": frozenset({"floor"}),
        "ground transport": frozenset({"floor"}),
        "ice cutter": frozenset({"floor", "cold"}),
        "ice-boring rig": frozenset({"floor", "cold"}),
        "seed-vault conservatory": frozenset({"open-space"}),
        "celestial astrolabe": frozenset(),
        "prismatic crystal pylon": frozenset(),
        "walker": frozenset({"floor"}),
        "labour droid": frozenset({"floor"}),
        "sentry unit": frozenset({"floor"}),
        "security automaton": frozenset({"floor"}),
        "exosuit walker": frozenset({"floor"}),
        "reptilian grazer": frozenset({"floor"}),
        "silicate browser": frozenset({"floor"}),
        "burrowing worm-form": frozenset({"floor"}),
        "marauder": frozenset({"floor"}),
        "insectoid": frozenset({"floor"}),
        "arachnoid": frozenset({"floor"}),
        "parasitic brood": frozenset({"floor"}),
        # Round XV: ``ground``, not ``floor`` -- a fungal colony in a colony
        # concourse was drawn growing out of the metal deck.
        "plant-form": frozenset({"ground"}),
        "fungal colony": frozenset({"ground"}),
        "crystalline growth": frozenset({"ground"}),
        # A tentacled bell-body on a dry mining pit drew an Earth octopus.
        "cephalopod": frozenset({"water"}),
        "buried lander": frozenset({"ground"}),
        "gate ring": frozenset({"vast"}),
        "alien engine": frozenset({"vast"}),
        "star": frozenset({"deep-space"}),
        "neutron star": frozenset({"deep-space"}),
        "black hole": frozenset({"deep-space"}),
        "nebula cloud": frozenset({"deep-space"}),
        "binary star pair": frozenset({"deep-space"}),
    },
    # A relation that needs open space around it.
    "relation": {
        "orbiting": frozenset({"open-space"}),
        "drifting beside": frozenset({"open-space"}),
    },
    # A condition that names an environmental *deposit* needs a place that
    # could deposit it. ``ice-encrusted`` in a lava field is the class of
    # defect a per-field check cannot see. A face condition also needs air: a
    # sunburnt or exhausted face is a bare face, and vacuum holds none.
    "condition": {
        "ice-encrusted": frozenset({"cold"}),
        "frost-rimed": frozenset({"cold"}),
        "dust-caked": frozenset({"dust"}),
        "dust-streaked": frozenset({"dust"}),
        "overgrown": frozenset({"life"}),
        "sun-bleached": frozenset({"sunlight"}),
        "sunburnt": frozenset({"sunlight", "air"}),
        "exhausted": frozenset({"air"}),
        "scarred": frozenset({"air"}),
    },
    # A garment that leaves a face or a throat open needs air to meet. A sealed
    # suit says so in its spoken form instead (``SPOKEN["material"]``), so a
    # person in vacuum or underwater is never drawn with a bare face.
    "material": {
        "woven thermal-weave suit": frozenset({"air"}),
        "mail-weave undersuit": frozenset({"air"}),
        "cracked polymer flight suit": frozenset({"air"}),
        "reinforced flight suit": frozenset({"air"}),
        "quilted insulation suit": frozenset({"air"}),
        "woven meta-aramid suit": frozenset({"air"}),
        "high-collared ceremonial command tunic": frozenset({"air"}),
        "layered envoy robes": frozenset({"air"}),
        "scaled flight harness": frozenset({"air"}),
    },
    # An aperture that opens the face to the air needs air around it.
    "aperture": {
        "open visor": frozenset({"air"}),
        "hood opening": frozenset({"air"}),
        "respirator grille": frozenset({"air"}),
        "breathing mask vent": frozenset({"air"}),
    },
}


#: A form a model reads as an Earth craft rather than as a starship. A crescent
#: wing in a blue sky is an airliner whatever the qualifier says, so the shape
#: stays in open space, where nothing it could be mistaken for is around.
VALUE_NEEDS["form"] = {
    value: frozenset({"open-space"})
    for value in (
        "delta-wing hull", "flat wide-winged hull", "crescent-wing hull",
        "crescent hull", "stacked-deck tower hull", "layered terrace hull",
        "T-shaped prow hull", "forked twin-prow hull", "broad blunt-nosed hull",
        "twin-hulled frame", "modular boxy cargo hull",
    )
}


#: Repairs the affordance lint named: each value names a place in its own text,
#: so the need is declared rather than the keyword weakened. Kept as an update
#: so the value card lives beside the lint that found it.
VALUE_NEEDS["situation"].update({
    "settling onto the water on its belly": frozenset({"shoreline"}),
    "kneeling to study a fresh bootprint": frozenset({"floor", "ground"}),
    "crouching behind a cargo pod": frozenset({"floor", "structure"}),
    "cutting through a jammed airlock with a plasma cutter": frozenset({"structure"}),
    "shouldering a buckling bulkhead back into place": frozenset({"structure"}),
    "carrying a child through a smoke-filled corridor": frozenset({"structure"}),
    "running through a collapsing gantry": frozenset({"structure"}),
    "holding an airlock door shut against boarders": frozenset({"structure"}),
    "rising from a half-buried crouch": frozenset({"ground", "floor"}),
    "tearing a hatch off its hinges": frozenset({"structure"}),
    "picking itself up beside a collapsed gantry": frozenset({"structure"}),
    "burying its fist in a bulkhead": frozenset({"structure"}),
    "spinning a resin nest between girders": frozenset({"floor", "structure"}),
    "hovering just above a plinth": frozenset({"floor"}),
    "hovering above a fallen plinth": frozenset({"floor"}),
    "settling onto a stone plinth": frozenset({"floor"}),
    "drawing a spiral of dust into orbit": frozenset({"open-space"}),
    "turning a cupola toward a nebula": frozenset({"open-space"}),
    "towing a string of cargo pods over rough ground": frozenset({"ground"}),
    "charging across open ground with its ramp raised": frozenset({"ground"}),
    "churning through a muddy flat": frozenset({"ground"}),
    "sliding down a scree slope": frozenset({"ground"}),
    "cutting through a dust storm at low altitude": frozenset({"sky"}),
    "sheltering a nest of hull-borers": frozenset({"floor"}),
})


#: The places a value names when it names one. These are the situations the lint
#: exposes once the blanket allowlist is narrowed: a shared pool key cannot carry
#: the need (the union rule would demand every place its groups are drawn in), so
#: the need is declared on the value. A declared empty set is deliberate -- the
#: action reads anywhere, and saying so is what keeps the coverage gate at 100%.
VALUE_NEEDS["situation"].update({
    # the cross-genre core: an action true of any subject still names its ground
    "advancing across open ground": frozenset({"ground"}),
    "crossing the open ground": frozenset({"ground"}),
    "rising from a low crouch": frozenset({"floor"}),
    # a starship's own manoeuvre names the orbit it holds
    "settling into a parking orbit": frozenset({"open-space"}),
    # a surface vehicle's actions name the ground under the wheels or tracks
    "sliding sideways on loose gravel": frozenset({"ground"}),
    "parking beside a rock outcrop": frozenset({"ground"}),
    "lowering a ramp onto sand": frozenset({"ground", "air"}),
    "crawling over a field of boulders": frozenset({"ground"}),
    "crossing a dry riverbed": frozenset({"ground"}),
    "rocking over a boulder": frozenset({"ground"}),
    "spraying mud from its tracks": frozenset({"ground"}),
    # a creature action can still name the medium: a shuttle flees through open
    # space, a captured drone can be coiled anywhere, a sled is towed over ground
    "striking at a fleeing courier starship": frozenset({"open-space"}),
    "coiling its body into a tight spiral": frozenset(),
})
VALUE_NEEDS["subkind"].update({
    "asteroid": frozenset({"open-space"}),
    "nebula cloud": frozenset({"open-space"}),
    "orbital shipyard": frozenset({"open-space"}),
    "void monastery": frozenset({"open-space"}),
    "void grazer": frozenset({"open-space"}),
    "vacuum drifter": frozenset({"open-space"}),
    "stripped void freighter": frozenset({"open-space"}),
    "beached hulk": frozenset({"shoreline"}),
    "sand crawler": frozenset({"floor", "ground"}),
    "buried frigate": frozenset({"ground"}),
    "crashed hull": frozenset({"ground"}),
    "fossilised bioship": frozenset({"ground"}),
    "drifting hulk": frozenset({"open-space"}),
    "comet": frozenset({"open-space"}),
})

#: A type that can exist anywhere its kind is offered says so.
_TYPES_NEEDING_NOTHING: tuple[str, ...] = (
    "rocky planet", "gas giant", "ice moon", "ringed world", "dwarf planet", "rogue planet",
    "volcanic moon", "ocean world", "ring system", "ice giant", "lava world", "carbon planet",
    "shattered planet", "energy being", "colonial swarm", "gelatinous mass",
    "gaseous drifter", "lithovore", "hive caste", "spore-caste drone", "mimic form",
    "radial hunter", "filter-swarm", "symbiont pair", "sessile brooder", "crystal grazer",
    "plasma drifter", "burrowing horror", "pilot", "engineer", "captain", "marine", "scientist",
    "medic", "smuggler", "colonist", "navigator", "salvager", "diplomat", "mercenary", "raider",
    "xenobiologist", "crew technician", "prospector", "void order priest", "quartermaster",
    "cyborg operative",
    "archaeologist", "cartographer", "repair drone", "survey drone", "android",
    "medical automaton", "swarm drone", "courier drone", "welding drone", "siege mech",
    "scout walker", "monolith", "obelisk", "beacon", "data core", "containment vault",
    "relic sphere", "sarcophagus pod", "resonant lattice spire", "drifting cargo pod",
    "sealed reliquary", "power cell array", "navigation marker pylon", "memory shard",
    "gravity anchor", "sealed gateway", "hovercraft", "skimmer", "hover bike",
    # "survey glider" was here and is not any more: this table is applied after
    # the per-value needs above and overwrote its own entry, so a glider needed
    # nothing of a place and was feasible at the bottom of an ocean trench. Its
    # twin "high-altitude glider" has always declared {"sky"}.
    "landing shuttlecraft", "drop pod", "amphibious crawler", "cargo sled",
    "burnt-out star cruiser", "ghost starliner", "collapsed station spar",
    "shattered interceptor", "abandoned mining rig", "half-salvaged star carrier",
    "torn-open habitat module", "gutted engine section",
)
VALUE_NEEDS["subkind"].update({value: frozenset() for value in _TYPES_NEEDING_NOTHING})
_WORLD_TYPE_NEEDS = frozenset({"deep-space", "vista"})
VALUE_NEEDS["subkind"].update({
    value: _WORLD_TYPE_NEEDS
    for group in ("solid world", "gas world", "disc system")
    for value in SUBKIND_GROUPS[group]
})
# D15: an alien person can stand anywhere a spacefarer can.
VALUE_NEEDS["subkind"].update({
    value: frozenset()
    for value in SUBKIND_GROUPS["alien people"]
})
VALUE_NEEDS[CONTEXT_FIELD].update({
    "stand of glass-bladed spires": frozenset({"ground"}),
    "thicket of glassy spore-towers": frozenset({"ground"}),
    "slope of lithophyte crusts": frozenset({"ground"}),
    "swarm of drifting luminous spore-motes": frozenset({"ground", "life"}),
    "grove of bulbous tube-flora": frozenset({"ground"}),
    "stand of tall luminous crystal spires": frozenset({"ground"}),
    "grove of chitin-plated fan-spires": frozenset({"ground"}),
    "field of light-drinking crystal fronds": frozenset({"ground"}),
    "service gantry above the deck": frozenset({"floor", "structure"}),
    "hatch standing open at the far end": frozenset({"floor", "structure"}),
})


# ---------------------------------------------------------------------------
# The affordance lint, and the defaults that make a huge pool safe
# ---------------------------------------------------------------------------
#
# A value that names a place-affordance in its own text must declare the need,
# or the lint in ``tests/validate_data.py`` fails it. The keyword list is
# deliberately narrow: a broad word matches half the corpus and the allowlist
# then grows without bound. ``AFFORDANCE_ALLOWLIST`` holds the needs-free cores,
# whose whole design is to be place-neutral.

#: ``{affordance: (keyword, ...)}`` -- the words that name a place in a value.
AFFORDANCE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "ground": (
        "sand", "dune", "scree", "gravel", "regolith", "salt flat", "canyon floor", "canyon wall",
        "riverbed", "mud", "soil", "boulder", "ridge", "ridge line", "broken ground",
        "open ground", "the ground", "rock outcrop", "slope", "cliff", "grit", "ruts",
        "cave mouth", "landing site", "crater wall", "crater floor",
    ),
    "floor": (
        "nest", "clutch of", "deck", "plinth", "kneel", "kneeling", "crouch", "crouching",
        "prone", "stretcher", "cart",
    ),
    "structure": (
        "airlock", "corridor", "hatch", "bulkhead", "girder", "girders", "gantry", "catwalk",
        "doorway", "door", "the hold", "cargo hold", "console", "seat", "cockpit", "ladder",
        "shaft", "cryo", "ceiling", "vents", "a wall", "low wall", "collapsing wall",
        # Round XXI: acts that presume a built interior around the actor. They
        # had no declared need, so a medic "sealed a hull breach with a foam
        # sprayer" on a fungal floor and a robot "cut a panel free" on a lava
        # field -- and the same acts reached fantasy and horror places whole.
        "hull breach", "breach", "panel", "cabling", "strut", "compartment",
        "falling beam", "cargo pod", "closing gap", "containment field", "the air thins",
    ),
    "gravity": (
        "falling", "falls", "under its own weight", "slide", "avalanche", "slumping", "burying",
        "down a slope", "mid-air", "out of the air", "off their feet", "toppling", "rockslide",
    ),
    "shoreline": (
        "shore", "lake", "marsh", "beach", "tide", "surf", "swamp", "riverbank", "coast",
        "water", "shallows",
    ),
    "submerged": (
        "underwater", "seabed", "abyssal", "sunken", "trench floor", "sonar", "ballast", "bubbles",
    ),
    "open-space": (
        "orbit", "void", "vacuum", "asteroid", "nebula", "deep space", "the stars", "debris field",
        "for a jump",
    ),
    "sky": (
        "thermals", "banking", "altitude", "cloud layer", "cloud deck", "storm band", "crosswind",
        "gust", "turbulence", "sky",
    ),
    "air": (
        "mid-air", "out of the air", "the wind", "into the wind",
    ),
    "cloud-deck": (
        "cloud tops", "storm band", "cloud bank", "cloud columns", "lightning front",
        "thermal column", "updraft", "downdraft", "the clouds",
    ),
    "dock": ("dock", "berth", "mooring", "drydock"),
}

#: The fields the lint and the coverage gate read. ``form`` is deliberately not
#: here: a shape does not need a place, it needs a *stance*, and the stance axis
#: is what keeps a ring out of a gravity well. Scanning a shape for the word
#: "deck" only ever finds a substring of "stacked-deck".
#: Task 4 Step 5 -- every situation declares the place it needs. The needs below are
#: the union of the affordance keywords its own text names, plus the place a shared
#: action is drawn in; a value that reads anywhere the subject can exist says so with
#: an explicit empty set. Grouped by the pool key it is authored under.
VALUE_NEEDS["situation"].update({
    "sweeping a red scanning laser across the room": frozenset({"structure", "bulkhead"}),  # robot or mech,small drone
    "angling its mirrors toward a star": frozenset({}),  # space station
    "studying a projected chart with a frown": frozenset({"floor"}),  # spacefarer
    "backing up to a cargo pod": frozenset({"structure"}),  # flying,hovering,legged,surface vehicle,underwater,wheeled/tracked
    "being circled by scanning drones": frozenset({}),  # alien artifact
    "being sliced open by the cutting beams of small drones": frozenset({}),  # wreck
    "being examined by a survey drone": frozenset({"floor"}),  # _default
    "being guarded by a flight of sentry drones": frozenset({"floor"}),  # alien artifact
    "being uncovered by a lone prospector brushing away the dust": frozenset({}),  # alien artifact
    "being stripped by a swarm of salvage drones": frozenset({}),  # space station,wreck
    "being surveyed by a drifting inspection drone": frozenset({}),  # wreck
    "being swarmed by small starships at every docking arm": frozenset({"dock"}),  # space station
    "pulsing in slow waves that ripple across the ground around it": frozenset({"ground"}),  # alien artifact
    "berthing rows of small spacecraft along its central truss": frozenset({}),  # space station
    "braking hard at a cliff edge": frozenset({"ground"}),  # flying,hovering,legged,surface vehicle,underwater,wheeled/tracked
    "breaking apart in a slow avalanche": frozenset({"gravity"}),  # wreck
    "breaking apart after a stray meteoroid strike": frozenset({}),  # _default
    "breaking in half across a failing frame": frozenset({}),  # courier,starship
    "breaking out of a containment field with a single lunge": frozenset({"structure"}),  # alien creature,diffuse being
    "breaking up as it falls": frozenset({"gravity"}),  # wreck
    "breaking up under a barrage along its central hull": frozenset({}),  # courier,starship
    "buckling as its main girder gives way": frozenset({"structure"}),  # wreck
    "bursting a hub against an obstacle": frozenset({}),  # flying,hovering,legged,surface vehicle,underwater,wheeled/tracked
    "shaking flakes of hardened resin from its back": frozenset({}),  # alien creature,diffuse being
    "bursting in a wave of light": frozenset({}),  # alien artifact
    "bursting through a sealed door": frozenset({"structure"}),  # alien creature
    "sending a slide of rubble and debris down the slope below it": frozenset({"gravity", "ground"}),  # wreck
    "burying its fist in a bulkhead": frozenset({"gravity", "structure"}),  # robot or mech
    "carrying a cage of refit scaffolding": frozenset({}),  # space station
    "sidestepping a rockslide pouring down a slope": frozenset({"gravity", "air"}),  # robot or mech,small drone
    "grabbing a handhold as the deck lurches": frozenset({"gravity", "air"}),  # spacefarer
    "catching the light along a torn edge": frozenset({}),  # wreck
    "chalking a mark on a wall": frozenset({"structure", "air"}),  # spacefarer
    "churning up a spray of grit": frozenset({"ground"}),  # flying,hovering,legged,surface vehicle,underwater,wheeled/tracked
    "circling a landing site": frozenset({"ground"}),  # flying,hovering,legged,surface vehicle,underwater,wheeled/tracked
    "climbing a hull on magnetic boots": frozenset({"floor"}),  # spacefarer
    "climbing over a low wall": frozenset({"structure"}),  # robot or mech,small drone
    "collapsing into a singularity": frozenset({}),  # alien artifact
    "breaking apart as whole modules tear away from its central core": frozenset({}),  # space station
    "resting deep in the crater it gouged": frozenset({}),  # wreck
    "collapsing under its own weight": frozenset({"gravity"}),  # wreck
    "coming apart along one long seam": frozenset({}),  # _default
    "cracking open along a docking arm": frozenset({}),  # space station
    "lying cracked open beside a dead survey drone": frozenset({}),  # alien artifact
    "cracking open along a seam in the hull": frozenset({}),  # courier,starship
    "cracking the ground beneath it": frozenset({"ground"}),  # alien artifact
    "hurling back a suited salvager who tried to cut into it": frozenset({}),  # alien artifact
    "crawling up a vertical face": frozenset({}),  # alien creature
    "cresting a rise in a cloud of dust": frozenset({"ground"}),  # flying,hovering,legged,surface vehicle,underwater,wheeled/tracked
    "crossing a star field in silhouette": frozenset({}),  # courier,starship
    "crouching to inspect wreckage": frozenset({"floor"}),  # robot or mech,small drone
    "crumbling into a field of drifting debris": frozenset({}),  # wreck
    "slamming its whole bulk down": frozenset({}),  # alien creature,diffuse being
    "shedding a slab of plating as it settles": frozenset({"gravity"}),  # wreck
    "curling into a defensive coil": frozenset({}),  # alien creature,diffuse being
    "cutting a panel free": frozenset({"structure"}),  # robot or mech,small drone
    "cycling a lock with a burst of vapour": frozenset({}),  # space station
    "decelerating on a long plume": frozenset({}),  # courier,starship
    "throwing arcs of lightning at an approaching survey rover": frozenset({}),  # alien artifact
    "flinching from a burst of steam from a split pipe": frozenset({"gravity"}),  # spacefarer
    "pinning a salvage drone beneath a buckled plate": frozenset({}),  # wreck
    "dragging a survivor into the dark": frozenset({}),  # alien creature
    "pulling a spiral of loose rubble toward its base": frozenset({}),  # alien artifact
    "drawing loose debris through the air toward itself": frozenset({"floor", "gravity"}),  # alien artifact
    "drifting with its bays sealed": frozenset({}),  # space station
    "drifting with its engines cold": frozenset({}),  # courier,starship
    "drilling a core sample from the bedrock": frozenset({"ground"}),  # surface vehicle
    "drilling into a wall": frozenset({"structure"}),  # robot or mech
    "driving through a blockade line": frozenset({}),  # starship
    "launching a probe from a nose bay": frozenset({}),  # courier,starship
    "dropping toward a landing pad on its belly thrusters": frozenset({}),  # surface vehicle
    "dumping fuel in a spreading cloud": frozenset({}),  # courier,starship
    "extending a cluster of feelers": frozenset({}),  # alien creature,diffuse being
    "extending a docking arm": frozenset({}),  # space station
    "extending a new module on assembly arms": frozenset({}),  # space station
    "extending a sampling boom": frozenset({}),  # flying,hovering,legged,surface vehicle,underwater,wheeled/tracked
    "extending a tool turret": frozenset({}),  # robot or mech,small drone
    "picking itself up beside a collapsed gantry": frozenset({"gravity", "structure"}),  # robot or mech
    "fanning a set of gill frills": frozenset({}),  # alien creature,diffuse being
    "feeding on a wreck's power core": frozenset({}),  # alien creature
    "sealing a hull breach with a foam sprayer": frozenset({"floor", "structure"}),  # spacefarer
    "firing a full weapons array at a closing formation": frozenset({}),  # starship
    "firing point-defence into a swarm": frozenset({}),  # space station
    "flaring a docking guide light": frozenset({}),  # space station
    "flaring in a single hard pulse": frozenset({}),  # _default
    "flaring its drive coils for a jump": frozenset({"open-space"}),  # starship
    "flashing a signal beacon in a slow pattern": frozenset({}),  # courier,starship
    "strobing a red beacon from its mast": frozenset({}),  # space station
    # Named a rock with no need for one -- a burrowing horror flattened
    # against a literal boulder in open space, in a "derelict shipyard
    # orbit" with nothing solid to press against.
    "flattening itself against a rock": frozenset({"ground"}),  # alien creature,diffuse being
    "fleeing in a hard turn": frozenset({}),  # _default
    "flipping onto its back on a hard turn": frozenset({}),  # flying,hovering,legged,surface vehicle,underwater,wheeled/tracked
    "floating above a ruined floor": frozenset({"structure"}),  # alien artifact
    "following a set of wheel ruts": frozenset({"ground"}),  # flying,hovering,legged,surface vehicle,underwater,wheeled/tracked
    "giving way under a salvage drone's cutting beam": frozenset({}),  # wreck
    "snuffing out the work lights set up around it one by one": frozenset({"floor"}),  # alien artifact
    "going down under a swarm of small scavenger drones": frozenset({}),  # robot or mech,small drone
    "locking up mid-motion with a seized joint": frozenset({}),  # robot or mech,small drone
    "clawing up a rocky slope": frozenset({"ground"}),  # flying,hovering,legged,surface vehicle,underwater,wheeled/tracked
    "hanging motionless in the open": frozenset({}),  # _default
    "hanging above a perfectly round crater it has carved into the ground": frozenset({"ground"}),  # alien artifact
    "feeding on a torn carcass": frozenset({}),  # alien creature
    "hauling a cargo pod up a ramp": frozenset({"floor", "structure"}),  # spacefarer
    "hauling a stretcher through a smoking corridor": frozenset({"floor", "structure"}),  # spacefarer
    "hoisting a beam into place": frozenset({}),  # robot or mech,small drone
    "holding a collapsing wall up with its shoulders": frozenset({"structure"}),  # robot or mech
    "straining to seal a hatch against a howling decompression": frozenset({"structure"}),  # spacefarer
    "holding a small starship in a docking cradle": frozenset({}),  # space station
    "holding formation with two escorts": frozenset({}),  # courier,starship
    "holding position over a landing pad": frozenset({"ground"}),  # courier,starship
    "holding station beside a survey beacon": frozenset({}),  # starship
    "forcing a jammed hatch open with a pry bar": frozenset({"floor", "structure"}),  # spacefarer
    "brightening seam by seam as a survey drone sweeps it with light": frozenset({}),  # alien artifact
    "throwing a pattern of alien glyphs across everything around it": frozenset({}),  # alien artifact
    "hunting through the rubble for movement": frozenset({}),  # robot or mech
    "idling with its lights on": frozenset({}),  # flying,hovering,legged,surface vehicle,underwater,wheeled/tracked
    "landing hard with its gear folding": frozenset({"ground"}),  # starship
    "lashing out with a hooked limb": frozenset({}),  # alien creature
    "launching interceptors from an open bay": frozenset({}),  # starship
    "leaning into the wind": frozenset({"air", "ground"}),  # _default
    "levelling their weapon at something off to one side": frozenset({"floor"}),  # spacefarer
    "levelling its shoulder cannon": frozenset({}),  # robot or mech
    "standing amid rubble drifting slowly upward around its base": frozenset({"ground"}),  # alien artifact
    "listing badly with half its hull gone": frozenset({}),  # space station
    # A full-throttle mishap needs room to have built up speed in -- reached
    # a "station docking ring interior" (a tight, walled place) as readily
    # as open ground, and rendered a ground vehicle racing indoors.
    "losing a wheel at full throttle": frozenset({"vast"}),  # flying,hovering,legged,surface vehicle,underwater,wheeled/tracked
    "handing a cargo container across to a docked starship on a long transfer arm": frozenset({}),  # space station
    "lowering a maintenance platform": frozenset({}),  # space station
    "sweeping the terrain below with a scanning beam": frozenset({}),  # courier,starship
    "lowering its jaws to drink": frozenset({}),  # alien creature
    "making first contact with open hands": frozenset({"floor"}),  # spacefarer
    "matching course with a slower cargo starship": frozenset({}),  # courier,starship
    "flexing a freshly moulted outer skin": frozenset({}),  # alien creature,diffuse being
    "moving out into the open": frozenset({}),  # _default
    "nosing into a cave mouth": frozenset({"ground"}),  # flying,hovering,legged,surface vehicle,underwater,wheeled/tracked
    "nosing over a sharp crest": frozenset({"ground"}),  # surface vehicle
    "opening a bank of bay doors": frozenset({}),  # space station
    "pulling a tool from a wall rack": frozenset({"floor"}),  # spacefarer
    "passing across the face of a planet": frozenset({}),  # space station
    "passing in front of a banded amber moon": frozenset({}),  # courier,starship
    "planting a beacon on a ridge": frozenset({"ground"}),  # spacefarer
    "ploughing a trench through the ground on impact": frozenset({"ground"}),  # starship
    "plunging through a sheet of thin ice": frozenset({"cold"}),  # surface vehicle
    "pressing its jaws to the ground": frozenset({"ground"}),  # alien creature
    "venting a slow white plume from a stack": frozenset({}),  # space station
    "projecting a chart of unmapped space": frozenset({}),  # alien artifact
    "projecting a column of light that a suited explorer stares up into": frozenset({}),  # alien artifact
    "prying open a hatch": frozenset({"structure"}),  # robot or mech,small drone
    "pulling a descending lander out of the sky": frozenset({"sky"}),  # alien artifact
    "pulling up beside a supply dome": frozenset({}),  # surface vehicle
    "pulsing light through its veins as a survey drone scans it": frozenset({}),  # alien artifact
    "punching through a debris curtain at speed": frozenset({}),  # courier,starship
    "pushing a cart of supplies": frozenset({"floor"}),  # spacefarer
    "raising a cloud of grit": frozenset({"ground"}),  # flying,hovering,legged,surface vehicle,underwater,wheeled/tracked
    "raising a crest of quills": frozenset({}),  # alien creature,diffuse being
    "raising a heavy rock drill": frozenset({}),  # robot or mech,small drone
    "ramming a barricade at full speed": frozenset({"vast", "ground"}),  # surface vehicle
    "hauling a jammed hatch open": frozenset({"floor"}),  # spacefarer
    "keying a sequence into a console": frozenset({"floor", "structure"}),  # spacefarer
    "rearing up on its hind limbs": frozenset({}),  # alien creature
    "retracting a docking boom": frozenset({}),  # space station
    "ducking low and backing away": frozenset({"floor"}),  # _default
    "reversing out of a gully": frozenset({"ground"}),  # surface vehicle
    "righting itself after a fall": frozenset({}),  # robot or mech
    "rising out of the ground beneath a startled prospector's feet": frozenset({"ground"}),  # alien artifact
    "rolling down a slope out of control": frozenset({"gravity", "ground"}),  # surface vehicle
    "rolling to present its armoured flank": frozenset({}),  # courier,starship
    "sitting inside a cordon of flashing quarantine beacons": frozenset({}),  # alien artifact
    "rotating slowly with its radiators aglow": frozenset({}),  # space station
    "running a course through a debris field": frozenset({"open-space"}),  # courier,starship
    "running a diagnostic on an open panel": frozenset({"floor", "structure"}),  # spacefarer
    "running a cargo gantry along a rail": frozenset({"structure"}),  # space station
    "running dark past a derelict": frozenset({}),  # courier,starship
    "scanning a doorway": frozenset({"structure"}),  # robot or mech,small drone
    "scanning a wall with a handheld": frozenset({"structure"}),  # spacefarer
    "scraping along a canyon wall": frozenset({"ground"}),  # starship
    "welding a torn hull seam shut in a shower of sparks": frozenset({"floor"}),  # spacefarer
    "sealing a cracked visor with tape": frozenset({"floor", "air"}),  # spacefarer
    "clamping its jaws shut with a crack": frozenset({"gravity"}),  # alien creature,diffuse being
    "severing a snarl of cabling": frozenset({"floor", "structure"}),  # spacefarer
    "shaking off a cloud of stinging motes": frozenset({}),  # alien creature,diffuse being
    "studying a holographic star map that hangs in the air before them": frozenset({"floor"}),  # spacefarer
    "shattering under a stray meteoroid strike": frozenset({}),  # _default
    "shearing a tread on a jagged edge": frozenset({}),  # flying,hovering,legged,surface vehicle,underwater,wheeled/tracked
    "shearing in half along its central truss": frozenset({}),  # space station
    "splitting down its length as a hull plate tears away": frozenset({}),  # wreck
    "shedding a crust of dust as it moves": frozenset({}),  # alien artifact
    "shedding flakes of light over a kneeling explorer": frozenset({}),  # alien artifact
    "shedding spores in a slow cloud": frozenset({}),  # alien creature,diffuse being
    "shuddering under a direct hit": frozenset({}),  # courier,starship
    "signalling with waves of colour along its flank": frozenset({}),  # alien creature,diffuse being
    "slewing hard as a hull section tears away": frozenset({}),  # courier,starship
    "slumping as a spar gives way": frozenset({"gravity"}),  # wreck
    "snapping an axle on a hard landing": frozenset({}),  # flying,hovering,legged,surface vehicle,underwater,wheeled/tracked
    "snapping at a passing spark": frozenset({}),  # alien creature,diffuse being
    "spilling a fan of debris down a slope": frozenset({"gravity", "ground"}),  # wreck
    "spilling a wave of debris across the ground": frozenset({"ground"}),  # wreck
    "venting a faint plume of vapour from a ruptured hull seam": frozenset({}),  # space station
    "spilling its contents across the ground": frozenset({"ground"}),  # wreck
    "spilling light from a widening crack as a suited explorer recoils from it": frozenset({}),  # alien artifact
    "spinning out at full throttle": frozenset({"vast"}),  # flying,hovering,legged,surface vehicle,underwater,wheeled/tracked
    "spinning out with a thruster stuck open": frozenset({}),  # courier,starship
    "spinning up a cloud of fragments": frozenset({}),  # alien artifact
    "spitting a stream of caustic bile": frozenset({}),  # alien creature,diffuse being
    "splitting open to bathe a kneeling xenoarchaeologist in light": frozenset({}),  # alien artifact
    "extending a docking boom between modules": frozenset({}),  # space station
    "spraying a fan of glittering coolant crystals from a ruptured line": frozenset({}),  # space station
    "welding a cracked hull plate back into place": frozenset({}),  # robot or mech,small drone
    "spreading a fan of spines": frozenset({}),  # alien creature,diffuse being
    "spreading a hood of skin": frozenset({}),  # alien creature,diffuse being
    "crossing cracked ground": frozenset({"ground"}),  # robot or mech
    "standing amid a circle of stones": frozenset({}),  # alien artifact
    "standing guard over a column of civilian starships": frozenset({}),  # starship
    "standing over the smoking wreckage of a downed skiff": frozenset({"floor"}),  # _default
    "steadying a swaying ladder": frozenset({"structure"}),  # spacefarer
    "steadying a load with an outrigger": frozenset({}),  # robot or mech,small drone
    "strapping into a seat": frozenset({"structure"}),  # spacefarer
    "lunging with its jaws flung wide": frozenset({}),  # alien creature
    "pulling a survey drone toward itself in a crackle of force": frozenset({}),  # alien artifact
    "swarming across a hull in a moving carpet": frozenset({}),  # alien creature
    "sweeping a searchlight across a hull": frozenset({}),  # courier,starship
    "swinging a beacon through the dark": frozenset({}),  # space station
    "extending a long docking arm out over open space": frozenset({}),  # space station
    "snapping at the air in a sudden strike": frozenset({"gravity", "air"}),  # alien creature
    "tearing loose from a docking clamp": frozenset({}),  # _default
    "tearing into a fallen hull": frozenset({}),  # alien creature,diffuse being
    "tearing open along a frost-welded seam": frozenset({"cold"}),  # wreck
    "tearing open along a line of light": frozenset({}),  # alien artifact
    "tearing open along a rusted seam": frozenset({}),  # wreck
    "throwing a track at speed": frozenset({"vast"}),  # flying,hovering,legged,surface vehicle,underwater,wheeled/tracked
    "climbing a dune ridge at full throttle": frozenset({"vast", "ground"}),  # surface vehicle
    "racing a storm front toward shelter": frozenset({"vast"}),  # flying,hovering,legged,surface vehicle,wheeled/tracked
    "tightening a coupling with a wrench": frozenset({"floor"}),  # spacefarer
    "hauling a stripped hulk in a tractor beam": frozenset({}),  # starship
    "tracking something overhead": frozenset({}),  # alien creature,diffuse being
    "trading shots across an open bay": frozenset({}),  # robot or mech
    "trailing a thin wake of particles": frozenset({}),  # courier,starship
    "trailing smoke from one dead engine pod": frozenset({}),  # starship
    "tumbling out of its rotation": frozenset({}),  # space station
    "turning its flank to a banded world": frozenset({}),  # courier,starship
    "turning its long truss against the light": frozenset({}),  # space station
    "turning to face a dust storm": frozenset({}),  # flying,hovering,legged,surface vehicle,underwater,wheeled/tracked
    "tying a bandage around their own forearm": frozenset({"floor", "air"}),  # spacefarer
    "flaring its body wide in a threat display": frozenset({}),  # alien creature,diffuse being
    "unfolding into a ring of thin crystal petals": frozenset({}),  # alien artifact
    "unfolding vast dull-red radiator wings": frozenset({}),  # space station
    "opening its forward launch bay doors": frozenset({}),  # courier,starship
    "unfolding its panels as a suited explorer lays a gloved hand on it": frozenset({}),  # alien artifact
    "unfolding a solar array wing": frozenset({}),  # space station
    "sweeping the dark ahead with a pale scanning beam": frozenset({}),  # courier,starship
    "unfolding from a resting pose": frozenset({}),  # _default
    "dropping a line of cargo pods off its rear ramp": frozenset({}),  # surface vehicle
    "clamping a magnetic beacon to a deck plate": frozenset({"floor"}),  # spacefarer
    "venting vapour from a ruptured central truss": frozenset({}),  # space station
    "venting white vapour from a torn flank": frozenset({}),  # starship
    "waiting at the edge of the clearing": frozenset({}),  # _default
    "waiting with its ramp down and cabin open": frozenset({"air"}),  # surface vehicle
    "waking from cryo with frost still on the suit": frozenset({"structure"}),  # spacefarer
    "weaving through a stand of stalks": frozenset({}),  # alien creature
    "welding a new spar in place": frozenset({}),  # space station
    "welding a seam along a hull plate": frozenset({}),  # robot or mech
    "welding a seam with an arc welder": frozenset({"floor"}),  # spacefarer
    "nosing through a cloud of stirred-up silt": frozenset({}),  # surface vehicle
})

AFFORDANCE_LINT_FIELDS: tuple[str, ...] = ("situation", "context", "subkind", "staging", "aspect")

#: Values the keyword scan skips, each because a place need would be false for a
#: place the value must still reach. The shared robot core is the one case the
#: union rule cannot classify: ``scanning a doorway`` and ``prying open a hatch``
#: are drawn by both ``robot or mech`` and the ``small drone`` subkind group, and
#: that group's situation pool sits exactly on the band floor, so any place need on
#: them drops it below the floor in every place that is not the need's own. The
#: words name a fitting the drone inspects, not a place it has to be. Every other
#: shared value that names a place declares it in ``value_needs`` instead.
AFFORDANCE_ALLOWLIST: frozenset[str] = frozenset({
    "scanning a doorway",
    # The subject's own fittings, not the place's: a station's docking cradle, a
    # vehicle's own hull breach or lift panel, an artifact's own lattice panel,
    # a drone towing a pod through open space.
    "trailing a long plume of escaping air from a ruptured module",
    "unfolding into a ring of thin crystal petals",
    "trailing a stream of bubbles from a breach",
    "losing a lift-pod panel in a violent gust",
    "guiding a cargo pod in a tractor beam",
    "drifting cargo pod",
    # A gas world seen from space names its own cloud tops; that is the body's
    # surface, not a place the scene stands in.
    "swallowing a comet in a flash across its cloud tops",
    "prying open a hatch",
    # A station's own fittings are not the place's affordances: a station
    # berthing a craft *is* the dock, so the dock word in its own actions is not
    # a place need. Same for a drydock-cradle station and a void-order priest.
    "berthing rows of small spacecraft along its central truss",
    "extending a docking arm",
    "holding a small starship in a docking cradle",
    "flaring a docking guide light",
    "being swarmed by small starships at every docking arm",
    "cracking open along a docking arm",
    "running a cargo gantry along a rail",
    "scatter of landers holding near a docking arm",
    "drydock cradle",
    "void order priest",
})

#: ``{field: {pool key: needs}}`` -- the need every value authored under that
#: key has unless it declares its own. Only a key whose values are drawn by one
#: subkind group can carry a place need; a shared core stays neutral on purpose,
#: because the same value would otherwise need two different places at once.
DEFAULT_NEEDS: dict[str, dict[str, frozenset[str]]] = {
    CONTEXT_FIELD: {
        "deep space": frozenset({"open-space"}),
        "orbit": frozenset({"open-space"}),
        "cloud layer": frozenset({"sky"}),
        "planetary surface": frozenset({"ground"}),
        "interior": frozenset({"floor"}),
    },
    "situation": {
        "celestial body": frozenset({"open-space"}),
        "solid world": frozenset({"open-space"}),
        "star body": frozenset({"open-space"}),
        "singularity": frozenset({"open-space"}),
        "diffuse cloud": frozenset({"open-space"}),
        "gas world": frozenset({"open-space"}),
        "small body": frozenset({"open-space"}),
        "binary system": frozenset({"open-space"}),
        "disc system": frozenset({"open-space"}),
    },
    #: A starship or a station needs room larger than a building around it.
    "subkind": {
        "starship": frozenset({"vast"}),
        "space station": frozenset({"vast"}),
    },
}

#: ``{affordance: stances the place supports}``.
PLACE_STANCES: dict[str, frozenset[str]] = {
    "ground": frozenset({"rests", "walks", "rolls"}),
    "floor": frozenset({"rests", "walks", "rolls", "hovers"}),
    "structure": frozenset({"rests", "walks", "rolls", "hovers"}),
    "sky": frozenset({"flies", "hovers", "falls"}),
    "open-space": frozenset({"floats", "orbits"}),
    "deep-space": frozenset({"floats", "orbits"}),
    "submerged": frozenset({"swims", "rests"}),
    "shoreline": frozenset({"rests", "walks", "rolls", "swims", "hovers"}),
    "dock": frozenset({"rests", "hovers"}),
}

#: Round XV: a seabed still has a floor to rest and walk on, but no wheel or
#: track rolls under water (a wheeled security robot crossed a vent field).
PLACE_STANCE_BLOCKS: dict[str, frozenset[str]] = {
    "submerged": frozenset({"rolls"}),
}


_STANCE_ORBIT = frozenset({"orbits"})
_STANCE_RING = frozenset({"floats", "orbits"})
_STANCE_SHIP = frozenset({"floats", "rests", "hovers"})
#: A station hovers too: a cloud-city platform holds itself up on lift, not on a floor.
_STANCE_STATION = frozenset({"floats", "orbits", "rests", "hovers"})
_STANCE_ARTIFACT = frozenset({"rests", "floats", "hovers"})
#: A wreck lies where it fell, drifts in vacuum, or is still falling through air.
_STANCE_WRECK = frozenset({"rests", "floats", "falls"})
_STANCE_WING = frozenset({"flies", "hovers", "rests"})
_STANCE_WALK = frozenset({"rests", "walks"})
#: A suited person drifts in vacuum as readily as they stand on a deck.
_STANCE_PERSON = frozenset({"rests", "walks", "floats"})
#: A drone flies on thrusters, so it holds position in vacuum as well as over a floor.
_STANCE_DRONE = frozenset({"hovers", "floats", "rests"})
_STANCE_WHEEL = frozenset({"rolls", "rests"})
_STANCE_HOVER = frozenset({"hovers", "rests"})
_STANCE_SWIM = frozenset({"swims", "rests"})
_STANCE_FLOAT = frozenset({"floats"})
_STANCE_STATIC = frozenset({"rests"})

#: Ring and disc silhouettes never rest. A ring standing on its ring is the
#: defect the stance axis exists to kill.
_RING_FORMS: frozenset[str] = frozenset({
    "torus-braced hull", "disc-and-boom hull", "torus", "stacked disc tiers",
    "spoke-and-hub wheel", "trussed wheel", "smooth torus", "hollow open hoop",
    "flat frilled disc body", "tall ridged segmented body",
    "pair of long habitat cylinders on a central spine", "disc of dust and rock", "banded disc",
    "stacked disc column", "floating circle of shards",
    "looped torque ring",
    # Megastructures hang in space whole.
    *FORM_POOLS["stellar collector array"], *FORM_POOLS["hollowed moon fortress"],
})


#: Robot and vehicle bodies say how they move one form at a time: a kind-wide default
#: let a tracked chassis "walk" and a hover disc stand in vacuum.
_ROBOT_FORM_STANCES: dict[str, frozenset[str]] = {
    "bipedal walker chassis": _STANCE_WALK,
    "humanoid android frame": _STANCE_WALK,
    "armoured humanoid frame": _STANCE_WALK,
    "slender humanoid frame": _STANCE_WALK,
    "heavyset humanoid frame": _STANCE_WALK,
    "dome-headed humanoid frame with four slender arms": _STANCE_WALK,
    "round-bodied humanoid frame with long jointed arms": _STANCE_WALK,
    "quad-rotor drone body": _STANCE_DRONE,
    "teardrop drone body": _STANCE_DRONE,
    "hoop-framed drone body": _STANCE_DRONE,
    "quadrupedal walker chassis": _STANCE_WALK,
    "insectile six-legged chassis": _STANCE_WALK,
    "tripod strider chassis": _STANCE_WALK,
    "multi-legged strider chassis": _STANCE_WALK,
    "eight-legged crawler chassis": _STANCE_WALK,
    "serpentine segmented chassis": _STANCE_WALK,
    "tracked chassis": _STANCE_WHEEL,
    "boxy utility chassis": _STANCE_WHEEL,
    "squat pillar chassis": _STANCE_STATIC,
    "twin-armed hauler frame": _STANCE_WHEEL,
    "wheeled drone body": _STANCE_WHEEL,
    "spherical drone body": _STANCE_DRONE,
    "hovering disc chassis": _STANCE_DRONE,
    **{v: _STANCE_WALK for v in FORM_POOLS["hound unit"] + FORM_POOLS["scarab unit"]},
    # A serpent slides: it neither walks nor rolls.
    **{v: _STANCE_STATIC for v in FORM_POOLS["serpent unit"]},
    # A void frame drifts on its thrusters or clamps onto a hull.
    **{v: frozenset({"floats", "rests"}) for v in (
        FORM_POOLS["void frame"] + FORM_POOLS["void combat mech"] + FORM_POOLS["hull-crawler robot"]
    )},
}
_VEHICLE_FORM_STANCES: dict[str, frozenset[str]] = {
    "boxy tracked hull": _STANCE_WHEEL,
    "six-wheeled rover chassis": _STANCE_WHEEL,
    "articulated cargo crawler chassis": _STANCE_WHEEL,
    "open-frame six-wheeled rover chassis": _STANCE_WHEEL,
    "articulated segmented crawler": _STANCE_WHEEL,
    "articulated two-section body": _STANCE_WHEEL,
    "twin-hull hauler frame": _STANCE_WHEEL,
    "low wedge chassis": _STANCE_WHEEL,
    "low skimmer hull": _STANCE_HOVER,
    "teardrop hover hull": _STANCE_HOVER,
    **{v: _STANCE_HOVER for v in FORM_POOLS["hover skiff"]},
    "twin-pod repulsor hull": _STANCE_HOVER,
    "articulated repulsor-skirt hull": _STANCE_HOVER,
    "plated hover-pallet chassis": _STANCE_HOVER,
    "walker leg frame": _STANCE_WALK,
    "six-legged walker frame": _STANCE_WALK,
    "blunt gravlift wedge": _STANCE_WING,
    "faceted anti-grav wedge": _STANCE_WING,
    "bulbous pressurised cabin": _STANCE_WING,
    "cylindrical submersible hull": _STANCE_SWIM,
    "bulbous observation sphere under a float hull": _STANCE_SWIM,
    "low six-legged seabed crawler hull": frozenset({"walks", "rests"}),
    "blunt re-entry capsule": _STANCE_WING,
    "squat lander with splayed legs": _STANCE_WING,
    "flat underslung gravlift hull": _STANCE_WING,
    "four-legged walker frame": _STANCE_WALK,
    "long-legged stilt walker frame": _STANCE_WALK,
    "teardrop-shaped submersible hull": _STANCE_SWIM,
    "swept delta hull": _STANCE_WING,
    "long narrow-spanned hull": _STANCE_WING,
    "wide-footed lander on four struts": _STANCE_WING,
    **{v: _STANCE_WHEEL for v in FORM_POOLS["ice-boring rig"]},
    **{v: _STANCE_HOVER for v in FORM_POOLS["rail craft"]},
    **{v: _STANCE_HOVER for v in FORM_POOLS["racing pod"]},
}


def _form_stances() -> dict[str, frozenset[str]]:
    """How each shape holds itself up. Rings first and never overridden; made things by
    kind; robots and vehicles form by form; creatures by body plan."""
    stances: dict[str, frozenset[str]] = {value: _STANCE_RING for value in _RING_FORMS}
    for value in FORM_POOLS["celestial body"] + FORM_POOLS["shattered planet"]:
        stances.setdefault(value, _STANCE_ORBIT)
    for value in FORM_POOLS["starship"]:
        stances.setdefault(value, _STANCE_SHIP)
    for value in FORM_POOLS["space station"] + FORM_POOLS["seed-vault conservatory"]:
        stances.setdefault(value, _STANCE_STATION)
    for value in (FORM_POOLS["alien artifact"] + FORM_POOLS["celestial astrolabe"]
                  + FORM_POOLS["prismatic crystal pylon"]):
        stances.setdefault(value, _STANCE_ARTIFACT)
    for value in FORM_POOLS["wreck"]:
        stances.setdefault(value, _STANCE_WRECK)
    for value in FORM_POOLS["spacefarer"]:
        stances.setdefault(value, _STANCE_PERSON)
    for value in FORM_POOLS["alien people"]:
        stances.setdefault(value, _STANCE_PERSON)
    stances.update(_ROBOT_FORM_STANCES)
    stances.update(_VEHICLE_FORM_STANCES)
    for value in FORM_POOLS["alien creature"]:
        stances.setdefault(value, _STANCE_WALK)
    for value in FORM_POOLS["winged"] + FORM_POOLS["cloud-grazing soarer"]:
        stances[value] = _STANCE_WING
    for value in FORM_POOLS["aquatic"] + FORM_POOLS["shell-backed reef grazer"]:
        stances[value] = _STANCE_SWIM
    for value in FORM_POOLS["diffuse being"] + FORM_POOLS["void dweller"]:
        stances[value] = _STANCE_FLOAT
    for group in (
        "solid world", "gas world", "small body", "star body", "singularity",
        "diffuse cloud", "binary system", "disc system",
    ):
        for value in FORM_POOLS[group]:
            stances.setdefault(value, _STANCE_ORBIT)
    stances["curled armour-plated body"] = _STANCE_WHEEL
    #: An energy being drifts in vacuum and hangs in the air of a hangar.
    for _diffuse in FORM_POOLS["diffuse being"]:
        stances[_diffuse] = frozenset({"floats", "hovers"})
    stances["quivering gel body"] = _STANCE_WALK
    stances["sprawling colonial body"] = _STANCE_WALK
    #: A bell-bodied swimmer needs water, not vacuum.
    stances["tentacled bell-body"] = _STANCE_SWIM
    stances["inverted funnel body"] = _STANCE_HOVER
    stances["fan-gilled drifting body"] = frozenset({"swims", "hovers"})
    #: A disc-bodied colony rests on what it grew on; only a void dweller drifts.
    stances["flat frilled disc body"] = _STANCE_HOVER
    stances["tall ridged segmented body"] = _STANCE_HOVER
    stances["branching crystalline lattice"] = _STANCE_STATIC
    stances["tessellated plate column"] = _STANCE_STATIC
    stances["stalked polyp column"] = _STANCE_STATIC
    stances["nested shell cluster"] = _STANCE_STATIC
    stances["spiral coil of gas"] = _STANCE_FLOAT
    stances["expanding gas shell"] = _STANCE_FLOAT
    stances["close-orbiting star core"] = _STANCE_ORBIT
    for value in (
        "long many-segmented frame", "squat dome-backed frame", "tall stilt-legged frame",
        "many-armed crawling body", "towering pillar of gel", "low spreading slime sheet",
        "squat heavy-jawed armoured body", "small many-legged scuttling body",
        "long-necked browsing body", "squat armour-plated body", "lean long-legged running body",
        "low slab-shouldered body", "broad-footed grinding body", "lumpy stone-like body",
        "flat leaf-like body", "five-rayed creeping body", "rider-and-host body",
        "shell-housed paired body",
    ):
        stances[value] = _STANCE_WALK
    stances["long-mantled tentacled body"] = _STANCE_SWIM
    for value in ("streamlined fin-tailed body", "broad-paddled swimming body"):
        stances[value] = _STANCE_SWIM
    for value in ("trailing veil-like body", "sieve-mouthed sac body"):
        stances[value] = frozenset({"swims", "hovers"})
    for value in (
        "tiered bracket-shelf body", "puffball mound", "jagged crystal spire cluster",
        "faceted crystal mound", "bulbous pitcher-like trap", "climbing vine-like tangle",
        "cyst-heaped mound", "domed brood chamber",
    ):
        stances[value] = _STANCE_STATIC
    return stances


VALUE_STANCES: dict[str, dict[str, frozenset[str]]] = {
    "form": _form_stances(),
    # Only the actions whose own wording implies a stance; the rest are
    # neutral and constrain nothing.
    "situation": {
        "lowering a ramp onto sand": frozenset({"rests"}),
        "settling deeper into the sand": frozenset({"rests"}),
        "sinking into the dust it rests on": frozenset({"rests"}),
        "guarding a nest": frozenset({"rests"}),
        "brooding over a clutch of luminous cysts": frozenset({"rests"}),
        "planting a survey marker in red dust": frozenset({"walks", "rests"}),
        "boring into rock with a heavy rock drill": frozenset({"rests", "walks"}),
        "grazing on radiant foliage": frozenset({"rests", "walks"}),
        "striding through waist-deep drifts": frozenset({"walks"}),
        "climbing a dune ridge at full throttle": frozenset({"rolls", "walks"}),
        "crawling over a field of boulders": frozenset({"rolls", "walks"}),
        "spinning a track in loose scree": frozenset({"rolls"}),
        "racing a storm front toward shelter": frozenset({"rolls", "walks"}),
        "hovering low over broken ground": frozenset({"hovers"}),
        "wheeling in slow circles high overhead": frozenset({"flies", "hovers"}),
        "drifting slowly through the void": frozenset({"floats"}),
        "breaking orbit on a long burn": frozenset({"floats", "orbits"}),
        "settling onto the water on its belly": frozenset({"swims", "rests"}),
        "fording a shallow methane channel": frozenset({"swims", "rests"}),
        "leaking a slick across the water": frozenset({"floats", "rests"}),
    },
}


#: A collective quantifier needs something large enough to array things across.
#: ``scale`` is entity field index 2 and the count nouns are 11/13/17/19, so it
#: is already resolved when they draw, and the constraint pass re-draws the count
#: from a pool that still holds "a single" through "eight".
_QUANTIFIER_ARRAYS: tuple[str, ...] = ("a dozen", "rows of", "banks of", "a constellation of")
_QUANTIFIER_SMALL_SCALES: tuple[str, ...] = ("tiny", "small")
_QUANTIFIER_RULES: tuple[ConstraintRule, ...] = tuple(
    ConstraintRule(
        type=RULE_EXCLUDE,
        field="entity*.scale",
        values=_QUANTIFIER_SMALL_SCALES,
        excludes_field=f"entity*.{count_field}",
        excludes_values=_QUANTIFIER_ARRAYS,
        reason="a collective quantifier describes an industrial array, which needs "
               "something large enough to array things across",
    )
    # ``armament_count`` is counted small in every register -- its pool holds no
    # collective quantifier at all -- so it needs no rule; a rule with nothing to
    # exclude never fires.
    for count_field in ("appendage_count", "emitter_count", "sensor_count")
)


#: Traits a value asserts about the thing it is on, and the pairs that cannot
#: both be true of one entity. Authored as traits rather than as pairs of
#: values because the alternative is thirty colours times ten materials of
#: near-identical rules -- unreadable, and unmaintainable the first time a pool
#: grows. The engine never learns what a trait is: this table is expanded into
#: ordinary multi-value exclusion rules below.
#:
#: Direction matters and is chosen deliberately: the trigger stands and the
#: target gives way. A material outranks a colour (the substance is the stronger
#: visual claim); a subkind outranks a condition (the noun was drawn first and
#: scopes half the entity). A foreign-genre value carries no trait, so no rule
#: fires on it -- correct and intended, so nobody "fixes" this into a crash.
def _traits(*groups: tuple[str, tuple[str, ...]]) -> dict[str, tuple[str, ...]]:
    """Merge ``(trait, values)`` pairs into one ``{value: (trait, ...)}`` map.

    A value can carry several traits -- a firing situation is both a hostile
    act and a powered one -- so the groups are unioned rather than overwritten.
    """
    merged: dict[str, list[str]] = {}
    for trait, values in groups:
        for value in values:
            merged.setdefault(value, []).append(trait)
    return {value: tuple(traits) for value, traits in merged.items()}


VALUE_TRAITS: dict[str, dict[str, tuple[str, ...]]] = {
    "material": {
        # A material whose own name fixes its colour cannot also be given one.
        "polished chrome plate": ("self-coloured",),
        "white thermal foil composite cladding": ("self-coloured",),
        "carved black volcanic obsidian": ("self-coloured",),
        "obsidian-black composite": ("self-coloured",),
        "gold foil thermal blanket": ("self-coloured",),
        "chrome-finished casing": ("self-coloured",),
        "brushed alloy plate": ("self-coloured",),
        "brushed aluminium": ("self-coloured",),
        "black stone": ("self-coloured",),
        "gold-veined stone": ("self-coloured",),
        "polished obsidian": ("self-coloured",),
        "corroded bronze": ("self-coloured",),
        "meteoric iron": ("self-coloured",),
        "bleached brittle polymer": ("self-coloured",),
        "oxidised steel plate": ("self-coloured",),
        "slag-fused metal": ("self-coloured", "heat-scarred"),
        # A frozen surface cannot also be heat-scarred or overgrown.
        "frost-shattered hull plate": ("frost-bound",),
        "water ice": ("frost-bound",),
        "methane ice": ("frost-bound",),
        "ammonia ice": ("frost-bound",),
        "nitrogen ice": ("frost-bound",),
        "ice-and-dust mantle": ("frost-bound",),
        "scorched ceramic tile": ("heat-scarred",),
        "molten rock": ("heat-scarred",),
        "fungus-grown plating": ("biological-overgrowth",),
        # An integument is dry or wet, never both.
        "fibrous bark-skin": ("dry-integument",),
        "scaled hide": ("dry-integument",),
        "leathery hide": ("dry-integument",),
        "mineral hide": ("dry-integument",),
        "translucent flesh": ("wet-integument",),
        "gelatinous membrane": ("wet-integument",),
        "resinous secretion": ("wet-integument",),
        "waxy cuticle": ("wet-integument",),
    },
    "primary_color": {
        value: ("states-a-colour",) for value in PRIMARY_COLOR_POOL
    },
    "surface_detail": {
        "ice fracture crazing": ("frost-bound",),
        "ice fissure networks": ("frost-bound",),
        "heat-bloom staining": ("heat-scarred",),
        "soot scoring": ("heat-scarred",),
        "sulphur crust flaking": ("heat-scarred",),
        "fungal mat growth": ("biological-overgrowth",),
        "overgrown with alien flora": ("biological-overgrowth",),
        "corrosion blooming": ("biological-overgrowth",),
        "damp mucous film": ("wet-integument",),
        "waxy sheen": ("wet-integument",),
        "translucent veining": ("wet-integument",),
        "fine bristled fuzz": ("dry-integument",),
        "pebbled hide texture": ("dry-integument",),
        "ridged chitin plating": ("dry-integument",),
    },
    # A wreck has no power, crew or intent, whatever its condition says.
    "subkind": {
        **{
            subkind: ("inactive",)
            for subkind in (
                SUBKIND_GROUPS["hull wreck"]
                + SUBKIND_GROUPS["structure wreck"]
                + SUBKIND_GROUPS["fragment wreck"]
            )
        },
        # Roles. A raider does not guide refugees; a combat mech does not haul
        # cargo; a mothballed hull does not stand guard.
        "raider": ("hostile-role",),
        "mercenary": ("hostile-role",),
        "smuggler": ("hostile-role",),
        "marauder": ("hostile-role",),
        "diplomat": ("pacifist-role",),
        "void order priest": ("pacifist-role",),
        "medic": ("pacifist-role", "medical-role"),
        "xenobiologist": ("pacifist-role",),
        "combat mech": ("combat-role",),
        "security automaton": ("combat-role",),
        "sentry unit": ("combat-role",),
        "warship": ("combat-role",),
        "dreadnought": ("combat-role", "inherently-vast"),
        "strike carrier": ("combat-role", "inherently-vast"),
        "interceptor": ("combat-role", "inherently-small"),
        "defence platform": ("combat-role",),
        "marine": ("combat-role",),
        "labour droid": ("labour-role",),
        "mining loader": ("labour-role",),
        "cargo hauler unit": ("labour-role",),
        "repair drone": ("labour-role", "inherently-small"),
        "terraforming walker": ("labour-role",),
        "salvage hauler": ("labour-role",),
        "ore hauler": ("labour-role",),
        "mining platform": ("labour-role",),
        "drydock cradle": ("labour-role",),
        "refuelling depot": ("labour-role",),
        "medical automaton": ("medical-role",),
        "hospital ship": ("medical-role",),
        "generation ship": ("inherently-vast",),
        "colony ship": ("inherently-vast",),
        "ring station": ("inherently-vast",),
        "arcology tower": ("inherently-vast",),
        "space elevator anchor": ("inherently-vast",),
        "orbital shipyard": ("inherently-vast",),
        "gate ring": ("inherently-vast",),
        "gas giant": ("inherently-vast",),
        "star": ("inherently-vast",),
        "courier drone": ("inherently-small",),
        "swarm drone": ("inherently-small",),
        "survey drone": ("inherently-small",),
        "hover bike": ("inherently-small",),
        "drop pod": ("inherently-small",),
        "data core": ("inherently-small",),
        "relic sphere": ("inherently-small",),
    },
    "scale": {
        "tiny": ("small-scale",),
        "small": ("small-scale",),
        "massive": ("large-scale",),
        "colossal": ("large-scale",),
        "planetary": ("large-scale",),
    },
    "condition": {
        # A thing in an ``inactive`` state has no crew and no power, whatever
        # noun is in front of it. Every wreck subkind carries it as well (see
        # ``DORMANT_ACTS`` at the end of the module).
        # The other end of the same axis: a thing that has just left the yard is
        # not simultaneously coming apart.
        "pristine": ("pristine-state",),
        "immaculate": ("pristine-state",),
        "freshly commissioned": ("pristine-state",),
        "newly repainted": ("pristine-state",),
        "freshly outfitted": ("pristine-state",),
        "mothballed": ("inactive",),
        "unfinished": ("inactive",),
        "half-built": ("inactive",),
        "half-disassembled": ("inactive",),
    },
    "situation": _traits(
        ("humanitarian", (
            "beckoning urgently toward an open airlock",
            "hauling a stretcher through a smoking corridor",
            "carrying an injured crewmember",
            "studying a holographic star map that hangs in the air before them",
            "making first contact with open hands",
        )),
        ("hostile-act", (
            "fleeing through an asteroid field",
            "firing a full weapons array at a closing formation",
            "launching interceptors from an open bay",
            "driving through a blockade line",
            "breaking apart under tidal stress",
            "repelling a boarding assault at the main lock",
            "shuttering its docks against an incoming barrage",
            "firing point-defence into a swarm",
            "stalking prey through the corridors",
            "dropping down out of an open ceiling vent",
            "striking at a fleeing courier starship",
            "dragging a kill toward its burrow",
            "coiling its body into a tight spiral",
            "levelling their weapon at something off to one side",
            "taking cover behind a buckled bulkhead",
            "leading a boarding party through a cut hatch",
            "levelling its shoulder cannon",
            "pulling a damaged unit to cover",
            "trading shots across an open bay",
            "hunting through the rubble for movement",
            "hurling back a suited salvager who tried to cut into it",
            "being guarded by a flight of sentry drones",
            "taking hits from a ridge line",
            "charging across open ground with its ramp raised",
            "advancing across open ground",
            "standing over the smoking wreckage of a downed skiff",
        )),
        ("labour-act", (
            "lifting a cargo container overhead",
            "welding a seam along a hull plate",
            "boring into rock with a heavy rock drill",
            "drilling a core sample from the bedrock",
            "unloading cargo onto a docking arm",
            "hauling a stripped hulk in a tractor beam",
            "nosing through a cloud of stirred-up silt",
            "extending a long docking arm out over open space",
            "planting sensor stakes in a grid",
            "handing a cargo container across to a docked starship on a long transfer arm",
        )),
        # ``powered-act`` is derived at the end of the module from
        # ``DORMANT_ACTS``: every situation not declared dormant carries it.
        # The subject is coming apart. Paired with ``pristine-state``: "a
        # freshly commissioned corvette is breaking up under a barrage" and "a
        # pristine terraforming station is bursting module after module".
        ("destruction-act", (
            "breaking up under a barrage along its central hull",
            "slewing hard as a hull section tears away",
            "cracking open along a seam in the hull",
            "spinning out with a thruster stuck open",
            "dumping fuel in a spreading cloud",
            "breaking in half across a failing frame",
            "shuddering under a direct hit",
            "breaking apart after a stray meteoroid strike",
            "shattering under a stray meteoroid strike",
            "coming apart along one long seam",
            "breaking apart under tidal stress",
            "shearing in half along its central truss",
        )),
    ),
    "armament": {
        # Every weapon in a machine, vessel or crew pool is military, so a civilian
        # hull (``civilian-hull``) or a civil role (``civil-role``) excludes the
        # whole pool and the field resolves to nothing. The prose never says
        # "unarmed"; it simply says nothing about weapons.
        **{
            value: ("military-weapon",)
            for key in (
                "starship", "space station", "surface vehicle", "hovering", "legged",
                "robot or mech", "small drone", "heavy chassis", "humanoid unit",
                "static unit", "spacefarer",
            )
            for value in ARMAMENT_POOLS[key]
        },
        "flame projector": ("military-weapon", "heat-weapon"),
        "plasma cannon": ("military-weapon", "heat-weapon"),
    },
    "form": {
        "elongated bipedal torso": ("bipedal-plan",),
        "humanoid android frame": ("bipedal-plan",),
        "slender humanoid frame": ("bipedal-plan",),
        "heavyset humanoid frame": ("bipedal-plan",),
        "bipedal walker chassis": ("bipedal-plan",),
        "tripodal frame": ("bipedal-plan",),
        "four-armed bilateral body": ("bipedal-plan",),
    },
    "appendages": {
        "gripping foot pad": ("leg-appendage",),
        "spindly leg": ("leg-appendage",),
        "jointed limb": ("leg-appendage",),
        "jointed crawler leg": ("leg-appendage",),
    },
}

#: ``(trigger trait, target trait)`` pairs that cannot both hold of one entity.
VALUE_TRAITS["kind"] = {"celestial body": ("world-scale-subject",)}
VALUE_TRAITS[CONTEXT_FIELD] = {
    value: ("built-scenery",)
    for value in (
        "scatter of dead hulls", "distant station with a row of lights",
        "swarm of escort drones at a safe distance", "scatter of navigation beacons",
        "distant formation holding station", "distant wrecked starship turning end over end",
        "split hull of a vast wrecked starship", "row of docking lights along a station arm",
        "distant orbital refinery", "field of slow-tumbling debris",
        "drifting cloud of hull fragments",
    )
}

#: 0.8.0: contexts small enough to sit near, so a foreground framing never puts
#: a mountain or a moon in front of the subject.
_NEAR_PROPS = (
    "rack of sealed sample tubes",
    "stack of cargo containers",
    "stack of sealed cargo pods",
    "pool of clear fluid on the deck",
    "specimen suspended in a tank of green fluid",
    "robotic arm poised over a dissection table",
    "low ridge of broken rock",
)
VALUE_TRAITS.setdefault(CONTEXT_FIELD, {})
for _value in _NEAR_PROPS:
    VALUE_TRAITS[CONTEXT_FIELD][_value] = (*VALUE_TRAITS[CONTEXT_FIELD].get(_value, ()), "near-prop")

#: A name that says "walker" is drawn walking on its legs; a chassis with no
#: legs cannot be one. The pair is a conflict, not a filter, so a locked value
#: still wins and says why.
VALUE_TRAITS["subkind"].update({
    "walker": ("legged-name",),
    "scout walker": ("legged-name",),
    "terraforming walker": ("legged-name", "labour-role"),
    "exosuit walker": ("legged-name",),
})
VALUE_TRAITS["form"].update({
    "serpentine segmented chassis": ("legless-plan",),
    "tracked chassis": ("legless-plan",),
    "boxy utility chassis": ("legless-plan",),
    "squat pillar chassis": ("legless-plan",),
    "twin-armed hauler frame": ("legless-plan",),
    "hovering disc chassis": ("legless-plan",),
    "quad-rotor drone body": ("legless-plan",),
    "teardrop drone body": ("legless-plan",),
    "hoop-framed drone body": ("legless-plan",),
    "spherical drone body": ("legless-plan",),
    "wheeled drone body": ("legless-plan",),
})
#: A civilian hull carries no military weapon, and a civilian crew keeps only a
#: sidearm. The starship civilians carry ``civilian-hull`` so the broad weapon
#: pool is the thing that gives way, not the sidearm a scientist may keep.
VALUE_TRAITS["subkind"].update({
    "starliner": ("civilian-role", "civilian-hull"),
    "colony ship": ("civilian-role", "civilian-hull", "inherently-vast"),
    "generation ship": ("civilian-role", "civilian-hull", "inherently-vast"),
    "survey vessel": ("civilian-role", "civilian-hull"),
    "survey cutter": ("civilian-role", "civilian-hull"),
    "supply ship": ("civilian-role", "civilian-hull"),
    "scientist": ("civilian-role",),
    "colonist": ("civilian-role",),
    "archaeologist": ("civilian-role",),
    "cartographer": ("civilian-role",),
    "crew technician": ("civilian-role",),
})
# D13: a civilian machine carries no weapon and a civilian crew no heavy one.
for _value in (
    "rover", "hovercraft", "crawler", "skimmer", "submersible", "bathyscaphe", "seabed crawler",
    "high-altitude glider",
    "tracked hauler", "landing shuttlecraft", "drop pod", "sand crawler", "ice cutter",
    "amphibious crawler", "cargo sled", "survey glider", "survey drone", "courier drone",
    "welding drone",
):
    VALUE_TRAITS["subkind"][_value] = tuple(
        VALUE_TRAITS["subkind"].get(_value, ())
    ) + ("civilian-hull",)
for _value in ("salvager", "prospector", "engineer", "navigator", "quartermaster"):
    VALUE_TRAITS["subkind"][_value] = tuple(
        VALUE_TRAITS["subkind"].get(_value, ())
    ) + ("civilian-role",)
# D15: the humanoid alien people carry a role like any other person.
VALUE_TRAITS["subkind"].update({
    "amphibian admiral": ("combat-role",),
    "horned warlord": ("combat-role",),
    "mandibled envoy": ("pacifist-role",),
    "reptilian bounty hunter": ("hostile-role",),
    "tusked mercenary": ("hostile-role",),
    "grey-skinned archivist": ("civilian-role",),
    "four-armed quartermaster": ("civilian-role",),
    "translucent medic": ("pacifist-role", "medical-role"),
})
VALUE_TRAITS["armament"].update({
    "back-slung plasma lance": ("military-weapon", "heavy-weapon"),
    "plasma charge harness": ("military-weapon", "heavy-weapon"),
    "magnetic slug thrower": ("military-weapon", "heavy-weapon"),
    "shoulder-braced arc lance": ("military-weapon", "heavy-weapon"),
})
VALUE_TRAITS[SITUATION_FIELD].update({
    "firing a full weapons array at a closing formation": ("hostile-act", "attack-act"),
    "launching interceptors from an open bay": ("hostile-act", "attack-act"),
    "firing point-defence into a swarm": ("hostile-act", "attack-act"),
    "standing guard over a column of civilian starships": ("attack-act",),
})
#: A room with furniture in it is a tabletop for anything small.
VALUE_TRAITS[ENVIRONMENT_FIELD] = {
    value: ("furnished-room",)
    for value in ("crew commons", "crew quarters", "medical bay", "chapel", "brig")
}
# A heavy frame fills a cramped room; a massive thing reads as a tabletop there.
for _value in (
    "cockpit interior", "maintenance crawlway", "airlock chamber", "observation cupola",
    "crew quarters", "brig", "spacecraft corridor", "subterranean moon base corridor",
    "cryogenic stasis bay", "data vault", "medical bay", "chapel", "crew commons",
    # Round XIII: the rooms the first pass missed. An armoury is a corridor with
    # racks on the walls -- "an alien creature in a starship weapons armoury"
    # was reported twice -- and a bridge, an engine room and a hydroponics bay
    # are all rooms you can touch both walls of.
    "armoury", "cargo hold", "hydroponics bay", "spacecraft bridge",
    "spacecraft engine room", "reactor hall", "alien hive resin chamber",
):
    VALUE_TRAITS[ENVIRONMENT_FIELD][_value] = tuple(
        VALUE_TRAITS[ENVIRONMENT_FIELD].get(_value, ())
    ) + ("cramped-room",)
for _value in (
    "exosuit walker", "siege mech", "terraforming walker", "mining loader", "combat mech",
    "scout walker", "cargo hauler unit",
):
    VALUE_TRAITS["subkind"][_value] = tuple(
        VALUE_TRAITS["subkind"].get(_value, ())
    ) + ("heavy-frame",)
# A sealed garment and an open face cannot be drawn on the same person.
VALUE_TRAITS.setdefault("material", {})
for _value in (
    "canvas-weave vac suit", "armour-composite hardsuit", "ceramic hardsuit",
    "much-repaired vac suit", "thermal-lined pressure suit", "impact-gel armour suit",
    "polymer soft-suit",
):
    VALUE_TRAITS["material"][_value] = tuple(
        VALUE_TRAITS["material"].get(_value, ())
    ) + ("sealed-helmet",)
VALUE_TRAITS.setdefault("aperture", {})
for _value in ("open visor", "hood opening", "respirator grille", "breathing mask vent"):
    VALUE_TRAITS["aperture"][_value] = ("open-face",)
# Anything else that asserts a helmet on a person carries the same trait, so the
# conflict reaches the markings, the fittings and the action as well as the suit.
for _field, _value in (
    ("emitters", "helmet visor strip"),
    ("emitters", "helmet beacon"),
    (SITUATION_FIELD, "sweeping a helmet beam across a derelict hull"),
):
    VALUE_TRAITS.setdefault(_field, {})
    VALUE_TRAITS[_field][_value] = tuple(
        VALUE_TRAITS[_field].get(_value, ())
    ) + ("sealed-helmet",)

TRAIT_CONFLICTS: tuple[tuple[str, str], ...] = (
    ("self-coloured", "states-a-colour"),
    ("frost-bound", "heat-scarred"),
    ("frost-bound", "biological-overgrowth"),
    ("heat-scarred", "biological-overgrowth"),
    ("dry-integument", "wet-integument"),
    ("hostile-role", "humanitarian"),
    ("pacifist-role", "hostile-act"),
    ("pacifist-role", "military-weapon"),
    ("combat-role", "labour-act"),
    ("labour-role", "hostile-act"),
    ("labour-role", "military-weapon"),
    ("medical-role", "hostile-act"),
    ("medical-role", "military-weapon"),
    ("medical-role", "heat-weapon"),
    ("world-scale-subject", "built-scenery"),
    ("inactive", "powered-act"),
    ("heat-weapon", "frost-bound"),
    ("inherently-vast", "small-scale"),
    ("inherently-small", "large-scale"),
    ("bipedal-plan", "leg-appendage"),
    ("legged-name", "legless-plan"),
    ("civilian-role", "attack-act"),
    ("civilian-role", "heavy-weapon"),
    ("civilian-hull", "military-weapon"),
    ("furnished-room", "small-scale"),
    ("sealed-helmet", "open-face"),
    ("cramped-room", "heavy-frame"),
    ("cramped-room", "large-scale"),
)

#: One sentence per conflict, in the pack's own voice. A reason may negate --
#: it is the pack's one deliberate exemption -- but it never quotes a pool value.
_TRAIT_REASONS: dict[str, str] = {
    "world-scale-subject|built-scenery":
        "a world shrinks built scenery beside it to a toy",
    "self-coloured|states-a-colour":
        "a material that already names its own colour fixes it, so a separate "
        "primary colour would contradict the substance",
    "frost-bound|heat-scarred":
        "a surface cannot be frozen and heat-scarred at once",
    "frost-bound|biological-overgrowth":
        "a surface cannot be frozen and overgrown at once",
    "heat-scarred|biological-overgrowth":
        "a surface cannot be heat-scarred and overgrown at once",
    "dry-integument|wet-integument":
        "an integument cannot be dry and wet at once",
    "hostile-role|humanitarian":
        "a raider does not guide refugees",
    "pacifist-role|hostile-act":
        "a diplomat does not fire on anything",
    "pacifist-role|military-weapon":
        "a medic does not carry a weapon",
    "combat-role|labour-act":
        "a combat machine does not haul cargo",
    "labour-role|hostile-act":
        "a labour machine does not fight",
    "labour-role|military-weapon":
        "a labour machine does not carry a weapon",
    "medical-role|hostile-act":
        "a medical machine does not fight",
    "medical-role|military-weapon":
        "a medical machine does not carry a weapon",
    "medical-role|heat-weapon":
        "a medical machine does not carry a flame projector",
    "inactive|powered-act":
        "a wreck or a mothballed thing has no power, crew or intent to act",
    "inactive|emissive":
        "a wreck or a mothballed thing has no power to light anything",
    "heat-weapon|frost-bound":
        "a frozen surface cannot carry a heat weapon",
    "inherently-vast|small-scale":
        "a vast thing is never drawn at a small scale",
    "inherently-small|large-scale":
        "a small thing is never drawn at a large scale",
    "bipedal-plan|leg-appendage":
        "a biped does not grow a set of extra legs",
    "legged-name|legless-plan":
        "a thing named for its legs walks on them",
    "civilian-role|attack-act":
        "a civilian crew does not fight",
    "civilian-role|heavy-weapon":
        "a civilian does not carry a heavy weapon",
    "civilian-hull|military-weapon":
        "a civilian hull carries no military weapon",
    "furnished-room|small-scale":
        "a small thing in a furnished room is drawn on the furniture",
    "sealed-helmet|open-face":
        "a sealed helmet leaves the face closed",
    "cramped-room|heavy-frame":
        "a heavy frame does not fit a cramped room",
    "cramped-room|large-scale":
        "a massive thing does not fit a cramped room",
}




CONSTRAINTS: tuple[ConstraintRule, ...] = (
    _SCALE_RULES
    + _RELATION_RULES
    + _QUANTIFIER_RULES
)


# ---------------------------------------------------------------------------
# Prose shape
# ---------------------------------------------------------------------------

PROSE = ProseSpec(
    scene_order=("environment", "entities", "relations"),
    # Narrative mode: the renderer composes the scene into connected prose
    # instead of a sentence per section -- the environment is its own setting
    # sentence ("Set in ..."), each entity is a subject + conjugated predicate,
    # and each relation is a standalone sentence naming both endpoints and an
    # optional spatial position ("the scout ship is attacking the heavy
    # freighter, from behind").
    narrative_mode=True,
    # The genre frame. Every noun in "a large battle-scarred warship with a
    # T-shaped prow hull" is also a naval noun, and a prompt that never says
    # what kind of world it is gets drawn as whatever its nouns most commonly
    # mean. Naming the genre once, in the sentence that was already establishing
    # the setting, costs three tokens.
    #
    # It is a **frame**, not appended scenery. A genre described as a trailing
    # noun phrase reads as one more thing in the scene -- the failure recorded
    # in ``t2i-prose-needs-a-rendering-frame`` -- so it is a connective in the
    # opening sentence rather than a clause bolted to the end.
    environment_sentence="A science fiction scene set in {a_value}",
    # A surface is stood on: "set in a glacier plain" is wrong English.
    environment_sentences={
        **dict.fromkeys((
            "floating cloud city platform",
            "rocky extraterrestrial shore",
            "black sand tidal flat",
            "cracked salt flat",
            "glass plain",
            "frontier spaceport landing pad",
            "megacity tower rooftop",
            "red dust plain of a dead world",
            "glacier plain of an ice world",
            "frozen sea ice",
            "methane sea shore",
            "floating-rock plateau",
            "plain of luminous gas-vent flora",
            "fossil megafauna ridge",
            "spacecraft bridge",
            "spacecraft hangar deck",
            "frozen methane flats",
            "floating gas-harvester platform",
            "high-altitude collector mooring deck",
            "geothermal silica terraces",
            "crust field of lithophyte mats",
            "crew commons",
        ), "A science fiction scene set on {a_value}"),
    },
    scene_field_moves={"staging": "lead", "aspect": "environment"},
    # A model grounds whatever it is not told floats. A station in a debris belt
    # is drawn standing on the debris; a submersible in a trench is drawn on a
    # beach. The first affordance the place has stages the sentence.
    environment_staging=(
        ("open-space", ", out in open space"),
        ("submerged", ", deep underwater"),
        ("cloud-deck", ", far above the planet's surface"),
    ),
    # A framing that needs distance says so. "In the distance, a stack of sealed
    # cargo pods is visible" inside a cockpit was the report: the context value
    # was right for the place and the *framing* was not, so this is a property of
    # the sentence rather than of the pool. The neutral patterns below carry no
    # need and are what a room draws from.
    #
    # Round XIV: a framing names *where* the context is, never how it holds
    # itself up. "A ladder crowds in close", "a trail of vapour stands further
    # back" and "a derelict stands" in open space were each a stance the template
    # imposed on a value that has its own; the validator's context-sentence check
    # fails a template that brings a stance verb back.
    context_sentences=(
        Sentence(text="Beyond {pronoun_object}, {a_context} is visible."),
        Sentence(text="Behind {pronoun_object} is {a_context}."),
        Sentence(text="{a_context} is visible behind {pronoun_object}."),
        Sentence(text="Past {pronoun_object}, {a_context} catches the light."),
        Sentence(text="The background shows {a_context}."),
        Sentence(text="In the distance, {a_context} is visible.",
                 needs=frozenset({"vast"})),
        Sentence(text="Further back, {a_context} is visible.", needs=frozenset({"vast"})),
        Sentence(text="Far behind {pronoun_object} is {a_context}.",
                 needs=frozenset({"vast"})),
        Sentence(text="In the foreground is {a_context}.", traits=frozenset({"near-prop"})),
        Sentence(text="Close at hand in the foreground is {a_context}.",
                 traits=frozenset({"near-prop"})),
    ),
    scene_frame="A science fiction scene",
    copula="is",
    copula_plural="are",
    pronoun="it",
    pronoun_plural="they",
    # ``descriptor_lead`` is only reached by the single-sentence fallback below
    # (a pack with no ``entity_sentences``, or an entity whose head noun was
    # cut). The shipped shape is the four-sentence plan.
    descriptor_lead="with",
    # ------------------------------------------------------------------
    # The sentence plan
    # ------------------------------------------------------------------
    #
    # Every entity is spoken by its archetype's patterns; a pattern is a whole
    # English sentence with holes (see ``Sentence``). The pack declares none of
    # its own because every kind reaches an archetype, and the archetype is
    # where the grammar belongs -- a hull is not "covered in" its plating and a
    # creature is. The empty tuple here is the fallback for an entity that
    # reaches no archetype at all: it renders through the single-sentence shape,
    # which is what keeps a pack with no prose authoring renderable.
    entity_sentences=(),
    # Sixteen clause heads: the 21 fields minus the five composed into another
    # (the four counts and the emitter colour). Identity first, then the body,
    # then its surface, then what is attached to it -- so an entity reads the
    # way you would describe one out loud.
    entity_clause_order=(
        "kind",
        "subkind",
        "scale",
        "condition",
        "variant",
        "form",
        "material",
        "primary_color",
        "accent_color",
        "surface_detail",
        "markings",
        "appendages",
        "emitters",
        "armament",
        "sensors",
        "aperture",
        "extras",
    ),
    subject_leading_kinds=frozenset({"alien creature"}),
    # ------------------------------------------------------------------
    # The opening noun phrase
    # ------------------------------------------------------------------
    #
    # Default: the subkind is the noun and the kind gives way to it -- "a large
    # battle-scarred heavy freighter" says "starship" already, so voicing the kind
    # as well would only spend tokens. ``kind`` stays in the chain as the
    # fallback for an entity whose subkind is set to None.
    #
    # Creature: the body plan is *promoted* to the head noun and nothing is
    # spoken in front of it. "a creature with a segmented worm body" reliably
    # draws a human holding a worm; "a segmented worm body, insectoid, massive"
    # draws the animal. The creature type and its scale and condition follow as
    # clauses instead of leading as adjectives, which is why the creature clause
    # order below opens with ``form``; ``ProseSpec`` cross-checks the two
    # declarations against each other, so this cannot quietly stop being true.
    #
    # The ladder underneath is the same as every other kind's, and it is what a
    # brief supporting slot falls back on: slots 2-4 never draw a ``form``, so a
    # background creature reads "a large parasitic brood" rather than losing its
    # head noun to the generic kind.
    head_phrase={
        POOL_DEFAULT_KEY: HeadPhrase(
            noun=("subkind", "kind"),
            modifiers=("scale", "condition", "variant"),
        ),
        "alien creature": HeadPhrase(
            noun=("subkind", "kind"),
            modifiers=("scale", "condition", "variant"),
            subject="form",
        ),
    },
    # ------------------------------------------------------------------
    # What a tight budget keeps
    # ------------------------------------------------------------------
    #
    # Deliberately NOT the clause order. Clause order is what reads well; this is
    # what survives when only three fields fit, and the two want different
    # things. The F5 gate asks whether twenty seeds produce visibly different
    # ship silhouettes, engine counts, glow colours, weapon loadouts and alien
    # anatomies -- so the five fields that answer it (``form``, ``emitters``
    # with its count and colour, ``armament``, ``sensors``, plus the type that
    # names the thing) are priced above the fields that only tint it. Pricing by
    # clause order instead would keep ``subkind``, ``scale`` and ``condition``
    # at Sparse and drop every one of the five, which is the default level
    # failing the point of the pack.
    #
    # ``kind`` is absent on purpose: it is the spine, never cut. It scopes every
    # other pool and it is the fallback head noun, so an entity without it is
    # not a leaner entity, it is a nameless one.
    # ``condition`` and ``scale`` sit above the component fields, which is a
    # change from the first ordering and was forced by measurement rather than
    # taste. They used to sit at index 9 and 6, which was survivable while a
    # supporting slot only had four fields to choose between -- they were the
    # only candidates, so they always won. Once a supporting slot drew its whole
    # morphology they lost every contest and stopped reaching any slot but the
    # hero: "no large creature was drawn in 400 seeds" is what that looked like
    # from the kaiju test, and a sweep showed `condition` reaching nothing.
    #
    # They earn the place on their own merits too. Both are single words with
    # outsized effect -- "derelict", "colossal" re-frame a whole image -- and
    # both are what makes a *supporting* slot read as a particular thing rather
    # than a generic one. The five fields the F5 gate measures all still land
    # inside the hero's allowance, which is what that gate actually asks.
    detail_priority=(
        "form",
        "subkind",
        "emitters",
        "primary_color",
        "condition",
        "variant",
        "scale",
        "armament",
        "sensors",
        "material",
        "appendages",
        "aperture",
        "markings",
        "surface_detail",
        "accent_color",
        "extras",
    ),
    # Hull colour belongs to a surface, not to the air. Folded onto the material
    # it is painted on ("gunmetal grey titanium alloy"), or onto the silhouette
    # when no material is standing ("a gunmetal grey needle hull"), and only
    # spoken alone when neither survived the budget.
    adjective_of={"primary_color": ("material", "form")},
    # ------------------------------------------------------------------
    # Clause templates
    # ------------------------------------------------------------------
    #
    # Article-less pool values in, English out. ``{a_value}`` articles a value
    # only when its head noun is singular, so one template covers "a cargo pod"
    # and "hazard chevrons" alike.
    #
    # Wording constraints these had to satisfy, both of which cost a first
    # draft: nothing here may contain a rendering term (no "glowing", no "lit
    # by" -- an emitter's colour is voiced as a plain adjective on the emitter,
    # "six cyan ion thrusters"), and nothing may negate.
    templates={
        # Scene
        ENVIRONMENT_FIELD: "{a_value}",
        SITUATION_FIELD: "{value}",
        RELATION_FIELD: "{first} is {value} {second}",
        # Entity -- the fields the head phrase does not consume
        "kind": "{a_value}",
        "subkind": "{a_value}",
        "scale": "{value}",
        "condition": "{value}",
        "variant": "{value}",
        "form": "{a_value}",
        "primary_color": "{value}",
        "accent_color": "{value} accents",
        "surface_detail": "{value}",
        "markings": "{value}",
        "appendages": "{value}",
        "emitters": "{value}",
        "armament": "{value}",
        "sensors": "{value}",
        "aperture": "{a_value}",
        "extras": "{a_value}",
    },
)


# ---------------------------------------------------------------------------
# Todo 11 -- content-filter tags
# ---------------------------------------------------------------------------
#
# Exactly one tag on every value of the five ``tag_scoped`` fields -- ``subkind``,
# ``armament``, ``aperture``, ``situation``, ``relation`` -- and on nothing else.
# ``environment``, ``condition``, ``scale``, ``material``, ``form`` and the
# colours are untagged on purpose: a red hull is not more or less peaceful, and
# tagging them would only make the filter quietly shrink pools it has no opinion
# about.
#
# What each tag means, stated once so a later author does not have to infer it
# from the entries:
#
# ``conflict_only``  the value asserts violence, threat, or its immediate
#                    aftermath. Dropped when the user asks for Peaceful.
# ``peaceful_only``  the value asserts calm, care, trade or routine that a
#                    Conflict scene would contradict. Dropped when the user asks
#                    for Conflict.
# ``neutral``        true in either kind of scene. Most of the pack.
#
# **Peaceful means no weapons are described, never that the subject is
# "unarmed".** Every ``armament`` value is ``conflict_only``, so under Peaceful
# that pool masks to empty, the field resolves to ``None``, and the prose simply
# says nothing about weapons. Its count partner is composed into its clause and
# so is not voiced either. That is the whole mechanism, and it is why the tag
# generator below tags armament wholesale rather than value by value: a weapon
# added later must inherit the rule, not wait to be noticed.
#
# ``subkind`` carries no ``peaceful_only`` value, and that is a decision rather
# than an oversight: what a thing *is* does not forbid a fight happening around
# it -- a passenger liner, a hospital ship and a monastery are all better subjects in a
# battle, not worse. What a thing *does* (``situation``) and what it *carries*
# (``armament``) is where peacefulness actually lives.


def _tag_map(
    *pools: tuple[str, ...] | dict[str, tuple[str, ...]],
    conflict: tuple[str, ...] = (),
    peaceful: tuple[str, ...] = (),
) -> dict[str, str]:
    """Tag every value of a field, defaulting to ``neutral``.

    Raises on a name in ``conflict``/``peaceful`` that is not a real value of
    the field. A typo would otherwise be silently ignored and the value it meant
    to tag would keep drawing under the wrong filter -- an authoring bug that
    only ever shows up as "the Peaceful scenes look violent sometimes".
    """
    values: dict[str, None] = {}
    for pool in pools:
        for group in (pool.values() if isinstance(pool, dict) else (pool,)):
            for value in group:
                values.setdefault(value, None)
    unknown = sorted((set(conflict) | set(peaceful)) - set(values))
    if unknown:
        raise ValueError(f"tagged values that are not in the pool: {unknown}")
    overlap = sorted(set(conflict) & set(peaceful))
    if overlap:
        raise ValueError(f"values tagged both conflict_only and peaceful_only: {overlap}")
    return {
        value: (
            TAG_CONFLICT_ONLY if value in conflict
            else TAG_PEACEFUL_ONLY if value in peaceful
            else TAG_NEUTRAL
        )
        for value in values
    }


_SITUATION_CONFLICT = (
    # vessel
    "fleeing through an asteroid field",
    "firing a full weapons array at a closing formation",
    "launching interceptors from an open bay",
    "driving through a blockade line",
    "breaking up under a barrage along its central hull",
    "slewing hard as a hull section tears away",
    "cracking open along a seam in the hull",
    "spinning out with a thruster stuck open",
    "dumping fuel in a spreading cloud",
    "breaking in half across a failing frame",
    "shuddering under a direct hit",
    "landing hard with its gear folding",
    "ploughing a trench through the ground on impact",
    "scraping along a canyon wall",
    # celestial body
    "breaking apart under tidal stress",
    "swallowing a small ochre moon in a single pass",
    "detonating in a shell of expanding gas",
    # station or structure
    "repelling a boarding assault at the main lock",
    "shuttering its docks against an incoming barrage",
    "firing point-defence into a swarm",
    "shearing in half along its central truss",
    "being swarmed by small starships at every docking arm",
    "tumbling out of its rotation",
    "cracking open along a docking arm",
    "breaking apart as whole modules tear away from its central core",
    "venting a faint plume of vapour from a ruptured hull seam",
    # creature or being
    "stalking prey through the corridors",
    "dropping down out of an open ceiling vent",
    "striking at a fleeing courier starship",
    "dragging a kill toward its burrow",
    "coiling its body into a tight spiral",
    "tearing into a fallen hull",
    "spitting a stream of caustic bile",
    "clamping its jaws shut with a crack",
    "slamming its whole bulk down",
    "breaking out of a containment field with a single lunge",
    "bursting through a sealed door",
    "snapping at the air in a sudden strike",
    "lunging with its jaws flung wide",
    "dragging a survivor into the dark",
    # person or spacefarer
    "levelling their weapon at something off to one side",
    "taking cover behind a buckled bulkhead",
    "leading a boarding party through a cut hatch",
    "holding an airlock door shut against boarders",
    "severing a snarl of cabling",
    "carrying a child through a smoke-filled corridor",
    "welding a torn hull seam shut in a shower of sparks",
    "running through a collapsing gantry",
    "flinching from a burst of steam from a split pipe",
    "cutting through a jammed airlock with a plasma cutter",
    "shouldering a buckling bulkhead back into place",
    "grabbing a handhold as the deck lurches",
    "straining to seal a hatch against a howling decompression",
    # robot or mech
    "levelling its shoulder cannon",
    "pulling a damaged unit to cover",
    "trading shots across an open bay",
    "hunting through the rubble for movement",
    "going down under a swarm of small scavenger drones",
    "tearing a hatch off its hinges",
    "picking itself up beside a collapsed gantry",
    "holding a collapsing wall up with its shoulders",
    # artifact or object
    "hurling back a suited salvager who tried to cut into it",
    "being guarded by a flight of sentry drones",
    "tearing open along a line of light",
    "pulling a spiral of loose rubble toward its base",
    "snuffing out the work lights set up around it one by one",
    "bursting in a wave of light",
    "collapsing into a singularity",
    "drawing loose debris through the air toward itself",
    "pulling a survey drone toward itself in a crackle of force",
    "cracking the ground beneath it",
    "pulling a descending lander out of the sky",
    # vehicle
    "taking hits from a ridge line",
    "charging across open ground with its ramp raised",
    "bursting a hub against an obstacle",
    "snapping an axle on a hard landing",
    "ramming a barricade at full speed",
    "rolling down a slope out of control",
    # wreck or derelict
    "being sliced open by the cutting beams of small drones",
    "collapsing under its own weight",
    "slumping as a spar gives way",
    "breaking apart in a slow avalanche",
    "shedding a slab of plating as it settles",
    "tearing open along a rusted seam",
    "pinning a salvage drone beneath a buckled plate",
    "giving way under a salvage drone's cutting beam",
    "sending a slide of rubble and debris down the slope below it",
    # _default
    "advancing across open ground",
    "ducking low and backing away",
    "standing over the smoking wreckage of a downed skiff",
    "breaking apart after a stray meteoroid strike",
    "shattering under a stray meteoroid strike",
    "fleeing in a hard turn",
    "flaring in a single hard pulse",
    "tearing loose from a docking clamp",
)
# Round XII: a rooted body reaches and engulfs, and the engulfing is a threat.
_SITUATION_CONFLICT = _SITUATION_CONFLICT + (
    "snapping shut in a sudden spasm",
    "lashing out with stinging fronds",
    "curling its fronds inward around its prey",
    "snapping shut around a small struggling creature",
    "drawing its tendrils tight around itself",
    "unfurling a snare of sticky filaments",
)

#: The creature body-plan split, as cards. A drifting or rooted body has no
#: limb, so these values are the whole vocabulary those bodies can draw from
#: beside the shared core.
SITUATION_TIERS.update({
    "stretching after a long rest": "activity",
    "shivering along its length": "activity",
    "twitching in its sleep": "idle",
    "flowing across a hull as one body": "activity",
    "swarming up a docking spar": "event",
    "releasing a slow drift of spores": "activity",
    "shaking loose a cloud of spores": "event",
    "spreading its membranes wide in a flat fan": "event",
    "spreading across a landing platform": "activity",
    "curling into a tight knot of light": "activity",
    "streaming away in a long luminous ribbon": "event",
    "enveloping a drifting hull plate": "event",
    "pulsing in slow waves of light": "idle",
    "spreading into a thin luminous veil": "activity",
    "drawing a thread of light out of a passing comet": "event",
    "shifting through a spectrum of colours": "idle",
    "folding its body inward in a slow pulse": "event",
    "seeping through a bulkhead in slow tendrils": "activity",
    "trailing a long ribbon of ionised gas": "event",
    "paling to a soft sheen": "idle",
    "gathering itself out of a drifting veil": "event",
    "sweeping a wide arc of light across a hull": "event",
    "reaching a thin strand of light toward a drifting survey probe": "activity",
    "wrapping around a derelict's hull": "event",
    "flickering across a whole hull": "idle",
    "unfurling a ring of luminous fronds": "activity",
    "snapping shut in a sudden spasm": "event",
    "lashing out with stinging fronds": "event",
    "curling its fronds inward around its prey": "event",
    "reaching out a ring of tendrils": "activity",
    "snapping shut around a small struggling creature": "event",
    "unfurling into a broad fan": "activity",
    "drawing its tendrils tight around itself": "event",
    "spreading into a broad mat": "activity",
    "unfurling a snare of sticky filaments": "event",
    "settling into a slow pulse": "idle",
})
VALUE_NEEDS["situation"].update({
    "stretching after a long rest": frozenset(),
    "shivering along its length": frozenset(),
    "twitching in its sleep": frozenset(),
    "flowing across a hull as one body": frozenset(),
    "swarming up a docking spar": frozenset(),
    "releasing a slow drift of spores": frozenset(),
    "shaking loose a cloud of spores": frozenset(),
    "spreading its membranes wide in a flat fan": frozenset(),
    "spreading across a landing platform": frozenset(),
    "curling into a tight knot of light": frozenset(),
    "streaming away in a long luminous ribbon": frozenset(),
    "enveloping a drifting hull plate": frozenset(),
    "pulsing in slow waves of light": frozenset(),
    "spreading into a thin luminous veil": frozenset(),
    "drawing a thread of light out of a passing comet": frozenset(),
    "shifting through a spectrum of colours": frozenset(),
    "folding its body inward in a slow pulse": frozenset(),
    "seeping through a bulkhead in slow tendrils": frozenset(),
    "trailing a long ribbon of ionised gas": frozenset(),
    "paling to a soft sheen": frozenset(),
    "gathering itself out of a drifting veil": frozenset(),
    "sweeping a wide arc of light across a hull": frozenset(),
    "reaching a thin strand of light toward a drifting survey probe": frozenset(),
    "wrapping around a derelict's hull": frozenset(),
    "flickering across a whole hull": frozenset(),
    "unfurling a ring of luminous fronds": frozenset(),
    "snapping shut in a sudden spasm": frozenset(),
    "lashing out with stinging fronds": frozenset(),
    "curling its fronds inward around its prey": frozenset(),
    "reaching out a ring of tendrils": frozenset(),
    "snapping shut around a small struggling creature": frozenset(),
    "unfurling into a broad fan": frozenset(),
    "drawing its tendrils tight around itself": frozenset(),
    "spreading into a broad mat": frozenset(),
    "unfurling a snare of sticky filaments": frozenset(),
    "settling into a slow pulse": frozenset(),
    "crawling up a vertical face": frozenset({"gravity"}),
    "swelling in slow pulses across its face": frozenset(),
    "settling into a slower spin": frozenset(),
    "rotating through a slow cycle": frozenset(),
    "tilting slowly on its axis": frozenset(),
    "turning its night side toward a distant sun": frozenset(),
    "paling along one flank": frozenset(),
    "flickering across its whole disc": frozenset(),
    "shedding a thin veil of gas": frozenset(),
    "darkening slowly along one edge": frozenset(),
    "swallowing a nearby star in a single gulp": frozenset(),
    "rippling in slow waves across its bands": frozenset(),
    "collapsing into a dense knot of newborn stars": frozenset(),
})
# Round XII: the three reach-floor additions.
SITUATION_TIERS.update({
    "swelling in slow pulses across its face": "activity",
    "settling into a slower spin": "activity",
    "rotating through a slow cycle": "activity",
    "tilting slowly on its axis": "activity",
    "turning its night side toward a distant sun": "activity",
    "paling along one flank": "activity",
    "flickering across its whole disc": "activity",
    "shedding a thin veil of gas": "activity",
    "darkening slowly along one edge": "activity",
    "swallowing a nearby star in a single gulp": "event",
    "rippling in slow waves across its bands": "event",
    "collapsing into a dense knot of newborn stars": "event",
})
VALUE_NEEDS["situation"].update({
    "swallowing a nearby star in a single gulp": frozenset(),
    "rippling in slow waves across its bands": frozenset(),
    "collapsing into a dense knot of newborn stars": frozenset(),
})

_SITUATION_PEACEFUL = (
    # vessel
    "unloading cargo onto a docking arm",
    "taking on fuel from a refuelling starship's boom",
    "deploying survey drones in a spreading fan",
    "holding station beside a survey beacon",
    "standing guard over a column of civilian starships",
    # celestial body
    "being mined by a swarm of salvage drones",
    # station or structure
    "extending a long docking arm out over open space",
    "extending a new module on assembly arms",
    "berthing rows of small spacecraft along its central truss",
    "handing a cargo container across to a docked starship on a long transfer arm",
    "carrying a cage of refit scaffolding",
    # creature or being
    "flexing a freshly moulted outer skin",
    "brooding over a clutch of luminous cysts",
    "guarding a nest",
    "grazing on radiant foliage",
    "spinning a resin nest between girders",
    "wheeling in slow circles high overhead",
    # person or spacefarer
    "making first contact with open hands",
    "running a diagnostic on an open panel",
    "studying a holographic star map that hangs in the air before them",
    "planting a survey marker in red dust",
    # robot or mech
    "welding a seam along a hull plate",
    "lifting a cargo container overhead",
    "powering down into a maintenance cradle",
    "boring into rock with a heavy rock drill",
    "planting sensor stakes in a grid",
    "clearing debris from a blocked hatch",
    # artifact or object
    "projecting a chart of unmapped space",
    "being uncovered by a lone prospector brushing away the dust",
    "being circled by scanning drones",
    "pulsing in slow waves that ripple across the ground around it",
    # vehicle
    "towing a string of cargo pods over rough ground",
    "pulling up beside a supply dome",
    "dropping a line of cargo pods off its rear ramp",
    "nosing through a cloud of stirred-up silt",
    "drilling a core sample from the bedrock",
    "waiting with its ramp down and cabin open",
    # wreck or derelict
    "being stripped by a swarm of salvage drones",
    "being surveyed by a drifting inspection drone",
    # _default
    "being examined by a survey drone",
)

#: A type that exists to fight. Dropped under Peaceful -- and note that leaving
#: one in would be worse than dropping it, because Peaceful also strips its
#: weapons: a dreadnought with no armament described is a duller image than no
#: dreadnought at all.
_SUBKIND_CONFLICT = (
    "warship", "dreadnought", "strike carrier", "interceptor", "troop transport",
    "defence platform", "prison station", "parasitic brood", "marine",
    "mercenary", "raider", "marauder", "combat mech", "security automaton", "sentry unit", "drop pod",
    "burnt-out star cruiser", "shattered interceptor",
)

#: An opening that is a weapon port, or a mouth whose whole design is predation.
#: A beak, a filter slit and a proboscis stay neutral: eating is not violence.
_APERTURE_CONFLICT = (
    "missile hatch", "gun port", "ammunition port",
    "circular toothed maw", "fanged jaw", "mandibled jaw",
)

_RELATION_CONFLICT = ("attacking", "fleeing from", "pursuing", "creeping toward",
                     "looming over", "towering over", "dwarfing", "shadowing", "closing on")


TAGS: dict[str, dict[str, str]] = {
    "subkind": _tag_map(SUBKIND_POOLS, conflict=_SUBKIND_CONFLICT),
    # Wholesale, by construction: every weapon is conflict-tagged, so a weapon
    # added in a later session inherits the Peaceful rule instead of quietly
    # surviving it.
    "armament": _tag_map(ARMAMENT_POOLS, conflict=tuple(
        value for pool in ARMAMENT_POOLS.values() for value in pool
    )),
    "aperture": _tag_map(APERTURE_POOLS, conflict=_APERTURE_CONFLICT),
    SITUATION_FIELD: _tag_map(
        SITUATION_POOLS,
        conflict=_SITUATION_CONFLICT,
        peaceful=_SITUATION_PEACEFUL,
    ),
    RELATION_FIELD: _tag_map(RELATION_POOL, conflict=_RELATION_CONFLICT),
}



# ---------------------------------------------------------------------------
# Archetypes -- how each category of thing is spoken
# ---------------------------------------------------------------------------
#
# ``kind`` decides what an entity is drawn *from*. An archetype decides how the
# result is *said*, and the two turned out not to be the same axis.
#
# The symptom was everywhere in the output: a nebula "clad in hydrogen and
# helium cloud", a black hole with an impact crater basin, a spacefarer "clad
# in" their own suit. ``ProseSpec.templates`` had no kind dimension at all, so
# "clad in {value}" was the only thing the contract could say about a material,
# whether that material was armour plate, a hide, a suit or a gas.
#
# The pack already knew the missing categories. It had them five times over as
# module-private tuples -- ``_LIVING_KINDS``, ``_MOVABLE_KINDS``,
# ``_DIFFUSE_CELESTIAL_SUBKINDS`` and friends -- each able only to delete values
# from a pool. Those tuples are still here and still generate their constraint
# rules; what is new is that the same categories can now change a word.
#
# Nine archetypes for nine kinds is nearly one-to-one, and that is a fact about
# this genre rather than the shape of the idea. The two places it is *not*
# one-to-one are the two that mattered:
#
#   * ``celestial body`` splits. A moon is a ``world`` with a crust; a nebula is
#     a ``phenomenon`` with no surface to describe at all.
#   * ``alien creature`` splits the same way and for the same reason -- an
#     energy being has no integument either.
#
# That split is what ``archetype_override_field`` exists for, and it is why the
# override is keyed on ``subkind`` rather than on a tenth kind: a black hole and
# a rocky planet belong in the same dropdown, just not in the same sentence.

#: The head phrase every *made* thing shares: the specific type is the noun and
#: the category follows it as an apposition.
#:
#: The apposition is the fix for the single most-reported defect. The noun
#: ladder suppresses the generic ``kind`` whenever a ``subkind`` was drawn,
#: which is right almost everywhere and was catastrophic here: "a large
#: battle-scarred warship with a T-shaped prow hull" contains no word that is
#: not also a naval word, and got drawn as a ship at sea every time. ", a
#: starship" settles it for two tokens.
_MADE_HEAD = HeadPhrase(
    noun=("subkind", "kind"),
    modifiers=("scale", "condition", "variant"),
    apposition="kind",
)

#: The same head phrase without the apposition, for archetypes whose ``subkind``
#: already names the category. "A neutron star, a celestial body" spends four
#: tokens restating what "neutron star" said, and the apposition exists to add
#: information rather than to be applied uniformly.
_SELF_NAMING_HEAD = HeadPhrase(
    noun=("subkind", "kind"), modifiers=("scale", "condition", "variant")
)

# The archetype's own detail shape. Every priority list opens
# ``form, subkind, material, primary_color`` -- the silhouette, the name, the
# substance and the colour, the four things a t2i model can actually place and
# the four the reference corpus's GOOD bucket always carries. ``primary_color``
# costs a budget slot but usually costs no clause: ``adjective_of`` folds it onto
# ``material`` (or onto ``form`` when material was cut), so pricing it high is
# what keeps a colour on the thing rather than on nothing. What differs after
# those four is what that class of thing *is*: a creature spends the rest on
# anatomy (appendages, sensors, aperture); a world on appendages (ring arcs,
# tidal tails -- a world's silhouette) and one emitter; a station and a craft on
# scale and one emitter; a wreck on condition; an artifact on surface_detail.
# ``armament``, ``markings``, ``accent_color`` and ``extras`` sit below the core
# for the built and inert archetypes deliberately: they are the greebles the
# corpus shows a model cannot place in every frame. They are not dead, though --
# ``detail_rotation`` reserves one or two of the cap's slots and fills them by a
# weighted draw, so a batch shows all of them and one frame stays coherent.
# The caps only ever *lower* the caller's allowance; a four-entity scene's
# supporting slots are still tapered by ALLOWANCE_BY_COUNT first.
#
# Every pattern here is a whole English sentence with holes. The connector, the
# verb and the possessive are written next to the noun they agree with, and a
# field spoken by one pattern is consumed so the next cannot repeat it -- which
# is what lets the ``is clad in``/``is clad in``/``has`` ladder stand down to
# exactly one rung. ``kind`` is exempt from the coverage check: it is the
# spine, not a description.
ARCHETYPES: dict[str, Archetype] = {
    # A gas giant has no crust: what the eye meets is its cloud deck.
    "giant": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        omits=frozenset({"armament", "variant"}),
        detail_cap=9,
        detail_priority=(
            "form", "subkind", "material", "primary_color", "scale", "condition",
            "appendages", "emitters",
        ),
        # Round XII (D12): a world's world-scale features -- a storm oval, an
        # ice cap, a crater row -- are drawn from the tail, never from the cap.
        # The cap is 9 so the emitters stay in the fixed order as well.
        # Round XII (D12): a world's world-scale features -- a storm oval, an
        # ice cap, a crater row -- are drawn from the tail, never from the cap.
        detail_rotation_slots=1,
        detail_rotation={
            "extras": 1.0, "markings": 0.8, "aperture": 0.8, "surface_detail": 0.5,
        },
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} {pronoun_copula} {form} seen from space[, wrapped in {material}]."),
            Sentence(text="{pronoun} {pronoun_copula} wrapped in {material}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{pronoun} bears {appendages, emitters, aperture, sensors, extras}."),
            Sentence(text="{pronoun} shows {surface_detail}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
        ),
    ),
    # A ring system is a plane of rubble: no surface, no opening, nothing that glows.
    "ring": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        omits=frozenset({
            "armament", "aperture", "sensors", "extras", "surface_detail", "emitters", "condition",
            "variant",
        }),
        detail_cap=7,
        detail_priority=("form", "subkind", "material", "primary_color", "appendages", "scale"),
        # Round XII (D12): a ring is seen whole, but its banding is worth a draw.
        detail_rotation_slots=1,
        detail_rotation={"markings": 1.0},
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} {pronoun_copula} {form} seen from space[, made of {material}]."),
            Sentence(text="{pronoun} {pronoun_copula} made of {material}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{pronoun} bears {appendages}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
        ),
    ),
    # A hull: plated, powered, and carrying things bolted to it.
    "craft": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        detail_cap=8,
        detail_priority=(
            "form", "subkind", "material", "primary_color", "emitters", "scale",
            "condition",
        ),
        detail_rotation_slots=1,
        detail_rotation={
            "appendages": 1.0, "armament": 1.0, "extras": 1.0, "aperture": 0.8,
            "sensors": 0.6, "markings": 0.6, "surface_detail": 0.5, "accent_color": 0.3,
        },
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} has {form}, clad in {material}."),
            Sentence(text="{pronoun} is clad in {material}."),
            Sentence(text="{pronoun} has {form}."),
            Sentence(text="{pronoun} shows {surface_detail}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
            Sentence(text="{pronoun} features {appendages, armament, sensors, extras}."),
            Sentence(text="{pronoun} bears {emitters, aperture}."),
        ),
    ),
    # Built, and standing still. Same grammar as a hull today; kept separate
    # because a station's sentence plan is the obvious next thing to diverge.
    "structure": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        # Round XVI: ``surface_detail``/``markings``/``accent_color`` moved out
        # of rotation and into the fixed head (see "object" below for why),
        # which added three fields to what the fixed head always tries to
        # speak. The cap rises by the same three, so a station keeps
        # everything it always used to say -- this was never about a station
        # saying *more*, only about which single field a solitary rotation
        # slot was allowed to spend itself on.
        detail_cap=11,
        detail_priority=(
            "form", "subkind", "material", "primary_color", "scale", "emitters",
            "condition", "surface_detail", "markings", "accent_color",
        ),
        detail_rotation_slots=1,
        detail_rotation={
            "appendages": 1.0, "extras": 1.0, "aperture": 0.8, "sensors": 0.6,
            "armament": 1.0,
        },
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} is built as {form}[, clad in {material}]."),
            Sentence(text="{pronoun} is clad in {material}."),
            Sentence(text="{pronoun} shows {surface_detail}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
            Sentence(text="{pronoun} features {appendages, armament, sensors, extras}."),
            Sentence(text="{pronoun} bears {emitters, aperture}."),
        ),
    ),
    # Was a hull. Still described as one -- a wreck is legible precisely
    # because you can still see what it used to be. A wreck spends its short
    # budget on what state it is in.
    "wreck": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        # Round XIV: a wreck has no power, so nothing on it glows. A lit port or
        # a sparking junction box drew a dead hull with its engines still firing.
        omits=frozenset({"emitters"}),
        detail_cap=9,
        detail_priority=(
            "form", "subkind", "material", "primary_color", "appendages",
            "condition",
        ),
        detail_rotation_slots=1,
        detail_rotation={
            "extras": 1.0, "surface_detail": 0.8, "aperture": 0.8, "armament": 0.6,
            "markings": 0.4, "sensors": 0.3, "accent_color": 0.2,
        },
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} {pronoun_copula} reduced to {form}[, clad in {material}]."),
            Sentence(text="{pronoun} is clad in {material}."),
            Sentence(text="{pronoun} has {form}."),
            Sentence(text="{pronoun} shows {surface_detail}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
            Sentence(text="{pronoun} shows {appendages, armament, sensors, extras}."),
            Sentence(text="{pronoun} bears {emitters, aperture}."),
        ),
    ),
    # No apposition: "a combat mech, a robot or mech" restates the noun, and
    # the kind reads as a dropdown label rather than as English.
    "machine": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        detail_cap=9,
        detail_priority=(
            "form", "subkind", "material", "primary_color", "scale", "sensors",
            "armament",
        ),
        detail_rotation_slots=1,
        detail_rotation={
            "emitters": 1.2, "appendages": 1.0, "extras": 0.8, "aperture": 0.6,
            "markings": 0.6, "surface_detail": 0.5, "accent_color": 0.3,
        },
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} has {form}, plated in {material}."),
            Sentence(text="{pronoun} is plated in {material}."),
            Sentence(text="{pronoun} has {form}."),
            Sentence(text="{pronoun} shows {surface_detail}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
            Sentence(text="{pronoun} features {appendages, armament, sensors, extras}."),
            Sentence(text="{pronoun} bears {emitters, aperture}."),
        ),
    ),
    # A person *wears* their material, and is spoken as "they" -- the pack never
    # knows a spacefarer's gender and must not guess one.
    "figure": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        # A person is person-sized; their build is already in ``form``.
        omits=frozenset({"scale"}),
        pronoun="they",
        pronoun_plural="they",
        possessive="their",
        possessive_plural="their",
        pronoun_copula="are",
        pronoun_object="them",
        pronoun_object_plural="them",
        detail_cap=9,
        # The material is a garment, so it takes an article: "an aged canvas
        # coverall", not "wear aged canvas coverall".
        templates={"material": "{a_value}"},
        # A spacefarer is a person, so livery reads on them: a uniform's
        # insignia and its trim are part of the subject, not a greeble. That is
        # what keeps ``markings`` and ``accent_color`` alive -- every built and
        # inert archetype leaves both in the tail.
        # Round XII: a person's livery is part of the subject, not a tail draw, so
        # ``markings`` moved into the fixed order and out of the rotation.
        detail_priority=(
            "form", "subkind", "material", "primary_color", "markings", "armament",
            "sensors", "condition", "scale",
        ),
        detail_rotation_slots=2,
        detail_rotation={
            "extras": 1.0, "accent_color": 0.6, "surface_detail": 0.5,
            "appendages": 0.4, "aperture": 0.4, "emitters": 0.4,
        },
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} have {form} and wear {material}."),
            Sentence(text="{pronoun} wear {material}."),
            Sentence(text="{pronoun} have {form}."),
            Sentence(text="{pronoun} show {surface_detail}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{possessive} gear bears {markings, accent_color}."),
            # A person does not *carry* their own hands, their boots or the pod
            # strapped to their back. "They carry a pair of gauntleted hands"
            # and "They carry a single magnetic boot" were both reported, and
            # both are this one clause putting worn kit behind a carrying verb.
            # Weapons and loose gear are carried; limbs and fitted optics are worn.
            Sentence(text="{pronoun} carry {armament, extras}."),
            Sentence(text="{pronoun} wear {appendages, sensors}."),
            Sentence(text="{pronoun} show {emitters, aperture}."),
        ),
    ),
    # A body plan is the *subject*: "a creature with a segmented worm body"
    # reliably draws a human holding a worm. Four Identity Forge render bugs
    # traced to getting this backwards, which is why the pack declares it and
    # ``ProseSpec`` cross-checks the declaration against the first pattern.
    "creature": Archetype(
        head_phrase=HeadPhrase(
            noun=("subkind", "kind"),
            modifiers=("scale", "condition", "variant"),
            subject="form",
            apposition="kind",
        ),
        detail_cap=12,
        # ``extras`` is the one greeble a creature can carry and still read as
        # one organism, so it is the archetype's last promotion rather than a
        # dead widget: every other archetype leaves it in the tail.
        # ``extras`` moved to the rotation in round XII: at the end of a ten-field
        # core order it was under the allowance, so it was a dead widget.
        detail_priority=(
            "form", "subkind", "material", "primary_color", "appendages",
            "sensors", "aperture", "scale", "armament",
        ),
        detail_rotation_slots=1,
        # Round XII: a creature's bioluminescence is a thing a model draws, so
        # ``emitters`` is in the tail rather than dead under the cap.
        detail_rotation={
            "markings": 1.0, "emitters": 1.0, "extras": 0.5, "surface_detail": 0.6,
            "accent_color": 0.3,
        },
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} {pronoun_copula} {subkind}[, covered in {material}]."),
            Sentence(text="{pronoun} {pronoun_copula} covered in {material}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{pronoun} shows {surface_detail}."),
            Sentence(text="{pronoun} has {appendages, armament, sensors, extras}."),
            Sentence(text="{pronoun} bears {emitters, aperture}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
        ),
    ),
    # A world has a surface but no maker. "Clad in basalt crust" says somebody
    # put it there; "a crust of basalt" says it is what the thing is.
    "world": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        omits=frozenset({"armament", "variant"}),
        detail_cap=9,
        detail_priority=(
            "form", "subkind", "material", "primary_color", "scale", "condition",
            "appendages", "emitters",
        ),
        # Round XII (D12): a world's world-scale features -- a storm oval, an
        # ice cap, a crater row -- are drawn from the tail, never from the cap.
        # The cap is 9 so the emitters stay in the fixed order as well.
        # Round XII (D12): a world's world-scale features -- a storm oval, an
        # ice cap, a crater row -- are drawn from the tail, never from the cap.
        detail_rotation_slots=1,
        detail_rotation={
            "extras": 1.0, "markings": 0.8, "aperture": 0.8, "surface_detail": 0.5,
        },
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} {pronoun_copula} {form} seen from space[, its surface {material}]."),
            Sentence(text="{pronoun} {pronoun_copula} a world of {material}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{pronoun} bears {appendages, emitters, aperture, sensors, extras}."),
            Sentence(text="{pronoun} shows {surface_detail}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
        ),
    ),
    # No surface at all. Everything a surface implies is omitted rather than
    # reworded -- absence by omission, never negation. This is the archetype the
    # whole mechanism was built for: a black hole was being described as
    # ice-encrusted, clad in molten rock, with an impact crater basin.
    "phenomenon": Archetype(
        # Subject-leading, like a creature and for the same reason, and the
        # apposition is the *subkind* ("a rust brown oblate sphere, a star")
        # because a star names itself and "a celestial body" does not.
        head_phrase=HeadPhrase(
            noun=("subkind", "kind"),
            modifiers=("scale", "condition", "variant"),
            subject="form",
            apposition="subkind",
        ),
        omits=frozenset(
            {
                "material", "surface_detail", "armament", "aperture", "extras",
                "sensors", "condition", "scale", "variant",
            }
        ),
        detail_cap=6,
        detail_priority=("form", "subkind", "primary_color", "emitters", "appendages"),
        # Round XII: the pattern already voices markings and accent, so the tail
        # reserves a slot for them -- otherwise both are dead widgets.
        detail_rotation_slots=1,
        detail_rotation={"markings": 1.0, "accent_color": 0.4},
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{pronoun} bears {appendages, emitters}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
        ),
    ),
    # Inert, old, and made of one substance. It carries nothing and shoots
    # nothing; what it has is what it was cut from. The short budget goes on
    # the finish -- what it was cut from is the whole subject.
    "object": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        omits=frozenset({"armament", "sensors"}),
        detail_cap=9,
        # Round XVI: ``markings``/``accent_color`` moved out of rotation and
        # into the fixed head, for the same reason as the "structure"
        # archetype above -- they used to be able to win the single rotation
        # slot outright and leave an alien artifact with no component spoken.
        detail_priority=(
            "form", "subkind", "material", "primary_color", "emitters",
            "surface_detail", "markings", "accent_color",
        ),
        detail_rotation_slots=1,
        detail_rotation={
            "aperture": 1.0, "extras": 1.0, "appendages": 0.6,
        },
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} takes the form of {form}, cut from {material}."),
            Sentence(text="{pronoun} {pronoun_copula} made of {material}."),
            Sentence(text="{pronoun} takes the form of {form}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{pronoun} shows {surface_detail}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
            Sentence(text="{pronoun} bears {emitters, aperture, appendages, extras}."),
        ),
    ),
    # The stranger's grammar. A foreign-genre entity wired into a sci-fi scene has
    # a kind this pack has never heard of, so it reaches no archetype of its own.
    # Without an entry here it falls through to the bare ``ProseSpec``. Neutral
    # wording that is true of anything with a surface, a head phrase that names
    # the foreign category once, and a modest cap.
    POOL_DEFAULT_KEY: Archetype(
        head_phrase=_MADE_HEAD,
        detail_cap=8,
        detail_priority=("form", "subkind", "material", "primary_color", "scale"),
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} {pronoun_copula} {form}[, covered in {material}]."),
            Sentence(text="{pronoun} {pronoun_copula} covered in {material}."),
            Sentence(text="{pronoun} has {form}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{pronoun} shows {surface_detail}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
            Sentence(text="{pronoun} features {appendages, armament, sensors, extras}."),
            Sentence(text="{pronoun} bears {emitters, aperture}."),
        ),
    ),
}

#: A war machine in a fight: four parts and a pair of acoustic grilles buried the act.
ARCHETYPES["war mech"] = replace(
    ARCHETYPES["machine"], omits=frozenset({"sensors", "extras", "aperture"}), detail_cap=7,
    detail_priority=("form", "subkind", "material", "primary_color", "scale"),
    detail_rotation={"armament": 1.2, "markings": 0.6, "surface_detail": 0.5, "emitters": 0.5,
                     "appendages": 0.4, "accent_color": 0.3},
)
#: A moon is rock: any plating, banding or mast spoken about it turns it into a metal ball.
ARCHETYPES["moon"] = replace(
    ARCHETYPES["structure"], detail_cap=5, detail_rotation_slots=0, detail_rotation={},
    omits=frozenset({"material", "primary_color", "surface_detail", "markings", "accent_color", "emitters",
                     "appendages", "extras", "aperture", "sensors", "armament"}),
    detail_priority=("form", "subkind", "scale", "condition"),
)

ARCHETYPE_OF_KIND: dict[str, str] = {
    "starship": "craft",
    "surface vehicle": "craft",
    "space station": "structure",
    "wreck": "wreck",
    "robot or mech": "machine",
    "spacefarer": "figure",
    "alien creature": "creature",
    "celestial body": "world",
    "alien artifact": "object",
}

#: The subkinds that leave their kind's archetype. Built from the *same* tuples
#: the diffuse constraint rules are generated from, deliberately: a thing with
#: no surface should neither draw surface values nor be given surface grammar,
#: and naming the set once is how those two halves stay in step.
ARCHETYPE_OF_SUBKIND: dict[str, str] = {
    **{subkind: "phenomenon"
       for subkind in _DIFFUSE_CELESTIAL_SUBKINDS + _DIFFUSE_CREATURE_SUBKINDS},
    **{subkind: "giant" for subkind in SUBKIND_GROUPS["gas world"]},
    **{subkind: "ring" for subkind in SUBKIND_GROUPS["disc system"]},
    "void combat mech": "war mech", "hollowed moon fortress": "moon",
}


#: (field, subkind group) pairs that are allowed to fall through to the kind
#: pool instead of having a group key of their own. The solid celestial groups
#: genuinely share the celestial aperture/surface-detail vocabulary; the
#: diffuse groups are omitted by the phenomenon archetype and need no entry.
SCOPE_FALLTHROUGH: frozenset[tuple[str, str]] = frozenset({
    ("aperture", "solid world"),
    ("aperture", "small body"),
    ("aperture", "disc system"),
    ("surface_detail", "solid world"),
    ("surface_detail", "small body"),
    ("surface_detail", "disc system"),
    # The six component fields scope on subkind now. Every group with no key of
    # its own shares its kind's vocabulary by design -- a body plan, a robot
    # class, a wreck class or a vehicle class says nothing about which engines or
    # weapons it carries -- and the groups that DO need their own key are keyed in
    # APPENDAGE_POOLS / EMITTER_POOLS / MARKINGS_POOLS. The celestial entries
    # below are the ones worth naming: a solid world keeps the celestial pool,
    # while a phenomenon has no armament, sensors or extras to fall through at
    # all (its archetype omits them).
    ("emitters", "disc system"),
    ("sensors", "solid world"),
    ("sensors", "gas world"),
    ("sensors", "small body"),
    ("sensors", "disc system"),
    ("extras", "solid world"),
    ("extras", "gas world"),
    ("extras", "small body"),
    ("extras", "disc system"),
    ("markings", "solid world"),
    ("markings", "gas world"),
    ("markings", "small body"),
    ("markings", "disc system"),
    # starship and space station have no subkind groups -- any hull class can be
    # any silhouette -- so their form falls through to the kind pool by design.
    ("form", "starship"),
    ("form", "space station"),
    # Only a small drone keeps its own situation key; the other robot groups
    # deliberately share the kind's actions, which are true of a walker or a
    # sentry unit alike.
    ("situation", "heavy chassis"),
    ("situation", "static unit"),
    ("situation", "hovering"),
    ("situation", "underwater"),
    ("situation", "legged"),
    ("situation", "wheeled/tracked"),
})


#: Cross-field word families. The engine never reads this; the distribution
#: sweep reports each one's share of the whole prompt, which is the only way a
#: bias spread across five fields becomes visible (see ``GenrePack.motifs``).
MOTIFS: dict[str, tuple[str, ...]] = {
    "ice": ("ice", "frost", "glacier", "cryo", "rime", "polar", "arctic"),
    "heat": ("scorch", "molten", "lava", "ember", "flame", "soot", "burn"),
    "rust": ("rust", "oxidis", "corrod", "verdigris", "patina"),
    "growth": ("fungal", "fungus", "overgrown", "spore", "flora", "moss", "bark"),
    "dust": ("dust", "sand", "regolith", "grit", "ash"),
    "ring": ("ring",),
}


def _hyphenated(tokens: tuple[str, ...]) -> dict[str, str]:
    """Spoken form for compound colour tokens: hyphenate the multi-word ones.

    "bone-white armour" is correct English for a compound modifier and stops
    "bone" being read as a noun; single-word tokens fall through to themselves.
    """
    return {token: token.replace(" ", "-") for token in tokens if " " in token}


#: ``{field: {token: spoken form}}`` -- how a value is said in a sentence when
#: that differs from how it reads in a dropdown. A subkind of an apposition-free
#: kind carries the category in its head noun here, so the category is said once
#: rather than twice.
_SPOKEN_SUBKIND: dict[str, str] = {
    # Starship
    "scout ship": "scout starship",
    "heavy freighter": "heavy cargo starship",
    "warship": "battle starship",
    "bioship": "grown organic starship",
    "salvage hauler": "salvage starship",
    "colony ship": "colony starship",
    "courier": "courier starship",
    "dreadnought": "dreadnought-class starship",
    "strike carrier": "carrier starship",
    "survey vessel": "survey starship",
    "ore hauler": "ore-hauling starship",
    "troop transport": "troop-carrier starship",
    # "passenger" reads as a present-day commercial airliner, especially
    # paired with a tube-and-windows hull -- a starliner wreck in a desert
    # rendered as a crashed jet fuselage.
    "starliner": "interstellar liner starship",
    "interceptor": "interceptor starfighter",
    "generation ship": "generation starship",
    "hospital ship": "medical starship",
    "smuggler runner": "smuggling starship",
    "supply ship": "supply starship",
    # Space station
    "ring station": "ring-shaped space station",
    "torus habitat": "torus habitat station",
    "orbital shipyard": "orbital shipyard station",
    "mining platform": "mining platform station",
    "listening post": "listening-post space station",
    "trade hub": "trade-hub space station",
    "defence platform": "defence platform station",
    "space elevator anchor": "space elevator anchor station",
    "research outpost": "research space station",
    "refuelling depot": "refuelling depot station",
    "prison station": "prison space station",
    "void monastery": "void monastery station",
    "terraforming tower": "terraforming space station",
    "arcology tower": "arcology space station",
    "drydock cradle": "drydock space station",
    "relay array": "relay-array space station",
    "stellar collector array": "star-girdling collector megastructure",
    "hollowed moon fortress": "moon hollowed out into a fortress",
    # Wreck
    "crashed hull": "crashed starship hull",
    "burnt-out star cruiser": "burnt-out star cruiser wreck",
    "drifting hulk": "drifting starship hulk",
    "stripped void freighter": "stripped cargo starship wreck",
    "ghost starliner": "ghost liner-starship wreck",
    "collapsed station spar": "collapsed space-station spar",
    "shattered interceptor": "shattered starfighter wreck",
    "abandoned mining rig": "abandoned asteroid-mining rig",
    "half-salvaged star carrier": "half-salvaged star carrier wreck",
    "buried lander": "buried planetary lander",
    "torn-open habitat module": "torn-open space habitat module",
    "gutted engine section": "gutted starship engine section",
    "sunken submersible": "sunken submersible wreck",
    "fossilised bioship": "fossilised bioship wreck",
    # Surface vehicle
    "rover": "planetary rover",
    "hovercraft": "hover transport",
    "crawler": "tracked planetary crawler",
    "skimmer": "hover skimmer",
    "ground transport": "armoured ground transport",
    "walker": "legged walker vehicle",
    "submersible": "deep-water submersible",
    "bathyscaphe": "deep-sea bathyscaphe",
    "seabed crawler": "legged seabed crawler",
    "high-altitude glider": "high-altitude gravlift flyer",
    "tracked hauler": "tracked cargo hauler",
    "landing shuttlecraft": "stubby landing craft",
    "drop pod": "orbital drop pod",
    "sand crawler": "armoured sand crawler",
    "ice cutter": "ice-cutting crawler",
    "hover bike": "scout hover bike",
    # Spacefarer
    "pilot": "starship pilot",
    "engineer": "starship engineer",
    "captain": "starship captain",
    "marine": "space marine",
    "scientist": "research scientist",
    "medic": "starship medic",
    "smuggler": "space smuggler",
    "colonist": "off-world colonist",
    "navigator": "starship navigator",
    "salvager": "space salvager",
    # "diplomat" alone drew a second figure to shake hands with.
    "diplomat": "lone interstellar diplomat",
    "mercenary": "space mercenary",
    "raider": "space raider",
    "xenobiologist": "xeno-biologist",
    "crew technician": "starship crew technician",
    "prospector": "asteroid prospector",
    "void order priest": "void-order priest",
    "cyborg operative": "cyborg operative",
    # D15: humanoid alien people. The word "alien" is in the spoken form, so a
    # model draws the face and the frame, not a human in a suit.
    "amphibian admiral": "bulbous-eyed amphibian alien admiral",
    "mandibled envoy": "mandibled alien envoy",
    "reptilian bounty hunter": "scaled reptilian alien bounty hunter",
    "grey-skinned archivist": "tall grey-skinned alien archivist",
    "tusked mercenary": "tusked alien mercenary",
    "tendril-faced navigator": "tendril-faced alien navigator",
    "crested pilot": "crest-headed alien pilot",
    "four-armed quartermaster": "four-armed alien quartermaster",
    "horned warlord": "horned alien warlord",
    "translucent medic": "translucent-skinned alien medic",
    # Robot or mech
    "labour droid": "labour robot",
    "combat mech": "combat mech",
    "repair drone": "repair drone",
    "survey drone": "survey drone",
    "android": "android unit",
    "exosuit walker": "exosuit walker mech",
    "mining loader": "ore-cutting mech",
    "cargo hauler unit": "cargo-hauling robot",
    "security automaton": "security robot",
    "medical automaton": "medical robot",
    "swarm drone": "swarm drone",
    "sentry unit": "sentry robot",
    "terraforming walker": "terraforming walker mech",
    "courier drone": "courier drone",
    # Alien artifact -- the apposition that said "alien" is gone, so the word
    # joins the head noun.
    "monolith": "alien monolith",
    "obelisk": "alien obelisk",
    "beacon": "alien beacon",
    "data core": "alien data core",
    "containment vault": "alien containment vault",
    "alien engine": "alien engine",
    "relic sphere": "alien relic sphere",
    "gate ring": "alien gate ring",
    "sarcophagus pod": "alien sarcophagus pod",
    "resonant lattice spire": "alien resonant lattice spire",
    "drifting cargo pod": "alien drifting cargo pod",
    "sealed reliquary": "alien sealed reliquary",
    "power cell array": "alien power cell array",
    "navigation marker pylon": "alien navigation marker pylon",
    # Celestial body
    "rocky planet": "rocky planet",
    "gas giant": "gas giant",
    "ice moon": "ice moon",
    "ringed world": "ringed world",
    "asteroid": "asteroid",
    "comet": "comet",
    "dwarf planet": "dwarf planet",
    "star": "star",
    "neutron star": "neutron star",
    "black hole": "black hole",
    "nebula cloud": "nebula",
    "rogue planet": "rogue planet",
    "volcanic moon": "volcanic moon",
    "ocean world": "ocean world",
    "binary star pair": "binary star pair",
    "ring system": "ring system",
    # The widened subkinds, where a sentence says them differently.
    "corvette": "corvette starship",
    "survey cutter": "survey starship",
    "prison transport": "prison-transport starship",
    "ice giant": "ice giant",
    "lava world": "lava world",
    "carbon planet": "carbon planet",
    "refinery platform": "refinery platform station",
    "observation station": "observation space station",
    "salvage yard": "orbital salvage yard station",
    "quartermaster": "starship quartermaster",
    "archaeologist": "xeno-archaeologist",
    "cartographer": "starship cartographer",
    "welding drone": "welding drone",
    "siege mech": "siege mech",
    "scout walker": "scout walker mech",
    "memory shard": "alien memory shard",
    "gravity anchor": "alien gravity anchor",
    "sealed gateway": "alien sealed gateway",
    "amphibious crawler": "amphibious crawler",
    "cargo sled": "cargo hover-hauler",
    "survey glider": "survey gravlift flyer",
    "hover skiff": "open-decked hover skiff riding on jets of air",
    "maglev train": "streamlined maglev train",
    "shattered planet": "shattered planet",
    "racing pod": "hover racing pod",
    "bartender robot": "bartender robot",
    "hound unit": "robot hound",
    "serpent unit": "robot serpent",
    "scarab unit": "robot scarab",
    "void combat mech": "humanoid war robot",
    "hull-crawler robot": "hull-crawling robot clamped to the side of a huge starship",
    "salvage construction mech": "zero-gravity construction mech",
    "beached hulk": "beached starship hulk",
    "buried frigate": "half-buried battle starship wreck",
    "seed-vault conservatory": "seed-vault conservatory station",
    "celestial astrolabe": "alien celestial astrolabe",
    "prismatic crystal pylon": "alien prismatic crystal pylon",
    "ice-boring rig": "tracked ice-boring rig",
}

_SPOKEN_ENVIRONMENT: dict[str, str] = {
    # An interior says whose interior it is, or it is drawn as a room on Earth.
    "crew commons": "starship crew commons deck",
    "crew quarters": "cramped bunk room aboard a starship",
    "brig": "starship brig cell block",
    "chapel": "void chapel aboard a space station",
    "armoury": "starship weapons armoury",
    "cargo hold": "starship cargo hold",
    "medical bay": "starship medical bay",
    "data vault": "orbital station data vault",
    "reactor hall": "fusion reactor hall of a space station",
    "maintenance crawlway": "starship maintenance crawlway",
    "hydroponics bay": "space station hydroponics bay",
    # A surface says which world it is on, with something no Earth sky holds.
    "orange sand dune sea": "orange dune sea beneath a banded gas giant",
    # Round XV: a bare or "cratered" moon is drawn as Earth's own. Each moon
    # carries a colour or a ring, and the tidal flat got a gas giant instead of
    # a second pair of Earth moons over an Earth beach.
    "black sand tidal flat": "black sand tidal flat beneath a vast banded gas giant",
    "barren alien wilderness": "barren alien wilderness beneath a rust-red moon",
    "cracked salt flat": "cracked salt flat of an alien world",
    "basalt mesa badlands": "basalt mesa badlands beneath two pale-green moons",
    "glass plain": "fused glass plain of a scorched world",
    "geyser field": "geyser field of an ice moon",
    "crater basin": "flooded crater basin of an alien moon",
    "obsidian canyon": "obsidian canyon of a volcanic world",
    "frozen sea ice": "frozen sea ice of a methane world",
    "domed colony concourse":
        "pressurised colony concourse under a lattice dome",
    "frontier spaceport landing pad":
        "frontier spaceport landing pad beneath a banded ochre moon and a thin pale-blue crescent moon",
    "temperate belt of a tidally locked world":
        "temperate belt of a tidally locked world with a vast red sun fixed low on the horizon",
    "megacity thoroughfare": "crowded lower thoroughfare between the towers of an alien megacity",
    "megacity tower rooftop": "windswept rooftop high above an alien megacity of tapering towers",
    "crowded alien bazaar": "crowded open-air bazaar in an alien port city",
    "prison colony yard": "walled yard of an off-world prison colony",
    "giant frond thicket": "steaming thicket of giant fronds on a humid alien world",
    "ruined alien temple complex": "ruined temple complex of a long-dead alien people",
    "starship breaking yard": "open-air starship breaking yard on a dead world",
    "dockside spacer cantina": "crowded cantina on a frontier space station",
    "field of fallen war mechs": "field of fallen war mechs rusting on an alien plain",
    "megacity back alley": "narrow rain-soaked back alley deep in an alien megacity",
    "cloning vat chamber": "cloning chamber aboard a research station lined with tall glass vats of luminous fluid",
    "undersea habitat gallery": "undersea habitat gallery with curved glass walls looking out on a dark alien ocean",
    "hydroponic kelp-tank gallery": "space station corridor lined with tall glass tanks of green kelp",
    "orbital elevator counterweight shaft": "deep vertical lift shaft inside an orbital elevator, ringed with steel maintenance walkways",
    "sinkhole cenote of a karst world": "flooded karst sinkhole beneath a pale banded gas giant",
    "geothermal silica terraces": "stepped white mineral terraces of steaming turquoise pools beneath a distant ochre moon",
}

#: A sealed garment says so in its spoken form, because a model draws "vac suit"
#: as an open suit with a bare face. The helmet is the render claim; it is not a
#: separate widget, and nothing carries it as a gadget.
_SPOKEN_MATERIAL: dict[str, str] = {
    "canvas-weave vac suit": "canvas-weave vac suit with a sealed domed helmet",
    "armour-composite hardsuit":
        "armour-composite hardsuit with a sealed full-face helmet",
    "ceramic hardsuit": "ceramic hardsuit with a mirrored full-face helmet",
    "much-repaired vac suit": "much-repaired vac suit with a scuffed domed helmet",
    "thermal-lined pressure suit":
        "thermal-lined pressure suit with a sealed faceplate helmet",
    "impact-gel armour suit": "impact-gel armour suit with a closed combat helmet",
    "polymer soft-suit": "polymer soft-suit with a clear bubble helmet",
}

SPOKEN: dict[str, dict[str, str]] = {
    "subkind": _SPOKEN_SUBKIND,
    "material": _SPOKEN_MATERIAL,
    "primary_color": _hyphenated(PRIMARY_COLOR_POOL),
    "accent_color": _hyphenated(ACCENT_COLOR_POOL),
    "emitter_color": _hyphenated(sorted({
        value for pool in EMITTER_COLOR_POOLS.values() for value in pool
    })),
}


#: Words a model will draw as the Earth object rather than as the subject.
#: Genre-blind: a fantasy pack lists modern ones.
SPOKEN[ENVIRONMENT_FIELD] = _SPOKEN_ENVIRONMENT
# "a wrecked vehicle" was drawn as an army jeep.
SPOKEN[SITUATION_FIELD] = {
    "shouldering aside a wrecked vehicle": "shouldering aside a wrecked armoured crawler",
    # Half its hunters are hoofed or clawless.
    "leaping onto a cargo container with its claws spread": "leaping high onto a cargo container",
    # The kill was left out of the picture.
    "mantling its wings over a fresh kill": "crouching over the torn carcass of a horned beast",
    # A mimic holding still was idle and never drawn; its stillness is an ambush.
    "holding perfectly still among the debris": "lying in ambush among the debris",
    # A dive near the ground was drawn as a crash into it.
    "folding both wings and plunging through a bank of cloud":
        "folding both wings and plunging down out of a bank of cloud high overhead",
    "diving on prey with its wings folded": "diving out of the sky at prey below with its wings folded",
}
# "swell" drew the surface waves of a sea inside the deep water.
SPOKEN["aspect"] = {"stirred by a slow swell": "clouded with stirred-up silt"}
SPOKEN["kind"] = {"robot or mech": "machine"}
# The word "ring" reached the ring motif's ceiling from places that are not
# about a ring; a place that is one (a ring system, a shepherd gap) keeps it.
SPOKEN[ENVIRONMENT_FIELD].update({
    "station docking ring interior": "space station docking concourse",
    "ring station docking approach": "space station docking approach",
    "rotating habitat ring with curving ground": "rotating space habitat with the ground curving up overhead",
})
SPOKEN[CONTEXT_FIELD] = {"half-built orbital ring segment": "half-built orbital station framework"}


FOREIGN_NOUNS: tuple[str, ...] = (
    "whale", "manta", "catamaran", "hammerhead", "cathedral", "mushroom",
    "ziggurat", "spider", "tree", "harp", "buoy", "barge", "tug", "potato",
    "tanker", "convoy", "shuttle", "trailer", "truck", "car", "boat",
    "aircraft", "jet", "bone", "blood", "craft",
    # A model draws each of these as the Earth thing rather than as the subject.
    "balloon", "graveyard", "cemetery", "monitor", "crate", "catwalk",
    "ship", "freighter", "frigate", "lamp", "lantern", "derrick", "crane",
    "galley", "sled", "overall", "vest", "jacket", "baton", "tribal",
    "hitch", "cube", "satellite",
    "warehouse", "plane", "helicopter", "sailboat", "lighthouse", "windmill",
    # An Earth place is drawn as the Earth place; the alien qualifier has to be
    # in the head noun, not only in front of it.
    "desert", "beach", "lake", "marsh", "tundra", "jungle", "forest", "swamp",
    # A shape a model draws as the Earth craft: a fuselage is an aircraft's body,
    # a starliner and an airliner are passenger aircraft, a roundel is a national
    # marking.
    "fuselage", "starliner", "airliner", "roundel",
    # A container, a tether or a bone is drawn as the Earth object however the
    # subject is qualified: a chain is a chain, a bladder is a balloon.
    "egg", "bladder", "drum", "barrel", "canister", "bucket", "pail",
    "chain", "rope", "net", "web", "skeleton", "fish", "shoal", "tether",
    "chain", "rope", "net", "web", "skeleton", "fish", "shoal", "tether",
)
# Round XII: a colour that is also an object, and the last Earth room and animal words.
FOREIGN_NOUNS = FOREIGN_NOUNS + (
    "rose", "brick", "moss", "mustard", "plum", "pearl", "jade", "ivory", "chalk",
    "seafoam", "salmon", "coral", "mint", "mites", "street", "mess", "headlamp",
)
FOREIGN_NOUN_FIELDS: tuple[str, ...] = (
    "kind", "subkind", "scale", "condition", "form", "material", "primary_color",
    "accent_color", "markings", "surface_detail", "appendages", "emitters",
    "armament", "sensors", "aperture", "extras", "situation", "relation",
    "relation_position", "context", "environment",
)
FOREIGN_NOUN_ALLOWLIST: frozenset[str] = frozenset({
    # Render-tested: drawn as an open hull on lift jets, where "skiff" drew a fishing boat.
    "hover skiff",
    # An astrophysical jet, not an aircraft.
    "plasma jet",
    "radiant polar jet",
    "jet knotting",
    # A tether that is part of a named structure, and a body plan whose head noun
    # is the human frame.
    "orbital elevator tether",
    "barrel-chested frame",
    "radiant polar jet",
    "jet knotting",
    "tentacled bell-body",
    "inverted funnel body",
    "curled armour-plated body",
    "spoke-and-hub wheel",
    "six-wheeled rover chassis",
    "plated bone",
    "bone club tail",
    "hollow-boned winged frame",
    "landing shuttlecraft",
    "sample trailer",
    "flinging a jet from its poles",
    "radiant polar jet",
})


SITUATION_TIERS.update({
    "anchoring itself against a dust storm": "activity",
    "tumbling into a debris cloud after a glancing collision": "event",
    "being struck by a lightning discharge": "event",
    "being struck by a tumbling fragment of hull": "event",
    "bracing against the kick of a rivet driver": "activity",
    "breaking up as it falls through the cloud tops": "event",
    "chasing a spinning fragment through the debris": "activity",
    "clinging to a spinning hull plate": "event",
    "clinging to the outside of a tumbling escape pod": "event",
    "crawling across a cracked plain": "activity",
    "deploying a spread of smaller sensor drones": "activity",
    "diving through a break in the cloud tops": "event",
    "dodging a tumbling hull fragment": "event",
    "drifting beside a shattered viewport": "idle",
    "driving a survey stake into the ground": "activity",
    "fighting a crosswind above the cloud tops": "event",
    "firing a short thruster burst to hold position": "idle",
    "firing suit thrusters to halt a slow spin": "event",
    "grabbing a spinning toolkit before it drifts away": "activity",
    "cutting a boarding grapple loose in open vacuum": "event",
    "scanning a fresh borehole over broken ground": "activity",
    "carrying an unconscious crewmate in a sealed suit": "event",
    "idling beside a cargo stack": "idle",
    "latching onto a hull with magnetic grapples": "activity",
    "losing altitude in a downdraft": "event",
    "lowering its ramp onto a deck": "activity",
    "parking between two cargo containers": "idle",
    "sealing a hull breach from the outside": "activity",
    "planting a magnetic beacon on a drifting asteroid": "activity",
    "dropping through the cloud tops in two pieces": "event",
    "punching through a curtain of rain": "event",
    "pushing off from a hull toward a drifting cargo pod": "activity",
    "racing a lightning front across the cloud tops": "event",
    "catching a drifting survey drone in both arms": "activity",
    "letting a damaged survey drone tumble away into the dark": "activity",
    "resting on a maintenance cradle": "idle",
    "manoeuvring through a debris field on suit thrusters": "event",
    "riding a thermal column above the cloud tops": "idle",
    "rolling to a stop in a hangar bay": "activity",
    "scanning a drifting wreck with a fan of sensor beams": "activity",
    "sealing a cracked viewport with a foam spray": "activity",
    "settling onto a landing pad on its thrusters": "activity",
    "shaking in the turbulence above a storm": "activity",
    "shedding burning plates as it falls": "event",
    "sheltering in the lee of a cloud bank": "idle",
    "shepherding a drifting survey drone back to its bay": "activity",
    "shielding a cracked visor from a spray of debris": "event",
    "shielding a stranded spacewalker from a spray of debris": "event",
    "signalling a distant rescue lander with a flare": "activity",
    "skimming the top of a storm band": "activity",
    "tumbling end over end after a snapped safety line": "event",
    "spinning down through a lightning front": "event",
    "spinning up a cutting beam against a derelict hull": "activity",
    "sweeping a helmet beam across a derelict hull": "activity",
    "sweeping a sensor beam across a field of debris": "activity",
    "sweeping a sensor beam through a storm band": "activity",
    "guiding a cargo pod in a tractor beam": "activity",
    "trailing smoke as it drops through a storm band": "event",
    "tumbling away from a hull after a suit-thruster failure": "event",
    "tumbling end over end through the clouds": "event",
    "tumbling end over end with a thruster pack jammed open": "event",
    "waiting on a launch platform": "idle",
    "watching a starship burn past at close range": "activity",
    "weaving through towering cloud columns at speed": "event",
    "welding a plate over a hull breach": "activity",
    "wrenching loose from a magnetic clamp": "event",
})
TAGS[SITUATION_FIELD].update({
    "tumbling into a debris cloud after a glancing collision": "conflict_only",
    "being struck by a lightning discharge": "conflict_only",
    "being struck by a tumbling fragment of hull": "conflict_only",
    "breaking up as it falls through the cloud tops": "conflict_only",
    "clinging to a spinning hull plate": "conflict_only",
    "clinging to the outside of a tumbling escape pod": "conflict_only",
    "dodging a tumbling hull fragment": "conflict_only",
    "firing suit thrusters to halt a slow spin": "conflict_only",
    "cutting a boarding grapple loose in open vacuum": "conflict_only",
    "carrying an unconscious crewmate in a sealed suit": "conflict_only",
    "losing altitude in a downdraft": "conflict_only",
    "dropping through the cloud tops in two pieces": "conflict_only",
    "catching a drifting survey drone in both arms": "peaceful_only",
    "shedding burning plates as it falls": "conflict_only",
    "shepherding a drifting survey drone back to its bay": "peaceful_only",
    "shielding a cracked visor from a spray of debris": "conflict_only",
    "shielding a stranded spacewalker from a spray of debris": "conflict_only",
    "tumbling end over end after a snapped safety line": "conflict_only",
    "spinning down through a lightning front": "conflict_only",
    "guiding a cargo pod in a tractor beam": "peaceful_only",
    "tumbling away from a hull after a suit-thruster failure": "conflict_only",
    "tumbling end over end with a thruster pack jammed open": "conflict_only",
})
VALUE_NEEDS["situation"].update({
    "anchoring itself against a dust storm": frozenset({"ground"}),
    "tumbling into a debris cloud after a glancing collision": frozenset({"open-space"}),
    "being struck by a lightning discharge": frozenset({"sky"}),
    "being struck by a tumbling fragment of hull": frozenset({"open-space"}),
    "bracing against the kick of a rivet driver": frozenset({"open-space"}),
    "breaking up as it falls through the cloud tops": frozenset({"gravity", "sky", "cloud-deck"}),
    "chasing a spinning fragment through the debris": frozenset({"open-space"}),
    "clinging to a spinning hull plate": frozenset({"open-space"}),
    "clinging to the outside of a tumbling escape pod": frozenset({"open-space"}),
    "crawling across a cracked plain": frozenset({"ground"}),
    "deploying a spread of smaller sensor drones": frozenset({"open-space"}),
    "diving through a break in the cloud tops": frozenset({"sky", "cloud-deck"}),
    "dodging a tumbling hull fragment": frozenset({"open-space"}),
    "drifting beside a shattered viewport": frozenset({"open-space"}),
    "driving a survey stake into the ground": frozenset({"ground"}),
    "fighting a crosswind above the cloud tops": frozenset({"sky", "cloud-deck"}),
    "firing a short thruster burst to hold position": frozenset({"open-space"}),
    "firing suit thrusters to halt a slow spin": frozenset({"open-space"}),
    "grabbing a spinning toolkit before it drifts away": frozenset({"open-space"}),
    "cutting a boarding grapple loose in open vacuum": frozenset({"open-space"}),
    "scanning a fresh borehole over broken ground": frozenset({"ground"}),
    "carrying an unconscious crewmate in a sealed suit": frozenset({"open-space"}),
    "idling beside a cargo stack": frozenset({"floor"}),
    "latching onto a hull with magnetic grapples": frozenset({"open-space"}),
    "losing altitude in a downdraft": frozenset({"sky", "cloud-deck"}),
    # An open ramp under water is an open door at the bottom of a trench.
    "lowering its ramp onto a deck": frozenset({"floor", "air"}),
    "parking between two cargo containers": frozenset({"floor"}),
    "sealing a hull breach from the outside": frozenset({"open-space", "structure"}),
    "planting a magnetic beacon on a drifting asteroid": frozenset({"open-space"}),
    "dropping through the cloud tops in two pieces": frozenset({"gravity", "sky", "cloud-deck"}),
    "punching through a curtain of rain": frozenset({"sky"}),
    "pushing off from a hull toward a drifting cargo pod": frozenset({"open-space", "structure"}),
    "racing a lightning front across the cloud tops": frozenset({"sky", "cloud-deck"}),
    "catching a drifting survey drone in both arms": frozenset({"open-space"}),
    "letting a damaged survey drone tumble away into the dark": frozenset({"open-space"}),
    "resting on a maintenance cradle": frozenset({"floor"}),
    "manoeuvring through a debris field on suit thrusters": frozenset({"open-space"}),
    "riding a thermal column above the cloud tops": frozenset({"sky", "cloud-deck"}),
    "rolling to a stop in a hangar bay": frozenset({"floor", "gantry"}),
    "scanning a drifting wreck with a fan of sensor beams": frozenset({"open-space"}),
    "sealing a cracked viewport with a foam spray": frozenset({"open-space"}),
    "settling onto a landing pad on its thrusters": frozenset({"floor"}),
    "shaking in the turbulence above a storm": frozenset({"sky", "cloud-deck"}),
    "shedding burning plates as it falls": frozenset({"gravity", "sky", "cloud-deck"}),
    "sheltering in the lee of a cloud bank": frozenset({"sky", "cloud-deck"}),
    "shepherding a drifting survey drone back to its bay": frozenset({"open-space"}),
    "shielding a cracked visor from a spray of debris": frozenset({"open-space"}),
    "shielding a stranded spacewalker from a spray of debris": frozenset({"open-space"}),
    "signalling a distant rescue lander with a flare": frozenset({"open-space"}),
    "skimming the top of a storm band": frozenset({"sky", "cloud-deck"}),
    "tumbling end over end after a snapped safety line": frozenset({"open-space"}),
    "spinning down through a lightning front": frozenset({"gravity", "sky", "cloud-deck"}),
    "spinning up a cutting beam against a derelict hull": frozenset({"open-space"}),
    "sweeping a helmet beam across a derelict hull": frozenset({"open-space"}),
    "sweeping a sensor beam across a field of debris": frozenset({"open-space"}),
    "sweeping a sensor beam through a storm band": frozenset({"sky", "cloud-deck"}),
    "guiding a cargo pod in a tractor beam": frozenset({"open-space"}),
    "trailing smoke as it drops through a storm band": frozenset({"gravity", "sky", "cloud-deck"}),
    "tumbling away from a hull after a suit-thruster failure": frozenset({"open-space"}),
    "tumbling end over end through the clouds": frozenset({"gravity", "sky", "cloud-deck"}),
    "tumbling end over end with a thruster pack jammed open": frozenset({"open-space"}),
    "waiting on a launch platform": frozenset({"floor"}),
    "watching a starship burn past at close range": frozenset({"open-space"}),
    "weaving through towering cloud columns at speed": frozenset({"sky", "cloud-deck"}),
    "welding a plate over a hull breach": frozenset({"open-space", "structure"}),
    "wrenching loose from a magnetic clamp": frozenset({"open-space"}),
})
VALUE_STANCES[SITUATION_FIELD].update({
    "tumbling into a debris cloud after a glancing collision": frozenset({"floats"}),
    "being struck by a tumbling fragment of hull": frozenset({"floats"}),
    "bracing against the kick of a rivet driver": frozenset({"floats"}),
    "breaking up as it falls through the cloud tops": frozenset({"falls"}),
    "chasing a spinning fragment through the debris": frozenset({"floats"}),
    "clinging to a spinning hull plate": frozenset({"floats"}),
    "clinging to the outside of a tumbling escape pod": frozenset({"floats"}),
    "deploying a spread of smaller sensor drones": frozenset({"floats"}),
    "diving through a break in the cloud tops": frozenset({"flies", "hovers"}),
    "dodging a tumbling hull fragment": frozenset({"floats"}),
    "drifting beside a shattered viewport": frozenset({"floats"}),
    "fighting a crosswind above the cloud tops": frozenset({"flies", "hovers"}),
    "firing a short thruster burst to hold position": frozenset({"floats"}),
    "firing suit thrusters to halt a slow spin": frozenset({"floats"}),
    "grabbing a spinning toolkit before it drifts away": frozenset({"floats"}),
    "cutting a boarding grapple loose in open vacuum": frozenset({"floats"}),
    "carrying an unconscious crewmate in a sealed suit": frozenset({"floats"}),
    "latching onto a hull with magnetic grapples": frozenset({"floats"}),
    "sealing a hull breach from the outside": frozenset({"floats"}),
    "planting a magnetic beacon on a drifting asteroid": frozenset({"floats"}),
    "dropping through the cloud tops in two pieces": frozenset({"falls"}),
    "punching through a curtain of rain": frozenset({"flies", "hovers"}),
    "pushing off from a hull toward a drifting cargo pod": frozenset({"floats"}),
    "racing a lightning front across the cloud tops": frozenset({"flies", "hovers"}),
    "catching a drifting survey drone in both arms": frozenset({"floats"}),
    "letting a damaged survey drone tumble away into the dark": frozenset({"floats"}),
    "manoeuvring through a debris field on suit thrusters": frozenset({"floats"}),
    "scanning a drifting wreck with a fan of sensor beams": frozenset({"floats"}),
    "sealing a cracked viewport with a foam spray": frozenset({"floats"}),
    "shaking in the turbulence above a storm": frozenset({"flies", "hovers"}),
    "shedding burning plates as it falls": frozenset({"falls"}),
    "shepherding a drifting survey drone back to its bay": frozenset({"floats"}),
    "shielding a cracked visor from a spray of debris": frozenset({"floats"}),
    "shielding a stranded spacewalker from a spray of debris": frozenset({"floats"}),
    "signalling a distant rescue lander with a flare": frozenset({"floats"}),
    "skimming the top of a storm band": frozenset({"flies", "hovers"}),
    "tumbling end over end after a snapped safety line": frozenset({"floats"}),
    "spinning down through a lightning front": frozenset({"falls"}),
    "spinning up a cutting beam against a derelict hull": frozenset({"floats"}),
    "sweeping a helmet beam across a derelict hull": frozenset({"floats"}),
    "sweeping a sensor beam across a field of debris": frozenset({"floats"}),
    "guiding a cargo pod in a tractor beam": frozenset({"floats"}),
    "trailing smoke as it drops through a storm band": frozenset({"falls"}),
    "tumbling away from a hull after a suit-thruster failure": frozenset({"floats"}),
    "tumbling end over end through the clouds": frozenset({"falls"}),
    "tumbling end over end with a thruster pack jammed open": frozenset({"floats"}),
    "watching a starship burn past at close range": frozenset({"floats"}),
    "weaving through towering cloud columns at speed": frozenset({"flies", "hovers"}),
    "welding a plate over a hull breach": frozenset({"floats"}),
    "wrenching loose from a magnetic clamp": frozenset({"floats"}),
})
VALUE_NEEDS[CONTEXT_FIELD].update({
    "lightning front below": frozenset({"sky", "cloud-deck"}),
    "terraforming processor tower on the horizon": frozenset({"ground", "structure"}),
    "bay door standing open on the dark": frozenset({"floor", "structure"}),
    "ladder rising into the dark": frozenset({"floor", "structure"}),
})


SITUATION_TIERS.update({
    "swelling to twice its size": "event",
    "thrashing violently in place": "event",
    "surging over a barricade in one wave": "event",
})
VALUE_NEEDS["situation"].update({
    "swelling to twice its size": frozenset(),
    "thrashing violently in place": frozenset(),
    "surging over a barricade in one wave": frozenset(),
})
VALUE_NEEDS["appendages"] = {
    "peeled hull-skin strip": frozenset({"gravity"}),
    "drifting debris cluster": frozenset({"open-space"}),
}
SITUATION_TIERS.update({
    "passing a vent chimney": "activity",
    "running a sonar sweep along the trench floor": "activity",
    "fighting a flooding compartment": "event",
    "collecting samples from a mineral chimney": "activity",
    "drifting end over end through the void": "activity",
    "trailing a slow cloud of hull fragments": "activity",
})
VALUE_NEEDS["situation"].update({
    "passing a vent chimney": frozenset({"submerged"}),
    "running a sonar sweep along the trench floor": frozenset({"submerged"}),
    "fighting a flooding compartment": frozenset({"structure"}),
    "collecting samples from a mineral chimney": frozenset({"submerged"}),
    "drifting end over end through the void": frozenset({"open-space"}),
    "trailing a slow cloud of hull fragments": frozenset({"open-space"}),
})


SITUATION_TIERS.update({
    "punching through the top of a storm band": "activity",
})
VALUE_NEEDS["situation"].update({
    "flinching from a burst of steam from a split pipe": frozenset({"gravity", "structure"}),
    "dropping a line of cargo pods off its rear ramp": frozenset({"ground"}),
    "crossing a star field in silhouette": frozenset({"open-space"}),
    "punching through the top of a storm band": frozenset({"sky", "cloud-deck"}),
})


VALUE_NEEDS["situation"].update({
})


# ---------------------------------------------------------------------------
# Stance and body vocabularies -- read only by tests/validate_data.py
# ---------------------------------------------------------------------------

#: ``{stance: (keyword, ...)}`` -- words that say how a body moves. A situation naming
#: one must declare that stance, or it is drawn by a form that cannot move that way.
STANCE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "rolls": ("wheel", "wheels", "hub", "axle", "tread", "treads", "track", "tracks", "ruts"),
    "walks": ("hip", "knee", "leg", "legs", "stride", "striding", "stamping", "stumbling"),
    "flies": ("banking", "thermals", "wingtip", "glide", "gliding", "stalling", "soaring"),
    "swims": ("swimming", "surfacing", "ballast"),
    "hovers": ("hovering", "skimming", "lift fan", "lift fans", "hover skirt"),
    "floats": ("thruster pack", "drifts away", "tumbling away"),
    "falls": ("as it falls", "falls through", "drops through", "plunging toward"),
}

#: ``{type, type group or kind: features}`` -- what a body has.
BODY_FEATURES: dict[str, frozenset[str]] = {
    "starship": frozenset({"wings", "arms", "jets"}),
    "space station": frozenset({"wings", "arms", "jets"}),
    "wreck": frozenset(),
    "alien artifact": frozenset({"crust"}),
    "spacefarer": frozenset({"arms", "hands", "head", "jets"}),
    "alien people": frozenset({"arms", "hands", "head", "jets"}),
    "robot or mech": frozenset(),
    "humanoid unit": frozenset({"arms", "hands", "head", "legs"}),
    "small drone": frozenset({"jets"}),
    "beast machine": frozenset({"head", "tail"}),
    "void frame": frozenset({"arms", "hands", "jets"}),
    "rail craft": frozenset(),
    "heavy chassis": frozenset({"legs", "tracks"}),
    "static unit": frozenset({"tracks"}),
    "surface vehicle": frozenset({"arms"}),
    "wheeled/tracked": frozenset({"arms", "tracks"}),
    "hovering": frozenset({"jets"}),
    "flying": frozenset({"wings", "jets"}),
    "lander": frozenset({"jets"}),
    "underwater": frozenset(),
    "celestial body": frozenset({"jets"}),
    "solid world": frozenset({"crust", "poles"}),
    "gas world": frozenset({"poles", "cloud-bands", "tail"}),
    "small body": frozenset({"crust", "tail"}),
    "star body": frozenset({"poles", "corona", "jets"}),
    "binary system": frozenset({"corona", "jets"}),
    "singularity": frozenset({"poles", "accretion", "jets"}),
    "diffuse cloud": frozenset(),
    "disc system": frozenset({"rings"}),
    "alien creature": frozenset({"jaws", "head", "legs", "limbs"}),
    "tentacular": frozenset({"jaws", "head", "arms", "limbs"}),
    "segmented": frozenset({"jaws", "head", "spines", "legs", "limbs"}),
    "vermiform": frozenset({"jaws", "head", "coils"}),
    "winged": frozenset({"jaws", "head", "wings", "tail"}),
    "aquatic": frozenset({"jaws", "head", "gills", "tail"}),
    "amorphous": frozenset(),
    "sessile growth": frozenset({"spores"}),
    "quadrupedal": frozenset({"jaws", "head", "spines", "tail", "legs", "limbs"}),
    "upright hunter": frozenset({"jaws", "head", "arms", "tail", "legs", "limbs"}),
    "diffuse being": frozenset(),
    "void dweller": frozenset(),
    "radial form": frozenset({"jaws", "spines"}),
    "stone feeder": frozenset({"jaws", "spines", "legs", "limbs"}),
    "caste swarm": frozenset({"jaws", "head", "legs", "limbs"}),
    "mimic body": frozenset(),
    "filter swarm": frozenset({"gills"}),
    "symbiotic body": frozenset({"spores"}),
    "brooding colony": frozenset({"spores", "spines"}),
}

#: Phrases that name the subject's own part. A word that more often names the place or
#: another object ("canyon", "hull") is deliberately absent.
BODY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "arms": ("tool arm", "severed arm", "sampling arm", "drill arm", "its shoulders", "its fist",
             "docking arm", "assembly arms"),
    "hands": ("open hands", "by the wrist"),
    "head": ("its head", "its snout"),
    "jaws": ("its jaws", "snapping at", "caustic bile"),
    "spines": ("spines", "quills"),
    "gills": ("gill", "gills"),
    "spores": ("spores", "spore"),
    "wings": ("wing", "wings", "wingtip"),
    "coils": ("coiling", "defensive coil"),
    "tail": ("tail",),
    "crust": ("crust", "continent", "fracture", "geysers"),
    "poles": ("pole", "poles", "polar"),
    "cloud-bands": ("cloud bands", "cloud belts", "storm oval", "aurora", "auroras"),
    "corona": ("corona", "coronal", "prominence", "sunspots"),
    "accretion": ("accretion", "event horizon"),
    "rings": ("rings", "ringlet", "ring ice", "ring particles", "ring bands"),
    "limbs": ("limb", "limbs"),
}
BODY_LINT_FIELDS: tuple[str, ...] = ("situation",)

#: ``{feature: (keyword, ...)}`` -- the words that name a body structure in a *part*.
#: Separate from ``BODY_KEYWORDS`` because a situation that names a track ("throwing a
#: track at speed") is legal for a tracked body and excluded at runtime by the stance
#: check, while a *part* is bolted on with no such escape.
PART_KEYWORDS: dict[str, tuple[str, ...]] = {
    "tracks": ("track", "tracks", "tread", "treads", "axle", "wheel", "wheels"),
    "legs": ("leg", "legs", "strut", "struts", "stilt", "stilts"),
    "jets": ("thruster", "thrusters", "nozzle", "nozzles", "exhaust", "nacelle",
             "jet", "jets", "drive plume"),
}
PART_LINT_FIELDS: tuple[str, ...] = (
    "appendages", "armament", "extras", "emitters", "sensors", "aperture",
)



VALUE_STANCES[SITUATION_FIELD].update({
    "breaking up as it falls": frozenset({"falls"}),
    "bursting a hub against an obstacle": frozenset({"rolls"}),
    "circling a landing site": frozenset({"flies", "hovers"}),
    "flipping onto its back on a hard turn": frozenset({"hovers", "rolls", "walks"}),
    "following a set of wheel ruts": frozenset({"rolls"}),
    "passing a vent chimney": frozenset(),
    "hovering above a fallen plinth": frozenset({"hovers"}),
    "hovering just above a plinth": frozenset({"hovers"}),
    "losing a wheel at full throttle": frozenset({"rolls"}),
    "racing a storm front toward shelter": frozenset({"hovers", "rolls", "walks"}),
    "ramming a barricade at full speed": frozenset({"hovers", "rolls", "walks"}),
    "shearing a tread on a jagged edge": frozenset({"rolls"}),
    "snapping an axle on a hard landing": frozenset({"rolls"}),
    "spinning out at full throttle": frozenset({"hovers", "rolls", "walks"}),
    "spraying mud from its tracks": frozenset({"rolls"}),
    "crossing cracked ground": frozenset({"walks"}),
    "throwing a track at speed": frozenset({"rolls"}),
})


SITUATION_TIERS.update({
    "being crushed in a rockfall": "event",
    "being flung into a cloud bank by a gust": "event",
    "burning through re-entry in a sheath of plasma": "event",
    "digging itself out of a drift": "event",
    "drifting between vent chimneys": "activity",
    "extending a boarding ramp onto a deck": "activity",
    "gliding in to land beside a supply dome": "activity",
    "holding position beside a docking cradle": "idle",
    "holding station against a crosswind": "idle",
    "losing a lift-pod panel in a violent gust": "event",
    "losing buoyancy and settling into the silt": "event",
    "opening its cargo bay onto a loading pad": "activity",
    "pulling up hard out of a canyon dive": "event",
    "recovering a probe from the seabed": "activity",
    "riding a thermal updraft over a storm band": "idle",
    "rolling to a stop inside a hangar": "activity",
    "settling onto a landing platform": "activity",
    "stalling nose-up in a violent crosswind": "event",
    "surfacing through a sheet of ice": "event",
    "sweeping a sensor beam across the cloud tops": "activity",
    "tumbling out of control after a lightning strike": "event",
    "waiting on a launch platform": "idle",
})
TAGS[SITUATION_FIELD].update({
    "being crushed in a rockfall": "conflict_only",
    "being flung into a cloud bank by a gust": "conflict_only",
    "gliding in to land beside a supply dome": "peaceful_only",
    "losing a lift-pod panel in a violent gust": "conflict_only",
    "tumbling out of control after a lightning strike": "conflict_only",
})
VALUE_NEEDS["situation"].update({
    "being crushed in a rockfall": frozenset({"ground"}),
    "being flung into a cloud bank by a gust": frozenset({"sky", "cloud-deck"}),
    "burning through re-entry in a sheath of plasma": frozenset({"sky"}),
    "digging itself out of a drift": frozenset({"ground"}),
    "drifting between vent chimneys": frozenset({"submerged"}),
    "extending a boarding ramp onto a deck": frozenset({"floor"}),
    "gliding in to land beside a supply dome": frozenset({"sky"}),
    "holding position beside a docking cradle": frozenset({"floor"}),
    "holding station against a crosswind": frozenset({"sky"}),
    "losing a lift-pod panel in a violent gust": frozenset({"sky"}),
    "losing buoyancy and settling into the silt": frozenset({"submerged"}),
    "opening its cargo bay onto a loading pad": frozenset({"floor"}),
    "pulling up hard out of a canyon dive": frozenset({"sky"}),
    "recovering a probe from the seabed": frozenset({"submerged"}),
    "riding a thermal updraft over a storm band": frozenset({"sky", "cloud-deck"}),
    "rolling to a stop inside a hangar": frozenset({"floor", "gantry"}),
    "settling onto a landing platform": frozenset({"floor"}),
    "stalling nose-up in a violent crosswind": frozenset({"sky"}),
    "surfacing through a sheet of ice": frozenset({"submerged", "cold"}),
    "sweeping a sensor beam across the cloud tops": frozenset({"sky", "cloud-deck"}),
    "tumbling out of control after a lightning strike": frozenset({"sky"}),
    "waiting on a launch platform": frozenset({"floor"}),
})



SITUATION_TIERS.update({
    "ascending a maintenance shaft": "activity",
    "being gripped by a tentacled creature": "event",
    "breaking up in a violent gust": "event",
    "cracking its hull under crushing pressure": "event",
    "crash-landing on its belly in a spray of dust": "event",
    "docking at a charging cradle": "idle",
    "gliding in to land beside a supply dome": "activity",
    "losing a lift-pod panel in a violent gust": "event",
    "releasing a spread of survey probes over the plain": "activity",
    "rolling along a corridor on a maintenance run": "activity",
    "rolling along a trench floor": "activity",
    "shaking in the turbulence above a storm": "activity",
    "soaring above a canyon on its gravlift pods": "activity",
    "sweeping a corridor with its optics": "activity",
    "tipping one lift pod over a volcanic vent": "activity",
    "skimming through an ash plume to take samples": "activity",
    "trailing a stream of bubbles from a breach": "event",
    "waiting beside a sealed hatch": "idle",
})
TAGS[SITUATION_FIELD].update({
    "being gripped by a tentacled creature": "conflict_only",
    "breaking up in a violent gust": "conflict_only",
    "cracking its hull under crushing pressure": "conflict_only",
    "crash-landing on its belly in a spray of dust": "conflict_only",
    "gliding in to land beside a supply dome": "peaceful_only",
    "losing a lift-pod panel in a violent gust": "conflict_only",
})
VALUE_NEEDS["situation"].update({
    "ascending a maintenance shaft": frozenset({"structure"}),
    "being gripped by a tentacled creature": frozenset({"submerged"}),
    "breaking up in a violent gust": frozenset({"sky"}),
    "cracking its hull under crushing pressure": frozenset({"submerged"}),
    "crash-landing on its belly in a spray of dust": frozenset({"ground"}),
    "docking at a charging cradle": frozenset({"floor"}),
    "gliding in to land beside a supply dome": frozenset({"ground"}),
    "losing a lift-pod panel in a violent gust": frozenset({"sky"}),
    "releasing a spread of survey probes over the plain": frozenset({"sky"}),
    "rolling along a corridor on a maintenance run": frozenset({"floor", "structure"}),
    "rolling along a trench floor": frozenset({"submerged"}),
    "shaking in the turbulence above a storm": frozenset({"sky", "cloud-deck"}),
    "soaring above a canyon on its gravlift pods": frozenset({"ground", "sky"}),
    "sweeping a corridor with its optics": frozenset({"structure"}),
    "tipping one lift pod over a volcanic vent": frozenset({"sky"}),
    "skimming through an ash plume to take samples": frozenset({"sky"}),
    "trailing a stream of bubbles from a breach": frozenset({"submerged"}),
    "waiting beside a sealed hatch": frozenset({"structure"}),
})
VALUE_STANCES[SITUATION_FIELD].update({
    "gliding in to land beside a supply dome": frozenset({"flies"}),
    "stalling nose-up in a violent crosswind": frozenset({"flies"}),
    "surfacing through a sheet of ice": frozenset({"swims"}),
})


SITUATION_TIERS.update({
    "being crushed by a closing hatch": "event",
    "being knocked from its cradle by a swinging cargo arm": "event",
    "folding its landing struts on contact": "event",
    "skidding to a stop against a bulkhead": "event",
    "slamming into a landing platform in a burst of dust": "event",
    "tearing loose from a tie-down clamp": "event",
})
TAGS[SITUATION_FIELD].update({
    "being crushed by a closing hatch": "conflict_only",
    "being knocked from its cradle by a swinging cargo arm": "conflict_only",
    "folding its landing struts on contact": "conflict_only",
    "skidding to a stop against a bulkhead": "conflict_only",
    "slamming into a landing platform in a burst of dust": "conflict_only",
    "tearing loose from a tie-down clamp": "conflict_only",
})
VALUE_NEEDS["situation"].update({
    "being crushed by a closing hatch": frozenset({"structure"}),
    "being knocked from its cradle by a swinging cargo arm": frozenset({"floor"}),
    "folding its landing struts on contact": frozenset({"floor"}),
    "skidding to a stop against a bulkhead": frozenset({"structure"}),
    "slamming into a landing platform in a burst of dust": frozenset({"floor"}),
    "tearing loose from a tie-down clamp": frozenset({"floor"}),
})
VALUE_STANCES[SITUATION_FIELD].update({
    "soaring above a canyon on its gravlift pods": {'flies'},
})


VALUE_STANCES[SITUATION_FIELD].update({
    "churning up a spray of grit": frozenset({"rolls", "walks"}),
    "raising a cloud of grit": frozenset({"rolls", "walks"}),
    "sliding sideways on loose gravel": frozenset({"rolls"}),
})


SITUATION_TIERS.update({
    "being bored into by automated drill rigs": "activity",
    "being gouged by a rust-brown moon plunging through its rings": "event",
    "being scattered by a passing black hole": "event",
    "erupting in a vast plume of molten rock from a fresh impact": "event",
    "being torn apart by a supernova shock front": "event",
    "being torn into a stream of debris by a passing star": "event",
    "blasting a coronal mass ejection toward a nearby world": "event",
    "breaking into a string of fragments along its orbit": "event",
    "bursting a new storm up through its cloud bands": "event",
    "capturing a comet into a tightening spiral": "activity",
    "carrying the dark disc of a transiting moon across its cloud bands": "idle",
    "churning a storm oval wider than a moon": "event",
    "collapsing into a ring of newborn stars": "event",
    "colliding two ring bands in a shower of ice": "event",
    "consuming an orbiting planet in a long streamer of fire": "event",
    "cracking apart as a rust-red companion moon grazes it": "event",
    "crackling with lightning storms along its cloud bands": "event",
    "drawing a pale-violet moon apart into a new ring": "event",
    "erupting a column of lava that arcs out into space": "event",
    "erupting in a storm of sunspots across its face": "activity",
    "firing twin plasma beams from its poles": "event",
    "flaring as a cloud of debris spirals in": "event",
    "flaring as a star detonates inside it": "event",
    "flaring as its two cores spiral closer": "event",
    "flaring hard enough to scour a nearby ochre moon": "event",
    "flaring into a coma of dust as it warms": "activity",
    "flaring vast auroras over both poles": "activity",
    "flickering as a shattered moon crosses its event horizon": "event",
    "hurling a looping prominence far off its surface": "event",
    "igniting a cluster of new stars along its edge": "event",
    "losing a vast plume of vapour into space": "event",
    "merging its two cores in a single detonation": "event",
    "outgassing plumes of vapour from a sunward crack": "activity",
    "raining ring debris down onto a nearby blue-green moon": "event",
    "rippling as a shock wave crosses it": "event",
    "rippling with spiral storms after a comet strike": "event",
    "rippling with spiral waves from a passing moon": "activity",
    "scattering into a spray of ice after an impact": "event",
    "shattering under a mining charge": "event",
    "shedding a long tail of gas toward a nearby star": "activity",
    "shedding a ring of gas from its equator": "activity",
    "shedding a ring of ice from its equator": "event",
    "shedding a spray of ice fragments into space": "event",
    "shedding its outer crust in a spreading debris ring": "event",
    "shredding a wandering planet into its disc": "event",
    "sparkling with ice crystals where a comet crossed it": "activity",
    "spiralling ring particles into a gap": "activity",
    "splitting along a molten rift that runs across its whole face": "event",
    "splitting its rings around a shepherd moon": "activity",
    "splitting open as it spins too fast": "event",
    "spraying chunks of ice from a fresh impact": "event",
    "streaming a long filament toward another cloud": "activity",
    "swallowing a comet in a flash across its cloud tops": "event",
    "swallowing a starship caught in its accretion disc": "event",
    "sweeping a pulsar beam across the dust around it": "activity",
    "swelling as its outer layers boil away": "event",
    "tearing a passing star into a long spiral stream": "event",
    "tearing a starship apart in a spray of ring ice": "event",
    "tearing a stream of plasma from a companion star": "event",
    "throwing a ring of ejecta into orbit after a giant impact": "event",
    "herding a scatter of small moons across its face": "idle",
    "trading a bridge of plasma between its two stars": "activity",
    "trailing a long twin tail of dust and gas": "activity",
    "tumbling end over end past a larger world": "activity",
    "twisting into a kinked ringlet": "activity",
    "venting a plume of ice crystals from a polar storm": "event",
    "wrapping a torn nebula into its disc": "event",
})
TAGS[SITUATION_FIELD].update({
    "being bored into by automated drill rigs": "peaceful_only",
    "being gouged by a rust-brown moon plunging through its rings": "conflict_only",
    "being scattered by a passing black hole": "conflict_only",
    "erupting in a vast plume of molten rock from a fresh impact": "conflict_only",
    "being torn apart by a supernova shock front": "conflict_only",
    "being torn into a stream of debris by a passing star": "conflict_only",
    "blasting a coronal mass ejection toward a nearby world": "conflict_only",
    "consuming an orbiting planet in a long streamer of fire": "conflict_only",
    "cracking apart as a rust-red companion moon grazes it": "conflict_only",
    "drawing a pale-violet moon apart into a new ring": "conflict_only",
    "flaring hard enough to scour a nearby ochre moon": "conflict_only",
    "merging its two cores in a single detonation": "conflict_only",
    "scattering into a spray of ice after an impact": "conflict_only",
    "shattering under a mining charge": "conflict_only",
    "shedding its outer crust in a spreading debris ring": "conflict_only",
    "shredding a wandering planet into its disc": "conflict_only",
    "swallowing a starship caught in its accretion disc": "conflict_only",
    "tearing a passing star into a long spiral stream": "conflict_only",
    "tearing a starship apart in a spray of ring ice": "conflict_only",
    "throwing a ring of ejecta into orbit after a giant impact": "conflict_only",
})


SITUATION_TIERS.update({
    "pulling a stream of gas into a tight knot": "activity",
    "spitting a stream of particles from its poles": "event",
    "sweeping a gap clean of ring particles": "activity",
})
TAGS[SITUATION_FIELD].update({
})



_TRAIT_ADDITIONS: dict[str, tuple[str, ...]] = {
    "survey drone": ("civil-role",),
    "courier drone": ("civil-role",),
    "android": ("civil-role",),
    # A crew role whose job is not fighting. Every spacefarer weapon carries
    # ``military-weapon``, so this empties the field rather than saying the
    # person is unarmed -- a scientist reading an instrument was being drawn
    # holding a pistol. The roles left armed are the ones a viewer expects armed:
    # pilot, captain, salvager, smuggler, marine, mercenary, raider, bounty
    # hunter, warlord.
    "engineer": ("civil-role",),
    "scientist": ("civil-role",),
    "colonist": ("civil-role",),
    "navigator": ("civil-role",),
    "crew technician": ("civil-role",),
    "prospector": ("civil-role",),
    "quartermaster": ("civil-role",),
    "archaeologist": ("civil-role",),
    "cartographer": ("civil-role",),
    "grey-skinned archivist": ("civil-role",),
    "tendril-faced navigator": ("civil-role",),
    "four-armed quartermaster": ("civil-role",),
    "mandibled envoy": ("civil-role", "pacifist-role"),
    "amphibian admiral": ("civil-role",),
    "translucent medic": ("civil-role", "medical-role"),
    "swarm drone": ("combat-role",),
    "scout walker": ("combat-role",),
    "siege mech": ("combat-role", "inherently-large"),
    "combat mech": ("inherently-large",),
    "terraforming walker": ("inherently-large",),
    "mining loader": ("inherently-large",),
    "heavy freighter": ("inherently-large",),
    "monolith": ("inherently-large",),
    "obelisk": ("inherently-large",),
    "sealed gateway": ("inherently-large",),
    "resonant lattice spire": ("inherently-large",),
    "alien engine": ("inherently-large",),
    "welding drone": ("labour-role", "inherently-small"),
    "exosuit walker": ("labour-role",),
    "memory shard": ("inherently-small",),
}
for _value, _added in _TRAIT_ADDITIONS.items():
    VALUE_TRAITS.setdefault("subkind", {})
    VALUE_TRAITS["subkind"][_value] = tuple(VALUE_TRAITS["subkind"].get(_value, ())) + _added
VALUE_TRAITS.setdefault("armament", {})
for _weapon in ("back-slung plasma lance", "plasma charge harness",
                "magnetic slug thrower", "shoulder-braced arc lance"):
    VALUE_TRAITS["armament"][_weapon] = tuple(
        VALUE_TRAITS["armament"].get(_weapon, ())
    ) + ("heavy-weapon",)

TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("pristine-state", "destruction-act"),
    ("civil-role", "military-weapon"),
    ("civil-role", "hostile-act"),
    ("inherently-large", "small-scale"),
    ("legless-plan", "leg-appendage"),
)
_TRAIT_REASONS.update({
    "pristine-state|destruction-act":
        "a thing just out of the yard is not also coming apart",
    "civil-role|military-weapon": "a survey or courier machine does not carry a weapon",
    "civil-role|hostile-act": "a survey or courier machine does not fight",
    "inherently-large|small-scale": "a large machine or monument is never drawn small",
    "legless-plan|leg-appendage": "a body with no legs does not grow a leg",
})


# ---------------------------------------------------------------------------
# Round XIII -- the axes the 915 batch exposed
# ---------------------------------------------------------------------------
#
# Every table here is an ``update`` and this is the last word in the module, so
# none of it can be undone by an earlier rebinding. The pattern is additive for
# the same reason ``_TRAIT_ADDITIONS`` is: a value may already carry a trait.

def _add_traits(field: str, additions: dict) -> None:
    """Union ``{value: (trait, ...)}`` into a field's trait map."""
    VALUE_TRAITS.setdefault(field, {})
    for _v, _added in additions.items():
        VALUE_TRAITS[field][_v] = tuple(
            dict.fromkeys(tuple(VALUE_TRAITS[field].get(_v, ())) + _added)
        )


#: Water fills the place. Fire does not burn in one, and the batch had a diver
#: dragging a crewmate "clear of a fire" at the bottom of a trench and an
#: ice-cutting crawler "catching fire" in an ocean.
_add_traits(ENVIRONMENT_FIELD, {
    "deep ocean trench of a water world": ("aqueous",),
    "subglacial ocean of an ice moon": ("aqueous",),
    "hydrothermal vent field of a water world": ("aqueous",),
})

#: An open flame. Kept apart from ``fire-word-not-fire``, which is about
#: "taking fire" meaning gunfire: these are the values that really do burn.
_add_traits(SITUATION_FIELD, {
    value: ("combustion",)
    for value in (
        "shedding burning plates as it falls",
        "burning through re-entry in a sheath of plasma",
    )
})

#: The thermal axis, on the two fields that were contradicting each other: a
#: "lava world" whose crust is "methane ice", and a "volcanic moon" venting
#: "cryovolcanic plumes". ``frost-bound|heat-scarred`` already existed, but only
#: in the direction that lets a material overrule a subkind -- and the subkind is
#: drawn first and names the whole body, so it has to be the one that stands.
_add_traits("subkind", {
    "lava world": ("heat-scarred",),
    "volcanic moon": ("heat-scarred",),
    "ice moon": ("frost-bound",),
    "ice giant": ("frost-bound",),
})
_add_traits("emitters", {
    "lava fissure": ("heat-scarred",),
    "volcanic vent": ("heat-scarred",),
    "ember-hot fissure": ("heat-scarred",),
    "cryovolcanic plume vent": ("frost-bound",),
    "sublimating ice fissure": ("frost-bound",),
})
_add_traits("appendages", {
    "cryovolcanic plume": ("frost-bound",),
    "ice plume": ("frost-bound",),
})

#: More of the same act. Every value verified against the pools it is drawn
#: from -- a trait naming a value the pack does not have is a silent no-op, and
#: this table only earns its place if it fires.
_add_traits(SITUATION_FIELD, {
    value: ("destruction-act",)
    for value in (
        "venting white vapour from a torn flank",
        "splitting open to bathe a kneeling xenoarchaeologist in light",
        "breaking apart as whole modules tear away from its central core",
        "giving way under a salvage drone's cutting beam",
        "tearing open along a frost-welded seam",
        "shedding its outer crust in a spreading debris ring",
        "splitting along a deep fissure system",
        "coming apart along one long seam",
        "breaking up as it falls through the cloud tops",
        "dropping through the cloud tops in two pieces",
    )
})

TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("aqueous", "combustion"),
    ("heat-scarred", "frost-bound"),
)
_TRAIT_REASONS.update({
    "aqueous|combustion": "nothing burns at the bottom of an ocean",
    "heat-scarred|frost-bound": "a molten body does not also wear ice",
})

#: Every value of a tiered field must carry a tier, so the four submerged
#: additions above are priced here rather than left for the validator to find.
SITUATION_TIERS.update({
    "blowing ballast in a rush of silt": "activity",
    "cutting a snarl of cable away with a manipulator": "activity",
    "tilting hard as a vent plume slams into its flank": "event",
    "punching through a curtain of rising bubbles": "event",
})

#: Each of the four is written for one place and says so, and the ballast line
#: says the body swims, so it declares that as well. Adding a value without its
#: whole card is what the affordance and stance lints exist to catch.
VALUE_NEEDS[SITUATION_FIELD].update({
    "blowing ballast in a rush of silt": frozenset({"submerged"}),
    "cutting a snarl of cable away with a manipulator": frozenset({"submerged"}),
    "tilting hard as a vent plume slams into its flank": frozenset({"submerged"}),
    "punching through a curtain of rising bubbles": frozenset({"submerged"}),
})
VALUE_STANCES[SITUATION_FIELD].update({
    "blowing ballast in a rush of silt": frozenset({"swims"}),
    "cutting a snarl of cable away with a manipulator": frozenset({"swims"}),
    "tilting hard as a vent plume slams into its flank": frozenset({"swims"}),
    "punching through a curtain of rising bubbles": frozenset({"swims"}),
})


# Task 10 residual: values the concern instrument reads as needing ground, and a
# serpentine chassis that does not walk.
VALUE_NEEDS["situation"].update({
    "pulling up hard out of a canyon dive": frozenset({"ground", "sky"}),
    "dropping toward a landing pad on its belly thrusters": frozenset({"ground"}),
})
VALUE_STANCES[SITUATION_FIELD].update({
    # Round XII: a drone that examines a wreck is a machine, and the value says
    # nothing about how the observer holds itself up.
    "being examined by a survey drone": frozenset(),
})
VALUE_STANCES["form"].update({
    "serpentine segmented chassis": frozenset({"rests"}),
})


# ---------------------------------------------------------------------------
# Round XIV -- the 0916 batch
# ---------------------------------------------------------------------------
#
# The last word in the module, like round XIII, so nothing earlier can undo it.
# Each block declares one relationship; the conflicts it needs are appended at
# the end of the section.

_ROUND_XIV_SITUATIONS = (
    _MACHINE_EVENTS + _DIFFUSE_ACTS + (
        "turning a slow circle to map its surroundings",
        "shoving through a heap of fallen rubble",
        "turning to follow a sudden movement",
        "snapping every frond open at once",
    )
)
TAGS[SITUATION_FIELD].update({
    value: "neutral"
    for value in _ROUND_XIV_SITUATIONS + _WRECK_ACTS + _STATION_ACTS + _STARSHIP_ACTS
})
SITUATION_TIERS.update({
    "resting on its side against a ridge": "idle",
    "being picked over by a pair of salvage drones": "activity",
    "lying half-buried under drifted dust": "idle",
    "turning slowly to show its gutted interior": "activity",
    "lying in two pieces across a shallow valley": "event",
    "settling slowly onto its side": "activity",
    "extending a boarding bridge to a docked starship": "activity",
    "releasing a string of cargo pods on a slow drift": "activity",
    "rotating a sensor array toward the far stars": "idle",
    "guiding a small starship into an open docking bay": "activity",
    "spreading a swarm of repair drones across its hull": "event",
    "spinning its habitat ring up to speed": "event",
    "trailing a long plume of escaping air from a ruptured module": "event",
    "towing a crippled courier starship in a tractor beam": "event",
    "recovering a probe into a side bay": "activity",
    "passing close along a derelict's flank": "activity",
    "arriving out of a jump in a ripple of distortion": "event",
    "swinging hard around a tumbling asteroid": "event",
})
VALUE_NEEDS[SITUATION_FIELD].update({
    "resting on its side against a ridge": frozenset({"ground"}),
    "being picked over by a pair of salvage drones": frozenset(),
    "lying half-buried under drifted dust": frozenset({"ground", "dust"}),
    "turning slowly to show its gutted interior": frozenset({"open-space"}),
    "lying in two pieces across a shallow valley": frozenset({"ground"}),
    **{value: frozenset({"open-space"}) for value in _STATION_ACTS + _STARSHIP_ACTS},
})
#: Place-neutral on purpose: each reads the same in a corridor, a trench or a
#: cloud deck.
VALUE_NEEDS[SITUATION_FIELD].update({value: frozenset() for value in _ROUND_XIV_SITUATIONS})
SITUATION_TIERS.update({
    "snapping every frond open at once": "event",
    "scattering into a swarm of drifting motes": "event",
    "reforming out of a scatter of drifting motes": "activity",
    "pouring through a narrow gap like a liquid": "event",
    "wrapping itself around a flickering light fitting": "activity",
    "swelling to twice its size in a single pulse": "event",
    "swerving hard around a sudden obstacle": "event",
    "slipping through a closing gap at full speed": "event",
    "recoiling from a sudden burst of light": "event",
    "turning a slow circle to map its surroundings": "activity",
    "shoving through a heap of fallen rubble": "event",
    "turning to follow a sudden movement": "activity",
    "rolling slowly to show a torn-open flank": "activity",
    "turning slowly inside a halo of its own debris": "idle",
    "being cut apart by a lone salvager in a hardsuit": "event",
})
VALUE_NEEDS[SITUATION_FIELD].update({
    "rolling slowly to show a torn-open flank": frozenset({"open-space"}),
    "turning slowly inside a halo of its own debris": frozenset({"open-space"}),
    "being cut apart by a lone salvager in a hardsuit": frozenset({"open-space"}),
    # A hull breach is fought from inside a hull.
    "sealing a hull breach with a foam sprayer": frozenset({"floor", "structure"}),
    # Nothing falls in open space: "a cephalopod tearing into a fallen hull" at
    # a lagrange point was drawn wrapped round a planet.
    "tearing into a fallen hull": frozenset({"ground"}),
    # A gap that closes is a door or a shutter: on a glass plain it had nothing
    # to close.
    "slipping through a closing gap at full speed": frozenset({"structure"}),
})
#: Round XXI replacements for the interior acts that now need a built place.
SITUATION_TIERS.update({
    "stumbling as the ground gives way underfoot": "event",
    "skidding down a loose slope on their heels": "event",
    "diving flat as something streaks low overhead": "event",
    "cowering in the beam of a searchlight tower": "event",
    "being dragged sideways by a surging current": "event",
    "kicking back from a sudden eruption of silt": "event",
    "prying a clinging tentacle off their helmet": "event",
    "losing their grip on a guideline in the current": "event",
    "shining a helmet light into the murk": "activity",
    "hauling themselves along a guideline": "activity",
    "clipping a sample bag to their belt": "activity",
    "checking a depth readout on their wrist": "activity",
    "following a trail of rising bubbles": "activity",
    "pushing off a rock ledge with one boot": "activity",
    "pressing a sensor plate against the seabed": "activity",
    "hovering to draw a sample with a probe": "activity",
    "riding a rising thermal in a slow spiral": "activity",
    "skimming low over a cloud bank at full speed": "event",
})
VALUE_NEEDS[SITUATION_FIELD].update({
    "stumbling as the ground gives way underfoot": frozenset({"ground", "gravity"}),
    "skidding down a loose slope on their heels": frozenset({"ground", "gravity"}),
    "diving flat as something streaks low overhead": frozenset({"ground", "sky"}),
    "cowering in the beam of a searchlight tower": frozenset({"floor"}),
    "being dragged sideways by a surging current": frozenset({"submerged"}),
    "kicking back from a sudden eruption of silt": frozenset({"submerged"}),
    "prying a clinging tentacle off their helmet": frozenset({"submerged"}),
    "losing their grip on a guideline in the current": frozenset({"submerged"}),
    "shining a helmet light into the murk": frozenset({"submerged"}),
    "hauling themselves along a guideline": frozenset({"submerged"}),
    "clipping a sample bag to their belt": frozenset({"floor"}),
    "checking a depth readout on their wrist": frozenset({"submerged"}),
    "following a trail of rising bubbles": frozenset({"submerged"}),
    "pushing off a rock ledge with one boot": frozenset({"submerged"}),
    "pressing a sensor plate against the seabed": frozenset({"submerged"}),
    "hovering to draw a sample with a probe": frozenset({"submerged"}),
    "riding a rising thermal in a slow spiral": frozenset({"sky"}),
    # Round XXII: the barricade now needs ground; the cloud decks keep their floor.
    "skimming low over a cloud bank at full speed": frozenset({"sky", "cloud-deck"}),
})
VALUE_STANCES[SITUATION_FIELD].update({
    "stumbling as the ground gives way underfoot": frozenset({"walks"}),
    "hauling themselves along a guideline": frozenset({"floats"}),
    "following a trail of rising bubbles": frozenset({"floats"}),
    "pushing off a rock ledge with one boot": frozenset({"floats"}),
    "pressing a sensor plate against the seabed": frozenset({"floats"}),
    "hovering to draw a sample with a probe": frozenset({"hovers"}),
})

#: **Dormant acts: the closed half of the ``inactive`` axis.** What a thing
#: with no power, crew or intent can be doing -- gravity, drift, decay, and
#: being acted on by something the sentence names. Every situation *not* listed
#: here carries ``powered-act`` (derived below), so a new situation is live until
#: someone declares it dormant. The two hand-kept ``powered-act`` lists this
#: replaced missed "riding a re-entry plasma sheath", "holding station beside a
#: survey beacon" and "crouching to inspect wreckage", each drawn on a dead hull.
#: A wreck act left off this list is filtered from every wreck, and
#: ``scripts/reach_audit.py --gate`` names it as a value nobody draws.
DORMANT_ACTS: frozenset[str] = frozenset({
    # A dead war robot and an abandoned moon.
    "drifting lifeless among wreckage with its eyes dark", "hanging dark and silent with a single window alight",
    "shedding a long stream of grey dust and broken rock", "breaking open along a molten crack that splits it in two",
    "being struck by a huge tumbling asteroid", "bleeding a plume of white vapour from a punctured crater",
    "eclipsing a blazing star",
    # Wrecks, by place.
    "settling deeper into the sand", "breaking up as it falls",
    "standing cold and silent with its windows smashed",
    "plunging toward the surface in a long smoking arc",
    "shedding a trail of torn wiring as it falls",
    "spiralling slowly as it falls",
    "breaking in half as it falls",
    "trailing a long plume of black smoke as it falls",
    "venting sparks from a torn seam as it falls",
    "rolling slowly onto its back as it falls",
    "plunging toward the surface bow-first",
    "scattering loose debris as it falls",
    "dragging a torn-off hull plate behind it as it falls",
    "tumbling slowly as it falls through thin air",
    "shedding its last intact spar as it falls",
    "coming apart in slow pieces as it falls",
    "being stripped by a swarm of salvage drones",
    "hanging at a steep angle against the stars", "sheltering a nest of hull-borers",
    "scraping against the rock it landed on", "shedding plates into a slow debris trail",
    "being sliced open by the cutting beams of small drones", "disappearing under a creeping fungal mat",
    "being surveyed by a drifting inspection drone", "leaking a slick across the water",
    "collapsing under its own weight", "spilling its contents across the ground",
    "spilling a fan of debris down a slope", "catching the light along a torn edge",
    "slumping as a spar gives way", "breaking apart in a slow avalanche",
    "shedding a slab of plating as it settles",
    "spilling a wave of debris across the ground", "resting deep in the crater it gouged",
    "tearing open along a rusted seam", "pinning a salvage drone beneath a buckled plate",
    "giving way under a salvage drone's cutting beam",
    "sending a slide of rubble and debris down the slope below it", "buckling as its main girder gives way",
    "splitting down its length as a hull plate tears away", "tearing open along a frost-welded seam",
    "crumbling into a field of drifting debris", "coming apart along one long seam",
    "shattering under a stray meteoroid strike", "being examined by a survey drone",
    "breaking up as it falls through the cloud tops",
    "shedding burning plates as it falls", "spinning down through a lightning front",
    "dropping through the cloud tops in two pieces",
    "trailing smoke as it drops through a storm band",
    "tumbling end over end through the clouds", "drifting end over end through the void",
    "trailing a slow cloud of hull fragments",
    "rolling slowly to show a torn-open flank",
    "turning slowly inside a halo of its own debris",
    "being cut apart by a lone salvager in a hardsuit",
    "resting on its side against a ridge", "being picked over by a pair of salvage drones",
    "lying half-buried under drifted dust", "turning slowly to show its gutted interior",
    "lying in two pieces across a shallow valley", "settling slowly onto its side",
    # A mothballed, unfinished or half-built station.
    "carrying a cage of refit scaffolding", "listing badly with half its hull gone",
    "turning its long truss against the light", "passing across the face of a planet",
    "drifting with its bays sealed", "tumbling out of its rotation",
    # Drift and spin need no power, so a world, and a ship a user locked into a
    # dead state, still have something to be doing.
    "drifting across a star field", "rotating through a slow cycle",
    "drifting slowly through the void", "drifting with its engines cold",
    # A half-disassembled artifact.
    "being uncovered by a lone prospector brushing away the dust", "being circled by scanning drones",
    "sinking into the dust it rests on",
    "sitting inside a cordon of flashing quarantine beacons", "standing amid a circle of stones",
    "hanging motionless in the open", "lying cracked open beside a dead survey drone",
    "turning slowly to show a gaping hole torn in its side",
    "venting a last glittering plume of frozen air",
    # 0.8.0: the wreck groups' own acts.
    "bleeding air from a slow hull breach", "flapping a loose hull plate on one bolt",
    "showing a faded hull name beneath scorch marks", "venting a thin spray of frozen coolant",
    "shedding a cloud of frozen cargo", "sagging under a heap of scavenged plating",
    "spilling torn insulation from a sheared section", "leaning on a buckled support strut",
    "dangling a broken drill string", "leaking coolant from a cracked tank",
    "creaking as a girder gives way", "showing rows of empty bunks through a split wall",
    "spinning slowly end over end", "trailing a cloud of glittering shards",
    "settling into a crater it made", "scraping along a rock as it drifts",
    "trailing a twisted strip of hull skin", "showing a twisted fin bent back on itself",
    "tumbling slowly with its cargo locks intact",
    "standing perfectly upright in a tilted landscape", "hanging perfectly still at head height",
})
_add_traits(SITUATION_FIELD, {
    value: ("powered-act",)
    for pool in SITUATION_POOLS.values()
    for value in pool
    if value not in DORMANT_ACTS
})

#: Every emitter is a light or an exhaust, so a thing with no power shows none.
#: The wreck archetype omits the field outright; this covers a mothballed
#: station and a half-disassembled artifact.
_add_traits("emitters", {
    value: ("emissive",) for pool in EMITTER_POOLS.values() for value in pool
})

#: **A craft is prey only for something big enough, outside.** "A tiny plant-form
#: snaring a passing drone" drew a toy drone, and "a serpent coiling around a
#: captured drone" inside a cockpit drew a creature in one ship seizing another.
_add_traits(ENVIRONMENT_FIELD, {
    value: ("interior-place",) for value in ENVIRONMENT_BANDS["interior"]
})
_add_traits(SITUATION_FIELD, {
    value: ("craft-prey",)
    for value in (
        "engulfing a tumbling escape pod whole",
        # Round XV: the small-machine prey acts (a drone, a probe, a cargo pod)
        # left the pool. A model fused the machine to the creature -- "a weird
        # metal thing on the end of its snout" -- so only a craft big enough to
        # read as a second object stays prey.
        "striking at a fleeing courier starship", "tearing into a fallen hull",
        "wrapping around a derelict's hull",
    )
})
#: A creature on the outside of a hull. Indoors the model has to invent a
#: second ship inside the room for it to cross.
_add_traits(SITUATION_FIELD, {
    value: ("outer-hull-act",)
    for value in (
        "flowing across a hull as one body", "swarming across a hull in a moving carpet",
        "flickering across a whole hull",
        "sweeping a wide arc of light across a hull", "enveloping a drifting hull plate",
    )
})

#: **One thrust source.** Exhaust on the hull plus an act that describes its own
#: plume drew engines firing backwards and downwards at once. The act is the
#: scene, so the emitter gives way and draws a light instead.
_add_traits("emitters", {
    value: ("exhaust-emitter",)
    for value in (
        "ion thruster", "fusion torch nozzle", "plasma vent", "manoeuvring thruster",
        "reactor exhaust port", "drive pod", "exhaust nozzle", "manoeuvring vent",
        "drive plume nozzle", "thruster nozzle", "drive thruster nozzle", "thruster vent",
        "drive plume vent", "propulsor ring vent",
    )
})
_add_traits(SITUATION_FIELD, {
    value: ("plume-act",)
    for value in (
        "breaking orbit on a long burn",
        "burning through re-entry in a sheath of plasma", "decelerating on a long plume",
        "dropping toward a landing pad on its belly thrusters",
        "firing a short thruster burst to hold position",
        "settling onto a landing pad on its thrusters",
        "spinning out with a thruster stuck open", "venting a faint plume of vapour from a ruptured hull seam",
    )
})

#: **A crew does not work calmly beside a monster.** "A marauder uncurling from
#: its cocoon" with "a crew working at the far end" behind it.
VALUE_TRAITS["kind"]["alien creature"] = ("creature-subject",)
_add_traits(CONTEXT_FIELD, {"maintenance drone working at the far end": ("crew-scenery",)})

#: A civil station does not fire on anything: "a terraforming station firing
#: point-defence into a swarm".
_add_traits("subkind", {
    value: ("civil-role",)
    for value in (
        "terraforming tower", "refinery platform", "research outpost", "relay array",
        "observation station", "trade hub", "void monastery", "listening post",
    )
})

#: **A cockpit hatch belongs to a piloted frame.** An android "bears a cockpit
#: hatch" in its chest. The part lint now knows the word, and only the heavy
#: chassis (walkers, loaders, mechs) has the structure.
PART_KEYWORDS["cockpit"] = ("cockpit",)
BODY_FEATURES["heavy chassis"] = BODY_FEATURES["heavy chassis"] | frozenset({"cockpit"})

TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("inactive", "emissive"),
    ("interior-place", "craft-prey"),
    ("interior-place", "outer-hull-act"),
    ("craft-prey", "small-scale"),
    ("outer-hull-act", "small-scale"),
    ("plume-act", "exhaust-emitter"),
    ("creature-subject", "crew-scenery"),
)
_TRAIT_REASONS.update({
    "interior-place|craft-prey": "a creature inside a hull does not seize another craft",
    "interior-place|outer-hull-act": "a creature inside a hull is not crossing its outside",
    "craft-prey|small-scale": "a small creature cannot take a craft",
    "outer-hull-act|small-scale": "a small creature cannot cover a whole hull",
    "plume-act|exhaust-emitter": "a hull that is already burning its drive shows one plume",
    "creature-subject|crew-scenery": "a crew does not work calmly beside a creature",
})

# ---------------------------------------------------------------------------
# Round XVI -- the 0917-afternoon batch
# ---------------------------------------------------------------------------

# "sensor gauntlet" (a worn sensor) and "magnetic grapple" (a carried extra)
# both localise to the hand/wrist; a spacefarer who draws both at once fused
# into one clunky mechanical claw. They are fine individually -- only their
# co-occurrence is the defect -- so this shares one trait across two fields
# rather than rewording either value.
_add_traits("sensors", {"sensor gauntlet": ("hand-mounted",)})
_add_traits("extras", {"magnetic grapple": ("hand-mounted",)})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("hand-mounted", "hand-mounted"),
)
_TRAIT_REASONS.update({
    "hand-mounted|hand-mounted": "a hand can carry a gauntlet or a grapple, not both at once",
})

# Round XXI: an act that fills both hands leaves none for held gear. "Sealing a
# hull breach with a foam sprayer" while carrying a magnetic grapple and two
# tool torches drew a figure with tools fused into every hand.
_add_traits(SITUATION_FIELD, {v: ("hands-busy",) for v in (
    "sealing a hull breach with a foam sprayer", "hauling a stretcher through a smoking corridor",
    "planting a survey marker in red dust", "sealing a cracked visor with tape",
    "signalling a descending lander with a flare", "clamping a magnetic beacon to a deck plate",
    "welding a seam with an arc welder", "planting a beacon on a ridge", "hauling a cargo pod up a ramp",
    "scanning a wall with a handheld", "pushing a cart of supplies",
    "tightening a coupling with a wrench", "chalking a mark on a wall", "pulling a tool from a wall rack",
    "forcing a jammed hatch open with a pry bar", "tying a bandage around their own forearm",
    "steadying a swaying ladder", "cutting through a jammed airlock with a plasma cutter",
    "shouldering a buckling bulkhead back into place", "severing a snarl of cabling",
    "carrying a child through a smoke-filled corridor", "grabbing a handhold as the deck lurches",
    "straining to seal a hatch against a howling decompression", "carrying an unconscious crewmate in a sealed suit",
    "cutting a boarding grapple loose in open vacuum", "sealing a hull breach from the outside",
    "planting a magnetic beacon on a drifting asteroid", "catching a drifting survey drone in both arms",
    "signalling a distant rescue lander with a flare", "grabbing a spinning toolkit before it drifts away",
    "bracing against the kick of a rivet driver", "welding a plate over a hull breach",
    "clipping a sample bag to their belt",
)})
_add_traits("armament", {v: ("hand-held",) for v in (
    "shoulder-braced arc lance", "magnetic slug thrower", "vibro-blade",
    "back-slung plasma lance", "neural stun rod",
)})
_add_traits("extras", {v: ("hand-held",) for v in (
    "magnetic anchor piton", "sealed sample case", "data slate", "magnetic grapple", "signal beacon",
)})
_add_traits("sensors", {v: ("hand-held",) for v in ("signal locator",)})
_add_traits("emitters", {"cutting tool emitter": ("hand-held",)})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (("hands-busy", "hand-held"),)
_TRAIT_REASONS.update({"hands-busy|hand-held": "both hands are already busy with the act"})

# Round XXII: horns and a crest do not fit inside a clear bubble helmet -- they
# were drawn piercing it.
_add_traits("subkind", {v: ("head-crest",) for v in ("crested pilot", "horned warlord")})
_add_traits("form", {v: ("head-crest",) for v in ("heavy horned frame", "narrow crested frame")})
# "immaculate" and "trailing smoke from one dead engine" on one carrier.
_add_traits(SITUATION_FIELD, {"trailing smoke from one dead engine pod": ("destruction-act",)})
# A "large swarm drone": a hand-sized drone keeps to tiny and small. Scoped to
# the drones, whose pool keeps two sizes; a hover bike keeps "large".
_add_traits("scale", {"large": ("big-scale",)})
_add_traits("subkind", {v: ("hand-sized",) for v in (
    "swarm drone", "courier drone", "repair drone", "survey drone",
)})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("sealed-helmet", "head-crest"),
    ("hand-sized", "big-scale"),
)
_TRAIT_REASONS.update({
    "sealed-helmet|head-crest": "horns or a crest do not fit inside a sealed helmet",
    "hand-sized|big-scale": "a hand-sized drone is never large",
})


# ---------------------------------------------------------------------------
# Round XV -- the 0916-evening batch
# ---------------------------------------------------------------------------

def _add_needs(field: str, additions: dict) -> None:
    """Union ``{value: needs}`` into a field's needs; a later table must not overwrite."""
    table = VALUE_NEEDS.setdefault(field, {})
    for _v, _needs in additions.items():
        table[_v] = frozenset(table.get(_v, frozenset())) | _needs


#: A fleet manoeuvre happens aloft. A planetary surface affords ``sky``,
#: so without the need a ship "holding formation with two escorts" or "passing in
#: front of a moon" was drawn parked on its landing gear in a ruin field, and read
#: as an airliner.
_add_needs(SITUATION_FIELD, {
    value: frozenset({"aloft"})
    for value in (
        "passing in front of a banded amber moon", "turning its flank to a banded world",
        "running dark past a derelict", "holding formation with two escorts",
        "matching course with a slower cargo starship",
        "standing guard over a column of civilian starships",
        "hauling a stripped hulk in a tractor beam", "driving through a blockade line",
        "firing a full weapons array at a closing formation",
        "launching interceptors from an open bay", "dumping fuel in a spreading cloud",
        "rolling to present its armoured flank", "sweeping the dark ahead with a pale scanning beam",
        "opening its forward launch bay doors", "launching a probe from a nose bay",
        "holding station beside a survey beacon", "sweeping a searchlight across a hull",
        "flashing a signal beacon in a slow pattern", "trailing a thin wake of particles",
        "decelerating on a long plume", "punching through a debris curtain at speed",
    )
})

SITUATION_TIERS.update({
    "lifting off in a blast of kicked-up grit": "event",
    "skimming low over broken ground at speed": "event",
    "descending onto a cleared landing site": "activity",
    "idling on the ground with its ramp lowered": "idle",
    "kicking up a wake of dust on a low pass": "event",
    "firing its braking thrusters above a landing site": "activity",
    "waiting on a scorched landing apron": "idle",
    "powering up on a cracked landing apron": "activity",
    "climbing hard under flak from a ground battery": "event",
    "venting coolant steam onto the ground after landing": "activity",
    "rising slowly on vertical thrusters": "event",
})
TAGS[SITUATION_FIELD].update({
    "lifting off in a blast of kicked-up grit": "neutral",
    "skimming low over broken ground at speed": "neutral",
    "descending onto a cleared landing site": "neutral",
    "idling on the ground with its ramp lowered": "neutral",
    "kicking up a wake of dust on a low pass": "neutral",
    "firing its braking thrusters above a landing site": "neutral",
    "waiting on a scorched landing apron": "neutral",
    "powering up on a cracked landing apron": "neutral",
    "climbing hard under flak from a ground battery": "conflict_only",
    "venting coolant steam onto the ground after landing": "neutral",
    "rising slowly on vertical thrusters": "neutral",
})
_add_needs(SITUATION_FIELD, {
    "lifting off in a blast of kicked-up grit": frozenset({"ground", "sky"}),
    "skimming low over broken ground at speed": frozenset({"ground", "sky"}),
    "descending onto a cleared landing site": frozenset({"ground", "sky"}),
    "idling on the ground with its ramp lowered": frozenset({"ground"}),
    "kicking up a wake of dust on a low pass": frozenset({"ground", "sky"}),
    "firing its braking thrusters above a landing site": frozenset({"ground", "sky"}),
    "waiting on a scorched landing apron": frozenset({"ground"}),
    "powering up on a cracked landing apron": frozenset({"ground"}),
    "climbing hard under flak from a ground battery": frozenset({"ground", "sky"}),
    "venting coolant steam onto the ground after landing": frozenset({"ground"}),
    "rising slowly on vertical thrusters": frozenset({"ground", "sky"}),
    "sweeping the terrain below with a scanning beam": frozenset({"ground", "sky"}),
    "seeping through a bulkhead in slow tendrils": frozenset({"structure"}),
    # A second body in the frame needs somewhere a bare face can be, or a hull.
    "nosing through a cloud of stirred-up silt": frozenset({"submerged"}),
    "welding a torn hull seam shut in a shower of sparks": frozenset({"structure"}),
    "dragging a survivor into the dark": frozenset({"floor", "air"}),
    # A slab of rock falls where there is rock above: not in a station corridor.
    "sidestepping a rockslide pouring down a slope": frozenset({"ground"}),
})

#: A flight act declares a flight stance. Without one, a crawler whose only
#: stance is rolling "burned through re-entry in a sheath of plasma" while
#: parked on a floating-rock plateau: the plateau affords sky, so the need alone
#: could not see it.
VALUE_STANCES[SITUATION_FIELD].update({
    "skimming low over a cloud bank at full speed": frozenset({"hovers", "flies"}),
    "skimming low over broken ground at speed": frozenset({"hovers", "flies"}),
    "kicking up a wake of dust on a low pass": frozenset({"hovers", "flies"}),
    "rising slowly on vertical thrusters": frozenset({"hovers", "flies"}),
    "punching through the top of a storm band": frozenset({"flies", "hovers"}),
    "pulling up hard out of a canyon dive": frozenset({"flies"}),
    "burning through re-entry in a sheath of plasma": frozenset({"flies", "hovers", "falls"}),
    "losing a lift-pod panel in a violent gust": frozenset({"flies", "hovers", "falls"}),
    "breaking up in a violent gust": frozenset({"flies", "hovers", "falls"}),
    "releasing a spread of survey probes over the plain": frozenset({"flies", "hovers"}),
    "tipping one lift pod over a volcanic vent": frozenset({"flies", "hovers"}),
    "skimming through an ash plume to take samples": frozenset({"flies", "hovers"}),
    "being flung into a cloud bank by a gust": frozenset({"flies", "hovers", "falls"}),
})
#: The words that caught the acts above, so the stance lint fails the next one.
STANCE_KEYWORDS["flies"] = STANCE_KEYWORDS["flies"] + (
    "re-entry", "dive", "gust", "lift pod",
)

#: A finish belongs to a body too: "mud-packed tread gaps" was drawn as tracks
#: under a submersible, because surface detail was the one part-bearing field
#: the part lint did not read.
PART_LINT_FIELDS = PART_LINT_FIELDS + ("surface_detail",)


# ---------------------------------------------------------------------------
# Round XXIII -- the 923 evening batch
# ---------------------------------------------------------------------------

# A moon or a world named only by colour is drawn as Earth's moon or Earth
# itself, and two of them as two Earth moons. Each gets a feature no Earth sky
# holds -- a ring, cloud bands, a crescent beside a different moon.
_SPOKEN_ENVIRONMENT.update({
    "barren alien wilderness": "barren alien wilderness beneath a huge rust-red moon",
    "basalt mesa badlands":
        "basalt mesa badlands beneath a banded pale-green moon and a thin ochre crescent moon",
    "high orbit above a gas giant": "high orbit above the swirling storm bands of a gas giant",
    "low orbit above a blue world": "low orbit above a blue ocean world beside a huge banded orange moon",
    "lunar far-side orbit": "orbit above the far side of an ochre moon streaked with pale ice",
    "high polar orbit": "high polar orbit above a banded amber world",
    "geosynchronous orbital lane": "geosynchronous orbital lane above a cloud-swirled violet world",
    "equatorial transfer lane": "equatorial transfer lane above a banded gas giant",
    "derelict disposal orbit": "derelict disposal orbit above a rust-red dust world",
    # Asteroid boulders and a white smoke plume: a comet stream is ice and dust.
    "cometary debris stream": "stretch of open space inside a comet's tail of drifting ice grains",
    # A commons deck filled itself with crew.
    "crew commons": "deserted starship crew commons deck",
    # Nothing floated.
    "floating-rock plateau": "plateau atop a rock island floating in the sky",
})
_SPOKEN_SUBKIND.update({
    "ringed world": "ringed world with broad flat rings",
    "space elevator anchor": "space elevator anchor station with its elevator cable dropping to the world below",
})

# An elevator anchor hangs over a world; it had none in a comet stream.
PLACE_AFFORDANCES["orbit"] = PLACE_AFFORDANCES["orbit"] | {"near-world"}
for _place in _ENVIRONMENT_ORBIT:
    if _place in PLACE_AFFORDANCES:
        PLACE_AFFORDANCES[_place] = PLACE_AFFORDANCES[_place] | {"near-world"}
# Cargo pods are stacked where cargo berths: they stood in a brig.
PLACE_AFFORDANCES["cargo hold"] = PLACE_AFFORDANCES["cargo hold"] | {"dock"}


def _add_needs(field: str, additions: dict) -> None:
    table = VALUE_NEEDS.setdefault(field, {})
    for _v, _needs in additions.items():
        table[_v] = frozenset(table.get(_v, frozenset())) | _needs


_add_needs("subkind", {"space elevator anchor": frozenset({"near-world"})})
_add_needs(CONTEXT_FIELD, {"stack of sealed cargo pods": frozenset({"dock"})})
_add_needs(SITUATION_FIELD, {
    # A circle of stones stood on a medical-bay floor.
    "standing amid a circle of stones": frozenset({"ground"}),
    # Smoke and dust clouds need an atmosphere to hang in.
    "trailing smoke from one dead engine pod": frozenset({"air"}),
    "shedding a crust of dust as it moves": frozenset({"air"}),
    "turning to face a dust storm": frozenset({"air"}),
    "slamming into a landing platform in a burst of dust": frozenset({"air"}),
    # Debris drifted in the air over a spore basin.
    "crumbling into a field of drifting debris": frozenset({"open-space"}),
    # Waking from cryo in a brig: frost needs the cold of a stasis bay.
    "waking from cryo with frost still on the suit": frozenset({"structure", "cold"}),
    "pulling a tool from a wall rack": frozenset({"structure"}),
    "hauling a jammed hatch open": frozenset({"structure"}),
    "grabbing a handhold as the deck lurches": frozenset({"floor"}),
    # A crater, and a side to settle on, are under a wreck that has come to rest.
    "settling slowly onto its side": frozenset({"floor"}),
    "resting deep in the crater it gouged": frozenset({"floor"}),
})

# A wreck hanging in a cloud deck was "coming apart along one long seam" with
# nothing holding it up. The stance axis reads an act against the body, not the
# place, so the place gates it: where there is nothing to rest on and no void
# to drift in, a wreck only falls.
_add_traits(ENVIRONMENT_FIELD, {
    v: ("midair-place",) for v in _ENVIRONMENT_CLOUD_LAYER
    if not PLACE_AFFORDANCES.get(v, PLACE_AFFORDANCES["cloud layer"]) & {"floor", "ground", "open-space"}
})
_add_traits(SITUATION_FIELD, {
    v: ("resting-act",) for v in _SITUATION_WRECK + _SITUATION_WRECK_SPACE + _WRECK_ACTS if "fall" not in v
})
VALUE_STANCES[SITUATION_FIELD]["crumbling into a field of drifting debris"] = frozenset({"floats"})
VALUE_STANCES["form"].update({
    "cluster of domed fungal caps": _STANCE_STATIC,
    "fan of fleshy fronds on a stalk": _STANCE_STATIC,
})

# #484 "pale-cyan lava fissures" drew lightning; a cryovolcano is not crimson.
_add_traits("emitter_color", {"pale cyan": ("cold-hue",)})
_add_traits("emitter_color", {v: ("warm-hue",) for v in ("deep orange", "crimson", "sulphur yellow", "dull red")})
# #502 a goggle worn inside a sealed full-face helmet.
_add_traits("sensors", {v: ("open-face",) for v in (
    "optic goggle", "targeting monocle", "neural-link eyepiece", "cybernetic eye", "optical implant",
)})
# A "tall grey-skinned" archivist with a stocky scaled frame; an amphibian in scales.
_add_traits("form", {"stocky scaled frame": ("scaled-skin",)})
_add_traits("subkind", {v: ("own-skin",) for v in ("grey-skinned archivist", "translucent medic", "amphibian admiral")})
# #503 horns grew over a tendril face.
_add_traits("subkind", {v: ("own-face",) for v in ("tendril-faced navigator", "mandibled envoy")})
# #513 a "pristine" android plated in welded scrap.
_add_traits("material", {
    v: ("worn-material",) for pool in MATERIAL_POOLS.values() for v in pool
    if any(w in v for w in ("scrap", "salvaged", "patched", "mismatched", "much-repaired",
                            "corroded", "delaminated", "cracked", "frost-shattered", "rust"))
})
# #520 a scorched hull at the bottom of the sea.
_add_traits("condition", {"scorched": ("combustion",)})
# #522 a hover skimmer burning through re-entry: that is a lander's act.
_add_traits(SITUATION_FIELD, {"burning through re-entry in a sheath of plasma": ("reentry-act",)})
_add_traits("subkind", {
    v: ("atmosphere-craft",) for v in SUBKIND_POOLS["surface vehicle"] if v not in SUBKIND_GROUPS["lander"]
})
# #526 a live landing pad beside a wreck.
_add_traits("kind", {"wreck": ("derelict-subject",)})
_add_traits(CONTEXT_FIELD, {
    v: ("working-port",) for v in ("landing pad walled in blast shields", "circle of landing beacons around a pad")
})
# #556 a translucent body in an opaque shell drew a golden bell.
_add_traits("form", {v: ("translucent-body",) for v in (
    "translucent jellyfish-like body", "long translucent streamer body",
)})
_add_traits("material", {v: ("opaque-shell",) for v in ("crystallised shell", "silicate shell")})

TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("heat-scarred", "cold-hue"),
    ("frost-bound", "warm-hue"),
    ("own-face", "head-crest"),
    ("own-skin", "scaled-skin"),
    ("pristine-state", "worn-material"),
    ("atmosphere-craft", "reentry-act"),
    ("derelict-subject", "working-port"),
    ("translucent-body", "opaque-shell"),
    ("midair-place", "resting-act"),
)
_TRAIT_REASONS.update({
    "heat-scarred|cold-hue": "molten rock does not shine pale cyan",
    "frost-bound|warm-hue": "an ice plume does not shine like fire",
    "own-face|head-crest": "a face the subkind names has no horns or crest over it",
    "own-skin|scaled-skin": "a skin the subkind names is not covered in scales",
    "pristine-state|worn-material": "a pristine thing is not plated in scrap",
    "atmosphere-craft|reentry-act": "only a lander burns in from orbit",
    "derelict-subject|working-port": "a wreck lies far from a working landing pad",
    "translucent-body|opaque-shell": "a translucent body shows through no shell",
    "midair-place|resting-act": "a wreck in mid-air is falling",
})

SITUATION_TIERS.update({
    "plunging toward the surface in a long smoking arc": "event",
    "shedding a trail of torn wiring as it falls": "activity",
    "spiralling slowly as it falls": "activity",
    "breaking in half as it falls": "event",
    "trailing a long plume of black smoke as it falls": "activity",
    "venting sparks from a torn seam as it falls": "activity",
    "rolling slowly onto its back as it falls": "activity",
    "plunging toward the surface bow-first": "event",
    "scattering loose debris as it falls": "activity",
    "dragging a torn-off hull plate behind it as it falls": "activity",
    "tumbling slowly as it falls through thin air": "activity",
    "shedding its last intact spar as it falls": "event",
    "coming apart in slow pieces as it falls": "event",
})
TAGS[SITUATION_FIELD].update({v: "neutral" for v in _WRECK_FALL_ACTS})
# Mid-air only: on a surface they crowded out the acts of a wreck at rest.
_add_needs(SITUATION_FIELD, {v: frozenset({"gravity", "sky", "cloud-deck"}) for v in _WRECK_FALL_ACTS})
VALUE_STANCES[SITUATION_FIELD].update({v: frozenset({"falls"}) for v in _WRECK_FALL_ACTS})
_add_traits(SITUATION_FIELD, {v: ("destruction-act",) for v in (
    "breaking in half as it falls",
    "shedding its last intact spar as it falls",
    "coming apart in slow pieces as it falls",
)})


# ---------------------------------------------------------------------------
# Round XXIV -- the 924 morning batch
# ---------------------------------------------------------------------------

# A ring gap with no rings in it and a binary with one sun (#652, #694).
_SPOKEN_ENVIRONMENT.update({
    "planetary ring shepherd gap": "gap between the broad icy rings of a ringed planet",
    "twin sun binary": "twin sun binary system with two blazing suns close together",
})
VALUE_STANCES["form"].update({
    "hunched boulder-backed body": _STANCE_WALK,
    "squat plated rock-crusher body": _STANCE_WALK,
})
_add_needs(SITUATION_FIELD, {
    # #694 a drone "pinned beneath a buckled plate" in open space stood on top.
    "pinning a salvage drone beneath a buckled plate": frozenset({"floor", "gravity"}),
    # Steam is air, and a split pipe is in a hull.
    "flinching from a burst of steam from a split pipe": frozenset({"air", "structure"}),
    "turning slowly to show a gaping hole torn in its side": frozenset({"open-space"}),
    "venting a last glittering plume of frozen air": frozenset({"open-space"}),
})
SITUATION_TIERS.update({
    "turning slowly to show a gaping hole torn in its side": "activity",
    "venting a last glittering plume of frozen air": "event",
})
SITUATION_TIERS.update({
    "firing a beam of white light straight up into the sky": "event",
    "hurling a survey rover through the air": "event",
    "opening a shimmering rift beside it": "event",
    "raising the dust around it into a spinning funnel": "event",
})
_add_needs(SITUATION_FIELD, {
    "firing a beam of white light straight up into the sky": frozenset({"sky"}),
    "hurling a survey rover through the air": frozenset({"ground", "gravity", "air"}),
    "raising the dust around it into a spinning funnel": frozenset({"ground", "air"}),
    "opening a shimmering rift beside it": frozenset(),
})
TAGS[SITUATION_FIELD].update({
    "firing a beam of white light straight up into the sky": "neutral",
    "hurling a survey rover through the air": "neutral",
    "opening a shimmering rift beside it": "neutral",
    "raising the dust around it into a spinning funnel": "neutral",
    "turning slowly to show a gaping hole torn in its side": "neutral",
    "venting a last glittering plume of frozen air": "neutral",
})
# #658 #660 #689 a "pristine" station with weathered stencils, a freshly
# commissioned one with scuffed plating, a pristine core with a weathered patina.
_WORN_WORDS = ("weathered", "faded", "scuffed", "peeling", "chipped", "patina", "scorch", "pitted",
               "stained", "scratched", "dented", "worn", "grime", "grimy", "rust", "corroded",
               "frayed", "cracked", "battered", "soot", "oxid", "tarnish", "flaking", "gouged",
               "burn", "blister", "streaked", "dust")
for _pools, _field in ((MARKINGS_POOLS, "markings"), (SURFACE_DETAIL_POOLS, "surface_detail")):
    _add_traits(_field, {
        v: ("worn-material",) for pool in _pools.values() for v in pool
        if any(w in v for w in _WORN_WORDS)
    })
# #660 a freshly commissioned station "cracking open along a docking arm".
_add_traits(SITUATION_FIELD, {v: ("destruction-act",) for v in (
    "cracking open along a docking arm", "lying cracked open beside a dead survey drone", "cracking its hull under crushing pressure",
    "hurling back a suited salvager who tried to cut into it", "breaking up as it falls", "breaking up in a violent gust",
    "bursting a hub against an obstacle", "splitting open as it spins too fast",
    "splitting into two drifting halves", "tearing loose from a docking clamp",
    "tearing loose from a tie-down clamp", "shattering under a mining charge",
)})
# #663 a plated serpent in a gelatinous membrane.
_add_traits("form", {v: ("armoured-body",) for v in (
    "plated serpent body", "squat plated rock-crusher body", "hunched boulder-backed body",
)})
# #668 "scorch-marked chest plates" burned as flames at the bottom of the sea.
_add_traits("markings", {
    v: ("combustion",) for pool in MARKINGS_POOLS.values() for v in pool
    if any(w in v for w in ("scorch", "burn", "soot", "charred"))
})
_add_traits("surface_detail", {
    v: ("combustion",) for pool in SURFACE_DETAIL_POOLS.values() for v in pool
    if any(w in v for w in ("scorch", "burn", "soot", "charred"))
})
# #680 a visor strip inside a clear bubble helmet drew pink goggles, and a
# holstered caster was drawn in the hand that was not welding.
_add_traits("material", {"polymer soft-suit": ("clear-helmet",)})
_add_traits("emitters", {"helmet visor strip": ("visor-light",)})
_add_traits("armament", {"holstered plasma caster": ("hand-held",)})

# An explicit need replaces the kind default, so the elevator anchor lost its
# ``vast`` in round XXIII.
_add_needs("subkind", {"space elevator anchor": frozenset({"vast"})})
# A generation ship was drawn landed on a surface (a known gap since round XIV).
# A trait, not a need: a second need would split the kind's ``vast`` rule.
_add_traits("subkind", {"generation ship": ("interstellar-hull",)})
_add_traits(ENVIRONMENT_FIELD, {
    v: ("planet-bound",) for band, places in ENVIRONMENT_BANDS.items() for v in places
    if "open-space" not in PLACE_AFFORDANCES.get(v, PLACE_AFFORDANCES.get(band, frozenset()))
})
# Small bodies stacked many separately counted parts (round XIX's protrusion
# gap; #567 again): a small or tiny thing keeps its counts low and a creature
# its extra growth off.
_add_traits("scale", {v: ("small-body",) for v in ("tiny", "small")})
_MANY = ("six", "eight", "a dozen", "rows of", "banks of", "a cluster of", "a fan of",
         "a constellation of", "a ring of")
for _count in ("appendage_count", "emitter_count", "armament_count", "sensor_count"):
    _add_traits(_count, {v: ("many-count",) for pool in POOLS[_count].values() for v in pool if v in _MANY})
_CREATURE_GROUPS = {g for g, subs in SUBKIND_GROUPS.items() if set(subs) <= set(SUBKIND_POOLS["alien creature"])}
_add_traits("extras", {
    v: ("extra-growth",) for key, pool in EXTRAS_POOLS.items()
    if key == "alien creature" or key in _CREATURE_GROUPS or key in SUBKIND_POOLS["alien creature"]
    for v in pool
})

TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("interstellar-hull", "planet-bound"),
    ("small-body", "many-count"),
    ("small-body", "extra-growth"),
    ("armoured-body", "wet-integument"),
    ("clear-helmet", "visor-light"),
)
_TRAIT_REASONS.update({
    "interstellar-hull|planet-bound": "a generation ship never comes down to a surface",
    "small-body|many-count": "a small body carries few of any one part",
    "small-body|extra-growth": "a small creature carries no extra growth",
    "armoured-body|wet-integument": "a plated body is not a soft wet membrane",
    "clear-helmet|visor-light": "a visor strip inside a clear bubble helmet reads as goggles",
})


# ---------------------------------------------------------------------------
# Round XXV -- the 924 noon batch
# ---------------------------------------------------------------------------

_FLOOR = frozenset({"floor"})
_GROUND_ONLY = frozenset({"ground"})
# An artifact's witness stands on something; a surface act needs the surface.
_add_needs(SITUATION_FIELD, {
    "splitting open to bathe a kneeling xenoarchaeologist in light": _FLOOR,
    "hurling back a suited salvager who tried to cut into it": _FLOOR,
    "unfolding its panels as a suited explorer lays a gloved hand on it": _FLOOR,
    "being uncovered by a lone prospector brushing away the dust": _GROUND_ONLY,
    "throwing arcs of lightning at an approaching survey rover": _GROUND_ONLY,
    "sitting inside a cordon of flashing quarantine beacons": _FLOOR,
    "shedding flakes of light over a kneeling explorer": _FLOOR,
    "projecting a column of light that a suited explorer stares up into": _FLOOR,
    "lying cracked open beside a dead survey drone": _FLOOR,
    # #861 "the deck lurches" in a flooded crater basin.
    "grabbing a handhold as the deck lurches": frozenset({"structure"}),
    # #844, #999 a starship spinning out stood on the ground of a basin: the
    # space act stays in space, and the surface has its airborne twin.
    "spinning out with a thruster stuck open": frozenset({"open-space"}),
    "slewing hard as a hull section tears away": frozenset({"open-space"}),
    "spinning down out of the sky with a thruster stuck open": frozenset({"sky"}),
    "slewing low over the ground as a hull section tears away": frozenset({"sky", "ground"}),
    "touching down hard in a spray of loose rock": frozenset({"sky", "ground"}),
    "banking low over a ridge line": frozenset({"sky", "ground"}),
    "swinging its nose round to face a rising storm front": frozenset({"sky", "air"}),
})
SITUATION_TIERS.update({
    "touching down hard in a spray of loose rock": "event",
    "banking low over a ridge line": "event",
    "swinging its nose round to face a rising storm front": "activity",
    "spinning down out of the sky with a thruster stuck open": "event",
    "slewing low over the ground as a hull section tears away": "event",
})
TAGS[SITUATION_FIELD].update({
    "touching down hard in a spray of loose rock": "neutral",
    "banking low over a ridge line": "neutral",
    "swinging its nose round to face a rising storm front": "neutral",
    "spinning down out of the sky with a thruster stuck open": "conflict_only",
    "slewing low over the ground as a hull section tears away": "conflict_only",
})
_add_traits(SITUATION_FIELD, {
    # Thrust named in the act: an exhaust emitter beside it is the same engine twice.
    "rising slowly on vertical thrusters": ("plume-act",),
    "firing its braking thrusters above a landing site": ("plume-act",),
    "spinning down out of the sky with a thruster stuck open": ("destruction-act", "plume-act"),
    "slewing low over the ground as a hull section tears away": ("destruction-act",),
})
VALUE_STANCES[SITUATION_FIELD].update({
    "spinning down out of the sky with a thruster stuck open": frozenset({"flies", "hovers"}),
    "slewing low over the ground as a hull section tears away": frozenset({"flies", "hovers"}),
    "touching down hard in a spray of loose rock": frozenset({"flies", "hovers"}),
    "banking low over a ridge line": frozenset({"flies", "hovers"}),
    # #875 a gravlift flyer "rocking over a boulder": these acts touch the ground.
    "rocking over a boulder": frozenset({"rolls", "walks"}),
    "clawing up a rocky slope": frozenset({"rolls", "walks"}),
    "cresting a rise in a cloud of dust": frozenset({"rolls", "walks"}),
})
# #869 a grove of tube-flora in an airless asteroid pit.
_add_needs(CONTEXT_FIELD, {"grove of bulbous tube-flora": frozenset({"life"})})
# #1012 sand scouring a rig in open space; #1022 frost in a dust storm.
_add_needs("surface_detail", {"sand-scoured polish": frozenset({"ground", "air"})})
_add_needs("material", {"frost-shattered hull plate": frozenset({"cold"})})
# #847 a drydock station in a cloud city: a ring, a torus and a drydock turn in space.
_add_needs("subkind", {v: frozenset({"open-space"}) for v in ("drydock cradle", "ring station", "torus habitat")})
# #876 a tracked hauler on a six-wheeled chassis.
_add_traits("subkind", {v: ("tracked-drive",) for v in SUBKIND_POOLS["surface vehicle"] if "tracked" in v})
# "wheeled", not "wheel": an ice-boring rig carries a cutting wheel and runs on tracks.
_add_traits("form", {v: ("wheeled-drive",) for pool in FORM_POOLS.values() for v in pool if "wheeled" in v})
# The act says what it runs on as well: a tracked hauler churned "its wheels" in mud, and a
# six-wheeled rover threw a track.
_add_traits("form", {v: ("tracked-drive",) for pool in FORM_POOLS.values() for v in pool if "tracked" in v})
_add_traits("situation", {v: ("wheel-act",) for v in (
    "losing a wheel at full throttle", "bursting a hub against an obstacle",
    "churning its wheels deep in mud", "cresting a dune with its wheels spinning",
    "snapping an axle on a hard landing",
)})
_add_traits("situation", {v: ("track-act",) for v in (
    "throwing a track at speed", "shearing a tread on a jagged edge",
    "spinning a track in loose scree", "spraying mud from its tracks",
)})
# #1015 a "small" planet was drawn as a boulder sitting on the ground.
_add_traits("kind", {"celestial body": ("world-scale-subject",)})
# #886 "cryogenic" drew a snowstorm inside a stasis bay.
_SPOKEN_ENVIRONMENT["cryogenic stasis bay"] = "stasis bay lined with sleeper pods"

# #899 a hand-sized cursed box set in an open dune sea was drawn the size of a
# house: an open landscape has nothing at hand's height to set it on or against.
_add_traits(ENVIRONMENT_FIELD, {
    place: ("open-landscape",)
    for band, places in ENVIRONMENT_BANDS.items() for place in places
    if {"vast", "ground"} <= PLACE_AFFORDANCES.get(place, PLACE_AFFORDANCES.get(band, frozenset()))
    and not {"structure", "room"} & PLACE_AFFORDANCES.get(place, PLACE_AFFORDANCES.get(band, frozenset()))
})

# 1003 render test: a sphere-hulled ship on a low pass over a landing pad
# was drawn as a ball standing on the ground; an open landscape has nothing to hold
# it level.
_add_traits("form", {"sphere-and-spar hull": ("spherical-hull",)})
# 1003 render test: a "vertical spire lander hull" in a star cluster was drawn as
# a tangled spire; it is a shape that stands on the ground.
VALUE_NEEDS["form"]["vertical spire lander hull"] = frozenset({"ground"})

# 1003 render test: a warship towing a shuttle in a tractor beam, with a
# wrecked starship in the background, was drawn beaming the distant wreck. An act
# aimed at a vessel or hulk owns the frame's other ships.
_add_traits("situation", {_v: ("beams-at-a-vessel",) for _v in (
    "towing a crippled courier starship in a tractor beam", "guiding a cargo pod in a tractor beam",
    "hauling a stripped hulk in a tractor beam", "scanning a drifting wreck with a fan of sensor beams",
    "spinning up a cutting beam against a derelict hull", "sweeping a helmet beam across a derelict hull",
)})
_add_traits("context", {_v: ("background-vessel",) for _v in (
    "distant formation holding station", "distant wrecked starship turning end over end",
    "split hull of a vast wrecked starship", "wreck of something larger",
    "column of cargo starships moving out", "scatter of dead hulls",
)})

TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("beams-at-a-vessel", "background-vessel"),
    ("open-landscape", "spherical-hull"),
    ("tracked-drive", "wheeled-drive"),
    ("tracked-drive", "wheel-act"),
    ("wheeled-drive", "track-act"),
    ("world-scale-subject", "small-body"),
)
_TRAIT_REASONS.update({
    "tracked-drive|wheeled-drive": "a tracked hauler runs on tracks, not wheels",
    "tracked-drive|wheel-act": "a vehicle on tracks has no wheel to spin or lose",
    "wheeled-drive|track-act": "a vehicle on wheels has no track to throw",
    "open-landscape|spherical-hull": "a sphere hull over open ground is drawn as a ball on it",
    "background-vessel|beams-at-a-vessel": "a beam aimed at a ship is drawn reaching the ship behind",
    "world-scale-subject|small-body": "a small world is drawn as a boulder on the ground",
})

# ---------------------------------------------------------------------------
# Round XXVI -- the 925 morning batch
# ---------------------------------------------------------------------------

# #1181 a quartermaster with a bare face in an asteroid pit: an asteroid has no air.
PLACE_AFFORDANCES["asteroid mining pit"] = PLACE_AFFORDANCES["asteroid mining pit"] - {"air"} | {"vacuum"}
# #1178 a sessile brooder on a heap of sand on a starship deck: it grows where it grew.
_add_needs("subkind", {"sessile brooder": frozenset({"ground"})})
# #1183 a cargo arm swinging in a natural geode cavern; #1190 a tie-down clamp at
# the bottom of an open trench.
_add_needs(SITUATION_FIELD, {
    "being knocked from its cradle by a swinging cargo arm": frozenset({"structure"}),
    "tearing loose from a tie-down clamp": frozenset({"structure"}),
    # #1189 a methane channel across a dry dust plain was drawn as blood.
    "fording a shallow methane channel": frozenset({"shoreline"}),
    "dropping down out of an open ceiling vent": frozenset({"structure"}),
})
# #1190 a "dust-caked" hull at the bottom of an ocean trench; #1192 ice crazing
# (drawn as icicles) on a sun-bleached salt flat.
_add_needs("material", {"dust-caked composite": frozenset({"air", "dust"})})
_add_needs("surface_detail", {"ice fracture crazing": frozenset({"cold"})})
_add_needs(SITUATION_FIELD, {"tumbling end over end in a surge from a vent chimney": frozenset({"submerged"})})
# #1173 a terraforming station out in an interstellar dust lane, far from any world.
_add_needs("subkind", {"terraforming tower": frozenset({"near-world"})})
# #1252 the power cell's own shapes hold themselves up like any artifact.
for _cell_form in FORM_POOLS["power cell array"]:
    VALUE_STANCES["form"][_cell_form] = _STANCE_ARTIFACT
# #1176 a "small" vast membrane, a small sprawling colony: a form that says it is big wins.
_add_traits("form", {
    v: ("big-form",) for pool in FORM_POOLS.values() for v in pool
    if any(w in v.split() for w in ("vast", "towering", "sprawling", "massive", "colossal", "huge"))
})
# #1177 a creature with an eye-spot that glows and a pair of eyes besides.
_add_traits("emitters", {v: ("eye-light",) for pool in EMITTER_POOLS.values() for v in pool if "eye" in v})
_add_traits("sensors", {v: ("eye-part",) for pool in SENSOR_POOLS.values() for v in pool if " eye" in f" {v}"})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("big-form", "small-body"),
    ("eye-light", "eye-part"),
    ("aqueous", "dry-craft"),
)
_TRAIT_REASONS.update({
    "big-form|small-body": "a body that is vast is never small",
    "eye-light|eye-part": "a glowing eye is the eye; a second pair was drawn",
    "aqueous|dry-craft": "only a submersible goes under the water",
})
# #1316 a "half-buried" hull hung in the sky: it is buried in something.
_add_needs("form", {"half-buried hull with its cockpit canopy still intact": frozenset({"ground"})})
# #1318 a hover skimmer at the bottom of a sunken hold: only a submersible, a
# bathyscaphe or a seabed crawler goes under the water. A trait, not an air need:
# a rover on an airless asteroid is still a rover.
_add_traits("subkind", {
    v: ("dry-craft",) for v in SUBKIND_POOLS["surface vehicle"]
    if v not in ("submersible", "bathyscaphe", "seabed crawler", "amphibious crawler")
})
# #1177 a broad-backed grazer, then a large hexapod, dropping out of a ceiling vent.
CONSTRAINTS = CONSTRAINTS + (
    ConstraintRule(
        type=RULE_EXCLUDE, field="entity*.scale", values=("large", "massive", "colossal", "planetary"),
        excludes_field=f"entity*.{SITUATION_FIELD}",
        excludes_values=("dropping down out of an open ceiling vent",),
        reason="only a small body fits through a ceiling vent",
    ),
)
# #1185 #1191 the gas-vent plain was drawn as an aquarium and as shrubs under green snow.
_SPOKEN_ENVIRONMENT["plain of luminous gas-vent flora"] = "open plain of luminous alien plants around steaming gas vents"
SITUATION_TIERS["tumbling end over end in a surge from a vent chimney"] = "event"
_add_needs(SITUATION_FIELD, {"veering away from a rockslide pouring down the slope": frozenset({"ground", "gravity"})})
_add_needs(SITUATION_FIELD, {
    "shielding a crouching colonist from falling debris": frozenset({"floor", "gravity"}),
    "hauling a jammed blast door open": frozenset({"structure"}),
})
# A robot can be shot anywhere it stands or drifts.
VALUE_NEEDS[SITUATION_FIELD]["staggering as a plasma bolt scores its chassis"] = frozenset()
SITUATION_TIERS.update({
    "shielding a crouching colonist from falling debris": "event",
    "hauling a jammed blast door open": "event",
    "staggering as a plasma bolt scores its chassis": "event",
})
TAGS[SITUATION_FIELD].update({
    "shielding a crouching colonist from falling debris": "neutral",
    "hauling a jammed blast door open": "neutral",
    "staggering as a plasma bolt scores its chassis": "conflict_only",
})
SITUATION_TIERS["veering away from a rockslide pouring down the slope"] = "event"
TAGS[SITUATION_FIELD]["veering away from a rockslide pouring down the slope"] = "neutral"
TAGS[SITUATION_FIELD]["tumbling end over end in a surge from a vent chimney"] = "neutral"

# 1003 render test (sceneweaver103): a frond-fan "alien creature" was drawn as a
# reptile holding a plant.
_SPOKEN_SUBKIND["plant-form"] = "rooted plant-like organism"

# Round XXVIII (sceneweaver103).
# A medical starship carried turret blisters and a salvage yard missile batteries:
# a hospital ship and the stations that refine, survey, house and repair are
# civil hulls. The armed stations stay armed.
_add_traits("subkind", {"hospital ship": ("civilian-hull",)})
_add_traits("subkind", {v: ("civilian-hull",) for v in (
    "ring station", "torus habitat", "orbital shipyard", "mining platform", "listening post",
    "trade hub", "space elevator anchor", "research outpost", "refuelling depot",
    "terraforming tower", "arcology tower", "drydock cradle", "relay array",
    "refinery platform", "observation station", "salvage yard",
)})
_add_traits("appendages", {"hull-flush turret blister": ("military-weapon",)})
# A creature carrying a hooked beak as its weapon and a beaked mouth as well said
# the same beak twice.
_add_traits("armament", {"hooked beak": ("beak-part",)})
_add_traits("aperture", {"beaked mouth": ("beak-part",)})
# A walker, a glider, a hovering bike, a pod or a boat has no cargo ramp; "charging
# across open ground with its ramp raised" drew energy bars across a ramp on a walker.
_add_traits(SITUATION_FIELD, {v: ("ramp-act",) for v in (
    "dropping a line of cargo pods off its rear ramp", "charging across open ground with its ramp raised",
    "waiting with its ramp down and cabin open", "idling on the ground with its ramp lowered",
    "lowering a ramp onto sand", "lowering its ramp onto a deck",
)})
_add_traits("subkind", {v: ("rampless",) for v in (
    "walker", "hover bike", "skimmer", "hovercraft", "high-altitude glider", "survey glider",
    "hover skiff", "maglev train", "racing pod",
    "submersible", "bathyscaphe", "seabed crawler", "drop pod", "ice cutter",
)})
_add_traits("form", {v: ("rampless",) for v in (
    "walker leg frame", "six-legged walker frame", "four-legged walker frame", "long-legged stilt walker frame",
)})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("beak-part", "beak-part"),
    ("rampless", "ramp-act"),
)
_TRAIT_REASONS.update({
    "beak-part|beak-part": "one beak: a creature with a beaked mouth carries no hooked beak as well",
    "rampless|ramp-act": "a walker, glider, pod or boat has no cargo ramp",
})

# Round XXIX -- grown places, a lab to break out of, and rites for the void order.
# An interior says whose interior it is, or it is drawn as a room on Earth.
_SPOKEN_ENVIRONMENT.update({
    "genetics laboratory": "genetics laboratory aboard a research station",
    "living bioship corridor": "organic corridor inside a living alien bioship",
    "terraced arboretum dome": "terraced arboretum dome of an orbital habitat",
})
_add_traits(ENVIRONMENT_FIELD, {v: ("cramped-room",) for v in (
    "genetics laboratory", "living bioship corridor", "cloning vat chamber", "undersea habitat gallery",
    "megacity back alley",
)})
_add_needs(SITUATION_FIELD, {
    "smashing out of a cracked specimen tank in a flood of green fluid": frozenset({"lab"}),
    "clamping a cracked specimen tank shut as green fluid sprays out": frozenset({"lab"}),
    "sliding a shrouded body into an open airlock as mourners kneel": frozenset({"structure", "floor"}),
    "swinging a smoking censer over a kneeling crew": frozenset({"floor", "air"}),
    "anointing a kneeling marine's helmet with oil": frozenset({"floor"}),
    "blessing a docked starship with both arms raised": frozenset({"dock"}),
    "kneeling to give last rites to a wounded crewman": frozenset({"floor"}),
})
SITUATION_TIERS.update({
    "smashing out of a cracked specimen tank in a flood of green fluid": "event",
    "clamping a cracked specimen tank shut as green fluid sprays out": "event",
    "sliding a shrouded body into an open airlock as mourners kneel": "event",
    "swinging a smoking censer over a kneeling crew": "activity",
    "anointing a kneeling marine's helmet with oil": "activity",
    "blessing a docked starship with both arms raised": "activity",
    "kneeling to give last rites to a wounded crewman": "event",
})
_add_traits(SITUATION_FIELD, {v: ("hands-busy",) for v in (
    "clamping a cracked specimen tank shut as green fluid sprays out",
    "sliding a shrouded body into an open airlock as mourners kneel",
    "anointing a kneeling marine's helmet with oil",
    "blessing a docked starship with both arms raised",
)})


# 0.8.0 own acts: tiers, tags, needs and stances.
SITUATION_TIERS.update({
    "running out its gun batteries": "activity",
    "swinging its main battery onto a distant target": "activity",
    "holding station at the head of a battle line": "idle",
    "taking a volley that blows plating from its flank": "event",
    "launching a screen of decoy flares": "event",
    "limping out of a battle trailing torn debris": "event",
    "hauling a string of cargo containers behind it": "activity",
    "swinging a loaded container clear on a cargo arm": "activity",
    "venting spent coolant in a long white stream": "activity",
    "easing a heavy load out of its open cargo bay": "activity",
    "shedding a loose container that tumbles away": "event",
    "lumbering under the weight of its cargo racks": "idle",
    "extending a long boarding gantry": "activity",
    "turning slowly with crowds at its promenade windows": "idle",
    "launching a string of small round escape pods from its flank": "event",
    "unfolding a broad sunshield over its passenger decks": "activity",
    "shepherding a pair of escort fighters alongside": "activity",
    "drawing in its docking arms before departure": "activity",
    "unfurling a sensor array as long as its hull": "activity",
    "launching a marker beacon onto an asteroid": "activity",
    "mapping a cratered surface below with a fan of scanning beams": "activity",
    "trailing a line of sampling probes": "activity",
    "swinging its dish array toward a faint signal": "activity",
    "pulling back from a sudden debris storm": "event",
    "thrusting hard with every engine at full": "event",
    "slipping quietly out of a crowded dock": "activity",
    "jinking between two pursuing patrol cutters": "event",
    "jettisoning its cargo to gain speed": "event",
    "hiding in the lee of a tumbling asteroid": "idle",
    "swapping its transponder plate in a hurried refit": "activity",
    "flexing its hull ribs with a slow pulse": "idle",
    "sealing a hull wound with fresh resin": "activity",
    "shedding a curl of old hull skin": "activity",
    "opening a mouth-like bay to swallow a smaller vessel": "event",
    "trailing long feeding filaments behind it": "activity",
    "spawning a cluster of small seed pods": "event",
    "spinning its residential ring as a ferry docks": "idle",
    "opening its arboretum shutters to the sun": "activity",
    "taking in a pilgrim transport at its central dock": "activity",
    "running a festival ribbon of lights along its spokes": "activity",
    "sealing a breached ring section behind blast doors": "event",
    "launching a stream of escape pods from one ring": "event",
    "swinging a heavy gantry arm over a half-built hull": "activity",
    "pouring molten ore into a slag shield": "activity",
    "feeding a refuelling line to a docked fuel hauler": "activity",
    "spitting sparks from a row of welding arms": "activity",
    "cutting a scrapped hull into sections": "activity",
    "suffering a refinery blast that tears open a tank farm": "event",
    "training its gun turrets on an approaching vessel": "event",
    "launching a patrol flight from its hangar bays": "activity",
    "sweeping the void with a cluster of sensor dishes": "activity",
    "running its searchlights along a prison block": "activity",
    "loosing a warning salvo across an intruder's bow": "event",
    "going to alert with its blast shutters closing": "event",
    "aiming a great telescope mirror at a far star": "activity",
    "releasing a weather probe on a slow descent": "activity",
    "launching a sampling probe into a planet's upper air": "activity",
    "running a test burst through a field coil": "event",
    "lowering a climber pod along its elevator spine": "activity",
    "venting a seeded cloud from a row of nozzles": "activity",
    "giving orders over a crackling comm channel": "activity",
    "signing a cargo manifest on a datapad": "activity",
    "presenting sealed credentials to an envoy": "activity",
    "studying a tactical display with folded arms": "idle",
    "saluting a departing honour guard": "activity",
    "tallying stacked supply cases with a hand scanner": "activity",
    "running a pre-flight check on a docked lander": "activity",
    "plotting a course over a holographic star chart": "activity",
    "patching a sparking power coupling": "activity",
    "climbing down from a cockpit hatch": "activity",
    "coaxing a stalled engine back to life": "activity",
    "swapping a burnt-out circuit board": "activity",
    "advancing behind a deployable shield": "event",
    "kicking open a jammed bulkhead door": "event",
    "pinning down attackers from behind a barricade": "event",
    "checking a fallen comrade for a pulse": "event",
    "stripping and cleaning a service weapon": "idle",
    "counting off a squad at a boarding hatch": "activity",
    "bagging a sample with gloved care": "activity",
    "sketching a strange fossil in a notebook": "activity",
    "brushing dust from a carved alien glyph": "activity",
    "peering into a specimen jar": "idle",
    "dressing a wound on an injured comrade": "activity",
    "unrolling a hand-drawn map of an alien valley": "activity",
    "haggling over a heap of salvage": "activity",
    "panning a stream of grit for ore": "activity",
    "hauling a tarp off a stash of contraband": "activity",
    "pegging out a homestead claim with marker posts": "activity",
    "prying a valuable panel off a derelict hull": "activity",
    "stacking supply tanks beside a prefab hut": "activity",
    "performing a greeting rite with raised palms": "activity",
    "chanting before a carved ancestral pillar": "activity",
    "trading carved tokens across a low table": "activity",
    "daubing clan sigils onto a carved pillar": "activity",
    "sounding a long curled horn": "activity",
    "inspecting a stranger's landed vessel from a cautious distance": "idle",
    "blessing a departing vessel with a lifted hand": "activity",
    "prying open a sealed container with its tentacles": "activity",
    "tasting the air with a curled tentacle tip": "idle",
    "changing colour in slow ripples along its skin": "idle",
    "wrapping a tentacle around a jutting rock": "activity",
    "squeezing its body through a narrow gap in the rocks": "activity",
    "dragging itself forward by its tentacles": "activity",
    "grooming its antennae with its forelegs": "idle",
    "snapping its mandibles in warning": "event",
    "sealing a clutch of brood sacs into a crevice": "activity",
    "rearing up with its forelegs spread": "event",
    "moulting out of a split old shell": "activity",
    "stringing silk lines between two rocks": "activity",
    "bursting up through the ground in a spray of rock": "event",
    "looping itself into a defensive circle": "idle",
    "swallowing loose stones as it moves": "activity",
    "preening its wing membranes": "idle",
    "mantling its wings over a fresh kill": "event",
    "diving on prey with its wings folded": "event",
    "riding a thermal in slow circles": "activity",
    "shrieking a long territorial call": "event",
    "landing on a jagged outcrop": "activity",
    "herding a swarm of tiny swimmers into a tight ball": "activity",
    "spiralling up out of the depths after a fleeing swimmer": "event",
    "sifting the silt with its snout": "activity",
    "hanging motionless in the current": "idle",
    "flaring its fins in a threat display": "event",
    "darting into a crevice in the rocks": "event",
    "oozing over a fallen cargo container": "activity",
    "splitting into two quivering masses": "event",
    "dissolving a scrap of metal inside itself": "activity",
    "pulling itself up a wall in a slow sheet": "activity",
    "pooling flat to slide under a door": "activity",
    "sprouting a dozen probing pseudopods": "event",
    "unfurling a new frond toward the sun": "activity",
    "releasing a burst of spores": "event",
    "closing its petals around a trapped scuttler": "event",
    "creeping a tendril across the ground": "activity",
    "cracking a rock with a swelling root": "activity",
    "budding a cluster of glassy new shoots": "activity",
    "grazing on a patch of lichen": "activity",
    "snorting and tossing its head in warning": "event",
    "leading a calf across open ground": "activity",
    "rolling in the dust to scratch its back": "activity",
    "locking horns with a rival": "event",
    "settling down to rest on its belly": "idle",
    "stalking low through tall growth": "activity",
    "sniffing a fresh trail on the ground": "activity",
    "dragging a kill back toward its den": "event",
    "leaping onto a cargo container with its claws spread": "event",
    "standing over a fallen rover with its jaws open": "event",
    "sharpening its claws on a rock": "idle",
    "grazing on a drifting ice cloud": "activity",
    "spreading a gauzy membrane as wide as a hangar": "activity",
    "drifting alongside a passing hull": "activity",
    "curling into a ball as a debris storm passes": "event",
    "calving a small bud from its side": "event",
    "creeping across a rock on its many arms": "activity",
    "prying a shell open with its arms": "activity",
    "regrowing a severed spine": "idle",
    "spinning on its axis to face a threat": "event",
    "clamping itself flat against a boulder": "idle",
    "everting its stomach over its prey": "event",
    "grinding a boulder down in its jaws": "activity",
    "licking a vein of salt from a cliff": "activity",
    "swallowing a fist-sized gemstone": "activity",
    "chewing through a girder": "activity",
    "spitting out a stream of chewed rubble": "activity",
    "passing thick nectar mouth to mouth along a line": "activity",
    "building a resin tower grain by grain": "activity",
    "forming a living bridge across a gap": "event",
    "guarding the mouth of its nest in ranks": "idle",
    "swarming over an intruding rival": "event",
    "carrying larvae to a deeper chamber": "activity",
    "shifting its skin to match the rock beside it": "idle",
    "unfolding from what looked like a cargo container": "event",
    "luring prey with a flower-like frond": "activity",
    "holding perfectly still among the debris": "activity",
    "peeling away from a wall it was mimicking": "event",
    "copying the outline of a nearby suited figure": "event",
    "straining a cloud of drifting motes": "activity",
    "closing into a tight sphere": "event",
    "streaming through a broken vent": "activity",
    "thinning into a wide feeding veil": "activity",
    "clotting around a leaking pipe": "activity",
    "passing a nutrient bulb from rider to host": "activity",
    "separating briefly into two bodies": "event",
    "turning its two heads in opposite directions": "idle",
    "shielding its smaller partner with its shell": "event",
    "rejoining its partner with a wet click": "event",
    "feeding its partner a strip of lichen": "activity",
    "splitting a cyst to free a hatchling": "event",
    "pulsing as a new brood ripens inside": "idle",
    "sealing a brood chamber with fresh resin": "activity",
    "releasing a cloud of tiny larvae": "event",
    "swelling over a trapped scavenger": "event",
    "warming its brood with a slow shiver": "idle",
    "condensing into a shape that mimics a figure": "event",
    "lifting a cargo container in both arms": "activity",
    "bracing itself to discharge its shoulder cannon": "event",
    "shouldering aside a wrecked vehicle": "event",
    "venting heat from its back radiators": "idle",
    "stomping deep prints into soft ground": "activity",
    "hammering a support pylon into the ground": "activity",
    "sweeping a doorway with a scanning beam": "activity",
    "sounding a shrill alarm": "event",
    "swivelling its sensor head toward a sound": "idle",
    "deploying a pair of armoured shutters": "event",
    "projecting a flickering warning glyph": "activity",
    "standing powered down beside a gate": "idle",
    "grinding up a steep scree slope": "activity",
    "fording a shallow stream in a spray of water": "activity",
    "towing a stalled rover behind it": "activity",
    "churning its wheels deep in mud": "event",
    "laying a line of survey stakes behind it": "activity",
    "cresting a dune with its wheels spinning": "activity",
    "skating across a frozen plain": "activity",
    "blasting a ring of dust out from under its skirt": "activity",
    "swerving hard around a rock pillar": "activity",
    "skimming over a river in a sheet of spray": "activity",
    "settling onto its landing pads": "activity",
    "racing a rival skimmer across a salt flat": "event",
    "firing its retro-rockets above a landing site": "event",
    "deploying a parachute cluster": "event",
    "unfolding a solar array after touchdown": "activity",
    "blowing its hatch open with explosive bolts": "event",
    "sitting scorched and smoking after a hard landing": "idle",
    "unfolding its boarding steps to the ground": "activity",
    "picking its way across a boulder field": "activity",
    "stepping over a crevasse": "activity",
    "crouching low on its folded walker struts": "idle",
    "wading a fast river on its long legs": "activity",
    "climbing a terraced slope one leg at a time": "activity",
    "losing its footing on loose shale": "event",
    "sweeping the seabed with a sonar pulse": "activity",
    "lowering a sampling probe toward a vent": "activity",
    "venting a stream of ballast bubbles": "activity",
    "nosing along a sunken pipeline": "activity",
    "sending a marker beacon up to the surface": "activity",
    "drifting nose-down over a trench edge": "idle",
    "bleeding air from a slow hull breach": "idle",
    "flapping a loose hull plate on one bolt": "idle",
    "showing a faded hull name beneath scorch marks": "idle",
    "venting a thin spray of frozen coolant": "event",
    "shedding a cloud of frozen cargo": "event",
    "sagging under a heap of scavenged plating": "activity",
    "spilling torn insulation from a sheared section": "idle",
    "leaning on a buckled support strut": "idle",
    "dangling a broken drill string": "idle",
    "leaking coolant from a cracked tank": "event",
    "creaking as a girder gives way": "event",
    "showing rows of empty bunks through a split wall": "idle",
    "spinning slowly end over end": "idle",
    "trailing a cloud of glittering shards": "idle",
    "settling into a crater it made": "idle",
    "scraping along a rock as it drifts": "event",
    "trailing a twisted strip of hull skin": "event",
    "showing a twisted fin bent back on itself": "idle",
    "humming a low note through the ground": "activity",
    "revealing a carved star map along one face": "event",
    "standing perfectly upright in a tilted landscape": "idle",
    "shedding an old crust of dust in a sudden shiver": "event",
    "holding a perfect reflection of distant stars": "idle",
    "sinking an inch into the ground with a boom": "event",
    "opening onto a field of unfamiliar stars": "event",
    "rotating its inner ring with a deep grinding": "event",
    "swallowing a drifting probe": "event",
    "rippling its open surface like a pond": "activity",
    "locking its rotating sections with a clang": "event",
    "sliding its rim symbols into a new order": "activity",
    "unsealing a seam with a hiss of ancient air": "event",
    "frosting over as its contents cool": "idle",
    "knocking faintly from the inside": "event",
    "sliding a lid aside by itself": "event",
    "revealing a sleeping figure through a clearing pane": "event",
    "tumbling slowly with its cargo locks intact": "idle",
    "spinning up with a rising whine": "event",
    "projecting a slowly rotating diagram": "activity",
    "warping the dust around it into spirals": "activity",
    "drawing power from a nearby reactor in crackling arcs": "event",
    "unfolding a shell of nested plates": "event",
    "leaking a thin trickle of silvery fluid": "idle",
    "rolling uphill against the slope": "event",
    "opening a ring of tiny ports across its surface": "event",
    "hanging perfectly still at head height": "idle",
    "showing a distant world in its mirrored skin": "activity",
    "splitting along its equator": "event",
    "chiming at a pitch that rattles loose stones": "event",
    "transmitting a repeating pulse into the heavens": "activity",
    "turning its crown toward a rising star": "activity",
    "singing in a rising wind": "idle",
    "throwing out a fan of sparks from its tip": "event",
    "extending a new segment with a heavy shudder": "event",
    "answering a passing vessel's signal in a burst of static": "event",
})
TAGS[SITUATION_FIELD].update({
    "taking a volley that blows plating from its flank": "conflict_only",
    "launching a screen of decoy flares": "conflict_only",
    "limping out of a battle trailing torn debris": "conflict_only",
    "extending a long boarding gantry": "peaceful_only",
    "turning slowly with crowds at its promenade windows": "peaceful_only",
    "jinking between two pursuing patrol cutters": "conflict_only",
    "spinning its residential ring as a ferry docks": "peaceful_only",
    "opening its arboretum shutters to the sun": "peaceful_only",
    "taking in a pilgrim transport at its central dock": "peaceful_only",
    "running a festival ribbon of lights along its spokes": "peaceful_only",
    "training its gun turrets on an approaching vessel": "conflict_only",
    "loosing a warning salvo across an intruder's bow": "conflict_only",
    "aiming a great telescope mirror at a far star": "peaceful_only",
    "signing a cargo manifest on a datapad": "peaceful_only",
    "presenting sealed credentials to an envoy": "peaceful_only",
    "saluting a departing honour guard": "peaceful_only",
    "tallying stacked supply cases with a hand scanner": "peaceful_only",
    "advancing behind a deployable shield": "conflict_only",
    "kicking open a jammed bulkhead door": "conflict_only",
    "pinning down attackers from behind a barricade": "conflict_only",
    "checking a fallen comrade for a pulse": "conflict_only",
    "bagging a sample with gloved care": "peaceful_only",
    "sketching a strange fossil in a notebook": "peaceful_only",
    "brushing dust from a carved alien glyph": "peaceful_only",
    "unrolling a hand-drawn map of an alien valley": "peaceful_only",
    "haggling over a heap of salvage": "peaceful_only",
    "pegging out a homestead claim with marker posts": "peaceful_only",
    "stacking supply tanks beside a prefab hut": "peaceful_only",
    "performing a greeting rite with raised palms": "peaceful_only",
    "chanting before a carved ancestral pillar": "peaceful_only",
    "trading carved tokens across a low table": "peaceful_only",
    "daubing clan sigils onto a carved pillar": "peaceful_only",
    "blessing a departing vessel with a lifted hand": "peaceful_only",
    "grazing on a patch of lichen": "peaceful_only",
    "locking horns with a rival": "conflict_only",
    "settling down to rest on its belly": "peaceful_only",
    "standing over a fallen rover with its jaws open": "conflict_only",
    "swarming over an intruding rival": "conflict_only",
    "bracing itself to discharge its shoulder cannon": "conflict_only",
})
VALUE_NEEDS["situation"].update({
    "running out its gun batteries": frozenset(),
    "swinging its main battery onto a distant target": frozenset(),
    "holding station at the head of a battle line": frozenset({"open-space"}),
    "taking a volley that blows plating from its flank": frozenset(),
    "launching a screen of decoy flares": frozenset(),
    "limping out of a battle trailing torn debris": frozenset(),
    "hauling a string of cargo containers behind it": frozenset({"open-space"}),
    "swinging a loaded container clear on a cargo arm": frozenset(),
    "venting spent coolant in a long white stream": frozenset(),
    "easing a heavy load out of its open cargo bay": frozenset(),
    "shedding a loose container that tumbles away": frozenset({"open-space"}),
    "lumbering under the weight of its cargo racks": frozenset(),
    "extending a long boarding gantry": frozenset({"structure"}),
    "turning slowly with crowds at its promenade windows": frozenset(),
    "launching a string of small round escape pods from its flank": frozenset({"open-space"}),
    "unfolding a broad sunshield over its passenger decks": frozenset(),
    "shepherding a pair of escort fighters alongside": frozenset({"open-space"}),
    "drawing in its docking arms before departure": frozenset(),
    "unfurling a sensor array as long as its hull": frozenset(),
    "launching a marker beacon onto an asteroid": frozenset({"open-space"}),
    "mapping a cratered surface below with a fan of scanning beams": frozenset(),
    "trailing a line of sampling probes": frozenset(),
    "swinging its dish array toward a faint signal": frozenset(),
    "pulling back from a sudden debris storm": frozenset({"open-space"}),
    "thrusting hard with every engine at full": frozenset(),
    "slipping quietly out of a crowded dock": frozenset({"dock"}),
    "jinking between two pursuing patrol cutters": frozenset({"open-space"}),
    "jettisoning its cargo to gain speed": frozenset({"open-space"}),
    "hiding in the lee of a tumbling asteroid": frozenset({"open-space"}),
    "swapping its transponder plate in a hurried refit": frozenset(),
    "flexing its hull ribs with a slow pulse": frozenset(),
    "sealing a hull wound with fresh resin": frozenset(),
    "shedding a curl of old hull skin": frozenset(),
    "opening a mouth-like bay to swallow a smaller vessel": frozenset(),
    "trailing long feeding filaments behind it": frozenset({"open-space"}),
    "spawning a cluster of small seed pods": frozenset(),
    "spinning its residential ring as a ferry docks": frozenset(),
    "opening its arboretum shutters to the sun": frozenset(),
    "taking in a pilgrim transport at its central dock": frozenset({"dock"}),
    "running a festival ribbon of lights along its spokes": frozenset(),
    "sealing a breached ring section behind blast doors": frozenset(),
    "launching a stream of escape pods from one ring": frozenset(),
    "swinging a heavy gantry arm over a half-built hull": frozenset({"structure"}),
    "pouring molten ore into a slag shield": frozenset(),
    "feeding a refuelling line to a docked fuel hauler": frozenset(),
    "spitting sparks from a row of welding arms": frozenset(),
    "cutting a scrapped hull into sections": frozenset(),
    "suffering a refinery blast that tears open a tank farm": frozenset(),
    "training its gun turrets on an approaching vessel": frozenset(),
    "launching a patrol flight from its hangar bays": frozenset(),
    "sweeping the void with a cluster of sensor dishes": frozenset({"open-space"}),
    "running its searchlights along a prison block": frozenset(),
    "loosing a warning salvo across an intruder's bow": frozenset(),
    "going to alert with its blast shutters closing": frozenset(),
    "aiming a great telescope mirror at a far star": frozenset(),
    "releasing a weather probe on a slow descent": frozenset(),
    "launching a sampling probe into a planet's upper air": frozenset(),
    "running a test burst through a field coil": frozenset(),
    "lowering a climber pod along its elevator spine": frozenset(),
    "venting a seeded cloud from a row of nozzles": frozenset(),
    "giving orders over a crackling comm channel": frozenset({"gravity"}),
    "signing a cargo manifest on a datapad": frozenset({"gravity"}),
    "presenting sealed credentials to an envoy": frozenset({"gravity"}),
    "studying a tactical display with folded arms": frozenset({"gravity"}),
    "saluting a departing honour guard": frozenset({"gravity"}),
    "tallying stacked supply cases with a hand scanner": frozenset({"gravity"}),
    "running a pre-flight check on a docked lander": frozenset({"floor"}),
    "plotting a course over a holographic star chart": frozenset({"gravity"}),
    "patching a sparking power coupling": frozenset({"gravity"}),
    "climbing down from a cockpit hatch": frozenset({"floor", "structure"}),
    "coaxing a stalled engine back to life": frozenset({"gravity"}),
    "swapping a burnt-out circuit board": frozenset({"gravity"}),
    "advancing behind a deployable shield": frozenset({"gravity"}),
    "kicking open a jammed bulkhead door": frozenset({"structure"}),
    "pinning down attackers from behind a barricade": frozenset({"gravity"}),
    "checking a fallen comrade for a pulse": frozenset({"gravity"}),
    "stripping and cleaning a service weapon": frozenset({"gravity"}),
    "counting off a squad at a boarding hatch": frozenset({"structure"}),
    "bagging a sample with gloved care": frozenset({"gravity"}),
    "sketching a strange fossil in a notebook": frozenset({"gravity"}),
    "brushing dust from a carved alien glyph": frozenset({"gravity"}),
    "peering into a specimen jar": frozenset({"gravity"}),
    "dressing a wound on an injured comrade": frozenset({"gravity"}),
    "unrolling a hand-drawn map of an alien valley": frozenset({"gravity"}),
    "haggling over a heap of salvage": frozenset({"gravity"}),
    "panning a stream of grit for ore": frozenset({"ground"}),
    "hauling a tarp off a stash of contraband": frozenset({"gravity"}),
    "pegging out a homestead claim with marker posts": frozenset({"ground"}),
    "prying a valuable panel off a derelict hull": frozenset({"structure"}),
    "stacking supply tanks beside a prefab hut": frozenset({"ground"}),
    "performing a greeting rite with raised palms": frozenset({"gravity"}),
    "chanting before a carved ancestral pillar": frozenset({"gravity"}),
    "trading carved tokens across a low table": frozenset({"gravity"}),
    "daubing clan sigils onto a carved pillar": frozenset({"gravity"}),
    "sounding a long curled horn": frozenset({"gravity"}),
    "inspecting a stranger's landed vessel from a cautious distance": frozenset({"gravity", "ground"}),
    "blessing a departing vessel with a lifted hand": frozenset({"gravity"}),
    "prying open a sealed container with its tentacles": frozenset(),
    "tasting the air with a curled tentacle tip": frozenset(),
    "changing colour in slow ripples along its skin": frozenset(),
    "wrapping a tentacle around a jutting rock": frozenset({"ground"}),
    "squeezing its body through a narrow gap in the rocks": frozenset({"ground"}),
    "dragging itself forward by its tentacles": frozenset(),
    "grooming its antennae with its forelegs": frozenset(),
    "snapping its mandibles in warning": frozenset(),
    "sealing a clutch of brood sacs into a crevice": frozenset({"ground", "floor"}),
    "rearing up with its forelegs spread": frozenset(),
    "moulting out of a split old shell": frozenset(),
    "stringing silk lines between two rocks": frozenset(),
    "bursting up through the ground in a spray of rock": frozenset({"ground"}),
    "looping itself into a defensive circle": frozenset(),
    "swallowing loose stones as it moves": frozenset(),
    "preening its wing membranes": frozenset(),
    "mantling its wings over a fresh kill": frozenset(),
    "diving on prey with its wings folded": frozenset(),
    "riding a thermal in slow circles": frozenset({"sky"}),
    "shrieking a long territorial call": frozenset(),
    "landing on a jagged outcrop": frozenset({"ground"}),
    "herding a swarm of tiny swimmers into a tight ball": frozenset({"submerged"}),
    "spiralling up out of the depths after a fleeing swimmer": frozenset(),
    "sifting the silt with its snout": frozenset({"submerged"}),
    "hanging motionless in the current": frozenset({"submerged"}),
    "flaring its fins in a threat display": frozenset(),
    "darting into a crevice in the rocks": frozenset({"submerged"}),
    "oozing over a fallen cargo container": frozenset(),
    "splitting into two quivering masses": frozenset(),
    "dissolving a scrap of metal inside itself": frozenset(),
    "pulling itself up a wall in a slow sheet": frozenset({"structure"}),
    "pooling flat to slide under a door": frozenset({"structure", "gravity"}),
    "sprouting a dozen probing pseudopods": frozenset(),
    "unfurling a new frond toward the sun": frozenset(),
    "releasing a burst of spores": frozenset(),
    "closing its petals around a trapped scuttler": frozenset(),
    "creeping a tendril across the ground": frozenset({"ground"}),
    "cracking a rock with a swelling root": frozenset({"ground"}),
    "budding a cluster of glassy new shoots": frozenset(),
    "grazing on a patch of lichen": frozenset({"ground"}),
    "snorting and tossing its head in warning": frozenset(),
    "leading a calf across open ground": frozenset({"ground"}),
    "rolling in the dust to scratch its back": frozenset({"ground"}),
    "locking horns with a rival": frozenset(),
    "settling down to rest on its belly": frozenset(),
    "stalking low through tall growth": frozenset({"ground"}),
    "sniffing a fresh trail on the ground": frozenset({"ground"}),
    "dragging a kill back toward its den": frozenset(),
    "leaping onto a cargo container with its claws spread": frozenset(),
    "standing over a fallen rover with its jaws open": frozenset(),
    "sharpening its claws on a rock": frozenset(),
    "grazing on a drifting ice cloud": frozenset({"open-space"}),
    "spreading a gauzy membrane as wide as a hangar": frozenset({"open-space"}),
    "drifting alongside a passing hull": frozenset({"open-space"}),
    "curling into a ball as a debris storm passes": frozenset({"open-space"}),
    "calving a small bud from its side": frozenset(),
    "creeping across a rock on its many arms": frozenset(),
    "prying a shell open with its arms": frozenset(),
    "regrowing a severed spine": frozenset(),
    "spinning on its axis to face a threat": frozenset(),
    "clamping itself flat against a boulder": frozenset({"ground"}),
    "everting its stomach over its prey": frozenset(),
    "grinding a boulder down in its jaws": frozenset({"ground"}),
    "licking a vein of salt from a cliff": frozenset({"ground"}),
    "swallowing a fist-sized gemstone": frozenset(),
    "chewing through a girder": frozenset({"structure"}),
    "spitting out a stream of chewed rubble": frozenset(),
    "passing thick nectar mouth to mouth along a line": frozenset(),
    "building a resin tower grain by grain": frozenset(),
    "forming a living bridge across a gap": frozenset(),
    "guarding the mouth of its nest in ranks": frozenset({"floor"}),
    "swarming over an intruding rival": frozenset(),
    "carrying larvae to a deeper chamber": frozenset(),
    "shifting its skin to match the rock beside it": frozenset(),
    "unfolding from what looked like a cargo container": frozenset(),
    "luring prey with a flower-like frond": frozenset(),
    "holding perfectly still among the debris": frozenset(),
    "peeling away from a wall it was mimicking": frozenset({"structure"}),
    "copying the outline of a nearby suited figure": frozenset(),
    "straining a cloud of drifting motes": frozenset(),
    "closing into a tight sphere": frozenset(),
    "streaming through a broken vent": frozenset({"structure"}),
    "thinning into a wide feeding veil": frozenset(),
    "clotting around a leaking pipe": frozenset({"structure"}),
    "passing a nutrient bulb from rider to host": frozenset(),
    "separating briefly into two bodies": frozenset(),
    "turning its two heads in opposite directions": frozenset(),
    "shielding its smaller partner with its shell": frozenset(),
    "rejoining its partner with a wet click": frozenset(),
    "feeding its partner a strip of lichen": frozenset(),
    "splitting a cyst to free a hatchling": frozenset(),
    "pulsing as a new brood ripens inside": frozenset(),
    "sealing a brood chamber with fresh resin": frozenset(),
    "releasing a cloud of tiny larvae": frozenset(),
    "swelling over a trapped scavenger": frozenset(),
    "warming its brood with a slow shiver": frozenset(),
    "condensing into a shape that mimics a figure": frozenset(),
    "lifting a cargo container in both arms": frozenset(),
    "bracing itself to discharge its shoulder cannon": frozenset(),
    "shouldering aside a wrecked vehicle": frozenset({"floor", "vast"}),
    "venting heat from its back radiators": frozenset(),
    "stomping deep prints into soft ground": frozenset({"ground"}),
    "hammering a support pylon into the ground": frozenset({"ground"}),
    "sweeping a doorway with a scanning beam": frozenset({"structure"}),
    "sounding a shrill alarm": frozenset(),
    "swivelling its sensor head toward a sound": frozenset(),
    "deploying a pair of armoured shutters": frozenset(),
    "projecting a flickering warning glyph": frozenset(),
    "standing powered down beside a gate": frozenset(),
    "grinding up a steep scree slope": frozenset({"ground"}),
    "fording a shallow stream in a spray of water": frozenset({"ground", "shoreline"}),
    "towing a stalled rover behind it": frozenset({"ground"}),
    "churning its wheels deep in mud": frozenset({"ground"}),
    "laying a line of survey stakes behind it": frozenset({"ground"}),
    "cresting a dune with its wheels spinning": frozenset({"ground"}),
    "skating across a frozen plain": frozenset({"ground"}),
    "blasting a ring of dust out from under its skirt": frozenset({"ground"}),
    "swerving hard around a rock pillar": frozenset({"ground"}),
    "skimming over a river in a sheet of spray": frozenset({"ground"}),
    "settling onto its landing pads": frozenset({"ground"}),
    "racing a rival skimmer across a salt flat": frozenset({"ground"}),
    "firing its retro-rockets above a landing site": frozenset({"sky", "ground"}),
    "deploying a parachute cluster": frozenset({"sky"}),
    "unfolding a solar array after touchdown": frozenset({"ground"}),
    "blowing its hatch open with explosive bolts": frozenset({"structure"}),
    "sitting scorched and smoking after a hard landing": frozenset({"ground"}),
    "unfolding its boarding steps to the ground": frozenset({"ground"}),
    "picking its way across a boulder field": frozenset({"ground"}),
    "stepping over a crevasse": frozenset({"ground"}),
    "crouching low on its folded walker struts": frozenset({"ground", "floor"}),
    "wading a fast river on its long legs": frozenset({"ground"}),
    "climbing a terraced slope one leg at a time": frozenset({"ground"}),
    "losing its footing on loose shale": frozenset({"ground"}),
    "sweeping the seabed with a sonar pulse": frozenset({"submerged"}),
    "lowering a sampling probe toward a vent": frozenset({"submerged"}),
    "venting a stream of ballast bubbles": frozenset({"submerged"}),
    "nosing along a sunken pipeline": frozenset({"submerged"}),
    "sending a marker beacon up to the surface": frozenset({"submerged"}),
    "drifting nose-down over a trench edge": frozenset({"submerged"}),
    "bleeding air from a slow hull breach": frozenset({"structure"}),
    "flapping a loose hull plate on one bolt": frozenset(),
    "showing a faded hull name beneath scorch marks": frozenset(),
    "venting a thin spray of frozen coolant": frozenset(),
    "shedding a cloud of frozen cargo": frozenset({"open-space"}),
    "sagging under a heap of scavenged plating": frozenset(),
    "spilling torn insulation from a sheared section": frozenset(),
    "leaning on a buckled support strut": frozenset({"structure"}),
    "dangling a broken drill string": frozenset(),
    "leaking coolant from a cracked tank": frozenset(),
    "creaking as a girder gives way": frozenset({"structure"}),
    "showing rows of empty bunks through a split wall": frozenset(),
    "spinning slowly end over end": frozenset({"open-space"}),
    "trailing a cloud of glittering shards": frozenset({"open-space"}),
    "settling into a crater it made": frozenset({"ground"}),
    "scraping along a rock as it drifts": frozenset(),
    "trailing a twisted strip of hull skin": frozenset(),
    "showing a twisted fin bent back on itself": frozenset(),
    "humming a low note through the ground": frozenset({"ground"}),
    "revealing a carved star map along one face": frozenset(),
    "standing perfectly upright in a tilted landscape": frozenset({"ground"}),
    "shedding an old crust of dust in a sudden shiver": frozenset(),
    "holding a perfect reflection of distant stars": frozenset(),
    "sinking an inch into the ground with a boom": frozenset({"ground"}),
    "opening onto a field of unfamiliar stars": frozenset(),
    "rotating its inner ring with a deep grinding": frozenset(),
    "swallowing a drifting probe": frozenset(),
    "rippling its open surface like a pond": frozenset(),
    "locking its rotating sections with a clang": frozenset(),
    "sliding its rim symbols into a new order": frozenset(),
    "unsealing a seam with a hiss of ancient air": frozenset(),
    "frosting over as its contents cool": frozenset(),
    "knocking faintly from the inside": frozenset(),
    "sliding a lid aside by itself": frozenset(),
    "revealing a sleeping figure through a clearing pane": frozenset(),
    "tumbling slowly with its cargo locks intact": frozenset({"open-space"}),
    "spinning up with a rising whine": frozenset(),
    "projecting a slowly rotating diagram": frozenset(),
    "warping the dust around it into spirals": frozenset(),
    "drawing power from a nearby reactor in crackling arcs": frozenset(),
    "unfolding a shell of nested plates": frozenset(),
    "leaking a thin trickle of silvery fluid": frozenset(),
    "rolling uphill against the slope": frozenset({"ground"}),
    "opening a ring of tiny ports across its surface": frozenset(),
    "hanging perfectly still at head height": frozenset(),
    "showing a distant world in its mirrored skin": frozenset(),
    "splitting along its equator": frozenset(),
    "chiming at a pitch that rattles loose stones": frozenset(),
    "transmitting a repeating pulse into the heavens": frozenset(),
    "turning its crown toward a rising star": frozenset(),
    "singing in a rising wind": frozenset(),
    "throwing out a fan of sparks from its tip": frozenset(),
    "extending a new segment with a heavy shudder": frozenset(),
    "answering a passing vessel's signal in a burst of static": frozenset(),
})
VALUE_STANCES[SITUATION_FIELD].update({
    "diving on prey with its wings folded": frozenset({"flies"}),
    "riding a thermal in slow circles": frozenset({"flies"}),
    "scooping up a swarm of tiny fliers in its gaping mouth": frozenset({"flies"}),
    "wheeling away as a smaller hunter snaps at its wing": frozenset({"flies"}),
    "bursting up through a bank of cloud": frozenset({"flies"}),
    "folding both wings and plunging through a bank of cloud": frozenset({"flies"}),
    "gliding at the head of a small flock of its own kind": frozenset({"flies"}),
    "drifting asleep on outspread wings": frozenset({"flies"}),
    "ramming a rival with the rim of its shell": frozenset({"swims"}),
    "bursting up out of the silt in a brown cloud": frozenset({"swims"}),
    "rowing itself over the sea floor with its flippers": frozenset({"swims"}),
    "herding a swarm of tiny swimmers into a tight ball": frozenset({"swims"}),
    "spiralling up out of the depths after a fleeing swimmer": frozenset({"swims"}),
    "hanging motionless in the current": frozenset({"swims"}),
    "darting into a crevice in the rocks": frozenset({"swims"}),
    "settling down to rest on its belly": frozenset({"rests"}),
    "standing powered down beside a gate": frozenset({"rests"}),
    "grinding up a steep scree slope": frozenset({"rolls"}),
    "fording a shallow stream in a spray of water": frozenset({"rolls"}),
    "towing a stalled rover behind it": frozenset({"rolls"}),
    "churning its wheels deep in mud": frozenset({"rolls"}),
    "laying a line of survey stakes behind it": frozenset({"rolls"}),
    "cresting a dune with its wheels spinning": frozenset({"rolls"}),
    "skating across a frozen plain": frozenset({"hovers"}),
    "blasting a ring of dust out from under its skirt": frozenset({"hovers"}),
    "swerving hard around a rock pillar": frozenset({"hovers"}),
    "skimming over a river in a sheet of spray": frozenset({"hovers"}),
    "settling onto its landing pads": frozenset({"hovers"}),
    "racing a rival skimmer across a salt flat": frozenset({"hovers"}),
    "picking its way across a boulder field": frozenset({"walks"}),
    "stepping over a crevasse": frozenset({"walks"}),
    "crouching low on its folded walker struts": frozenset({"walks"}),
    "wading a fast river on its long legs": frozenset({"walks"}),
    "climbing a terraced slope one leg at a time": frozenset({"walks"}),
    "losing its footing on loose shale": frozenset({"walks"}),
    "venting a stream of ballast bubbles": frozenset({"swims"}),
})


# ---------------------------------------------------------------------------
# 0.8.0 -- what placement and place state need of the place, and what they rule out
# ---------------------------------------------------------------------------

OMITTED_POOLS = OMITTED_POOLS | frozenset(
    ("variant", key) for key, values in VARIANT_POOLS.items() if not values and key in KINDS
)

# A variant's open garment leaves the face bare, so it needs air like the suits
# beside it; a worn make is worn, so a pristine condition never meets it.
VALUE_NEEDS["material"].update({
    value: frozenset({"air"})
    for value in _VARIANT_MATERIAL["spacefarer"] + _VARIANT_MATERIAL["alien people"]
})
_add_traits("material", {
    value: ("worn-material",)
    for value in (
        "dented cargo-grade hull plate", "bolted-on scavenged armour plating", "riveted scrap-iron sheeting",
        "home-welded scrap plating", "chipped surplus armour casing", "threadbare travel cloak",
        "torch-cut hull plate", "oil-stained work coverall",
    )
})

_FLOOR_ROOM = frozenset({"floor", "structure"})
#: Every placement and state declares its need, so a value authored under two keys
#: never takes the union of their defaults.
VALUE_NEEDS["staging"] = {
    "some distance away": frozenset(),
    "far off against the stars": frozenset({"open-space"}),
    "far out in the open void": frozenset({"open-space"}),
    "between two drifting asteroids": frozenset({"open-space", "dust"}),
    "beside a tumbling chunk of rock": frozenset({"open-space", "dust"}),
    "well clear of a slowly turning wreck": frozenset({"open-space"}),
    "high above the curve of the world": frozenset({"near-world"}),
    "far out along the orbital lane": frozenset({"near-world"}),
    "beside a docking gantry": frozenset({"dock", "structure"}),
    "near a cluster of station modules": frozenset({"structure", "open-space"}),
    "far off between towering cloud walls": frozenset({"cloud-deck"}),
    "well above the rolling clouds": frozenset({"cloud-deck"}),
    "beside a towering column of cloud": frozenset({"cloud-deck"}),
    "low over a broad bank of cloud": frozenset({"cloud-deck"}),
    "at the far edge of the landing platform": frozenset({"floor", "dock"}),
    "at the far edge of the mooring deck": frozenset({"floor", "dock"}),
    "beside a coiled fuelling hose": frozenset({"floor", "dock"}),
    "beside a squat mooring bollard": frozenset({"floor", "dock"}),
    "beside a drum of wound cable": frozenset({"floor", "dock"}),
    "beneath an overhead pipe gantry": frozenset({"floor", "dock", "structure"}),
    "on an overhanging limestone ledge": frozenset({"ground", "shoreline"}),
    "on a crusted silica shelf": frozenset({"ground", "shoreline"}),
    "beside a rack of harvesting baskets": _FLOOR_ROOM | {"life"},
    "on a wet steel walkway": _FLOOR_ROOM,
    "beside a bundle of thick lift cables": _FLOOR_ROOM,
    "on a narrow maintenance catwalk": _FLOOR_ROOM,
    "beside a stack of cargo containers": frozenset({"floor"}),
    **{v: frozenset({"ground"}) for v in _STG_SURFACE if v not in _STG_SOME},
    "at the water's edge": frozenset({"ground", "shoreline"}),
    "far along the shoreline": frozenset({"ground", "shoreline"}),
    **{v: frozenset({"submerged"}) for v in _STG_DEEP if v not in _STG_SOME},
    "beside a towering vent chimney": frozenset({"submerged"}),
    "at the far end of the cavern": frozenset({"ground"}),
    "on a broad ledge above the floor": frozenset({"ground"}),
    "beside a thick ice column": frozenset({"ground", "cold"}),
    "at the foot of a frozen cascade": frozenset({"ground", "cold"}),
    "beside a cluster of giant crystals": frozenset({"ground"}),
    "at the foot of a crystal wall": frozenset({"ground"}),
    "at the far end of the concourse": _FLOOR_ROOM,
    "beside a planter of colony crops": _FLOOR_ROOM,
    "in front of a row of shuttered stalls": _FLOOR_ROOM,
    "partway up a broad ramp": _FLOOR_ROOM,
    "at the far edge of the landing pad": frozenset({"ground"}),
    **{v: _FLOOR_ROOM for v in _STG_INTERIOR},
    "partway along a narrow gantry": _FLOOR_ROOM,
    "between two rows of growing racks": _FLOOR_ROOM | {"life"},
    **{v: _FLOOR_ROOM for place in ("megacity thoroughfare", "megacity tower rooftop", "crowded alien bazaar",
                                    "prison colony yard", "dockside spacer cantina", "megacity back alley",
                                    "cloning vat chamber", "undersea habitat gallery")
       for v in STAGING_POOLS[place] if v not in _STG_SOME + ("beside a stack of cargo containers",)},
    **{v: frozenset({"ground"}) for place in ("giant frond thicket", "ruined alien temple complex",
                                              "starship breaking yard", "field of fallen war mechs")
       for v in STAGING_POOLS[place] if v not in _STG_SOME},
}
VALUE_NEEDS["aspect"] = {
    "in a gusting wind": frozenset({"sky", "air"}),
    "beneath a gathering storm": frozenset({"sky", "air"}),
    "in a howling dust storm": frozenset({"sky", "dust", "air"}),
    "under a fall of fine ash": frozenset({"sky", "dust", "air"}),
    "in driving rain": frozenset({"sky", "water", "air"}),
    "in a warm drizzle": frozenset({"sky", "life", "air"}),
    "in swirling methane snow": frozenset({"sky", "cold", "air"}),
    "in a fierce ice storm": frozenset({"sky", "cold", "air"}),
    **{v: frozenset({"ground"}) for v in _ASP_GROUND},
    "cracked by recent quakes": frozenset({"ground"}),
    "crackling with forked blue discharges": frozenset({"cloud-deck"}),
    "with broken cryogenic sleeper pods tipped across the floor": _FLOOR_ROOM,
    "veiled in rising coolant vapour": _FLOOR_ROOM,
    "rimed with fresh frost": frozenset({"ground", "cold"}),
    "half-buried in drifted dust": frozenset({"ground", "dust"}),
    **{v: frozenset({"open-space"}) for v in _ASP_ORBIT},
    "busy with orbital traffic": frozenset({"near-world"}),
    "under quarantine, cordoned off by warning beacons": frozenset({"near-world"}),
    **{v: frozenset({"cloud-deck"}) for v in _ASP_CLOUD},
    **{v: frozenset({"submerged"}) for v in _ASP_DEEP},
    **{v: _FLOOR_ROOM for v in _ASP_ROOM + _ASP_CONCOURSE},
    "overgrown with creeping vines": _FLOOR_ROOM | {"life"},
    "in a steady downpour": frozenset({"sky", "floor", "structure"}),
    "slick with recent rain": frozenset({"sky", "floor", "structure"}),
    "under lockdown, with every gate sealed": _FLOOR_ROOM,
    "strewn with sodden scraps of packaging": frozenset({"sky", "floor", "structure"}),
    "shrouded in steam from its vents": frozenset({"sky", "floor", "structure"}),
}
#: Frost here is the room's state after a leak, not a need of the place; the
#: affordance lint reads "frost" as a cold place.
AFFORDANCE_ALLOWLIST = AFFORDANCE_ALLOWLIST | frozenset({"frosted over after a coolant leak"})

#: An act that leaves the ground cannot be done beside a survey beacon.
_OFF_GROUND = frozenset({"floats", "orbits", "flies", "falls", "swims"})
_add_traits(SITUATION_FIELD, {
    value: ("off-ground",) for value, stances in VALUE_STANCES[SITUATION_FIELD].items()
    if stances and stances <= _OFF_GROUND
})
_STG_COVER = (
    "beside a tumbling chunk of rock", "beside a docking gantry", "near a cluster of station modules",
    "beside a stack of cargo containers", "beside a half-buried survey beacon", "beside a towering rock pinnacle",
    "beside a towering vent chimney", "beside a thick ice column", "beside a cluster of giant crystals",
    "beside a planter of colony crops", "in a far corner of the compartment", "just inside the hatch",
    "beside a bank of consoles", "between two rows of growing racks",
    "beside a steaming vent grate", "beside a cluster of antenna masts", "in front of a squat vent stack",
    "beside a heaped market stall", "beneath a striped awning", "between two arching roots",
    "beside a round gaming table", "just inside the entrance", "beside a stack of stripped engine parts",
    "between two leaning pillars",
)
_add_traits("staging", {
    value: ("ground-staging",) for value, needs in VALUE_NEEDS["staging"].items()
    if needs & {"ground", "floor", "shoreline"}
})
_add_traits("staging", {value: ("cover-staging",) for value in _STG_COVER})
_add_traits("kind", {kind: ("big-kind",) for kind in ("starship", "space station", "celestial body", "wreck")})
_add_traits("aspect", {
    v: ("weather-aspect",) for v in _ASP_SKY + ("in a steady downpour", "torn by a passing storm", "in a howling wind",
                                                 "thick with driving hail", "swept by a solar storm")
})
_add_traits(CONTEXT_FIELD, {v: ("weather-context",) for v in (
    "curtain of dust across the stars", "towering wall of storm cloud", "lightning front below",
    "column of dust on the horizon",
)})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("off-ground", "ground-staging"),
    ("large-scale", "cover-staging"),
    ("big-kind", "cover-staging"),
    ("weather-context", "weather-aspect"),
)
_TRAIT_REASONS.update({
    "off-ground|ground-staging": "a subject adrift, aloft or swimming is not standing beside a landmark",
    "large-scale|cover-staging": "a huge subject is not screened by a console or a beacon",
    "big-kind|cover-staging": "a ship, a station or a world is not screened by a console or a beacon",
    "weather-context|weather-aspect": "the context already says what the weather is doing",
})
# The variant word says what its looks say, so it carries their traits and the
# same rules rule it out. Colour traits stay behind.
_COLOUR_TRAITS = frozenset({"self-coloured", "states-a-colour"})
# The mended plating is worn plating; the #513 word list does not name it.
_add_traits("material", {"plating mended with welded sheet": ("worn-material",)})
for _field, _owners in VALUE_VARIANTS.items():
    for _value, _variants in _owners.items():
        _inherited = tuple(sorted(set(VALUE_TRAITS.get(_field, {}).get(_value, ())) - _COLOUR_TRAITS))
        if _inherited:
            _add_traits("variant", {v: _inherited for v in _variants})


# Round XXXII -- an act that names its own place needs that place (_PLACE_TOKENS).
_add_needs(SITUATION_FIELD, {
    **{v: frozenset({"corridor"}) for v in (
        "hauling a stretcher through a smoking corridor",
        "carrying a child through a smoke-filled corridor",
        "stalking prey through the corridors",
        "sweeping a corridor with its optics",
        "rolling along a corridor on a maintenance run",
        "ascending a maintenance shaft",
    )},
    **{v: frozenset({"bulkhead"}) for v in (
        "holding an airlock door shut against boarders",
        "hauling a jammed blast door open",
        "cutting through a jammed airlock with a plasma cutter",
        "shouldering a buckling bulkhead back into place",
        "taking cover behind a buckled bulkhead",
        "burying its fist in a bulkhead",
        "leading a boarding party through a cut hatch",
        "kicking open a jammed bulkhead door",
        "beckoning urgently toward an open airlock",
        "sliding a shrouded body into an open airlock as mourners kneel",
        "straining to seal a hatch against a howling decompression",
        "fighting a flooding compartment",
        "seeping through a bulkhead in slow tendrils",
        "counting off a squad at a boarding hatch",
        "skidding to a stop against a bulkhead",
        "clearing debris from a blocked hatch",
        "dropping down out of an open ceiling vent",
        "forcing a jammed hatch open with a pry bar",
        "hauling a jammed hatch open",
        "sealing a hull breach with a foam sprayer",
        "strapping into a seat",
        "grabbing a handhold as the deck lurches",
        "prying open a hatch",
        "waiting beside a sealed hatch",
    )},
    **{v: frozenset({"gantry"}) for v in (
        "running through a collapsing gantry",
        "picking itself up beside a collapsed gantry",
    )},
    **{v: frozenset({"asteroids"}) for v in (
        "fleeing through an asteroid field",
    )},
    **{v: frozenset({"nebula"}) for v in (
        "emerging from a nebula",
    )},
    **{v: frozenset({"canyon"}) for v in (
        "scraping along a canyon wall",
        "pulling up hard out of a canyon dive",
        "soaring above a canyon on its gravlift pods",
    )},
    **{v: frozenset({"dune"}) for v in (
        "climbing a dune ridge at full throttle",
        "cresting a dune with its wheels spinning",
    )},
    **{v: frozenset({"salt"}) for v in (
        "racing a rival skimmer across a salt flat",
    )},
    **{v: frozenset({"shoreline"}) for v in (
        "skimming over a river in a sheet of spray",
        "wading a fast river on its long legs",
    )},
    **{v: frozenset({"cold"}) for v in (
        "skating across a frozen plain",
    )},
    **{v: frozenset({"shrine"}) for v in (
        "chanting before a carved ancestral pillar",
        "daubing clan sigils onto a carved pillar",
    )},
    **{v: frozenset({"dock"}) for v in (
        "swarming up a docking spar",
    )},
    **{v: frozenset({"structure"}) for v in (
        "standing powered down beside a gate",
        "trading shots across an open bay",
        "wrapping itself around a flickering light fitting",
    )},
    **{v: frozenset({"floor"}) for v in (
        "surging over a barricade in one wave",
        "leaping onto a cargo container with its claws spread",
        "oozing over a fallen cargo container",
        "shouldering aside a wrecked vehicle",
    )},
    **{v: frozenset({"ground"}) for v in (
        "dragging a kill back toward its den",
        "stringing silk lines between two rocks",
        "releasing a spread of survey probes over the plain",
        "tipping one lift pod over a volcanic vent",
        "waiting at the edge of the clearing",
        "pulling up beside a supply dome",
    )},
    **{v: frozenset({"vast"}) for v in (
        "cutting through a dust storm at low altitude",
        "skimming through an ash plume to take samples",
        "shaking in the turbulence above a storm",
        "burning through re-entry in a sheath of plasma",
    )},
})


# Round XXXII -- the new subjects' acts and traits.
SITUATION_TIERS.update({
    "clamping itself flat as debris streaks past": "event",
    "clinging on as plasma bolts streak past": "event",
    "crawling out of a jagged hole in the plating": "event",
    "chasing a smaller robot across the plating": "event",
    "pulling a stranded spacewalker back to the hull": "event",
    "prying a blinking mine off the plating": "event",
    "gripping the plating as the engines flare": "event",
    "peeling back a buckled hull plate": "activity",
    "welding a seam in the plating with a blinding arc": "activity",
    "climbing over the rim of a starship's engine bell": "activity",
    "sweeping a sensor beam along the plating": "activity",
    "carrying a spare hull plate on its back": "activity",
    "scraping frost off a viewport": "activity",
    "bolting an antenna mast onto the plating": "activity",
    "clamping down a loose cargo container": "activity",
    "scanning a jagged impact crater in the plating": "activity",
    "unbolting a cracked sensor dome from the plating": "activity",
    "clinging motionless with its lights dimmed": "idle",
    "scooping up a swarm of tiny fliers in its gaping mouth": "event",
    "wheeling away as a smaller hunter snaps at its wing": "event",
    "bursting up through a bank of cloud": "event",
    "folding both wings and plunging through a bank of cloud": "event",
    "sheltering a calf beneath one outspread wing": "activity",
    "gliding at the head of a small flock of its own kind": "activity",
    "drifting asleep on outspread wings": "idle",
    "pulling its head into its shell as a hunter strikes": "event",
    "ramming a rival with the rim of its shell": "event",
    "bursting up out of the silt in a brown cloud": "event",
    "ripping up a clump of luminous weed in its mouth": "event",
    "nibbling a stalk of luminous weed": "activity",
    "carrying a garden of luminous polyps on its shell": "activity",
    "rowing itself over the sea floor with its flippers": "activity",
    "resting half buried in silt with its eyes showing": "idle",
    "slicing through a wrecked starship with a long energy blade": "event",
    "bracing behind a battered shield as plasma bolts burst against it": "event",
    "streaking through wreckage with its back thrusters blazing": "event",
    "firing twin arm cannons at an attacking starship": "event",
    "tearing the engine off an attacking starship": "event",
    "bursting out through the side of an exploding starship": "event",
    "twisting aside as a missile streaks past its shoulder": "event",
    "firing a volley of missiles from its shoulder launchers": "event",
    "punching through the armour of an attacking starship": "event",
    "shielding a small starship from a storm of debris": "event",
    "cutting a spinning asteroid in half with an energy blade": "event",
    "diving head first toward a burning starship": "event",
    "charging forward with an energy lance levelled": "event",
    "pushing a crippled starship clear of a debris field": "activity",
    "drawing a long energy blade from its back": "activity",
    "levelling a long rifle at a distant starship": "activity",
    "kicking off a drifting asteroid": "activity",
    "carrying a rescued escape pod against its chest": "activity",
    "flying at the head of a wedge of small fighter starships": "activity",
    "drifting lifeless among wreckage with its eyes dark": "idle",
    "floating guard beside a huge starship": "idle",
    "firing one enormous beam of light out of its largest crater": "event",
    "firing its gun towers at a swarm of tiny attacking starships": "event",
    "shuddering as explosions ripple across its craters": "event",
    "launching a stream of tiny starships like specks of light": "event",
    "swallowing a tiny captured starship into its hangar mouth": "event",
    "breaking open along a molten crack that splits it in two": "event",
    "blasting itself out of orbit on a cluster of colossal engines": "event",
    "being struck by a huge tumbling asteroid": "event",
    "pouring a river of molten rock out of a broken crater": "event",
    "flaring every one of its windows alight at once": "event",
    "dwarfing a passing fleet of tiny starships": "activity",
    "drawing in a long line of tiny cargo starships": "activity",
    "sweeping a searchlight beam across a tiny drifting starship": "activity",
    "shedding a long stream of grey dust and broken rock": "activity",
    "opening a pair of vast armoured gates in its surface": "activity",
    "raising a shimmering energy shield around itself": "activity",
    "bleeding a plume of white vapour from a punctured crater": "activity",
    "towing a tiny wrecked starship on a tractor beam": "activity",
    "eclipsing a blazing star": "idle",
    "hanging dark and silent with a single window alight": "idle",
    "turning slowly to show the city hollowed into its far side": "idle",
    "shielding a spacewalker from streaking debris": "event",
    "plugging a split seam as vapour pours out of it": "event",
    "lunging at an armoured raider": "event",
    "snarling over a fallen armoured raider": "event",
    "biting a small survey drone in half": "event",
    "lowering its head to scan a trail": "activity",
    "standing guard over a wounded salvager": "activity",
    "pulling a trapped miner out of fallen rubble": "event",
    "shaking a cloud of dust from its plating": "idle",
    "curling up around a heat vent to recharge": "idle",
    "shoving a metal supply case twice its size": "activity",
    "leaping over a wide crack in the ground": "event",
    "wrenching open the hull of a crippled starship": "event",
    "bolting a hull plate onto a half-built starship": "activity",
    "lifting a dead engine block out of a wreck": "activity",
    "crossing a starship's hull on magnetic clamps": "activity",
    "catching a tumbling escape pod in both hands": "event",
    "launching off a hull on a burst of plasma": "event",
    "slicing a wrecked hull apart with a plasma cutter": "activity",
    "boosting through tumbling wreckage with its thrusters flaring": "event",
    "trailing a slow stream of broken plating": "event",
    "turning slowly around a small white star": "idle",
    "being swarmed by tiny construction starships": "activity",
    "dwarfing a passing fleet of starships": "idle",
    "venting a plume of molten rock from a breached section": "event",
    "splitting open along a seam of molten metal": "event",
    "powering up section by section after a long silence": "event",
    "casting its outline across the face of a star": "activity",
    "drawing a stream of plasma off a nearby star": "event",
    "easing to a stop beside a crowded platform": "activity",
    "racing along an elevated guideway": "activity",
    "fending off raiders climbing over its roof": "event",
    "throwing up a curtain of grit as it brakes": "event",
    "leaping a gap blown in its guideway": "event",
    "punching through a barricade across its guideway": "event",
    "leaning into a long curve at full speed": "activity",
    "letting a stream of passengers down onto the platform": "activity",
    "jolting as its rear carriage breaks loose": "event",
    "pulling a string of sealed freight wagons": "activity",
    "being looked over by a flight of repair drones": "activity",
    "braking hard as a signal beacon flashes red": "event",
    "waiting with its boarding steps lowered": "activity",
    "shuddering as an explosion rips through its rear carriage": "event",
    "hauling a stalled engine behind it": "activity",
    "hurtling past a burning signal mast": "event",
    "jolting to a halt as a stray beast bolts past": "event",
    "lurching as one side loses power": "event",
    "swerving around a startled courier": "event",
    "chirping an alarm at a sleeping mechanic": "activity",
    "engulfing a tumbling escape pod whole": "event",
    "veering away as a starship's engines flare": "event",
    "swirling around a startled technician": "event",
    "closing over a struggling crewman's helmet": "event",
    "venting coolant steam along the platform": "activity",
    "standing cold and silent with its windows smashed": "idle",
    "crackling with arcs along its guide coils": "activity",
    "outrunning a pursuing patrol drone": "event",
    "swerving as a courier drone cuts across its path": "event",
    "rocking as a plasma bolt scores its flank": "event",
})
TAGS[SITUATION_FIELD].update({
    "lunging at an armoured raider": "conflict_only",
    "snarling over a fallen armoured raider": "conflict_only",
    "biting a small survey drone in half": "conflict_only",
    "lowering its head to scan a trail": "neutral",
    "standing guard over a wounded salvager": "neutral",
    "pulling a trapped miner out of fallen rubble": "neutral",
    "shaking a cloud of dust from its plating": "neutral",
    "curling up around a heat vent to recharge": "neutral",
    "shoving a metal supply case twice its size": "neutral",
    "leaping over a wide crack in the ground": "neutral",
    "wrenching open the hull of a crippled starship": "neutral",
    "bolting a hull plate onto a half-built starship": "neutral",
    "lifting a dead engine block out of a wreck": "neutral",
    "crossing a starship's hull on magnetic clamps": "neutral",
    "clamping itself flat as debris streaks past": "neutral",
    "clinging on as plasma bolts streak past": "neutral",
    "crawling out of a jagged hole in the plating": "neutral",
    "chasing a smaller robot across the plating": "neutral",
    "pulling a stranded spacewalker back to the hull": "neutral",
    "prying a blinking mine off the plating": "neutral",
    "gripping the plating as the engines flare": "neutral",
    "peeling back a buckled hull plate": "neutral",
    "welding a seam in the plating with a blinding arc": "neutral",
    "climbing over the rim of a starship's engine bell": "neutral",
    "sweeping a sensor beam along the plating": "neutral",
    "carrying a spare hull plate on its back": "neutral",
    "scraping frost off a viewport": "neutral",
    "bolting an antenna mast onto the plating": "neutral",
    "clamping down a loose cargo container": "neutral",
    "scanning a jagged impact crater in the plating": "neutral",
    "unbolting a cracked sensor dome from the plating": "neutral",
    "clinging motionless with its lights dimmed": "neutral",
    "scooping up a swarm of tiny fliers in its gaping mouth": "neutral",
    "wheeling away as a smaller hunter snaps at its wing": "neutral",
    "bursting up through a bank of cloud": "neutral",
    "folding both wings and plunging through a bank of cloud": "neutral",
    "sheltering a calf beneath one outspread wing": "neutral",
    "gliding at the head of a small flock of its own kind": "neutral",
    "drifting asleep on outspread wings": "neutral",
    "pulling its head into its shell as a hunter strikes": "neutral",
    "ramming a rival with the rim of its shell": "neutral",
    "bursting up out of the silt in a brown cloud": "neutral",
    "ripping up a clump of luminous weed in its mouth": "neutral",
    "nibbling a stalk of luminous weed": "neutral",
    "carrying a garden of luminous polyps on its shell": "neutral",
    "rowing itself over the sea floor with its flippers": "neutral",
    "resting half buried in silt with its eyes showing": "neutral",
    "slicing through a wrecked starship with a long energy blade": "neutral",
    "bracing behind a battered shield as plasma bolts burst against it": "conflict_only",
    "streaking through wreckage with its back thrusters blazing": "neutral",
    "firing twin arm cannons at an attacking starship": "conflict_only",
    "tearing the engine off an attacking starship": "conflict_only",
    "bursting out through the side of an exploding starship": "conflict_only",
    "twisting aside as a missile streaks past its shoulder": "conflict_only",
    "firing a volley of missiles from its shoulder launchers": "conflict_only",
    "punching through the armour of an attacking starship": "conflict_only",
    "shielding a small starship from a storm of debris": "neutral",
    "cutting a spinning asteroid in half with an energy blade": "neutral",
    "diving head first toward a burning starship": "neutral",
    "charging forward with an energy lance levelled": "conflict_only",
    "pushing a crippled starship clear of a debris field": "neutral",
    "drawing a long energy blade from its back": "neutral",
    "levelling a long rifle at a distant starship": "conflict_only",
    "kicking off a drifting asteroid": "neutral",
    "carrying a rescued escape pod against its chest": "neutral",
    "flying at the head of a wedge of small fighter starships": "neutral",
    "drifting lifeless among wreckage with its eyes dark": "neutral",
    "floating guard beside a huge starship": "neutral",
    "firing one enormous beam of light out of its largest crater": "conflict_only",
    "firing its gun towers at a swarm of tiny attacking starships": "conflict_only",
    "shuddering as explosions ripple across its craters": "conflict_only",
    "launching a stream of tiny starships like specks of light": "neutral",
    "swallowing a tiny captured starship into its hangar mouth": "neutral",
    "breaking open along a molten crack that splits it in two": "neutral",
    "blasting itself out of orbit on a cluster of colossal engines": "neutral",
    "being struck by a huge tumbling asteroid": "neutral",
    "pouring a river of molten rock out of a broken crater": "neutral",
    "flaring every one of its windows alight at once": "neutral",
    "dwarfing a passing fleet of tiny starships": "neutral",
    "drawing in a long line of tiny cargo starships": "neutral",
    "sweeping a searchlight beam across a tiny drifting starship": "neutral",
    "shedding a long stream of grey dust and broken rock": "neutral",
    "opening a pair of vast armoured gates in its surface": "neutral",
    "raising a shimmering energy shield around itself": "neutral",
    "bleeding a plume of white vapour from a punctured crater": "neutral",
    "towing a tiny wrecked starship on a tractor beam": "neutral",
    "eclipsing a blazing star": "neutral",
    "hanging dark and silent with a single window alight": "neutral",
    "turning slowly to show the city hollowed into its far side": "neutral",
    "shielding a spacewalker from streaking debris": "neutral",
    "plugging a split seam as vapour pours out of it": "neutral",
    "catching a tumbling escape pod in both hands": "neutral",
    "launching off a hull on a burst of plasma": "neutral",
    "slicing a wrecked hull apart with a plasma cutter": "neutral",
    "boosting through tumbling wreckage with its thrusters flaring": "neutral",
    "trailing a slow stream of broken plating": "neutral",
    "turning slowly around a small white star": "neutral",
    "being swarmed by tiny construction starships": "neutral",
    "dwarfing a passing fleet of starships": "neutral",
    "venting a plume of molten rock from a breached section": "neutral",
    "splitting open along a seam of molten metal": "neutral",
    "powering up section by section after a long silence": "neutral",
    "casting its outline across the face of a star": "neutral",
    "drawing a stream of plasma off a nearby star": "neutral",
    "easing to a stop beside a crowded platform": "neutral",
    "racing along an elevated guideway": "neutral",
    "fending off raiders climbing over its roof": "conflict_only",
    "throwing up a curtain of grit as it brakes": "neutral",
    "leaping a gap blown in its guideway": "neutral",
    "punching through a barricade across its guideway": "neutral",
    "leaning into a long curve at full speed": "neutral",
    "letting a stream of passengers down onto the platform": "neutral",
    "jolting as its rear carriage breaks loose": "neutral",
    "pulling a string of sealed freight wagons": "neutral",
    "being looked over by a flight of repair drones": "neutral",
    "braking hard as a signal beacon flashes red": "neutral",
    "waiting with its boarding steps lowered": "neutral",
    "shuddering as an explosion rips through its rear carriage": "conflict_only",
    "hauling a stalled engine behind it": "neutral",
    "hurtling past a burning signal mast": "neutral",
    "jolting to a halt as a stray beast bolts past": "neutral",
    "lurching as one side loses power": "neutral",
    "swerving around a startled courier": "neutral",
    "chirping an alarm at a sleeping mechanic": "neutral",
    "engulfing a tumbling escape pod whole": "neutral",
    "veering away as a starship's engines flare": "neutral",
    "swirling around a startled technician": "neutral",
    "closing over a struggling crewman's helmet": "neutral",
    "venting coolant steam along the platform": "neutral",
    "standing cold and silent with its windows smashed": "neutral",
    "crackling with arcs along its guide coils": "neutral",
    "outrunning a pursuing patrol drone": "conflict_only",
    "swerving as a courier drone cuts across its path": "neutral",
    "rocking as a plasma bolt scores its flank": "conflict_only",
})
_add_needs(SITUATION_FIELD, {
    "lunging at an armoured raider": frozenset({"floor"}),
    "snarling over a fallen armoured raider": frozenset({"floor"}),
    "biting a small survey drone in half": frozenset({"floor"}),
    "lowering its head to scan a trail": frozenset({"floor"}),
    "standing guard over a wounded salvager": frozenset({"floor"}),
    "pulling a trapped miner out of fallen rubble": frozenset({"floor"}),
    "shaking a cloud of dust from its plating": frozenset({"floor", "air"}),
    "curling up around a heat vent to recharge": frozenset({"floor"}),
    "shoving a metal supply case twice its size": frozenset({"floor"}),
    "leaping over a wide crack in the ground": frozenset({"floor", "ground"}),
    "wrenching open the hull of a crippled starship": frozenset({"open-space"}),
    "bolting a hull plate onto a half-built starship": frozenset({"open-space"}),
    "lifting a dead engine block out of a wreck": frozenset({"open-space"}),
    "crossing a starship's hull on magnetic clamps": frozenset({"open-space"}),
    "clamping itself flat as debris streaks past": frozenset({"open-space"}),
    "clinging on as plasma bolts streak past": frozenset({"open-space"}),
    "crawling out of a jagged hole in the plating": frozenset({"open-space"}),
    "chasing a smaller robot across the plating": frozenset({"open-space"}),
    "pulling a stranded spacewalker back to the hull": frozenset({"open-space"}),
    "prying a blinking mine off the plating": frozenset({"open-space"}),
    "gripping the plating as the engines flare": frozenset({"open-space"}),
    "peeling back a buckled hull plate": frozenset({"open-space"}),
    "welding a seam in the plating with a blinding arc": frozenset({"open-space"}),
    "climbing over the rim of a starship's engine bell": frozenset({"open-space"}),
    "sweeping a sensor beam along the plating": frozenset({"open-space"}),
    "carrying a spare hull plate on its back": frozenset({"open-space"}),
    "scraping frost off a viewport": frozenset({"open-space"}),
    "bolting an antenna mast onto the plating": frozenset({"open-space"}),
    "clamping down a loose cargo container": frozenset({"open-space"}),
    "scanning a jagged impact crater in the plating": frozenset({"open-space"}),
    "unbolting a cracked sensor dome from the plating": frozenset({"open-space"}),
    "clinging motionless with its lights dimmed": frozenset({"open-space"}),
    "scooping up a swarm of tiny fliers in its gaping mouth": frozenset({"sky"}),
    "wheeling away as a smaller hunter snaps at its wing": frozenset({"sky"}),
    "bursting up through a bank of cloud": frozenset({"sky"}),
    "folding both wings and plunging through a bank of cloud": frozenset({"sky"}),
    "sheltering a calf beneath one outspread wing": frozenset(),
    "gliding at the head of a small flock of its own kind": frozenset({"sky"}),
    "drifting asleep on outspread wings": frozenset({"sky"}),
    "pulling its head into its shell as a hunter strikes": frozenset({"submerged"}),
    "ramming a rival with the rim of its shell": frozenset({"submerged"}),
    "bursting up out of the silt in a brown cloud": frozenset({"submerged"}),
    "ripping up a clump of luminous weed in its mouth": frozenset({"submerged"}),
    "nibbling a stalk of luminous weed": frozenset({"submerged"}),
    "carrying a garden of luminous polyps on its shell": frozenset({"submerged"}),
    "rowing itself over the sea floor with its flippers": frozenset({"submerged"}),
    "resting half buried in silt with its eyes showing": frozenset({"submerged"}),
    "slicing through a wrecked starship with a long energy blade": frozenset({"open-space"}),
    "bracing behind a battered shield as plasma bolts burst against it": frozenset({"open-space"}),
    "streaking through wreckage with its back thrusters blazing": frozenset({"open-space"}),
    "firing twin arm cannons at an attacking starship": frozenset({"open-space"}),
    "tearing the engine off an attacking starship": frozenset({"open-space"}),
    "bursting out through the side of an exploding starship": frozenset({"open-space"}),
    "twisting aside as a missile streaks past its shoulder": frozenset({"open-space"}),
    "firing a volley of missiles from its shoulder launchers": frozenset({"open-space"}),
    "punching through the armour of an attacking starship": frozenset({"open-space"}),
    "shielding a small starship from a storm of debris": frozenset({"open-space"}),
    "cutting a spinning asteroid in half with an energy blade": frozenset({"open-space"}),
    "diving head first toward a burning starship": frozenset({"open-space"}),
    "charging forward with an energy lance levelled": frozenset({"open-space"}),
    "pushing a crippled starship clear of a debris field": frozenset({"open-space"}),
    "drawing a long energy blade from its back": frozenset({"open-space"}),
    "levelling a long rifle at a distant starship": frozenset({"open-space"}),
    "kicking off a drifting asteroid": frozenset({"open-space"}),
    "carrying a rescued escape pod against its chest": frozenset({"open-space"}),
    "flying at the head of a wedge of small fighter starships": frozenset({"open-space"}),
    "drifting lifeless among wreckage with its eyes dark": frozenset({"open-space"}),
    "floating guard beside a huge starship": frozenset({"open-space"}),
    "firing one enormous beam of light out of its largest crater": frozenset({"open-space"}),
    "firing its gun towers at a swarm of tiny attacking starships": frozenset({"open-space"}),
    "shuddering as explosions ripple across its craters": frozenset({"open-space"}),
    "launching a stream of tiny starships like specks of light": frozenset({"open-space"}),
    "swallowing a tiny captured starship into its hangar mouth": frozenset({"open-space"}),
    "breaking open along a molten crack that splits it in two": frozenset({"open-space"}),
    "blasting itself out of orbit on a cluster of colossal engines": frozenset({"open-space"}),
    "being struck by a huge tumbling asteroid": frozenset({"open-space"}),
    "pouring a river of molten rock out of a broken crater": frozenset({"open-space"}),
    "flaring every one of its windows alight at once": frozenset({"open-space"}),
    "dwarfing a passing fleet of tiny starships": frozenset({"open-space"}),
    "drawing in a long line of tiny cargo starships": frozenset({"open-space"}),
    "sweeping a searchlight beam across a tiny drifting starship": frozenset({"open-space"}),
    "shedding a long stream of grey dust and broken rock": frozenset({"open-space"}),
    "opening a pair of vast armoured gates in its surface": frozenset({"open-space"}),
    "raising a shimmering energy shield around itself": frozenset({"open-space"}),
    "bleeding a plume of white vapour from a punctured crater": frozenset({"open-space"}),
    "towing a tiny wrecked starship on a tractor beam": frozenset({"open-space"}),
    "eclipsing a blazing star": frozenset({"open-space"}),
    "hanging dark and silent with a single window alight": frozenset({"open-space"}),
    "turning slowly to show the city hollowed into its far side": frozenset({"open-space"}),
    "shielding a spacewalker from streaking debris": frozenset({"open-space"}),
    "plugging a split seam as vapour pours out of it": frozenset({"open-space"}),
    "catching a tumbling escape pod in both hands": frozenset({"open-space"}),
    "launching off a hull on a burst of plasma": frozenset({"open-space"}),
    "slicing a wrecked hull apart with a plasma cutter": frozenset({"open-space"}),
    "boosting through tumbling wreckage with its thrusters flaring": frozenset({"open-space"}),
    "trailing a slow stream of broken plating": frozenset({"open-space"}),
    "turning slowly around a small white star": frozenset({"open-space"}),
    "being swarmed by tiny construction starships": frozenset({"open-space"}),
    "dwarfing a passing fleet of starships": frozenset({"open-space"}),
    "venting a plume of molten rock from a breached section": frozenset({"open-space"}),
    "splitting open along a seam of molten metal": frozenset({"open-space"}),
    "powering up section by section after a long silence": frozenset({"open-space"}),
    "casting its outline across the face of a star": frozenset({"open-space"}),
    "drawing a stream of plasma off a nearby star": frozenset({"open-space"}),
    "easing to a stop beside a crowded platform": frozenset({}),
    "racing along an elevated guideway": frozenset({}),
    "fending off raiders climbing over its roof": frozenset({}),
    "throwing up a curtain of grit as it brakes": frozenset({"ground"}),
    "leaping a gap blown in its guideway": frozenset({}),
    "punching through a barricade across its guideway": frozenset({}),
    "leaning into a long curve at full speed": frozenset({}),
    "letting a stream of passengers down onto the platform": frozenset({}),
    "jolting as its rear carriage breaks loose": frozenset({}),
    "pulling a string of sealed freight wagons": frozenset({}),
    "being looked over by a flight of repair drones": frozenset({}),
    "braking hard as a signal beacon flashes red": frozenset({}),
    "waiting with its boarding steps lowered": frozenset({}),
    "shuddering as an explosion rips through its rear carriage": frozenset({}),
    "hauling a stalled engine behind it": frozenset({}),
    "hurtling past a burning signal mast": frozenset({}),
    "jolting to a halt as a stray beast bolts past": frozenset({"floor", "air"}),
    "lurching as one side loses power": frozenset(),
    "swerving around a startled courier": frozenset({"floor", "air"}),
    "chirping an alarm at a sleeping mechanic": frozenset({"floor", "air"}),
    "engulfing a tumbling escape pod whole": frozenset({"open-space"}),
    "veering away as a starship's engines flare": frozenset({"open-space"}),
    "swirling around a startled technician": frozenset(),
    "closing over a struggling crewman's helmet": frozenset(),
    "venting coolant steam along the platform": frozenset({}),
    "standing cold and silent with its windows smashed": frozenset({}),
    "crackling with arcs along its guide coils": frozenset({}),
    "outrunning a pursuing patrol drone": frozenset({}),
    "swerving as a courier drone cuts across its path": frozenset(),
    "rocking as a plasma bolt scores its flank": frozenset(),
})
VALUE_STANCES[SITUATION_FIELD].update({
    v: frozenset() for v in (
        *_SITUATION_VEHICLE_COMMON[:2], *_DRONE_ACTS[-2:], *_OWN_VOID_DWELLER[-2:], *_OWN_FILTER_SWARM[-2:],
        *_OWN_BEAST_MACHINE, *_OWN_VOID_FRAME, *_OWN_MEGASTRUCTURE, *_OWN_RAIL_CRAFT,
        *_OWN_WAR_MECH, *_OWN_MOON_FORTRESS,
        "swerving as a courier drone cuts across its path", "rocking as a plasma bolt scores its flank",
    )
})
_add_traits(SITUATION_FIELD, {v: ("hostile-act",) for v in (
    "lunging at an armoured raider",
    "snarling over a fallen armoured raider",
    "biting a small survey drone in half",
    "bracing behind a battered shield as plasma bolts burst against it",
    "firing twin arm cannons at an attacking starship",
    "tearing the engine off an attacking starship",
    "bursting out through the side of an exploding starship",
    "twisting aside as a missile streaks past its shoulder",
    "firing a volley of missiles from its shoulder launchers",
    "punching through the armour of an attacking starship",
    "charging forward with an energy lance levelled",
    "levelling a long rifle at a distant starship",
    "firing one enormous beam of light out of its largest crater",
    "firing its gun towers at a swarm of tiny attacking starships",
    "shuddering as explosions ripple across its craters",
)})
_add_traits(SITUATION_FIELD, {v: ("labour-act",) for v in (
    "bolting a hull plate onto a half-built starship", "slicing a wrecked hull apart with a plasma cutter",
)})
_add_traits("subkind", {
    "void combat mech": ("combat-role", "inherently-large"),
    "hound unit": ("combat-role",), "serpent unit": ("combat-role",), "scarab unit": ("combat-role",),
    "hull-crawler robot": ("labour-role",),
    "salvage construction mech": ("labour-role", "inherently-large"),
    "maglev train": ("inherently-large",),
    **{v: ("inherently-vast",) for v in SUBKIND_GROUPS["megastructure"]},
})
_add_traits("form", {v: ("legless-plan",) for v in FORM_POOLS["serpent unit"]})


# Round XXXIII -- the new subjects' acts and traits.
SITUATION_TIERS.update(dict.fromkeys(_OWN_SHATTERED_PLANET_EV + _OWN_RACING_POD_EV + _OWN_BARTENDER_EV, "event"))
SITUATION_TIERS.update(dict.fromkeys(_OWN_SHATTERED_PLANET_ACT + _OWN_RACING_POD_ACT + _OWN_BARTENDER_ACT, "activity"))
_XXXIII_FIGHTS = (
    "ducking as plasma bolts smash the flasks behind it",
    "hoisting a brawling alien off the floor by the collar",
)
_XXXIII_ACTS = (
    _OWN_SHATTERED_PLANET_EV + _OWN_SHATTERED_PLANET_ACT + _OWN_RACING_POD_EV + _OWN_RACING_POD_ACT
    + _OWN_BARTENDER_EV + _OWN_BARTENDER_ACT
)
TAGS[SITUATION_FIELD].update({v: "conflict_only" if v in _XXXIII_FIGHTS else "neutral" for v in _XXXIII_ACTS})
_add_needs(SITUATION_FIELD, {
    **{v: frozenset({"open-space"}) for v in _OWN_SHATTERED_PLANET_EV + _OWN_SHATTERED_PLANET_ACT},
    **{v: frozenset({"ground"}) for v in _OWN_RACING_POD_EV + _OWN_RACING_POD_ACT},
    "bursting through a curtain of blown dust": frozenset({"ground", "sky", "dust"}),
    **{v: frozenset({"bar"}) for v in _OWN_BARTENDER_EV + _OWN_BARTENDER_ACT},
})
VALUE_STANCES[SITUATION_FIELD].update({v: frozenset() for v in _XXXIII_ACTS})

# Something each of these visibly runs from, for a locked "fleeing from".
_RETREATS = {
    "recoiling from a snapping arc of electricity": frozenset({"dry"}),
    "kicking hard away through a cloud of stirred-up silt": frozenset({"submerged"}),
    "banking hard away from a toppling rock spire": frozenset({"ground", "sky", "gravity"}),
}
SITUATION_TIERS.update(dict.fromkeys(_RETREATS, "event"))
TAGS[SITUATION_FIELD].update(dict.fromkeys(_RETREATS, "neutral"))
_add_needs(SITUATION_FIELD, _RETREATS)
VALUE_STANCES[SITUATION_FIELD].update({
    **dict.fromkeys(_RETREATS, frozenset()),
    "banking hard away from a toppling rock spire": frozenset({"flies"}),
})
_add_traits("subkind", {"racing pod": ("inherently-small",), "bartender robot": ("inherently-small", "civil-role")})

# Content ideas round -- new acts, vehicle/variant traits, and relations.
_IDEAS_ACTS = (
    "venting a silver stream of frozen coolant into vacuum",
    "scraping a shower of sparks along a docking cradle",
    "lowering a heavy cargo frame onto flat ground beneath its belly",
    "sweeping hard through a dense storm band",
    "unfolding a vast petal array of solar mirrors",
    "releasing a volley of escape pods into the void",
    "catching a tumbling cargo starship with grappling arms",
    "lifting a halo of loose boulders to circle slowly around itself",
    "casting a crisp geometric grid across the surrounding stone",
) + _OWN_ICE_RIG
TAGS[SITUATION_FIELD].update({
    v: "conflict_only" if v == "releasing a volley of escape pods into the void" else "neutral"
    for v in _IDEAS_ACTS
})
_add_needs(SITUATION_FIELD, {
    "venting a silver stream of frozen coolant into vacuum": frozenset({"open-space"}),
    "scraping a shower of sparks along a docking cradle": frozenset({"dock", "open-space"}),
    "lowering a heavy cargo frame onto flat ground beneath its belly": frozenset({"ground", "air"}),
    "sweeping hard through a dense storm band": frozenset({"cloud-deck", "sky"}),
    "unfolding a vast petal array of solar mirrors": frozenset({"open-space"}),
    "releasing a volley of escape pods into the void": frozenset({"open-space"}),
    "catching a tumbling cargo starship with grappling arms": frozenset({"open-space"}),
    "lifting a halo of loose boulders to circle slowly around itself": frozenset({"ground"}),
    "casting a crisp geometric grid across the surrounding stone": frozenset({"ground"}),
    **{v: frozenset({"floor", "cold"}) for v in _OWN_ICE_RIG},
})
VALUE_STANCES[SITUATION_FIELD].update({
    v: frozenset() for v in _IDEAS_ACTS
})
VALUE_STANCES[SITUATION_FIELD]["lowering a heavy cargo frame onto flat ground beneath its belly"] = frozenset({"hovers"})
VALUE_STANCES[SITUATION_FIELD].update({v: frozenset({"rolls", "rests"}) for v in _OWN_ICE_RIG})
_add_traits("subkind", {v: ("civilian-hull",) for v in ("ice-boring rig", "seed-vault conservatory")})
_add_traits("material", {"insulated cold-weather composite cladding": ("frost-bound",)})
_add_traits("variant", {"arctic-rigged": ("cold-rig",)})
_add_traits("variant", {"dune-rigged": ("dry-craft",)})
_add_traits("variant", {"scrap-welded": ("worn-material",)})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("heat-scarred", "cold-rig"),
    ("biological-overgrowth", "cold-rig"),
)
_TRAIT_REASONS["heat-scarred|cold-rig"] = "an arctic rig is not heat-scarred"
_TRAIT_REASONS["biological-overgrowth|cold-rig"] = "an arctic rig is not overgrown"


# Far off, a model drops the action and its victim: only an idle act is placed there.
_far_stagings, _busy_acts = far_placement_traits(STAGING_POOLS, SITUATION_TIERS)
_add_traits("staging", _far_stagings)
_add_traits(SITUATION_FIELD, _busy_acts)
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (("busy-act", "far-staging"),)
_TRAIT_REASONS["busy-act|far-staging"] = "an action is lost when its subject stands far off"

# 0.12.0 -- three pairs that described two bodies at once.
_add_traits("appendages", {v: ("tail-limb",) for v in ("spined tail club", "whip tail")})
_add_traits("armament", {"bone club tail": ("tail-weapon",)})
_add_traits("form", {v: ("armoured-build",) for v in (
    "hard-suited silhouette", "armoured bulk", "heavy-set armoured frame",
)})
_add_traits("material", {v: ("cloth-wear",) for v in (
    "pressed regulation jumpsuit", "tailored company coverall", "hide-lined work coat", "oil-stained work coverall",
)})
_add_traits("primary_color", {v: ("sand-colour",) for v in ("pale sand", "sand beige")})
_add_traits("material", {"sand-polished silicate plating": ("sand-worded",), "sand-scoured panel": ("sand-worded",)})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("tail-limb", "tail-weapon"), ("cloth-wear", "armoured-build"), ("sand-worded", "sand-colour"),
)
_TRAIT_REASONS["tail-limb|tail-weapon"] = "one body has one tail"
_TRAIT_REASONS["cloth-wear|armoured-build"] = "a coat or coverall does not make an armoured outline"
_TRAIT_REASONS["sand-worded|sand-colour"] = "the material already says sand"


# What a subject is doing has to allow what it is doing to another subject: a
# sleeping dragon was "hunting" and a fleeing kobold was "hunting" too. The act is the
# trigger, so the relation is re-drawn; a locked relation re-draws the act instead.
_AWAY_ACTS: tuple[str, ...] = (
    "clinging to the outside of a tumbling escape pod", "cowering in the beam of a searchlight tower",
    "crouching behind a cargo pod", "ducking low and backing away", "fleeing in a hard turn",
    "fleeing through an asteroid field", "hiding in the lee of a tumbling asteroid",
    "limping out of a battle trailing torn debris", "recoiling from a sudden burst of light",
    "pulling back from a sudden debris storm", "veering away as a starship's engines flare",
    "veering away from a rockslide pouring down the slope", "wheeling away as a smaller hunter snaps at its wing",
    *_RETREATS,
)
#: Acts that can also be running or hiding. Only these and the ones above go with
#: "fleeing from": a medic sketched a fossil while fleeing from an android.
_FLIGHT_ACTS = frozenset(_AWAY_ACTS) | {
    "banking low over a ridge line", "boosting through tumbling wreckage with its thrusters flaring",
    "climbing a dune ridge at full throttle", "darting into a crevice in the rocks",
    "diving flat as something streaks low overhead", "diving through a break in the cloud tops",
    "dodging a tumbling hull fragment", "flaring its drive coils for a jump",
    "folding both wings and plunging through a bank of cloud", "jettisoning its cargo to gain speed",
    "jinking between two pursuing patrol cutters", "kicking up a wake of dust on a low pass",
    "launching a screen of decoy flares", "leaping off a ridge at full throttle",
    "leaping over a wide crack in the ground", "manoeuvring through a debris field on suit thrusters",
    "pouring through a narrow gap like a liquid", "pulling back from a sudden debris storm",
    "punching through a debris curtain at speed", "racing a storm front toward shelter",
    "racing along an elevated guideway", "running a course through a debris field",
    "running dark past a derelict", "running through a collapsing gantry",
    "seeping through a bulkhead in slow tendrils", "sheltering in the lee of a cloud bank",
    "sidestepping a rockslide pouring down a slope", "skimming low over a cloud bank at full speed",
    "skimming low over broken ground at speed", "slipping quietly out of a crowded dock",
    "slipping through a closing gap at full speed", "squeezing its body through a narrow gap in the rocks",
    "streaking through wreckage with its back thrusters blazing", "streaming away in a long luminous ribbon",
    "stumbling as the ground gives way underfoot", "swerving hard around a rock pillar",
    "swerving hard around a sudden obstacle", "taking cover behind a buckled bulkhead",
    "thrusting hard with every engine at full", "twisting aside as a missile streaks past its shoulder",
    "veering away as a starship's engines flare", "veering away from a rockslide pouring down the slope",
    "weaving through towering cloud columns at speed", "wheeling away as a smaller hunter snaps at its wing",
}
_ASLEEP_ACTS = frozenset({
    "drifting asleep on outspread wings", "standing powered down beside a gate", "twitching in its sleep",
    # Out of control is as helpless as asleep.
    *(v for v in SITUATION_TIERS if "tumbling end over end" in v),
})
#: At rest: neither rushing at another subject nor running from one.
_AT_REST: tuple[str, ...] = tuple(sorted(
    v for v, tier in SITUATION_TIERS.items()
    if tier == "idle" or v.startswith(("sitting ", "kneeling ", "resting ", "squatting "))
))
#: Out of control or coming to pieces: a ship "breaking in half" was "guarding" another.
_HELPLESS_ACTS: tuple[str, ...] = tuple(sorted(v for v in SITUATION_TIERS if v.startswith((
    "being ", "breaking apart ", "breaking in half ", "breaking into ", "breaking up ",
    "coasting to a halt ", "cracking apart ", "cracking its hull ", "cracking open ", "crash-landing ",
    "going down under ", "jolting as ", "locking up ", "losing ", "lurching as ",
    "rolling down a slope out ", "shearing ", "shuddering as ", "shuddering under ",
    "skidding sideways ", "slewing ", "sliding sideways ", "snapping an axle ", "spinning down ",
    "spinning out ", "splitting ", "stalling ", "suffering ", "taking a volley ", "taking hits ",
    "tearing loose ", "tearing open ", "throwing a track ", "tilting hard ",
    "trailing a long plume of escaping ", "trailing a slow stream of broken ",
    "trailing a stream of bubbles from a breach ", "trailing black smoke ", "trailing smoke ",
    "tumbling ", "venting a faint plume ", "venting a plume of molten ", "venting vapour ",
    "venting white vapour ", "wrenching loose ",
)) and v not in _FLIGHT_ACTS))
#: Settled work: a pilot "running a pre-flight check" was "attacking" a beacon.
_BUSY_ACTS: tuple[str, ...] = tuple(sorted(v for v in SITUATION_TIERS if v.startswith((
    "anointing ", "bagging ", "balancing ", "blessing ", "bolting ", "brushing ", "building ",
    "carrying a tray ", "chalking ", "chanting ", "checking ", "clipping a sample ", "coaxing ",
    "collecting ", "counting ", "cutting a panel ", "cutting a scrapped ", "daubing ", "dressing ",
    "drilling a core ", "driving a survey ", "dropping smoking ", "feeding ", "giving orders ",
    "grazing ", "haggling ", "hammering ", "handing ", "hoisting a beam ", "juggling ", "keying ",
    "leaning over a counter ", "licking ", "lining up ", "making first contact ", "nibbling ",
    "panning ", "passing a nutrient ", "passing thick ", "patching ", "pegging ", "performing ",
    "planting ", "plotting ", "plugging ", "polishing ", "pouring a luminous ", "pouring from two ",
    "pouring molten ", "presenting ", "pulling a tool ", "pushing a cart ", "running a diagnostic ",
    "running a festival ", "running a pre-flight ", "running a test ", "saluting ", "saving ",
    "scraping frost ", "sealing ", "setting a drink ", "shaking a drink ", "signing ", "sketching ",
    "sliding a full ", "sliding a shrouded ", "stacking ", "stirring ", "strapping ", "studying ",
    "swapping ", "swinging a smoking ", "taking on fuel ", "tallying ", "tightening ", "trading carved ",
    "tying ", "unbolting ", "unrolling ", "waking ", "welding ", "wiping ",
))))
#: Everything but where one body lies against another.
_WILLED_RELATIONS: tuple[str, ...] = tuple(v for v in RELATION_POOL if v not in {
    "orbiting", "looming over", "towering over", "drifting beside", "dwarfing",
    "half-hidden behind", "lying in the path of",
    "dwarfed by", "side by side with", "just out of reach of",
})
_RELATIONS_TO_THE_AWAKE: tuple[str, ...] = (
    "pursuing", "fleeing from", "ignoring", "escorting", "flanking", "trailing", "shadowing",
    "hailing", "signalling", "riding", "just out of reach of",
)
_RELATIONS_AT_SPEED: tuple[str, ...] = (
    "attacking", "pursuing", "closing on", "creeping toward", "rescuing",
)
#: The states that leave a subject nothing but a dormant act; without these a locked
#: relation re-draws the act and the state hands the same act back.
_STILL_STATES: tuple[str, ...] = tuple(sorted(
    v for v, traits in VALUE_TRAITS["condition"].items() if {"inactive", "asleep"} & set(traits)
))
_RELATIONS_NOT_IN_FLIGHT: tuple[str, ...] = tuple(v for v in _WILLED_RELATIONS if v not in {
    "fleeing from", "facing", "observing", "hailing", "signalling",
})
#: A size the scale word says outright has to agree with the size the relation claims.
_SMALL_SCALES: tuple[str, ...] = tuple(sorted(
    v for v, traits in VALUE_TRAITS["scale"].items() if "small-scale" in traits
))
_LARGE_SCALES: tuple[str, ...] = tuple(sorted(
    v for v, traits in VALUE_TRAITS["scale"].items() if "large-scale" in traits
))
CONSTRAINTS = CONSTRAINTS + (
    ConstraintRule(
        type=RULE_EXCLUDE, field="first.scale", values=_SMALL_SCALES,
        excludes_field=RELATION_ANY, excludes_values=("looming over", "towering over", "dwarfing"),
        reason="a small subject does not loom over another",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field="second.scale", values=_SMALL_SCALES,
        excludes_field=RELATION_ANY, excludes_values=("half-hidden behind", "dwarfed by"),
        reason="a small subject neither hides nor dwarfs another",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field="first.scale", values=_LARGE_SCALES,
        excludes_field=RELATION_ANY, excludes_values=("dwarfed by",),
        reason="a vast subject is not dwarfed",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field=RELATION_ANY, value="side by side with",
        excludes_field=RELATION_ANY_POSITION,
        excludes_values=tuple(v for v in RELATION_POSITION_POOL if v not in {
            "in the background", "in the foreground", "in the middle distance",
        }),
        reason="side by side already says where the two stand",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field=RELATION_ANY, value="lying in the path of",
        excludes_field=RELATION_ANY_POSITION,
        excludes_values=("from behind", "from above", "from below"),
        reason="a thing in the way is ahead, not behind, above or below",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field="first.condition", values=_STILL_STATES,
        excludes_field=RELATION_ANY, excludes_values=_WILLED_RELATIONS,
        reason="a subject that is asleep, ruined or shut down does nothing to another",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field="second.condition", values=_STILL_STATES,
        excludes_field=RELATION_ANY, excludes_values=_RELATIONS_TO_THE_AWAKE,
        reason="this relation needs the other subject awake and able to act",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field=f"first.{SITUATION_FIELD}", values=tuple(sorted(DORMANT_ACTS | _ASLEEP_ACTS)),
        excludes_field=RELATION_ANY, excludes_values=_WILLED_RELATIONS,
        reason="something lifeless, asleep or out of control does nothing to another subject",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field=f"second.{SITUATION_FIELD}", values=tuple(sorted(DORMANT_ACTS | _ASLEEP_ACTS)),
        excludes_field=RELATION_ANY, excludes_values=_RELATIONS_TO_THE_AWAKE,
        reason="this relation needs the other subject awake and able to act",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field=f"first.{SITUATION_FIELD}", values=_AWAY_ACTS,
        excludes_field=RELATION_ANY, excludes_values=_RELATIONS_NOT_IN_FLIGHT,
        reason="a subject running or hiding is not also closing with another",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field=f"first.{SITUATION_FIELD}",
        values=tuple(sorted(set(SITUATION_TIERS) - (_FLIGHT_ACTS - set(_AT_REST)))),
        excludes_field=RELATION_ANY, excludes_values=("fleeing from",),
        reason="a subject at rest or busy with something else is not also running",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field=f"second.{SITUATION_FIELD}", values=_AWAY_ACTS,
        excludes_field=RELATION_ANY, excludes_values=("fleeing from",),
        reason="two subjects do not run from each other",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field=f"first.{SITUATION_FIELD}", values=_HELPLESS_ACTS,
        excludes_field=RELATION_ANY, excludes_values=_WILLED_RELATIONS,
        reason="a subject out of control does nothing to another",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field=f"first.{SITUATION_FIELD}",
        values=tuple(sorted({*_AT_REST, *_BUSY_ACTS})),
        excludes_field=RELATION_ANY, excludes_values=_RELATIONS_AT_SPEED,
        reason="a subject at rest or at work is not also rushing at another",
    ),
)


# An act that names a thing needs a place that has it: a searchlight tower stood in a
# genetics lab and a meteoroid struck a vault indoors.
_add_needs(SITUATION_FIELD, {
    "cowering in the beam of a searchlight tower": frozenset({"sky"}),
    "shattering under a stray meteoroid strike": frozenset({"vast"}),
    "turning its crown toward a rising star": frozenset({"vast"}),
    "transmitting a repeating pulse into the heavens": frozenset({"vast"}),
    "drawing a thread of light out of a passing comet": frozenset({"vast"}),
    "lying in two pieces across a shallow valley": frozenset({"vast"}),
    "singing in a rising wind": frozenset({"sky"}),
    "standing over the smoking wreckage of a downed skiff": frozenset({"air"}),
    "plunging through a sheet of thin ice": frozenset({"floor"}),
    "building a resin tower grain by grain": frozenset({"floor"}),
    "carrying larvae to a deeper chamber": frozenset({"floor"}),
    "lowering its jaws to drink": frozenset({"floor", "air"}),
    "weaving through a stand of stalks": frozenset({"life"}),
})

# Dust, sparks and flame need a place that is not the seabed; vacuum holds them all.
for _band, _places in ENVIRONMENT_BANDS.items():
    for _place in _places:
        _affords = PLACE_AFFORDANCES.get(_place, PLACE_AFFORDANCES[_band])
        PLACE_AFFORDANCES[_place] = _affords if "submerged" in _affords else _affords | {"dry"}
_add_needs(SITUATION_FIELD, {v: frozenset({"dry"}) for v in (
    "brushing dust from a carved alien glyph", "shedding an old crust of dust in a sudden shiver",
    "warping the dust around it into spirals", "snapping at a passing spark",
    "patching a sparking power coupling", "pushing a cart of supplies",
)})
# Card players at a table on an open dust plain, and at the bottom of a trench.
_add_needs(SITUATION_FIELD, {"trading carved tokens across a low table": frozenset({"structure", "dry"})})
for _field, _need, _values in (
    ("armament", "dry", ("flame projector",)),
    ("material", "dry", ("dust-dulled chitin",)),
    ("markings", "dry", ("dust-caked striping", "dust-scoured livery", "dust-splashed mottling", "wind-scour mottling")),
    ("extras", "dry", ("dust shroud",)),
    ("surface_detail", "dry", ("dust film", "dust-ingrained creasing")),
    ("surface_detail", "ground", ("mud-caked underbody",)),
):
    for _v in _values:
        VALUE_NEEDS.setdefault(_field, {}).update({_v: VALUE_NEEDS.get(_field, {}).get(_v, frozenset()) | {_need}})

#: Rooted growths share the creature's roles, so one was "escorting" a freighter.
_ROOTED_TYPES = SUBKIND_GROUPS["sessile growth"] + SUBKIND_GROUPS["brooding colony"]
_ON_THE_MOVE = ("pursuing", "escorting", "flanking", "trailing", "shadowing", "hailing", "signalling")
# "A ring station is dwarfed by a cargo pod": the kind is massive, this type is not.
CONSTRAINTS = CONSTRAINTS + (
    ConstraintRule(
        type=RULE_EXCLUDE, field="first.subkind", values=_ROOTED_TYPES,
        excludes_field=RELATION_ANY,
        excludes_values=(*_ON_THE_MOVE, "fleeing from", "closing on", "holding station near", "orbiting"),
        reason="a rooted growth neither travels nor calls out",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field="second.subkind", values=_ROOTED_TYPES,
        excludes_field=RELATION_ANY, excludes_values=(*_ON_THE_MOVE, "lying in the path of"),
        reason="a rooted growth goes nowhere to be followed",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field="second.subkind",
        values=("shattered interceptor", "buried lander", "torn-open habitat module", "sunken submersible"),
        excludes_field=RELATION_ANY, excludes_values=("dwarfed by",),
        reason="a small wreck does not dwarf another subject",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field="first.kind", values=("celestial body", "space station"),
        excludes_field=RELATION_ANY, excludes_values=("dwarfed by", "just out of reach of"),
        reason="a world or a station is neither dwarfed nor stepping out of reach",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field="first.kind", values=("wreck",),
        excludes_field=RELATION_ANY, excludes_values=("just out of reach of",),
        reason="a wreck does not step out of reach",
    ),
)


SCIFI_PACK = GenrePack(
    slug="scifi",
    display="Sci-Fi",
    class_suffix="SciFi",
    kinds=KINDS,
    entity_fields=ENTITY_FIELDS,
    scene_fields=SCENE_FIELDS,
    pools=POOLS,
    labels=LABELS,
    counts=COUNTS,
    tags=TAGS,
    constraints=CONSTRAINTS,
    place_affordances=PLACE_AFFORDANCES,
    default_needs=DEFAULT_NEEDS,
    value_stances=VALUE_STANCES,
    place_stances=PLACE_STANCES,
    place_stance_blocks=PLACE_STANCE_BLOCKS,
    affordance_keywords=AFFORDANCE_KEYWORDS,
    affordance_lint_fields=AFFORDANCE_LINT_FIELDS,
    affordance_allowlist=AFFORDANCE_ALLOWLIST,
    stance_keywords=STANCE_KEYWORDS,
    body_features=BODY_FEATURES,
    body_keywords=BODY_KEYWORDS,
    body_lint_fields=BODY_LINT_FIELDS,
    part_keywords=PART_KEYWORDS,
    part_lint_fields=PART_LINT_FIELDS,
    value_needs=VALUE_NEEDS,
    value_traits=VALUE_TRAITS,
    value_variants=VALUE_VARIANTS,
    specificity_exponent=0.5,
    value_tiers={"situation": SITUATION_TIERS},
    tier_weights=TIER_WEIGHTS,
    trait_conflicts=TRAIT_CONFLICTS,
    trait_reasons=_TRAIT_REASONS,
    kind_capabilities=KIND_CAPABILITIES,
    relation_roles=RELATION_ROLES,
    omitted_pools=OMITTED_POOLS,
    shared_vocabulary=SHARED_VOCABULARY,
    distinct_within_entity=DISTINCT_COUNTS,
    pool_groups=POOL_GROUPS,
    value_cardinality=CARDINALITY,
    cardinality_counts=CARDINALITY_COUNTS,
    scope_fallthrough=SCOPE_FALLTHROUGH,
    environment_bands=ENVIRONMENT_BANDS,
    motifs=MOTIFS,
    spoken=SPOKEN,
    foreign_nouns=FOREIGN_NOUNS,
    foreign_noun_fields=FOREIGN_NOUN_FIELDS,
    foreign_noun_allowlist=FOREIGN_NOUN_ALLOWLIST,
    archetypes=ARCHETYPES,
    archetype_of_kind=ARCHETYPE_OF_KIND,
    archetype_override_field="subkind",
    archetype_of_override=ARCHETYPE_OF_SUBKIND,
    prose=PROSE,
)
