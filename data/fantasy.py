"""The fantasy ``GenrePack``.

The second genre, built on the seam the sci-fi pack proved. Nothing under
``nodes/`` or ``engine/`` imports it; the repo-root ``__init__.py`` does.

**Same field keys as sci-fi, fantasy labels.** A ``SCENE_ENTITY`` payload is
matched to its host scene by field key, so a gorgon wired into a sci-fi station
keeps its serpent hair and its bronze scales. Only ``LABELS`` differ.

**What this pack carries over from thirteen sci-fi rounds, by construction:**

* Coherence is declared, not listed: a place affords, a value needs, a form says
  how it holds itself up, and two facts that cannot both hold are a trait
  conflict. ``engine/`` never learns what a troll is.
* Liveness is a **closed list**. ``DORMANT_ACTS`` is what a petrified, ruined or
  dormant thing can be doing and ``SLEEP_ACTS`` what a slumbering one can; every
  other situation is derived as live. A new situation is live until declared
  otherwise, so the safe default needs no memory.
* A dead or petrified thing shows no light: every emitter is ``emissive``.
* A small body does not carry off a big one, and an interior holds nothing huge.
* **Pools are literals** (``scripts/builtin_options.py`` reads them with
  ``ast``). Situations are authored in *buckets* -- one tuple per (tier, tag,
  needs) -- and the pool literals concatenate the buckets, so a value's tier, tag
  and needs are declared once, by the bucket it sits in.
* Never negate. Never name rendering: "glow", "shadow", "mist", "dawn",
  "moonlight" are the style pack's words, not the subject's.

Authoring rules are the sci-fi pack's: bare article-less noun phrases, singular
where a count partners the pool, every situation opens with a gerund and is
legible in one still frame without an actor the scene has not described.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import replace

try:
    from .genre import (
        feminine,
        masculine,
        CONTEXT_FIELD,
        ENVIRONMENT_FIELD,
        KIND_FIELD,
        NONE,
        POOL_DEFAULT_KEY,
        RELATION_ANY,
        RELATION_ANY_POSITION,
        RELATION_FIELD,
        RELATION_POSITION_FIELD,
        RULE_EXCLUDE,
        RULE_REQUIRE,
        POSTURE_VERBS,
        SITUATION_FIELD,
        TAG_CONFLICT_ONLY,
        TAG_NEUTRAL,
        TAG_PEACEFUL_ONLY,
        Archetype,
        ConstraintRule,
        FieldSpec,
        GenrePack,
        far_placement_traits,
        HeadPhrase,
        ProseSpec,
        Sentence,
    )
except ImportError:  # pragma: no cover -- standalone/test context
    from data.genre import (
        feminine,
        masculine,
        CONTEXT_FIELD,
        ENVIRONMENT_FIELD,
        KIND_FIELD,
        NONE,
        POOL_DEFAULT_KEY,
        RELATION_ANY,
        RELATION_ANY_POSITION,
        RELATION_FIELD,
        RELATION_POSITION_FIELD,
        RULE_EXCLUDE,
        RULE_REQUIRE,
        POSTURE_VERBS,
        SITUATION_FIELD,
        TAG_CONFLICT_ONLY,
        TAG_NEUTRAL,
        TAG_PEACEFUL_ONLY,
        Archetype,
        ConstraintRule,
        FieldSpec,
        GenrePack,
        far_placement_traits,
        HeadPhrase,
        ProseSpec,
        Sentence,
    )

_IDENTITY = "Identity"
_FORM = "Form & Material"
_SURFACE = "Surface & Colour"
_COMPONENTS = "Components"
_SCENE = "Scene"
_RELATIONS = "Relations"


# ---------------------------------------------------------------------------
# Weights
# ---------------------------------------------------------------------------

#: Scale reads by contrast; a flat draw makes a third of everything enormous.
#:
#: The measured sizes belong to the bodies whose size *is* the subject -- a
#: giant, a troll, a goblin, a pixie -- and are weighted to be voiced far more
#: often than ``omission_weight`` leaves them out. "A large hill giant" reads
#: as a tall man; a measurement is what a model draws as a change of scale. No
#: comparison object ("the size of a house") -- a model draws the house.
SCALE_WEIGHTS: dict[str, float] = {
    "tiny": 1.0, "small": 2.0, "large": 2.0, "huge": 1.2, "colossal": 0.6, "titanic": 0.3,
    "nine-foot-tall": 20.0, "twelve-foot-tall": 20.0,
    "ten-foot-tall": 20.0, "fourteen-foot-tall": 20.0,
    "twenty-foot-tall": 20.0, "forty-foot-tall": 16.0,
    "three-foot-tall": 10.0, "two-foot-tall": 10.0,
    "six-inch-tall": 12.0, "ten-inch-tall": 12.0,
}

#: Small counts are the readable case; a collective on every part reads as an inventory.
COUNT_WEIGHTS: dict[str, float] = {
    "a dozen": 0.35, "a ring of": 0.6, "a cluster of": 0.6,
    "a fan of": 0.6,
}

#: A slumbering, petrified or ruined subject can only rest, so it is a quiet
#: frame; weighted down so it stays an occasional one.
CONDITION_WEIGHTS: dict[str, float] = {
    "slumbering": 0.35, "petrified": 0.35, "dormant": 0.4, "ruined": 0.6, "abandoned": 0.5,
    "wrecked": 0.5,
}

#: What a fantasy scene is most often about. Beasts, dragons and people carry a
#: frame on their own; a building or an object is best as an occasional subject.
KIND_WEIGHTS: dict[str, float] = {
    "dragon": 1.3, "mythic beast": 1.4, "folk": 1.4, "hybrid folk": 1.0, "giant-kin": 1.0,
    "small folk": 0.9, "spirit or elemental": 0.9, "undead": 0.9, "construct": 0.8,
    "vessel": 0.8, "structure": 0.6, "artifact": 0.6,
}


# ---------------------------------------------------------------------------
# The entity fields -- IN WIDGET ORDER. Never reorder; only ever append.
# ---------------------------------------------------------------------------
#
# The keys and their order match the sci-fi pack exactly, which is what lets an
# entity from either genre fill a slot in the other.

ENTITY_FIELDS: "OrderedDict[str, FieldSpec]" = OrderedDict([
    ("kind", FieldSpec(
        group=_IDENTITY, label="Kind",
        tooltip="What this entity fundamentally is. Scopes every other field on this slot -- "
                "its options and its labels. Set to None to leave the slot empty.",
        brief=True, scope=(ENVIRONMENT_FIELD,), weights=KIND_WEIGHTS,
    )),
    ("subkind", FieldSpec(
        group=_IDENTITY, label="Type",
        tooltip="The specific type within the kind -- a unicorn, a frost troll, a galleon.",
        kind_scoped=True, tag_scoped=True, brief=True,
    )),
    ("scale", FieldSpec(
        group=_IDENTITY, label="Scale",
        tooltip="How big it is relative to a person.",
        brief=True, scope=("subkind", KIND_FIELD), weights=SCALE_WEIGHTS, omission_weight=6.5,
    )),
    ("condition", FieldSpec(
        group=_IDENTITY, label="Condition",
        tooltip="Age and state -- ancient, battle-scarred, slumbering, petrified.",
        brief=True, scope=("subkind", KIND_FIELD), omission_weight=0.6, weights=CONDITION_WEIGHTS,
    )),
    ("variant", FieldSpec(
        group=_IDENTITY, label="Variant",
        tooltip="A hidden draw: the clan, strain or make of this type -- a frost-clan orc, a "
                "witch-flame fire elemental. It picks which of the type's looks go together.",
        widget="hidden", scope=("subkind", KIND_FIELD), omission_weight=1.0,
    )),
    ("form", FieldSpec(
        group=_FORM, label="Form",
        tooltip="The silhouette: a body plan, a build, a hull or a tower's shape. The field "
                "that makes two dragons actually look different.",
        scope=("subkind", "kind"),
    )),
    ("material", FieldSpec(
        group=_FORM, label="Material",
        tooltip="What it is covered in, made of, or wearing.",
        scope=("subkind", "kind"),
    )),
    ("primary_color", FieldSpec(
        group=_SURFACE, label="Primary colour",
        tooltip="The colour of the thing itself -- scales, coat, robes, stone. Describes the "
                "subject, never the lighting.",
        scope=("subkind", KIND_FIELD),
    )),
    ("accent_color", FieldSpec(
        group=_SURFACE, label="Accent colour",
        tooltip="A secondary colour: trim, banding, the underside of a wing.",
    )),
    ("markings", FieldSpec(
        group=_SURFACE, label="Markings",
        tooltip="Heraldry, war paint, patterning. Carries no readable lettering.",
        scope=("subkind", KIND_FIELD),
    )),
    ("surface_detail", FieldSpec(
        group=_SURFACE, label="Surface detail",
        tooltip="Finish and wear at close range -- scars, moss, weathering, stitching of hide.",
        scope=("subkind", "kind"),
    )),
    ("appendages", FieldSpec(
        group=_COMPONENTS, label="Appendages",
        tooltip="What sticks out: horns, wings, tails, tusks, towers and masts.",
        scope=("subkind", KIND_FIELD), count_partner="appendage_count",
    )),
    ("appendage_count", FieldSpec(
        group=_COMPONENTS, label="Appendage count",
        tooltip="How many. Composed into the appendage phrase.",
        scope=("appendages", KIND_FIELD), weights=COUNT_WEIGHTS,
        count_partner="appendages", renders_with="appendages",
    )),
    ("emitters", FieldSpec(
        group=_COMPONENTS, label="Emitters",
        tooltip="What shines with its own light: enchanted gems, rune tracery, ember eyes, "
                "a spell held in the hand.",
        scope=("subkind", KIND_FIELD), count_partner="emitter_count",
    )),
    ("emitter_count", FieldSpec(
        group=_COMPONENTS, label="Emitter count",
        tooltip="How many.",
        scope=("emitters", KIND_FIELD), weights=COUNT_WEIGHTS,
        count_partner="emitters", renders_with="emitters",
    )),
    ("emitter_color", FieldSpec(
        group=_COMPONENTS, label="Emitter colour",
        tooltip="The colour of the magic itself. Belongs to the subject, not the lighting.",
        renders_with="emitters", scope=("subkind", KIND_FIELD),
    )),
    ("armament", FieldSpec(
        group=_COMPONENTS, label="Armament",
        tooltip="Weapons, carried or grown: a longsword, a war maul, horns and talons.",
        scope=("subkind", KIND_FIELD), tag_scoped=True, count_partner="armament_count",
    )),
    ("armament_count", FieldSpec(
        group=_COMPONENTS, label="Armament count",
        tooltip="How many weapons.",
        scope=("armament", KIND_FIELD), weights=COUNT_WEIGHTS,
        count_partner="armament", renders_with="armament",
    )),
    ("sensors", FieldSpec(
        group=_COMPONENTS, label="Sensors",
        tooltip="How it sees: eyes, many eyes, a lantern-bearing gaze.",
        scope=("subkind", KIND_FIELD), count_partner="sensor_count",
    )),
    ("sensor_count", FieldSpec(
        group=_COMPONENTS, label="Sensor count",
        tooltip="How many. A cyclops and a many-eyed horror are different things.",
        scope=("sensors", KIND_FIELD), weights=COUNT_WEIGHTS,
        count_partner="sensors", renders_with="sensors",
    )),
    ("aperture", FieldSpec(
        group=_COMPONENTS, label="Aperture",
        tooltip="The opening: a fanged maw, a visor, a gatehouse arch.",
        scope=("subkind", "kind"), tag_scoped=True,
    )),
    ("extras", FieldSpec(
        group=_COMPONENTS, label="Extras",
        tooltip="One more distinguishing thing -- a saddle, a satchel, a hanging banner.",
        scope=("subkind", KIND_FIELD),
    )),
])

SCENE_FIELDS: "OrderedDict[str, FieldSpec]" = OrderedDict([
    (ENVIRONMENT_FIELD, FieldSpec(
        group=_SCENE, label="Environment",
        tooltip="Where the scene is: wild lands, the water, the sky, underground, a town, "
                "a hall, or a realm beyond the world.",
    )),
    (SITUATION_FIELD, FieldSpec(
        group=_SCENE, label="Situation",
        tooltip="What this entity is doing -- an event in progress, not a pose.",
        scope=("subkind", KIND_FIELD), tag_scoped=True,
    )),
    (RELATION_FIELD, FieldSpec(
        group=_RELATIONS, label="Relation",
        # The quiet pairings; an inert subject has little else, so they stay occasional.
        weights={"side by side with": 0.3, "just out of reach of": 0.6},
        tooltip="How two slots relate. Rendered only when both entities exist. Opt-in.",
        kind_scoped=False, tag_scoped=True, default=NONE,
    )),
    (RELATION_POSITION_FIELD, FieldSpec(
        group=_RELATIONS, label="Position",
        tooltip="Where the first entity sits relative to the second.",
        kind_scoped=False, tag_scoped=False, default=NONE,
    )),
    (CONTEXT_FIELD, FieldSpec(
        group=_SCENE, label="Context",
        tooltip="What else is in the shot besides the subject -- a secondary detail for "
                "scale and story. Always a thing in the world, never a lighting instruction.",
        scope=(ENVIRONMENT_FIELD,), omission_weight=1.4,
    )),
    ("staging", FieldSpec(
        group=_SCENE, label="Placement",
        tooltip="Where the first subject is in the place -- far off across the moor, at the "
                "far end of the hall. Said of the place, never of the picture.",
        scope=(ENVIRONMENT_FIELD,), omission_weight=3.0,
    )),
    ("aspect", FieldSpec(
        group=_SCENE, label="Place state",
        tooltip="What is happening to the place -- driving rain, a fresh fall of snow, autumn "
                "leaves, freshly ransacked. Weather, season and state, or night over an "
                "open-air place.",
        scope=(ENVIRONMENT_FIELD,), omission_weight=5.0,
    )),
])

COUNTS: dict[str, str] = {
    "appendages": "appendage_count",
    "emitters": "emitter_count",
    "armament": "armament_count",
    "sensors": "sensor_count",
}

DISTINCT_COUNTS: tuple[frozenset[str], ...] = (
    frozenset({"appendage_count", "emitter_count", "armament_count", "sensor_count"}),
)
SHARED_VOCABULARY: tuple[frozenset[str], ...] = (
    frozenset({"primary_color", "accent_color", "emitter_color"}),
)


# ---------------------------------------------------------------------------
# Environments -- seven bands
# ---------------------------------------------------------------------------
#
# Wild lands, waterside, underwater, the sky, underground, settlement, interior
# and the otherworld. A place states only what it *is*; the time of day and the
# weather's look belong to a style.

_ENV_WILDS = (
    "ancient oak forest",
    "enchanted forest glade",
    "windswept moorland",
    "rolling highland hills",
    "high mountain pass",
    "snowbound mountain peak",
    "glacier valley",
    "red sandstone canyon",
    "desert of shifting dunes",
    "salt-crusted wasteland",
    "volcanic ashlands",
    "petrified forest",
    "wildflower meadow",
    "bramble-choked valley",
    "forest of giant mushrooms",
    "crystal-studded plateau",
    "overgrown elven ruins",
    "field of standing stones",
    "old battlefield of rusted banners",
    "thorn-wrapped hillside of barrow mounds",
    "jungle temple ruins",
    "desert oasis",
    "towering bamboo forest",
    "terraced hillside vineyard",
    "valley of colossal dragon bones",
)
_ENV_WATERSIDE = (
    "storm-lashed sea cliffs",
    "black sand beach",
    "lake shore below a waterfall",
    "shallow river ford",
    "reed marsh",
    "mangrove fen",
    "frozen lake shore",
    "rocky coast of a stormy sea",
    "pirate cove",
    "plunging waterfall gorge",
)
_ENV_UNDERWATER = (
    "sunken temple ruins",
    "kelp forest depths",
    "coral reef grotto",
    "abyssal sea trench",
    "drowned city streets",
    "giant ribcage reef",
    "flooded bell tower",
    "thermal vent field of black chimneys",
    "bioluminescent pearl grotto",
)
_ENV_SKY = (
    "sea of clouds",
    "floating island archipelago",
    "stormy sky above a mountain range",
    "open sky above a great forest",
    "wind-carved stone spire above the clouds",
    "chained floating citadel rampart",
    "sky-dock lashed to a drifting crag",
    "cataract spilling off a sky island",
)
_ENV_UNDERGROUND = (
    "dwarven great hall",
    "crystal cavern",
    "dragon's hoard cavern",
    "magma cavern",
    "catacomb crypt",
    "abandoned mine tunnels",
    "underground river cavern",
    "fungal grotto",
)
_ENV_SETTLEMENT = (
    "cobbled market square",
    "walled city gate",
    "harbour town quay",
    "village green",
    "castle courtyard",
    "elven treetop village",
    "dwarven mountain stronghold gate",
    "ruined city plaza",
    "gladiatorial arena",
    "tournament jousting field",
    "bustling night market",
    "canal city of arched bridges",
    "weathered ship deck at sea",
    "village of mushroom-capped cottages",
    "arched stone aqueduct",
    "sunken bathhouse courtyard",
)
_ENV_INTERIOR = (
    "royal throne room",
    "castle great hall",
    "wizard's tower study",
    "apothecary's workshop",
    "temple sanctum",
    "vaulted library",
    "dungeon cell block",
    "tavern common room",
    "blacksmith's forge",
    "treasure vault",
    "ice palace hall",
    "grand palace ballroom",
    "domed star observatory",
    "castle kitchen",
    "artificer's clock-tower workshop",
)
_ENV_OTHERWORLD = (
    "fairy ring glade",
    "astral void between worlds",
    "blazing elemental plane",
    "realm of endless night",
    "frozen realm of the frost giants",
    "mirror-still salt sea of reflections",
    "endless stepped brass-gear terrace",
    "forest of towering glass trees",
    "slender silver bridge over a bottomless chasm",
)

ENVIRONMENT_POOL: tuple[str, ...] = (
    _ENV_WILDS + _ENV_WATERSIDE + _ENV_UNDERWATER + _ENV_SKY + _ENV_UNDERGROUND
    + _ENV_SETTLEMENT + _ENV_INTERIOR + _ENV_OTHERWORLD
)

ENVIRONMENT_BANDS: dict[str, tuple[str, ...]] = {
    "wilds": _ENV_WILDS,
    "waterside": _ENV_WATERSIDE,
    "underwater": _ENV_UNDERWATER,
    "sky": _ENV_SKY,
    "underground": _ENV_UNDERGROUND,
    "settlement": _ENV_SETTLEMENT,
    "interior": _ENV_INTERIOR,
    "otherworld": _ENV_OTHERWORLD,
}

#: What else is in the shot. Always secondary, plural or architectural, never a
#: second described subject.
#:
#: Round XV: a place key wins over its band, so each place draws from its own
#: tuple plus the shared tuple of its kind of place. A band-wide list put a wall
#: of library books into a blacksmith's forge and a feasting table into a temple,
#: and made ravens, gulls, herons and a lighthouse most of what stood behind an
#: outdoor subject.
_CTX_OPEN = (
    "ring of weathered standing stones", "ruined arch wrapped in creepers",
    "abandoned campsite of charred logs", "weathered statue of a forgotten king",
    "column of pilgrims on a far road", "lone ancient oak on a rise",
    "carved boundary stone beside the path", "burned-out wagon beside the road",
)
_CTX_FOREST = (
    "hollow fallen trunk furred with moss", "ring of pale toadstools",
    "overgrown shrine among the roots", "weathered statue of a forgotten king",
    "wooden lookout platform high in the branches", "stream winding between the roots",
)
_CTX_PEAKS = (
    "distant range of jagged peaks", "valley winding far below", "stone cairn marking the pass",
    "dwarven waystone carved into the rock",
)
_CTX_BARRENS = (
    "toppled colossal stone statue", "bleached bones of a great beast",
    "abandoned caravan tents", "wind-carved rock arch", "toppled obelisk half-sunk in the ground",
)
_CTX_SEA = (
    "wrecked longship on the rocks", "lighthouse on a distant headland",
    "sea stacks rising from the surf", "overturned rowing boat on the shingle",
)
_CTX_FRESH = (
    "fishing village of stilted huts", "line of weathered pilings",
    "willow trees trailing into the water", "ruined watermill on the far bank",
    "stepping stones across the water",
)
#: Round XXIX: weather as something happening in the frame, never as the light.
_CTX_SNOW = ("squall of snow sweeping across the far slope", "avalanche pouring down a distant mountainside")
_CTX_SAND = ("sandstorm rolling in from the horizon", "tall dust devil whirling past")
CONTEXT_POOLS: dict[str, tuple[str, ...]] = {
    "valley of colossal dragon bones": (
        "row of colossal ribs arching against the sky", "horned dragon skull the size of a house",
        "line of huge vertebrae half-buried in the earth", "curved claw as tall as a tower",
        "scavengers' camp pitched inside a ribcage",
    ),
    "village of mushroom-capped cottages": (
        "row of small round front doors", "winding path lined with toadstools",
        "tiny water mill under a spotted cap", "washing line strung between two stalks",
        "stone well roofed with a broad red cap", "garden of knee-high seedlings",
    ),
    "towering bamboo forest": (
        "moss-covered stone lantern", "weathered wooden shrine among the bamboo",
        "old stone well ringed with ferns", "narrow plank bridge over a stream",
        "row of mossy stone steps climbing between the stalks",
    ),
    "terraced hillside vineyard": (
        "row of staked grapevines", "stone pressing house with a tiled roof",
        "line of wicker baskets heaped with grapes", "cluster of cypress trees on a ridge",
        "terrace edged with wild roses",
    ),
    "plunging waterfall gorge": (
        "tall waterfall plunging into the gorge", "rope bridge strung across the gorge",
        "bank of ferns clinging to the wet rock", "cave mouth behind the falling water",
        "natural arch of water-worn rock",
    ),
    "bustling night market": (
        "row of paper lanterns strung between the stalls", "steaming food stall under an awning",
        "carpet stall heaped with patterned rugs", "fortune teller's striped tent",
        "stack of woven baskets",
    ),
    "canal city of arched bridges": (
        "row of crooked timber-framed houses along the canal", "arched stone bridge over the canal",
        "painted rowing boat tied to a post", "flight of steps leading down to the water",
        "line of striped mooring poles",
    ),
    "weathered ship deck at sea": (
        "ship's wheel on a raised deck", "coil of thick rope", "tall mast hung with rigging",
        "row of lashed-down barrels", "carved wooden railing",
    ),
    "grand palace ballroom": (
        "pair of sweeping marble staircases", "musicians' gallery hung with velvet",
        "row of tall gilt mirrors", "long table set with crystal goblets",
        "chandelier hung with crystal drops",
    ),
    "domed star observatory": (
        "great brass telescope", "domed ceiling painted with constellations", "brass orrery",
        "ladder against a wall of star charts", "globe of the night sky on a stand",
    ),
    "castle kitchen": (
        "huge hearth with a roasting spit", "row of copper pots on hooks",
        "long chopping table heaped with vegetables", "wall of spice jars", "rack of hanging hams",
    ),
    # Weather stays on the band key: a place key would stop a user's own "wilds"
    # or "sky" contexts reaching that place. Its needs keep it where it fits.
    "wilds": _CTX_OPEN + ("line of wildfire creeping along a far ridge",),
    "ancient oak forest": _CTX_FOREST,
    "enchanted forest glade": _CTX_FOREST,
    "forest of giant mushrooms": _CTX_FOREST,
    "bramble-choked valley": _CTX_FOREST + _CTX_OPEN,
    "high mountain pass": _CTX_PEAKS + _CTX_SNOW,
    "snowbound mountain peak": _CTX_PEAKS + _CTX_SNOW + ("frozen waterfall on a cliff face",),
    "glacier valley": _CTX_PEAKS + _CTX_SNOW + ("frozen waterfall on a cliff face",),
    "red sandstone canyon": _CTX_BARRENS + ("tall dust devil whirling past",),
    "desert of shifting dunes": _CTX_BARRENS + _CTX_SAND,
    "salt-crusted wasteland": _CTX_BARRENS + _CTX_SAND,
    "petrified forest": _CTX_BARRENS,
    "volcanic ashlands": _CTX_BARRENS + ("distant volcano trailing a plume of ash",),
    "jungle temple ruins": (
        "toppled stone block wrapped in vines", "toppled carved idol half-buried in roots",
        "stream tumbling over mossy blocks", "hanging curtain of creepers",
    ),
    "desert oasis": (
        "cluster of date palms around a spring", "line of tethered camels",
        "striped trader's tent", "wind-carved rock arch",
    ),
    "pirate cove": (
        "hidden sea cave mouth in the cliff", "overturned rowing boat on the shingle",
        "rotting jetty of salvaged planks", "stack of weathered barrels",
    ),
    "waterside": _CTX_FRESH,
    "storm-lashed sea cliffs": _CTX_SEA + ("waterspout twisting offshore",),
    "black sand beach": _CTX_SEA,
    "rocky coast of a stormy sea": _CTX_SEA + ("waterspout twisting offshore",),
    "underwater": (
        "cluster of toppled marble columns", "shoal of silver fish", "swaying forest of kelp",
        "barnacle-crusted anchor", "sunken statue of a sea god", "scatter of old coins in the sand",
    ),
    "sky": (
        "floating island trailing waterfalls", "distant airship under full sail",
        "towering cloud bank", "scatter of drifting rock islets", "distant floating castle",
        "bolt of lightning lancing down from a storm cloud",
    ),
    "underground": (
        "cluster of pale cave crystals", "flight of stone steps descending into the deep",
        "rope bridge over a deep chasm", "forest of dripping stalactites",
    ),
    "dwarven great hall": (
        "row of rune-carved stone pillars", "long stone feasting table",
        "row of carved ancestor statues", "great forge hearth set into the wall",
    ),
    "crystal cavern": (
        "cluster of pale cave crystals", "mirror-still underground lake", "ceiling of glittering crystal",
        "cluster of crystal spires on the cavern floor", "arch of fused crystal columns",
    ),
    "dragon's hoard cavern": (
        "heap of spilled gold coins", "scatter of bones of past challengers",
        "toppled suit of armour half-buried in gold",
        "pile of jewelled goblets and crowns", "long scorch mark across the rock face",
    ),
    "magma cavern": (
        "flow of slow-moving lava", "field of black basalt columns", "bubbling basin of molten rock",
        "crust of cracked black rock", "plume of steam from a crack in the floor",
    ),
    "catacomb crypt": (
        "wall of niches stacked with skulls", "row of stone sarcophagi",
        "carved burial effigy on a tomb lid",
        "row of burial urns in a niche", "scatter of crumbling burial goods",
    ),
    "abandoned mine tunnels": (
        "abandoned mine cart on rusted rails", "sagging timber shoring beams",
        "rusted pickaxe left against the wall",
        "rusted ore bucket hanging from a winch", "side tunnel choked with fallen rubble",
    ),
    "underground river cavern": (
        "rope bridge over a deep chasm", "flight of stone steps descending into the deep",
        "glistening curtain of flowstone",
        "stack of fishing spears against the rock", "narrow ledge running beside the water",
    ),
    "fungal grotto": (
        "cluster of luminous toadstools", "spore-dusted stalagmites", "towering pale mushroom stalk",
        "carpet of soft grey moss", "shelf fungus growing in tiers up a stalagmite",
    ),
    "settlement": (
        "row of timber-framed shops", "crowd of townsfolk at a distance",
        "stone well at the square's centre", "row of market stalls under striped awnings",
    ),
    "walled city gate": (
        "banner-hung stretch of castle wall", "line of guards on the battlements",
        "cluster of wagons waiting at the gate",
        "pair of iron-studded gatehouse doors", "toll keeper's booth by the gate",
    ),
    "harbour town quay": (
        "moored fishing boat at the quay", "stack of barrels and crates", "tall ship at the dock",
        "heap of drying fishing nets", "stack of lobster pots",
    ),
    "village green": (
        "row of thatched cottages", "stone well at the green's edge", "ribbon-hung maypole",
        "duck pond ringed with reeds", "timber-framed inn with a thatched porch",
    ),
    "castle courtyard": (
        "banner-hung stretch of castle wall", "row of stable doors", "rack of practice spears",
        "stone well with a wooden windlass", "row of straw archery targets",
    ),
    "elven treetop village": (
        "graceful bridge between two great trees", "lantern-hung platform among the branches",
        "spiral stair winding around a trunk",
        "woven walkway strung between platforms", "archway grown from living branches",
    ),
    "dwarven mountain stronghold gate": (
        "pair of carved guardian statues", "great stone stair cut into the mountain",
        "pair of rune-carved bronze doors set into the rock", "line of carts loaded with ore", "stone bridge across a deep ravine",
    ),
    "ruined city plaza": (
        "toppled statue of a forgotten ruler", "broken fountain choked with weeds",
        "collapsed colonnade",
        "cracked mosaic floor", "row of roofless market arches",
    ),
    "gladiatorial arena": (
        "tiered stone seating", "iron portcullis gate", "rack of blunted weapons",
        "sand-strewn fighting pit", "row of iron-barred holding cages",
    ),
    "tournament jousting field": (
        "row of striped pavilions", "tiered wooden spectator seating", "rack of tournament lances",
        "pennant-hung barrier fence",
    ),
    "royal throne room": (
        "row of tall stained-glass windows", "row of hanging battle banners",
        "raised dais under a carved canopy",
        "long red carpet leading to the throne", "pair of carved stone lions",
    ),
    "castle great hall": (
        "long feasting table", "stone hearth with a banked fire", "row of hanging battle tapestries",
        "minstrels' gallery above the hall", "row of mounted antlers",
    ),
    "wizard's tower study": (
        "shelf of arcane curiosities", "desk buried under unrolled scrolls", "brass orrery",
        "iron cauldron on a tripod", "stack of dusty spellbooks",
    ),
    "apothecary's workshop": (
        "shelf of stoppered jars", "bundle of drying roots hung from a beam", "bubbling alembic",
        "mortar and pestle on a scarred bench", "rack of glass vials",
    ),
    "temple sanctum": (
        "carved stone altar", "towering statue of a deity", "row of stone pews",
        "row of votive candles", "bronze offering bowl on a tripod",
    ),
    "vaulted library": (
        "wall of leather-bound books", "reading lectern", "tall rolling ladder",
        "chained book on a stone stand", "globe of the known world",
    ),
    "ice palace hall": (
        "row of fluted ice pillars", "frozen fountain", "throne carved from a single block of ice",
        "staircase of clear ice", "chandelier of icicles",
    ),
    "dungeon cell block": (
        "row of iron-barred cells", "set of rusted manacles on the wall", "iron candelabra",
        "heap of mouldy straw", "iron-banded door with a grille",
    ),
    "tavern common room": (
        "crowded bar counter", "stack of ale barrels behind the bar", "stone hearth with a banked fire",
        "long trestle table", "rack of pewter tankards",
    ),
    "blacksmith's forge": (
        "anvil beside the hearth", "rack of tongs and hammers", "quenching trough",
        "rack of polished weapons along one wall",
    ),
    "treasure vault": (
        "heap of spilled gold coins", "row of iron-bound chests", "suit of armour on a stand",
        "jewelled crown on a velvet cushion", "stack of silver ingots",
    ),
    "fairy ring glade": ("ring of tall pale mushrooms", "circle of dancing fey lights", "moss-covered tree stump", "patch of bluebells", "mossy log hollowed by age"),
    "astral void between worlds": (
        "field of floating crystal shards", "distant silhouette of a vast palace",
        "cloud of drifting silver motes",
        "slowly turning ring of stone", "shattered moon drifting in pieces",
    ),
    "blazing elemental plane": ("flow of slow-moving lava", "field of black basalt columns", "fountain of roaring flame", "towering obsidian spire", "field of cracked black glass"),
    "realm of endless night": ("toppled idol of black iron", "circle of pale standing stones", "scatter of silver bones", "black lake as still as glass", "ruined tower of pale stone"),
    "frozen realm of the frost giants": ("towering ice-carved statue", "field of frozen warriors", "giant war axe half-buried in snow", "giant's frozen war horn", "great hall carved into a glacier"),
    # Content ideas round
    "wind-carved stone spire above the clouds": (
        "distant floating stone arch", "flock of soaring sky-birds far below",
        "weathered stone cairn at the spire rim", "ragged banner lashed to a wind-bent pole",
    ),
    "chained floating citadel rampart": (
        "heavy iron chain stretching away into the clouds", "row of tall battlements against the sky",
        "distant flying ship riding the wind", "iron brazier blazing in the wind",
    ),
    "sky-dock lashed to a drifting crag": (
        "timber gangway reaching out over the drop", "heavy iron ring bolted into raw rock",
        "stack of strapped cargo crates", "distant airship riding at anchor",
    ),
    "cataract spilling off a sky island": (
        "sheet of falling water vanishing into white cloud", "faint rainbow arching through the spray",
        "curtain of hanging moss over wet rock", "distant floating isle trailing thin falls",
    ),
    "giant ribcage reef": (
        "curve of colossal bleached ribs arching above", "cluster of branching reef fans on bone",
        "shoal of darting silver fish between the ribs", "half-buried vertebra encrusted with shells",
    ),
    "flooded bell tower": (
        "huge verdigris bell lying on its side in the silt",
        "huge green bronze bell hanging from a stone arch",
        "arched stone belfry window opening on dark water", "swaying fronds of kelp rooted in the masonry",
    ),
    "thermal vent field of black chimneys": (
        "cluster of black mineral chimneys", "rising column of dark mineral smoke",
        "bed of pale tube-worms hugging the warm rock", "crust of yellow mineral over the rocks",
    ),
    "bioluminescent pearl grotto": (
        "cluster of giant pale luminous shells", "curtain of luminous drifting tendrils",
        "vaulted grotto roof studded with pearly nodules", "shoal of translucent shimmering fish",
    ),
    "mirror-still salt sea of reflections": (
        "lone white spire mirrored beneath itself",
        "row of tall crystal-crusted posts marching to the horizon",
        "bank of cloud mirrored perfectly underfoot", "cluster of wind-carved salt pillars",
    ),
    "endless stepped brass-gear terrace": (
        "colossal brass gear slowly turning in the floor", "tier of notched terraces climbing away",
        "row of huge bronze pendulums swinging in unison", "archway of interlocking toothed rings",
    ),
    "forest of towering glass trees": (
        "towering trunk of clear green glass", "fallen glass bough shattered into glittering shards",
        "canopy of sharp glass fronds", "ring of glassy roots gripping the pale earth",
    ),
    "slender silver bridge over a bottomless chasm": (
        "parapet of polished silver filigree", "sheer drop vanishing into deep darkness below",
        "far gatehouse at the end of the span", "cluster of drifting silver motes along the span",
    ),
    "arched stone aqueduct": (
        "line of towering masonry arches marching away", "narrow stone channel brimful of clear water",
        "moss-draped stone pier rising from the valley", "weathered bronze sluice gate along the parapet",
    ),
    "sunken bathhouse courtyard": (
        "stepped marble basin filled with still emerald water", "row of fluted colonnade pillars",
        "weathered stone spout pouring a thin stream", "damp mossy tile pavement beside the basin",
    ),
    "artificer's clock-tower workshop": (
        "wall of giant interlocking brass gears", "huge round clock face of frosted glass seen from inside",
        "workbench heaped with tiny springs and gears",
        "long bronze pendulum hanging from dark timber beams",
    ),
}


# ---------------------------------------------------------------------------
# Kinds and types
# ---------------------------------------------------------------------------

KINDS: tuple[str, ...] = (
    "dragon",
    "mythic beast",
    "giant-kin",
    "small folk",
    "hybrid folk",
    "folk",
    "spirit or elemental",
    "undead",
    "construct",
    "structure",
    "vessel",
    "artifact",
)

#: Which kinds a place can hold. A band key covers its places; a place key wins.
KIND_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: KINDS,
    "wilds": ("dragon", "mythic beast", "giant-kin", "small folk", "hybrid folk", "folk",
              "spirit or elemental", "undead", "construct", "structure", "vessel", "artifact"),
    "waterside": ("dragon", "mythic beast", "giant-kin", "small folk", "hybrid folk", "folk",
                  "spirit or elemental", "undead", "structure", "vessel", "artifact"),
    "underwater": ("dragon", "mythic beast", "hybrid folk", "spirit or elemental", "undead",
                   "artifact"),
    "sky": ("dragon", "mythic beast", "spirit or elemental", "vessel"),
    "floating island archipelago": ("dragon", "mythic beast", "spirit or elemental", "vessel",
                                    "structure", "artifact", "folk"),
    "wind-carved stone spire above the clouds": ("dragon", "mythic beast", "spirit or elemental", "vessel",
                                                 "structure", "artifact", "folk"),
    "chained floating citadel rampart": ("dragon", "mythic beast", "spirit or elemental", "vessel",
                                         "structure", "artifact", "folk"),
    "sky-dock lashed to a drifting crag": ("dragon", "mythic beast", "spirit or elemental", "vessel",
                                           "structure", "artifact", "folk"),
    "cataract spilling off a sky island": ("dragon", "mythic beast", "spirit or elemental", "vessel",
                                                         "artifact"),
    "astral void between worlds": ("dragon", "mythic beast", "spirit or elemental", "undead",
                                   "artifact"),
    "underground": ("dragon", "mythic beast", "giant-kin", "small folk", "folk",
                    "spirit or elemental", "undead", "construct", "artifact"),
    "settlement": ("dragon", "mythic beast", "giant-kin", "small folk", "hybrid folk", "folk",
                   "undead", "construct", "structure", "vessel", "artifact"),
    # A deck holds who sails on it or boards it, never a building or another ship.
    "weathered ship deck at sea": ("mythic beast", "small folk", "hybrid folk", "folk",
                                   "spirit or elemental", "undead", "construct", "artifact"),
    "interior": ("small folk", "hybrid folk", "folk", "spirit or elemental", "undead",
                 "construct", "artifact"),
    # A plane of living fire holds what fire cannot kill: a knight was drawn
    # standing in the flames with a lantern.
    "blazing elemental plane": ("dragon", "spirit or elemental", "undead", "construct", "artifact"),
    # The frost giants' own realm could not hold a giant.
    "frozen realm of the frost giants": ("dragon", "mythic beast", "giant-kin", "hybrid folk", "folk",
                                         "spirit or elemental", "undead", "construct", "structure",
                                         "vessel", "artifact"),
    "otherworld": ("dragon", "mythic beast", "hybrid folk", "folk", "spirit or elemental",
                   "undead", "construct", "structure", "artifact"),
    "sunken bathhouse courtyard": (
        "dragon", "mythic beast", "giant-kin", "small folk", "hybrid folk", "folk",
        "spirit or elemental", "undead", "construct", "artifact",
    ),
}

SUBKIND_GROUPS: dict[str, tuple[str, ...]] = {
    # dragon
    "winged dragon": ("true dragon", "elder dragon", "drake", "wyvern", "fire drake", "skeletal dragon"),
    "serpent wyrm": ("wyrm", "lindworm", "cave wyrm"),
    "sea wyrm": ("sea serpent", "leviathan", "abyssal wyrm", "anglerfish-headed serpent"),
    "many-headed dragon": ("hydra", "marsh hydra"),
    # mythic beast
    "hoofed beast": ("unicorn", "nightmare steed", "kelpie", "silver stag"),
    "winged beast": ("pegasus", "hippogriff", "griffin", "roc", "phoenix", "thunderbird",
                     "cockatrice", "giant eagle", "obsidian-feathered raven"),
    "chimeric beast": ("manticore", "chimera", "sphinx"),
    "great beast": ("dire wolf", "cave bear", "great tusked boar", "basilisk", "behemoth",
                    "giant cave spider", "hellhound", "treant", "woolly mammoth", "giant scorpion",
                    "giant toad", "nine-tailed fox", "antlered frost hound", "moss-backed giant tortoise"),
    "sea beast": ("kraken", "hippocamp", "giant sea turtle"),
    # giant-kin
    "troll": ("cave troll", "bridge troll", "frost troll", "moss troll", "river troll"),
    "ogre-kin": ("ogre", "ogre brute", "ogre shaman"),
    "giant": ("hill giant", "frost giant", "fire giant", "stone giant", "cyclops", "ettin"),
    # small folk
    "goblinoid": ("goblin", "goblin shaman", "kobold", "redcap"),
    "gnome-kin": ("gnome tinkerer", "forest gnome", "brownie", "mushroom creature"),
    "winged fey": ("pixie", "sprite", "imp", "bog sprite"),
    # hybrid folk
    "hoofed folk": ("centaur", "satyr", "faun", "minotaur"),
    "serpent folk": ("gorgon", "naga", "lamia"),
    "beast folk": ("werewolf", "lizardfolk warrior"),
    "winged folk": ("harpy",),
    "sea folk": ("merfolk", "selkie"),
    "tree folk": ("dryad",),
    # folk
    "adventurer": ("knight", "paladin", "ranger", "cleric", "bard", "rogue", "sorcerer",
                   "hedge witch", "druid", "monk", "necromancer", "warlord", "blacksmith",
                   "herbalist", "travelling merchant", "archer", "beastmaster", "potion-brewer",
                   "wandering scholar", "gladiator", "pirate captain", "witch hunter", "queen",
                   "court jester", "fisher", "farmer"),
    "elf": ("wood elf archer", "high elf mage", "elven bladedancer", "dark elf assassin"),
    "dwarf": ("mountain dwarf smith", "dwarf axe-warden", "dwarf runesmith", "dwarf miner"),
    "orc": ("orc warchief", "orc shaman", "orc raider"),
    "halfling": ("halfling burglar", "halfling scout"),
    # spirit or elemental
    "elemental": ("fire elemental", "water elemental", "air elemental", "storm elemental",
                  "ice elemental", "earth elemental", "magma elemental"),
    "fey spirit": ("will-o'-wisp", "sylph", "undine", "forest spirit"),
    "greater spirit": ("djinn", "celestial guardian"),
    # undead
    "walking dead": ("skeleton warrior", "ghoul", "death knight", "lich", "mummy", "revenant",
                     "drowned revenant", "bone-cage colossus"),
    "restless spirit": ("wraith", "banshee", "spectral knight"),
    # construct
    "golem": ("stone golem", "clay golem", "iron golem", "bronze colossus", "crystal golem"),
    "animated": ("animated armour", "clockwork guardian", "living statue", "gargoyle",
                 "coloured-glass knight", "wicker harvest giant", "porcelain court sentinel"),
    # Round XXIX: a made animal. No token says "clock" -- the word drew a clock face.
    "brass beast": ("brass hound", "brass stag", "brass spider", "brass falcon", "brass bull",
                    "brass owl"),
    # structure
    "fortification": ("castle", "watchtower", "ruined keep", "city gate", "fortified bridge"),
    "sacred site": ("shrine", "temple", "standing stone circle", "mountain monastery",
                    "wayside shrine"),
    "arcane tower": ("wizard's tower", "floating citadel", "crystal spire"),
    "dwelling": ("elven tree palace", "dwarven stronghold gate", "windmill", "lighthouse",
                 "witch's hut"),
    # vessel
    "sailing ship": ("galleon", "longship", "war galley", "river barge", "pirate sloop",
                     "river ferry"),
    "flying ship": ("airship", "sky galleon", "cloud skiff", "hot-air balloon", "flying carpet"),
    "snow sled": ("dog sled", "reindeer sleigh"),
    "land vehicle": ("war chariot", "merchant caravan wagon", "royal carriage", "siege tower",
                     "painted travelling wagon"),
    # artifact
    # An object a hand could lift, which rests on something; and a set piece that
    # stands in the scene. A war horn left the pool: a carried object with nothing
    # to rest on was drawn hanging in the middle of a forest.
    "relic": ("crystal orb", "enchanted tome", "reliquary", "magic mirror", "jewelled crown",
              "staff of power", "jewelled chalice", "dragon egg", "ancient hourglass",
              "black grail", "singing harp", "bubbling cauldron"),
    "monument": ("sword in the stone", "runestone", "cursed idol", "portal arch",
                 "rune-carved anvil", "dragon-skull totem", "weeping idol"),
}

SUBKIND_POOLS: dict[str, tuple[str, ...]] = {
    "dragon": SUBKIND_GROUPS["winged dragon"] + SUBKIND_GROUPS["serpent wyrm"]
    + SUBKIND_GROUPS["sea wyrm"] + SUBKIND_GROUPS["many-headed dragon"],
    "mythic beast": SUBKIND_GROUPS["hoofed beast"] + SUBKIND_GROUPS["winged beast"]
    + SUBKIND_GROUPS["chimeric beast"] + SUBKIND_GROUPS["great beast"]
    + SUBKIND_GROUPS["sea beast"],
    "giant-kin": SUBKIND_GROUPS["troll"] + SUBKIND_GROUPS["ogre-kin"] + SUBKIND_GROUPS["giant"],
    "small folk": SUBKIND_GROUPS["goblinoid"] + SUBKIND_GROUPS["gnome-kin"]
    + SUBKIND_GROUPS["winged fey"],
    "hybrid folk": SUBKIND_GROUPS["hoofed folk"] + SUBKIND_GROUPS["serpent folk"]
    + SUBKIND_GROUPS["winged folk"] + SUBKIND_GROUPS["sea folk"] + SUBKIND_GROUPS["tree folk"]
    + SUBKIND_GROUPS["beast folk"],
    "folk": SUBKIND_GROUPS["adventurer"] + SUBKIND_GROUPS["elf"] + SUBKIND_GROUPS["dwarf"]
    + SUBKIND_GROUPS["orc"] + SUBKIND_GROUPS["halfling"],
    "spirit or elemental": SUBKIND_GROUPS["elemental"] + SUBKIND_GROUPS["fey spirit"]
    + SUBKIND_GROUPS["greater spirit"],
    "undead": SUBKIND_GROUPS["walking dead"] + SUBKIND_GROUPS["restless spirit"],
    "construct": SUBKIND_GROUPS["golem"] + SUBKIND_GROUPS["animated"] + SUBKIND_GROUPS["brass beast"],
    "structure": SUBKIND_GROUPS["fortification"] + SUBKIND_GROUPS["sacred site"]
    + SUBKIND_GROUPS["arcane tower"] + SUBKIND_GROUPS["dwelling"],
    "vessel": SUBKIND_GROUPS["sailing ship"] + SUBKIND_GROUPS["flying ship"]
    + SUBKIND_GROUPS["land vehicle"] + SUBKIND_GROUPS["snow sled"],
    "artifact": SUBKIND_GROUPS["relic"] + SUBKIND_GROUPS["monument"],
}

# ---------------------------------------------------------------------------
# Form -- the silhouette, keyed where the body differs
# ---------------------------------------------------------------------------
#
# An iconic creature is keyed by its own type, so a unicorn never draws a
# griffin's body; a group shares forms only where every member fits them.

_FORM_WINGED_DRAGON = (
    "long-necked four-legged winged body", "heavy-shouldered four-legged winged body",
    "lean whip-tailed winged body", "serpentine winged body on four short legs",
    "two-legged body with wing-arms", "barrel-chested horned winged body",
    "sleek crested winged body",
)
_FORM_SERPENT_WYRM = (
    "long serpentine body", "coiled serpentine body with two clawed forelegs",
    "armoured burrowing serpentine body", "ridged serpentine body with a spiked tail",
    # Round XXI: wyrms read as one animal ("too similar"); more silhouettes.
    "two-legged lindworm body with a coiling tail", "long sinuous cave-serpent body",
    "frilled serpentine body on stubby clawed legs",
)
_FORM_SEA_SERPENT = (
    "finned serpentine body", "vast eel-like body with a crested spine",
    "ridged sea-serpent body with paddle fins", "long coiling sea-serpent body",
)
_FORM_HYDRA = (
    "heavy body with a cluster of serpent heads", "squat many-headed body", "long-necked many-headed body",
)
_FORM_HORSE = ("slender horse body", "powerful warhorse body", "long-maned horse body")
_FORM_WINGED_HORSE = ("feather-winged horse body", "broad-winged warhorse body")
_FORM_GIANT = ("towering muscular body", "rangy weathered body", "massive broad-chested body")
_FORM_FOLK = (
    "tall lean build", "broad powerful build", "wiry agile build", "stocky solid build",
    "weathered rangy build", "slight nimble build",
)
_FORM_ELEMENTAL = (
    "towering humanoid shape", "swirling vortex shape", "crouching bestial shape",
    "tall serpentine shape", "billowing cloak-like shape", "coiling ribbon-like shape",
    "hunched many-limbed shape",
)
_FORM_WALKING_DEAD = (
    "gaunt skeletal frame", "hunched emaciated frame", "tall armoured frame",
    "withered robed frame",
)
_FORM_RESTLESS = ("tattered translucent shape", "hooded drifting shape", "armoured translucent shape")
_FORM_GOLEM = ("hulking humanoid body", "towering blocky body", "broad-shouldered squat body")

# ---------------------------------------------------------------------------
# Variants -- the clan, strain or make of a type (0.8.0)
# ---------------------------------------------------------------------------

#: A variant is a hidden draw that picks which of a type's own looks go together:
#: a frost-clan orc wears frost-rimed furs, a swamp-dwelling one reed armour. The
#: looks it owns are authored into the type's pools below and named here, so a
#: pool is still a literal; ``VALUE_VARIANTS`` says who owns what.
VARIANT_POOLS: dict[str, tuple[str, ...]] = {
    # A kind with no variants of its own has an empty key of its own, declared in
    # OMITTED_POOLS.
    "dragon": (), "mythic beast": (), "giant-kin": (), "small folk": (), "hybrid folk": (),
    "folk": (), "spirit or elemental": (), "undead": (), "construct": (), "structure": (),
    "vessel": (), "artifact": (),
    "orc": ("frost-clan", "swamp-dwelling", "iron-tusk", "ash-wastes", "skull-taker"),
    "fire elemental": ("witch-flame", "cinder-wreathed", "smoke-crowned", "sun-forged"),
    "water elemental": ("tide-born", "marsh-born", "brine-crusted"),
    "air elemental": ("cloud-trailing", "sand-scouring", "leaf-whirling"),
    "storm elemental": ("thunderhead", "hail-laden", "squall-born"),
    "ice elemental": ("rime-crusted", "glacier-born", "frost-feathered"),
    "earth elemental": ("moss-grown", "crystal-veined", "clay-born"),
    "magma elemental": ("obsidian-crusted", "ash-belching", "slag-heaped"),
    "winged dragon": ("gold-hoarding", "storm-crowned", "venom-blooded", "volcanic-plated", "bone-crested"),
    "serpent wyrm": ("barrow-haunting", "venom-blooded", "earth-burrowing"),
    "many-headed dragon": ("regenerating", "poison-breathed", "chain-scarred"),
    "sea wyrm": ("tempest-born", "weed-shrouded", "harpoon-scarred"),
    "hoofed beast": ("moon-blessed", "wild-born", "royal-bred"),
    "winged beast": ("war-trained", "storm-feathered", "moult-ragged"),
    "phoenix": ("new-hatched", "ash-feathered", "sun-touched"),
    "chimeric beast": ("war-bred", "mange-ridden", "temple-kept"),
    "great beast": ("pack-leading", "winter-coated", "arrow-scarred"),
    "basilisk": ("lichen-backed", "desert-bred", "crystal-spined"),
    "giant cave spider": ("web-weaving", "venom-sacked", "brood-mothering"),
    "hellhound": ("brimstone-bred", "chain-broken", "ash-coated"),
    "treant": ("oak-elder", "blighted", "blossoming"),
    "woolly mammoth": ("tundra-herding", "war-harnessed", "old-bull"),
    "giant scorpion": ("dune-dwelling", "venom-heavy", "tomb-haunting"),
    "sea beast": ("barnacle-bound", "weed-trailing", "ship-fighting"),
    "troll": ("bone-gnawing", "toad-skinned", "scar-knotted"),
    "ogre-kin": ("clan-painted", "raiding", "bone-adorned"),
    "giant": ("chieftain", "outcast", "war-band"),
    "frost giant": ("jarl-ranked", "rime-armoured", "raiding"),
    "fire giant": ("forge-lord", "ash-clan", "lava-walking"),
    "goblinoid": ("warband", "mushroom-cult", "trap-making"),
    "gnome-kin": ("tinker-minded", "hearth-keeping", "moss-hatted"),
    "winged fey": ("frost-touched", "thorn-court", "summer-court"),
    "imp": ("brimstone", "familiar-bound", "chain-tethered"),
    "hoofed folk": ("war-herd", "wine-revelling", "wood-wandering"),
    "minotaur": ("arena-champion", "temple-bound", "trophy-taking"),
    "serpent folk": ("temple-priestess", "venom-cult", "royal-blooded"),
    "winged folk": ("carrion-feeding", "storm-shrieking", "nest-hoarding"),
    "sea folk": ("reef-court", "kelp-ranging", "wreck-scavenging"),
    "selkie": ("storm-coast", "shore-wed", "moon-tide"),
    "tree folk": ("oak-bound", "willow-weeping", "autumn-turned"),
    "knight": ("errant", "order-sworn", "tourney"),
    "paladin": ("sun-sworn", "grail-seeking", "penitent"),
    "adventurer": ("guild-bound", "highland-born", "city-bred"),
    "cleric": ("battle-priest", "pilgrim", "high-temple"),
    "sorcerer": ("court-kept", "wild-blooded", "desert-born"),
    "hedge witch": ("bog-dwelling", "village-kept", "crow-keeping"),
    "druid": ("grove-elder", "beast-bonded", "stone-circle"),
    "monk": ("cloistered", "fist-sworn", "mendicant"),
    "necromancer": ("court-kept", "grave-robbing", "bone-cult"),
    "blacksmith": ("village", "armourer", "guild-master"),
    "herbalist": ("road-wandering", "temple-garden", "swamp-gathering"),
    "travelling merchant": ("spice-road", "pedlar", "guild-rich"),
    "wandering scholar": ("archive-bound", "star-reading", "exiled"),
    "gladiator": ("arena-champion", "pit-fighting", "beast-hunting"),
    "pirate captain": ("privateer", "corsair", "barnacle-cursed"),
    "witch hunter": ("inquisition-sworn", "frontier", "penitent"),
    "elf": ("moon-court", "exile", "highborn"),
    "high elf mage": ("astral-order", "court-sworn", "battle-trained"),
    "dwarf": ("deep-hold", "clan-thane", "ironbound"),
    "halfling": ("shire-born", "river-folk", "road-wise"),
    "will-o'-wisp": ("bog-lantern", "grave-candle", "frost-born"),
    "sylph": ("storm-veiled", "zephyr", "high-air"),
    "undine": ("spring-born", "brackish", "glacial"),
    "forest spirit": ("fungal", "evergreen", "blooming"),
    "walking dead": ("barrow-risen", "plague-dead", "war-dead"),
    "death knight": ("oathbreaker", "frost-cursed", "hellforged"),
    "lich": ("crowned", "tomb-scholar", "ice-throned"),
    "mummy": ("royal", "peat-preserved", "priest-cursed"),
    "drowned revenant": ("shipwrecked", "fisher-dead", "river-taken"),
    "restless spirit": ("widowed", "battle-slain", "plague-year"),
    "stone golem": ("temple-guarding", "quarry-hewn", "war-forged"),
    "clay golem": ("potter-made", "riverbed-shaped", "kiln-fired"),
    "iron golem": ("furnace-born", "rust-eaten", "siege-built"),
    "bronze colossus": ("harbour-standing", "sun-temple", "crack-mended"),
    "crystal golem": ("geode-hearted", "smoke-cored", "frost-grown"),
    "animated armour": ("tourney", "battlefield", "ceremonial"),
    "clockwork guardian": ("court-made", "mine-built", "old-mechanism"),
    "living statue": ("garden", "tomb-carved", "temple-idol"),
    "gargoyle": ("cathedral", "moss-eaten", "rain-pitted"),
    "brass beast": ("court-made", "war-built", "prototype"),
    "fortification": ("border-march", "royal", "dwarf-built", "cliff-carved", "salt-bleached", "ice-hewn"),
    "sacred site": ("sun-cult", "moon-cult", "old-faith", "root-bound"),
    "standing stone circle": ("druid-kept", "giant-raised", "witch-cursed"),
    "arcane tower": ("star-reading", "elemental-bound", "hermit-kept", "ice-hewn"),
    "crystal spire": ("prism-cut", "deep-grown", "rune-veined"),
    "elven tree palace": ("summer-court", "winter-court", "old-grove"),
    "dwarven stronghold gate": ("deep-clan", "ancestor-carved", "war-scarred"),
    "dwelling": ("coastal", "village", "hill-farm", "root-bound", "salt-bleached"),
    "witch's hut": ("bog-sunk", "gingerbread", "bone-fenced"),
    "sailing ship": ("royal-navy", "merchant-guild", "raiding",
                     "bone-ribbed", "swan-carved"),
    "flying ship": ("gnome-built", "royal", "raider-crewed"),
    "war chariot": ("royal-guard", "steppe", "spiked"),
    "land vehicle": ("road-worn", "fairground", "wealthy"),
    "siege tower": ("dwarf-built", "orc-built", "royal-army"),
    "crystal orb": ("seer-kept", "dragon-forged", "fey"),
    "enchanted tome": ("forbidden", "elven", "monastery"),
    "relic": ("saint-blessed", "pagan", "hexed"),
    "magic mirror": ("queen-owned", "fey", "hexed"),
    "jewelled crown": ("elven", "dwarven", "barbarian"),
    "staff of power": ("druidic", "court", "bone-cult"),
    "jewelled chalice": ("temple", "plundered", "elven"),
    "ancient hourglass": ("star-charting", "dragon-hoard", "grave"),
    "singing harp": ("elven", "college", "sea-cursed"),
    "bubbling cauldron": ("coven-kept", "kitchen-worn", "bone-footed"),
    "skeletal dragon": ("crypt-raised", "battlefield-raised", "ice-entombed"),
    "nine-tailed fox": ("shrine-guarding", "moon-born", "mountain-dwelling"),
    "flying carpet": ("palace-woven", "thief-patched", "star-embroidered"),
    "monument": ("giant-raised", "elder-age", "temple-kept"),
    "giant toad": ("bog-fattened", "warning-striped", "stone-backed"),
    "beast folk": ("tribe-sworn", "outcast", "trophy-hunting"),
    "queen": ("warrior", "widowed", "newly crowned"),
    "court jester": ("carnival", "road-wandering", "masked"),
    "fisher": ("deep-water", "river-bred", "pearl-diving"),
    "farmer": ("hill-country", "orchard-keeping", "harvest-hired"),
    "djinn": ("lamp-bound", "dune-born", "palace-serving"),
    "celestial guardian": ("star-armoured", "mercy-bearing", "gate-keeping"),
    "hot-air balloon": ("fairground", "scouting", "royal"),
    "snow sled": ("festival", "chieftain-built", "fur-trading"),
    # Content ideas round -- subkind-specific variants.
    "bone-cage colossus": ("barrow-bound", "battlefield-raised", "iron-riveted"),
    "coloured-glass knight": ("chapel-kept", "lead-mended", "furnace-blown"),
    "wicker harvest giant": ("ribbon-hung", "fire-charred", "sheaf-stuffed"),
    "porcelain court sentinel": ("gold-mended", "vine-painted", "mask-faced"),
    "brass owl": ("gilded-plumage", "soot-darkened", "verdigris-winged"),
    "antlered frost hound": ("rime-pelted", "glacier-bred", "winter-scarred"),
    "obsidian-feathered raven": ("ash-dusted", "rune-etched", "glass-plumed"),
    "anglerfish-headed serpent": ("trench-scarred", "barnacle-hung", "glass-skinned"),
    "mushroom creature": ("spotted-cap", "shelf-fungus", "ink-cap"),
    "bog sprite": ("reed-clad", "moss-cloaked", "frogskin-clad"),
    "moss-backed giant tortoise": ("ruin-bearing", "grove-topped", "tide-worn"),
}
_VARIANT_MATERIAL: dict[str, tuple[str, ...]] = {
    "orc": (
        "suit of frost-rimed fur and hide armour", "suit of mud-caked reed-woven armour",
        "suit of riveted iron plate armour", "suit of sand-scoured scale-and-leather armour",
        "suit of armour hung with trophy skulls",
    ),
    "fire elemental": (
        "eerie cold spirit-fire", "smouldering slag and drifting cinders",
        "flame wrapped in rolling smoke", "white-hot sunfire",
    ),
    "water elemental": (
        "surging foam-flecked tidewater", "brackish marsh water thick with weed",
        "seawater crusted with salt",
    ),
    "air elemental": (
        "thin cold wind trailing wisps of cloud", "scouring wind laden with sand",
        "spinning wind full of torn leaves",
    ),
    "storm elemental": (
        "towering thundercloud", "churning cloud pelting hail", "racing squall of wind-driven rain",
    ),
    "ice elemental": ("rime-crusted packed snow", "ancient glacier ice", "feathery hoarfrost over clear ice"),
    "earth elemental": (
        "mossy earth and tangled roots", "granite seamed with crystal veins",
        "wet river clay and stones",
    ),
    "magma elemental": (
        "glassy obsidian plates over molten rock", "molten rock under a crust of ash",
        "heaped slag and cooling iron",
    ),
    "winged dragon": (
        "scales crusted with embedded coins", "lightning-scarred scales", "acid-pitted scales",
        "cooled volcanic plate scales", "scales ridged with pale bone crests",
    ),
    "serpent wyrm": ("grave-dust dulled scales", "venom-glossed scales", "soil-scoured scales"),
    "many-headed dragon": (
        "scales knotted with regrowth scars", "venom-stained scales", "scales worn smooth by old chains",
    ),
    "sea wyrm": (
        "salt-scoured scales", "scales hung with trailing weed", "scales gouged by old harpoons",
    ),
    "hoofed beast": ("moon-dappled coat", "burr-tangled coat", "ribbon-braided coat"),
    "winged beast": ("harness-worn plumage", "storm-ruffled plumage", "ragged moulting plumage"),
    "phoenix": ("downy new-fledged plumage", "ash-dusted plumage", "sun-gilded plumage"),
    "chimeric beast": ("scar-crossed hide", "mange-thinned fur", "gold-dusted groomed fur"),
    "great beast": (
        "thick scarred ruff of fur", "dense frost-matted fur", "hide studded with old arrowheads",
    ),
    "basilisk": ("lichen-crusted scales", "sand-scoured scales", "crystal-studded scales"),
    "giant cave spider": ("silk-draped chitin", "venom-glistening chitin", "egg-sac laden chitin"),
    "hellhound": ("sulphur-crusted hide", "collar-scarred hide", "ash-caked fur"),
    "treant": ("deep-furrowed oak bark", "fungus-riddled bark", "blossom-laden bark"),
    "woolly mammoth": ("frost-clotted fur", "chain-hung fur", "grizzled thinning fur"),
    "giant scorpion": ("sand-pitted chitin", "venom-slick chitin", "grave-dust caked chitin"),
    "sea beast": (
        "barnacle-scarred skin", "weed-tangled hide", "hide ringed with old harpoon scars",
    ),
    "troll": ("gristle-stained hide", "slimy toadlike skin", "scar-knotted hide"),
    "ogre-kin": (
        "hide wraps daubed with clan paint", "looted mail draped over hide", "hide wraps strung with bones",
    ),
    "giant": ("bear-fur mantle", "ragged sackcloth wrap", "crude riveted iron plates"),
    "frost giant": ("polar bear-fur mantle", "ice-crusted mail", "looted chain hauberk"),
    "fire giant": (
        "slag-crusted forge plate", "ash-caked leather hauberk", "obsidian-studded hauberk",
    ),
    "goblinoid": (
        "mismatched looted armour scraps", "spore-stained rags", "wire-strung leather scraps",
    ),
    "gnome-kin": ("gear-hung leather apron", "flour-dusted smock", "moss-dyed wool cloak"),
    "winged fey": ("rime-laced gossamer wrap", "thorn-pinned leaf tunic", "blossom-woven wrap"),
    "imp": ("sulphur-singed rags", "tiny embroidered collar and wrap", "chain-hung scorched wrap"),
    "hoofed folk": ("bronze-studded breastplate", "vine-wreathed sash", "moss-stained hide wrap"),
    "minotaur": (
        "gilded arena harness", "chain-scarred bronze harness", "trophy-hung leather kilt",
    ),
    "serpent folk": (
        "jewelled temple robes", "snakeskin-trimmed robes", "gold-collared scale hauberk",
    ),
    "winged folk": ("carrion-fouled rags", "storm-torn linen wrap", "trinket-strung harness"),
    "sea folk": ("pearl-strung harness", "braided kelp girdle", "harness of salvaged ship's brass"),
    "selkie": ("salt-stiff sealskin cloak", "wool shawl over sealskin", "pearl-clasped sealskin"),
    "tree folk": ("oak-leaf bodice", "trailing willow-frond gown", "dry fallen-leaf gown"),
    "knight": (
        "travel-stained plate and tabard", "plate armour with a quartered tabard", "plumed tourney plate",
    ),
    "paladin": ("sun-blazoned plate", "pilgrim-cloaked plate", "chain-wrapped penitent plate"),
    "adventurer": (
        "guild-stitched leather coat", "fur-lined highland cloak", "slashed velvet doublet",
    ),
    "cleric": (
        "mail under a stained tabard", "dust-hemmed pilgrim's robe", "gold-embroidered vestments",
    ),
    "sorcerer": ("jewelled court robes", "rune-singed robes", "veiled layered silks"),
    "hedge witch": ("peat-stained shawls", "flour-dusted apron and shawl", "feather-hung shawl"),
    "druid": ("oak-leaf wreathed robe", "antler-clasped hide robe", "lichen-dyed wool robe"),
    "monk": ("rough hemp cloister robe", "bound-sleeve training wrap", "threadbare begging robe"),
    "necromancer": (
        "silk-lined funereal robes", "grave-dirt caked robes", "robes strung with finger bones",
    ),
    "blacksmith": ("scorched leather apron", "chain-sleeved apron", "fine tooled leather apron"),
    "herbalist": ("dusty road-worn smock", "clean bleached linen robe", "mud-hemmed smock"),
    "travelling merchant": (
        "spice-stained silk robes", "pack-strapped road coat", "fur-collared brocade coat",
    ),
    "wandering scholar": (
        "dust-caked archivist's robe", "star-chart lined robe", "frayed academic gown",
    ),
    "gladiator": ("gilded parade cuirass", "scarred rope-bound wraps", "lion-pelt harness"),
    "pirate captain": (
        "naval coat with torn epaulettes", "silk sash over a sea coat", "sea coat crusted with barnacles",
    ),
    "witch hunter": (
        "seal-hung leather coat", "dust-caked duster coat", "chain-belted cloak over a hair shirt",
    ),
    "elf": ("moonsilk armour", "travel-frayed leathers", "gold-leaf filigreed armour"),
    "high elf mage": (
        "constellation-stitched robes", "silver-collared court robes", "mail-laced battle robes",
    ),
    "dwarf": ("coal-caked delver's leathers", "gold-chased thane's plate", "iron-scaled hauberk"),
    "halfling": ("embroidered weskit", "oiled riverman's jerkin", "many-pocketed travelling coat"),
    "will-o'-wisp": ("marsh-gas flame", "guttering candle flame", "crackling frost sparks"),
    "sylph": ("storm-torn veils", "gentle drifting silks", "thin cloud-woven gauze"),
    "undine": ("clear spring water", "brackish marsh water", "ice-cold meltwater"),
    "forest spirit": (
        "mushroom-studded loam", "pine needles and resin", "petals and twining vines",
    ),
    "walking dead": (
        "barrow dirt and corroded grave goods", "plague-sore rags", "battle-torn tabard and mail",
    ),
    "death knight": ("defaced holy plate", "rime-crusted plate", "spiked hellforged plate"),
    "lich": ("rotted royal vestments", "dust-caked archivist robes", "frost-stiff burial robes"),
    "mummy": ("gilded burial linens", "peat-stained wrappings", "spice-soaked wrappings"),
    "drowned revenant": ("rotted naval coat", "kelp-wound rags", "silt-caked rags"),
    "restless spirit": (
        "mourning veil and shroud", "tattered phantom surcoat", "grave-sheet wrappings",
    ),
    "stone golem": ("rune-carved temple granite", "chisel-marked quarry stone", "battle-chipped basalt"),
    "clay golem": ("glazed potter's clay", "cracked river-mud clay", "soot-streaked fired clay"),
    "iron golem": (
        "scale-hammered wrought plate", "rust-flaked cast plate", "spike-riveted siege plate",
    ),
    "bronze colossus": ("salt-pitted cast metal", "gilded cast plate", "crack-welded cast plate"),
    "crystal golem": ("geode-banded quartz", "smoky quartz", "rime-veined quartz"),
    "animated armour": ("plumed tourney plate", "arrow-pierced steel plate", "etched parade plate"),
    "clockwork guardian": (
        "enamelled filigree plating", "soot-caked iron cogs", "verdigris-crusted gears",
    ),
    "living statue": ("moss-veined garden marble", "funerary alabaster", "gilded painted marble"),
    "gargoyle": ("soot-streaked cathedral stone", "moss-eaten granite", "rain-pitted sandstone"),
    "brass beast": (
        "gilded filigree plating", "spiked armour plating", "half-finished open-frame plating",
    ),
    "fortification": (
        "rough-mortared border stone", "dressed ashlar with carved crests", "precision-cut granite",
        "cliff-hewn dark stone", "salt-bleached coastal limestone", "carved glacial ice blocks",
    ),
    "sacred site": (
        "gold-leafed sandstone", "silver-veined marble", "moss-swallowed carved stone",
        "root-laced temple masonry",
    ),
    "standing stone circle": (
        "garland-hung granite", "towering rough-split basalt", "soot-scorched megaliths",
    ),
    "arcane tower": (
        "star-chart engraved stone", "rune-veined obsidian", "ivy-choked old stone",
        "sculpted frost-glass masonry",
    ),
    "crystal spire": ("prism-cut quartz", "geode-rooted quartz", "rune-etched quartz"),
    "elven tree palace": (
        "blossom-wreathed living wood", "frost-silvered living wood", "moss-hung heartwood",
    ),
    "dwarven stronghold gate": (
        "rune-chased basalt", "ancestor-faced granite", "siege-chipped fieldstone",
    ),
    "dwelling": (
        "salt-scrubbed plaster", "whitewashed wattle and daub", "drystone and timber",
        "root-wrapped aged timber", "salt-bleached shingle timber",
    ),
    "witch's hut": ("peat-turf walls", "sugar-crusted gingerbread walls", "bone-pegged timber"),
    "sailing ship": (
        "carved and painted oak", "salt-bleached oak planking", "pitch-tarred lapstrake planking",
        "ribbed hull clad in lashed whalebone", "pale cedar carved with swans",
    ),
    "flying ship": (
        "riveted copper plating", "gilded lacquered timber", "mismatched salvaged timber",
    ),
    "war chariot": (
        "gold-chased bronze panels", "hide-lashed ash wood", "spike-studded iron plating",
    ),
    "land vehicle": (
        "mud-spattered timber", "carved and painted timber", "lacquered panelling with brass fittings",
    ),
    "siege tower": ("iron-plated timber", "crude lashed timber", "wet-hide-draped oak"),
    "crystal orb": ("smoke-clouded glass", "fire-veined quartz", "dew-clear glass"),
    "enchanted tome": ("chain-bound leather", "gilt-tooled vellum", "worn oak boards and vellum"),
    "relic": ("gilded rock crystal", "carved antler", "pitted iron"),
    "magic mirror": (
        "gilded frame and silvered glass", "frosted moon-glass", "cracked tarnished silvering",
    ),
    "jewelled crown": (
        "leaf-wrought filigree", "heavy riveted gold", "beaten copper set with teeth",
    ),
    "staff of power": ("living rowan wood", "gilded ironwood", "fused vertebrae"),
    "jewelled chalice": ("gem-set electrum", "dented sea-salvaged gold", "leaf-wrought silver"),
    "ancient hourglass": ("brass and star-etched glass", "jewel-crusted gold", "bone-framed glass"),
    "singing harp": ("silver-strung birchwood", "lacquered maple", "salt-bleached driftwood"),
    "bubbling cauldron": ("iron etched with coven sigils", "dented iron patched with rivets",
                          "iron banded with carved bone"),
    "skeletal dragon": ("cobwebs and rotted burial shrouds", "old arrows and rusted spearheads",
                        "thick jagged ice"),
    "nine-tailed fox": ("sleek fur hung with prayer ribbons", "silky pearl-sheened fur",
                        "thick wind-ruffled fur"),
    "flying carpet": ("silk threaded with gold", "patched wool and sackcloth",
                      "wool stitched with silver stars"),
    "monument": ("towering rough-split granite", "eroded basalt", "gold-leafed stone"),
    "giant toad": ("glistening mud-slick skin", "smooth skin ringed in bold stripes", "pebbled grey skin"),
    "beast folk": ("beaded hide tunic", "ragged hooded cloak", "harness hung with claws and teeth"),
    "queen": ("gilded breastplate over a velvet gown", "black mourning gown and veil", "cloth-of-gold gown"),
    "court jester": ("feather-trimmed carnival suit", "patched travelling motley", "diamond-patterned suit"),
    "fisher": ("tarred canvas coat", "rolled-up linen smock", "rope-belted linen wrap"),
    "farmer": ("sheepskin jerkin", "fruit-stained canvas apron", "straw-flecked linen shirt"),
    "djinn": ("thick incense smoke", "whirling sand and smoke", "golden smoke and silk"),
    "celestial guardian": ("silver plate over pale light", "rose-gold plate and white feathers", "veined marble and gold"),
    "hot-air balloon": ("bunting-hung canvas and wicker", "drab canvas and rope", "gold-stitched silk and wicker"),
    "snow sled": ("weather-greyed birchwood", "carved whalebone and ashwood", "tar-sealed pine"),
    # Content ideas round -- subkind-specific variant materials.
    "bone-cage colossus": (
        "moss-packed barrow bones", "scorched battlefield bones", "bones riveted with iron plates",
    ),
    "coloured-glass knight": (
        "diamond-leaded translucent glass", "cracked translucent glass mended with lead",
        "bubbled hand-blown translucent glass",
    ),
    "wicker harvest giant": (
        "woven willow hung with ribbons", "soot-charred wicker", "wicker stuffed with wheat sheaves",
    ),
    "porcelain court sentinel": (
        "glazed porcelain mended with gold", "porcelain painted with flowering vines",
        "lacquered porcelain with a painted mask for a face",
    ),
    "brass owl": (
        "burnished brass feather plates", "soot-darkened feather plates",
        "verdigris-crusted feather plates",
    ),
    "antlered frost hound": (
        "rime-crusted winter coat", "shaggy ice-matted fur", "thick scarred hide and winter fur",
    ),
    "obsidian-feathered raven": (
        "ash-dusted volcanic-glass feathers", "rune-scratched volcanic-glass feathers",
        "clear-edged glass plumes",
    ),
    "anglerfish-headed serpent": (
        "scar-crossed abyssal hide", "barnacle-studded scales", "translucent deep-sea skin",
    ),
    "mushroom creature": ("speckled fungal skin", "tiered shelf-fungus hide", "dripping ink-cap skin"),
    "bog sprite": ("bound reed tunic", "trailing moss cloak", "stitched frogskin tunic"),
    "moss-backed giant tortoise": (
        "ruin-crowned shell plates", "sapling-grown shell plates", "tide-smoothed limestone shell plates",
    ),
}
_VARIANT_ARMAMENT: dict[str, tuple[str, ...]] = {
    "orc": (
        "heavy bearded axe", "barbed fishing spear", "spiked iron maul", "hooked desert blade",
        "jagged bone cleaver",
    ),
}
#: ``{field: {value: variants that own it}}``, read off the tables above in order.
VALUE_VARIANTS: dict[str, dict[str, frozenset[str]]] = {
    field: {
        value: frozenset({variant})
        for key, values in table.items()
        for variant, value in zip(VARIANT_POOLS[key], values)
    }
    for field, table in (("material", _VARIANT_MATERIAL), ("armament", _VARIANT_ARMAMENT))
}


FORM_POOLS: dict[str, tuple[str, ...]] = {
    #: The stranger's forms: only a foreign-genre kind reaches these.
    POOL_DEFAULT_KEY: ("hulking body", "slender body", "sprawling body"),
    # dragon
    "winged dragon": _FORM_WINGED_DRAGON,
    "serpent wyrm": _FORM_SERPENT_WYRM,
    "sea wyrm": _FORM_SEA_SERPENT,
    "many-headed dragon": _FORM_HYDRA + ("seven-headed serpentine body",),
    # mythic beast
    "unicorn": _FORM_HORSE + ("goat-legged horse body",),
    "nightmare steed": ("gaunt horse body", "powerful warhorse body") + ("lean long-necked horse body", "tall bony-ridged horse body",),
    "kelpie": ("sleek dripping horse body", "long-maned horse body") + ("weed-maned pony body", "slender long-legged horse body",),
    "silver stag": ("long-legged stag body", "heavy-antlered stag body") + ("slender young stag body", "broad-chested old stag body",),
    "pegasus": _FORM_WINGED_HORSE + ("slender swan-winged horse body", "small grey-winged pony body",),
    "hippogriff": ("eagle-fronted horse body with broad wings", "long-winged eagle-headed horse body") + ("sleek falcon-fronted horse body", "stocky owl-fronted horse body",),
    "griffin": ("lion body with an eagle's head and wings", "lean eagle-fronted lion body") + ("heavy-maned lion body with eagle wings", "slender hawk-fronted lion body",),
    "roc": ("vast eagle body", "long-tailed raptor body") + ("broad-winged vulture body", "crested eagle body with a hooked beak",),
    "phoenix": ("long-tailed firebird body", "slender crested bird body") + ("broad-winged crested firebird body", "long-necked heron-like firebird body",),
    "thunderbird": ("vast storm-feathered bird body", "broad-winged raptor body") + ("crested eagle body with ragged wingtips", "long-tailed storm-feathered raptor body",),
    "cockatrice": ("serpent-tailed fowl body", "long-necked wattled fowl body") + ("bat-winged rooster body", "squat scaled fowl body",),
    "manticore": ("lion body with a scorpion tail", "bat-winged lion body") + ("spine-maned lion body", "lean scorpion-tailed lion body with bat wings",),
    "chimera": ("lion body with a goat's head on its back", "three-headed lion body") + ("lion body with a serpent tail and a goat's head", "winged lion body with a goat's head",),
    "sphinx": ("lion body with a human face", "winged lion body with a human face") + ("reclining lion body with a human face", "lean lion body with a woman's face and eagle wings",),
    # Round XV: a plain bear, wolf, boar, turtle or spider body is drawn as the Earth
    # animal; the silhouette itself has to say it is not one.
    "dire wolf": ("rangy wolf body with a bristling bony spine",
                  "heavy-shouldered wolf body with curling brow horns") + ("lean long-legged wolf body", "broad-skulled wolf body with a thick ruff",),
    "cave bear": ("hulking bear body with a ridge of stony plates",
                  "long-clawed bear body with bony forearm spurs") + ("broad-headed bear body with a sloping back", "lean-flanked bear body with a long snout",),
    "great tusked boar": ("boar body with an armoured bony crest",
                          "hump-shouldered boar body with iron-dark tusks") + ("bristle-backed boar body", "long-legged razorback boar body",),
    "basilisk": ("eight-legged lizard body", "low serpentine lizard body") + ("six-legged crested lizard body", "squat thick-tailed lizard body",),
    "behemoth": ("vast horned quadruped body", "elephantine armoured body") + ("broad-backed tusked quadruped body", "long-tailed horned beast body",),
    "woolly mammoth": ("shaggy mammoth body with a high domed skull",
                       "tusked mammoth body with a sloping back") + ("long-tusked mammoth body with a humped back", "young shaggy mammoth body",),
    "giant scorpion": ("armoured scorpion body with a curled stinger tail",
                       "broad-clawed scorpion body with a segmented tail",
                       "low-slung scorpion body with heavy pincers",
                       "long-tailed scorpion body with a hooked sting"),
    "giant cave spider": ("long-legged spider body with a crystal-studded abdomen",
                          "bloated spider body with a spined abdomen") + ("long-legged hunting spider body", "squat trapdoor spider body",),
    # A lean hound read as a pet dog (#1122).
    "hellhound": ("massive smouldering hound body", "lean hound body with ember-cracked hide") + ("two-headed hound body", "spine-backed hound body",),
    "treant": ("towering tree body on root legs", "gnarled oak body with branch arms") + ("willow body with drooping branch arms", "stooped pine body on root legs",),
    "kraken": ("vast many-armed body", "long-armed cephalopod body") + ("squid-like body with a hooked beak", "bulbous octopus-like body",),
    "hippocamp": ("horse-fronted fish-tailed body",) + ("horse-fronted body with a coiling fish tail", "web-hoofed body with a finned tail", "slender seahorse-like body with a horse's head",),
    # "a mossy island" drew moss on an ordinary turtle's shell (#1241).
    "giant sea turtle": ("vast domed-shell turtle body with a grassy wooded island on its back",
                         "ridge-shelled turtle body crusted with coral spires") + ("barnacle-shelled turtle body", "long-necked leathery turtle body",),
    # giant-kin
    "troll": ("hunched long-armed body", "towering gaunt body", "stooped knuckle-dragging body") + ("squat warty body",),
    "ogre-kin": ("pot-bellied brawny body", "broad-shouldered hulking body") + ("thick-necked lumbering body", "long-armed knuckled body",),
    "giant": _FORM_GIANT + ("long-limbed stooped body",),
    "ettin": ("two-headed hulking body", "two-headed towering body") + ("two-headed stooped body", "two-headed pot-bellied body",),
    # small folk
    "goblinoid": ("wiry stooped build", "scrawny long-eared build", "squat muscular build") + ("hunched sharp-eared build",),
    "kobold": ("small scaled lizard build", "wiry scaled build") + ("horned scaled build", "tail-dragging scaled build",),
    "gnome-kin": ("stout short build", "spry wiry build", "round-bellied short build") + ("long-nosed slight build",),
    "pixie": ("slender dragonfly-winged build", "moth-winged slight build") + ("butterfly-winged slight build", "bee-winged plump build",),
    "sprite": ("slender dragonfly-winged build", "moth-winged slight build") + ("wasp-winged slender build", "leaf-winged lithe build",),
    "imp": ("bat-winged wiry build", "horned bat-winged build") + ("pot-bellied bat-winged build", "spindly long-tailed build",),
    "bog sprite": (
        "dragonfly-winged slight marsh build", "moth-winged damp wiry build",
        "reedy winged slight build", "web-fingered tiny winged build",
    ),
    # hybrid folk
    # Naming the animal half first ("horse body below a human torso") drew a
    # complete horse, head included, with a human torso separately attached
    # -- put the human half first, matching the gorgon/naga phrasing that
    # renders as one fused body.
    "centaur": ("human face and torso above a horse's body", "human face and broad torso above a draught-horse's body") + ("human face and lean torso above a racing horse's body", "human face and bare muscular chest above a sturdy horse's body",),
    # "goat-legged human build" drew a goat-headed man: human half first.
    "satyr": ("human face and torso above shaggy goat legs", "bearded human face and torso above goat legs") + ("human face and stocky torso above goat legs", "horned human face and lean torso above goat legs",),
    "faun": ("human face and torso above goat legs", "human face and slender torso above goat legs") + ("boyish human face and torso above goat legs", "human face and tall torso above shaggy goat legs",),
    "minotaur": ("bull-headed towering build", "bull-headed brawny build") + ("bull-headed lean build", "bull-headed hunched build",),
    "gorgon": ("human face, torso and arms above a coiled serpent tail", "two-legged scaled body") + ("human face, torso and arms above a thick serpent tail", "winged two-legged scaled body",),
    "naga": ("human face, torso and arms above a long serpent tail",) + ("human face, torso and arms above a hooded cobra's tail", "four-armed torso above a coiled serpent tail", "slender torso above a banded serpent tail",),
    "harpy": ("feather-armed taloned build",) + ("vulture-winged gaunt build", "owl-winged taloned build", "hunched feather-armed build",),
    "merfolk": ("human face and torso above a long fish tail",) + ("human face and torso above a finned eel-like tail", "human face and slender torso above a spotted fish tail", "human face and broad torso above a shark-like tail",),
    "selkie": ("sleek seal-like build", "lithe seal-skinned build") + ("round-faced seal-like build", "tall dark-eyed seal-skinned build",),
    "dryad": ("slender woman-shaped build with bark-textured skin",
              "willowy woman-shaped build with bark-textured skin") + ("slender build with leafy hair", "willowy build with twig-like fingers",),
    # folk
    "adventurer": _FORM_FOLK,
    "elf": ("tall willowy build", "lithe graceful build", "slender poised build") + ("tall angular build",),
    "dwarf": ("stocky broad build", "barrel-chested short build", "thickset powerful build") + ("broad squat build",),
    "orc": (
        "hulking muscled build", "lean scarred build", "broad tusked build",
        "squat barrel-chested build", "towering long-armed build", "stooped heavy-jawed build",
    ),
    "halfling": ("small nimble build", "round-cheeked small build") + ("plump small build", "lean wiry small build",),
    # spirit or elemental
    "elemental": _FORM_ELEMENTAL,
    "earth elemental": (
        "hulking boulder-limbed shape", "towering rock-slab shape",
        "squat four-legged boulder shape", "lumbering hunched rock-pile shape",
    ),
    "magma elemental": (
        "hulking humanoid shape", "towering humanoid shape",
        "slumping crawling lava-flow shape", "broad-shouldered hunched shape",
    ),
    "will-o'-wisp": ("small drifting orb shape", "wavering teardrop shape") + ("flickering spindle shape", "pair of circling orb shapes",),
    "sylph": ("slender winged humanoid shape", "willowy drifting humanoid shape") + ("long-haired floating humanoid shape", "slight swallow-winged humanoid shape",),
    "undine": ("flowing humanoid shape", "slender rising column shape") + ("kneeling humanoid shape", "long-haired flowing woman shape",),
    "forest spirit": ("antlered humanoid shape", "tall stag-headed shape") + ("owl-headed humanoid shape", "small fox-faced shape",),
    # undead
    "walking dead": _FORM_WALKING_DEAD,
    "death knight": ("tall armoured frame", "towering armoured frame") + ("broad armoured frame", "gaunt armoured frame",),
    "mummy": ("bandage-wrapped withered frame", "tall bandage-wrapped frame") + ("hunched bandage-wrapped frame", "shrunken bandage-wrapped frame",),
    "drowned revenant": ("weed-draped swollen frame", "gaunt weed-draped frame") + ("bloated barnacled frame", "stooped dripping frame",),
    "restless spirit": _FORM_RESTLESS + ("long-haired translucent shape",),
    # construct
    "golem": _FORM_GOLEM + ("long-armed lumbering body",),
    "bronze colossus": ("towering statuesque body", "vast armoured statuesque body") + ("helmeted statuesque body", "spear-bearing statuesque body",),
    "animated armour": ("hollow plate-armoured body", "towering plate-armoured body") + ("broad plate-armoured body", "slender mail-armoured body",),
    "clockwork guardian": ("gear-driven humanoid body", "lion-headed gear-driven humanoid body") + ("owl-headed gear-driven body", "four-armed gear-driven body",),
    "living statue": ("statuesque humanoid body", "robed statuesque body") + ("winged statuesque body", "kneeling statuesque body",),
    "gargoyle": ("winged crouching stone body", "horned winged stone body") + ("long-necked winged stone body", "squat grinning stone body",),
    "brass hound": ("lean long-legged hound body", "broad-chested hound body on piston legs") + ("heavy-jawed hound body", "slender greyhound-like body",),
    "brass stag": ("tall stag body on piston legs", "slender long-necked stag body") + ("broad-antlered stag body", "slender young stag body on piston legs",),
    "brass spider": ("eight-legged spider body", "squat spider body on jointed piston legs") + ("long-legged spider body", "bulbous spider body",),
    "brass falcon": ("sleek falcon body", "broad-winged falcon body") + ("hooked-beaked falcon body", "long-tailed falcon body",),
    "brass bull": ("massive humped bull body", "thick-necked bull body on piston legs") + ("long-horned bull body", "low-slung bull body",),
    # structure
    "castle": ("high-walled keep with round towers", "square stone keep with corner turrets",
               "sprawling hilltop fortress") + ("moated stone stronghold",),
    "watchtower": ("tall narrow tower", "squat round tower") + ("narrow tower on arched stone legs", "ivy-clad stone tower",),
    "ruined keep": ("square stronghold with broken walls", "roofless round fortress") + ("tall shell of a stronghold", "half-collapsed hilltop stronghold",),
    "city gate": ("twin-towered gatehouse", "arched gatehouse in a high wall") + ("portcullised gatehouse", "low barbican with a drawbridge",),
    "fortified bridge": ("arched stone span with a gate tower", "long many-arched causeway") + ("covered timber span between two towers", "humpbacked stone span with a toll house",),
    "shrine": ("domed stone rotunda", "open-sided pillared pavilion") + ("moss-roofed stone hut", "rock-cut niche in a cliff",),
    "temple": ("columned stone sanctuary", "stepped pyramid") + ("domed marble sanctuary", "rock-cut cliff sanctuary",),
    "standing stone circle": ("ring of tall rough-hewn stones", "double ring of leaning stones") + ("ring of squat stones around a central slab", "avenue of paired stones",),
    "mountain monastery": ("cluster of terraced cliffside halls", "walled compound on a crag") + ("pagoda-roofed halls on a ridge", "stone halls clinging to a sheer cliff",),
    "wayside shrine": ("small roofed niche on a post", "carved stone wayside pillar") + ("roofed wooden cross", "cairn with a carved stone face",),
    "wizard's tower": ("tall spiralling spire", "crooked leaning spire") + ("squat round keep with a domed roof", "slender spire with a halo of drifting rubble",),
    "floating citadel": ("fortress-crowned floating rock", "spire-crowned floating crag") + ("walled town on a floating rock", "tiered fortress on a floating isle",),
    "crystal spire": ("tall faceted pinnacle", "cluster of faceted pinnacles") + ("twisted spiral pinnacle", "split twin pinnacle",),
    "elven tree palace": ("halls woven into a giant tree", "tiered halls among giant boughs") + ("halls ringing a great trunk", "bridged halls between giant trees",),
    "dwarven stronghold gate": ("vast carved stone gateway between two stone guardians",) + ("rune-cut doors set into a cliff", "iron-bound doors under a carved stone face", "broad stair rising to carved stone doors",),
    "windmill": ("tall timber mill with lattice arms", "stone mill tower with lattice arms") + ("squat mill with four canvas sails", "tower mill on a hill",),
    "lighthouse": ("tall stone beacon tower", "squat headland beacon tower") + ("slender tower on a sea stack", "beacon tower with a keeper's cottage",),
    "witch's hut": ("crooked cottage on stilts", "moss-roofed crooked cottage") + ("turf-roofed hovel", "cottage on chicken legs",),
    # vessel
    "galleon": ("three-masted high-sterned hull",) + ("four-masted towering-sterned hull", "squat two-masted hull", "high-castled three-masted hull",),
    "longship": ("long low dragon-prowed hull",) + ("broad shield-lined hull", "slender oared hull with a carved stern", "single-masted clinker-built hull",),
    "war galley": ("long oared hull with a bronze ram",) + ("twin-banked oared hull", "single-masted oared hull with a beaked prow", "broad oared hull with a fighting tower",),
    "river barge": ("broad flat-bottomed hull",) + ("long hull with a deckhouse", "squat hull with a single square sail", "tow-roped hull with a cargo deck",),
    "pirate sloop": ("sleek single-masted hull",) + ("rakish two-masted hull", "low black narrow-sterned hull", "narrow sharp-prowed hull",),
    "airship": ("gasbag above a wooden hull", "twin gasbags above a long hull", "long gasbag above a slung gondola hull",
                "torn gasbag sagging over a broken hull"),
    "sky galleon": ("winged wooden hull under full sail",) + ("three-masted hull with sail-like wings", "high-sterned hull under billowing sails", "broad hull with spinning sky sails",
                   "broken-masted hull trailing torn sails"),
    "cloud skiff": ("slim skiff hull under a canvas wing",) + ("narrow hull with twin sails", "open hull with bat-like wings", "outrigger hull under a striped sail",
                    "splintered skiff hull under torn canvas"),
    "war chariot": ("light two-wheeled frame", "heavy iron-shod frame") + ("frame with bladed wheel hubs", "four-wheeled armoured frame",),
    "merchant caravan wagon": ("canvas-covered four-wheeled cart",) + ("hooped canvas cover over a wheeled bed", "open flatbed heaped with crates", "covered two-wheeled cart",),
    "royal carriage": ("gilded enclosed coach body",) + ("glass-windowed state coach", "open landau with folding hoods", "gilded pumpkin-round coach",),
    "siege tower": ("tall wheeled timber frame",) + ("hide-covered wheeled timber frame", "three-storey wheeled frame of timber", "squat ram-house on wheels",),
    "painted travelling wagon": ("barrel-roofed wooden caravan",) + ("bow-topped caravan body", "tall boxy body with a stovepipe", "flat-roofed show caravan",),
    # artifact
    "sword in the stone": ("longsword thrust into a boulder",) + ("greatsword sunk into an anvil on a stone", "rusted blade buried to the hilt in rock", "slender blade thrust into a cracked altar stone",),
    "crystal orb": ("perfect sphere on a claw-footed stand", "floating sphere") + ("sphere cradled in silver claws", "sphere on a twisted pedestal",),
    "runestone": ("tall carved standing stone", "squat rune-cut boulder") + ("leaning carved slab", "carved slab with a hole through it",),
    "cursed idol": ("squat many-armed figure", "tall grimacing many-armed effigy") + ("pot-bellied squatting figure", "tall serpent-headed figure",),
    "portal arch": ("freestanding carved stone gateway", "ring of carved stone") + ("pair of carved stone pillars", "tall pointed stone archway",),
    "enchanted tome": ("thick iron-bound book", "heavy open book") + ("slim clasped book", "vast lectern-bound book",),
    "reliquary": ("ornate gabled chest", "spired model of a cathedral") + ("upright sculpted forearm with blessing fingers", "small domed chest",),
    "magic mirror": ("tall oval glass in a carved frame", "round hand glass") + ("hexagonal glass on a stand", "long glass in a black frame",),
    "jewelled crown": ("high-spired circlet", "simple circlet") + ("tall peaked diadem", "broad crenellated band",),
    "staff of power": ("tall gnarled rod", "long rod crowned with a claw") + ("straight rod bound with wire", "rod ending in a spiral crook",),
    "jewelled chalice": ("tall footed goblet",) + ("squat two-handled goblet", "slender stemmed goblet", "lidded goblet",),
    "dragon egg": ("large scaled ovoid", "cluster of scaled ovoids") + ("cracked scaled ovoid", "half-buried scaled ovoid",),
    "ancient hourglass": ("tall sand-timer in a carved frame",) + ("squat sand-timer in a metal cage", "twin-bulbed sand-timer on a swivel", "tall sand-timer on a pedestal",),
    "rune-carved anvil": ("squat block of rune-cut iron", "horned block of blackened iron") + ("broad-faced iron block on a tree stump", "squat iron block with a single long horn",),
    "dragon-skull totem": ("vast horned skull set on a stone slab",
                           "skull half-sunk in a heap of bones") + ("skull on a tall pole of bones", "skull wreathed in hanging charms",),
    "black grail": ("wide shallow drinking bowl", "tall tarnished chalice") + ("squat lidded cup", "two-handled loving cup",),
    "singing harp": ("tall standing frame harp", "small bow-shaped frame strung for the lap") + ("small triangular frame", "tall frame with a carved pillar",),
    "bubbling cauldron": ("squat three-legged pot", "wide-bellied pot with two ring handles",
                          "deep round pot with a domed belly", "huge basin on four clawed feet"),
    "skeletal dragon": ("long-necked winged skeleton", "huge horned winged skeleton",
                        "two-legged winged skeleton with wing-arms", "broad-ribbed winged skeleton"),
    "nine-tailed fox": ("slender body with nine fanned tails", "long-legged body with nine sweeping tails",
                        "large-eared body with nine plumed tails", "lithe body with nine curling tails"),
    "flying carpet": ("long rectangular rug with tasselled ends", "wide square rug curling up at its front edge",
                      "narrow runner rug with a rippling body", "short wide rug with a deep fringe"),
    "weeping idol": ("kneeling robed figure", "hooded figure with bowed head") + ("standing robed figure with clasped hands", "seated figure with a hand over its face",),
    # Round XXXII
    "giant eagle": (
        "golden-naped raptor body",
        "crested raptor body with banded tail feathers",
        "white-headed raptor body with a heavy beak",
        "long-winged raptor body",
    ),
    "giant toad": (
        "squat warty amphibian body",
        "bloated horned amphibian body",
        "broad-mouthed body with bulging eyes",
        "humped amphibian body on long hind legs",
    ),
    "lamia": (
        "human face, torso and arms above a patterned python tail",
        "human face and slender torso above a long striped serpent tail",
        "human face, torso and arms above a diamond-scaled tail",
        "human face and broad torso above a heavy coiled tail",
    ),
    "werewolf": (
        "wolf-headed hulking build",
        "wolf-headed lean build",
        "wolf-headed hunched build on clawed hind legs",
        "wolf-headed broad-shouldered build",
    ),
    "lizardfolk warrior": (
        "crested reptilian build with a heavy tail",
        "broad scaled build with a crocodile-like head",
        "lean scaled build with a long tail",
        "squat scaled build with a spined back",
    ),
    "djinn": (
        "broad-chested humanoid shape trailing into smoke",
        "long-bearded humanoid shape rising on a smoke tail",
        "slender robed humanoid shape with a smoke tail",
        "four-armed humanoid shape of billowing smoke",
    ),
    "celestial guardian": (
        "tall six-winged humanoid shape",
        "winged armoured humanoid shape",
        "veiled winged humanoid shape",
        "robed winged humanoid shape with bare feet",
    ),
    "river ferry": (
        "flat raft-like hull drawn along a rope",
        "broad flat hull with low rails",
        "wide flat hull with a thatched shelter",
        "pole-driven flat hull",
    ),
    "hot-air balloon": (
        "striped gasbag above a wicker basket",
        "patched round gasbag above a basket",
        "teardrop gasbag above a carved gondola",
        "tall ribbed gasbag above a wicker basket",
    ),
    "dog sled": (
        "long birch runner frame",
        "low basket frame on curved runners",
        "high-backed runner frame",
        "cargo frame lashed to twin runners",
    ),
    # A fisher away from the water is known by the net, not by a smock.
    "fisher": (
        "weathered rangy build with a fishing net slung over one shoulder",
        "broad sun-browned build with a string of silver fish at the belt",
        "stooped wiry build under a heap of folded netting",
        "stocky solid build with a wicker fish basket strapped across the back",
    ),
    "reindeer sleigh": (
        "curved carved body on iron runners",
        "high-sided box body on runners",
        "swan-necked carved body on runners",
        "open bench body on curled runners",
    ),
    # Content ideas round -- subkind-specific silhouettes.
    "bone-cage colossus": (
        "towering hunched skeleton with a barred cage for a ribcage",
        "vast broad-shouldered skeleton bound in iron bands",
        "colossal four-armed skeleton with a horned skull",
        "lumbering skeleton of fused thighbones and spines",
    ),
    "coloured-glass knight": (
        "broad see-through body of faceted glass plates",
        "tall hollow body of glass panes joined by lead strips",
        "slender see-through body in fluted glass armour",
        "heavy-shouldered hollow body under a crested glass helm",
    ),
    "wicker harvest giant": (
        "towering broad-shouldered woven figure stuffed with straw",
        "hunched woven figure crowned with antlers", "lumbering hollow-bellied woven figure bound in rope",
        "tall woven figure under a peaked straw hood",
    ),
    "porcelain court sentinel": (
        "tall slender figure with smooth jointed limbs", "masked courtier figure with ceramic sleeves",
        "poised narrow-waisted figure in fluted ceramic plates",
        "stiff high-collared figure with delicate jointed hands",
    ),
    "brass owl": (
        "broad-winged owl body with rotating eyes", "compact tuft-eared owl body with layered wing plates",
        "long-winged owl body with exposed cogs", "plump round-headed owl body on jointed talons",
    ),
    "antlered frost hound": (
        "lean long-legged wolf body crowned with branching antlers",
        "broad-chested hunting hound build with sweeping ice antlers",
        "gaunt deep-ribbed hound frame beneath jagged white antlers",
        "low prowling lupine body with a heavy frost-rimmed crest",
    ),
    "obsidian-feathered raven": (
        "large broad-winged corvid body with jagged dark plumes",
        "sleek long-tailed corvid frame with razor-edged feathers",
        "hunched sharp-beaked bird body with fanned wing blades",
        "towering wide-spanned corvid with a crested neck",
    ),
    "anglerfish-headed serpent": (
        "long sinuous eel-like body with a hinged needle-toothed jaw",
        "coiled fin-crested abyssal body with a lure stalk on its brow",
        "broad-headed fang-ringed body tapering into a ribbon tail",
        "ridged deep-water body with a thin lure stalk arching over its jaws",
    ),
    "mushroom creature": (
        "broad-capped squat body on short stout legs", "tall slender stalk body under a fluted cap",
        "hunched stalk body under a spotted dome cap", "wiry little stalk body under a wide drooping cap",
    ),
    "moss-backed giant tortoise": (
        "vast four-legged body under a domed shell", "mountain-backed four-legged body with a ridged shell",
        "low broad-footed body under a tiered shell", "vast long-necked body under a craggy shell",
    ),
}


# ---------------------------------------------------------------------------
# Material -- hide, coat, garb, stone, timber
# ---------------------------------------------------------------------------

_MAT_DRAGON = (
    "overlapping armoured scales", "iridescent scales", "rough ridged scales",
    "smooth glossy scales", "dark-edged scales", "heavy plated scales",
    "crystal-flecked scales", "mottled leathery hide", "banded horn-plated hide",
    "fine pearly scales",
)
_MAT_ADVENTURER = (
    "suit of polished plate armour", "chainmail hauberk", "hooded leather jerkin",
    "travel-worn cloak and tunic", "quilted gambeson", "fur-trimmed coat",
)
#: "cracked river clay" was cracked on a newly forged golem (#1308).

MATERIAL_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("weathered stone", "carved oak", "hammered bronze", "woven cloth"),
    # dragon
    "winged dragon": _MAT_DRAGON + _VARIANT_MATERIAL["winged dragon"],
    "serpent wyrm": _MAT_DRAGON + _VARIANT_MATERIAL["serpent wyrm"],
    "many-headed dragon": _MAT_DRAGON + _VARIANT_MATERIAL["many-headed dragon"],
    "sea wyrm": ("slick finned scales", "barnacle-crusted scales", "pearlescent scales") + _VARIANT_MATERIAL["sea wyrm"],
    # mythic beast
    "hoofed beast": ("silky coat", "dappled coat", "shaggy winter coat", "short sleek coat") + _VARIANT_MATERIAL["hoofed beast"],
    # Embers belong to the firebird: a pegasus in them read as a hell-horse (#918).
    "winged beast": ("dense plumage", "fur and feathers", "iridescent plumage") + _VARIANT_MATERIAL["winged beast"],
    "phoenix": ("ember-tipped plumage", "iridescent plumage") + _VARIANT_MATERIAL["phoenix"],
    "chimeric beast": ("short lion fur", "matted mane and hide", "leathery hide") + _VARIANT_MATERIAL["chimeric beast"],
    "great beast": ("thick shaggy fur", "coarse heavy fur", "bristly hide", "armoured hide") + _VARIANT_MATERIAL["great beast"],
    # A mammoth is shaggy: "armoured hide" read as a stone-plated beast.
    "woolly mammoth": ("thick shaggy fur", "coarse heavy fur", "long matted fur") + _VARIANT_MATERIAL["woolly mammoth"],
    "basilisk": ("stony scales", "rough ridged scales") + _VARIANT_MATERIAL["basilisk"],
    "giant cave spider": ("bristled chitin", "glossy chitin") + _VARIANT_MATERIAL["giant cave spider"],
    "giant scorpion": ("glossy chitin", "bristled chitin", "ridged armoured chitin",
                       "dull plated chitin") + _VARIANT_MATERIAL["giant scorpion"],
    "hellhound": ("sooty scorched hide", "short cinder-flecked fur") + _VARIANT_MATERIAL["hellhound"],
    "treant": ("gnarled bark", "moss-draped bark") + _VARIANT_MATERIAL["treant"],
    "sea beast": ("rubbery mottled skin", "sleek scales", "barnacled shell") + _VARIANT_MATERIAL["sea beast"],
    # giant-kin
    "troll": ("warty hide", "moss-grown hide", "rough stony skin") + _VARIANT_MATERIAL["troll"],
    "ogre-kin": ("coarse warty skin and hide wraps", "thick hide wraps") + _VARIANT_MATERIAL["ogre-kin"],
    "giant": ("rough furs and hides", "stitched hide tunic", "iron-studded leather hauberk") + _VARIANT_MATERIAL["giant"],
    "frost giant": ("frost-rimed furs", "rough furs and hides") + _VARIANT_MATERIAL["frost giant"],
    "fire giant": ("suit of soot-blackened iron armour", "iron-studded leather hauberk") + _VARIANT_MATERIAL["fire giant"],
    # small folk
    "goblinoid": ("ragged leathers", "scavenged chainmail scraps", "oversized hooded cloak") + _VARIANT_MATERIAL["goblinoid"],
    "gnome-kin": ("leather tinker's apron", "hooded wool tunic", "embroidered waistcoat") + _VARIANT_MATERIAL["gnome-kin"],
    "winged fey": ("leaf-woven tunic", "spider-silk wrap", "petal-layered wrap") + _VARIANT_MATERIAL["winged fey"],
    "imp": ("tattered loincloth", "scorched rag wrap") + _VARIANT_MATERIAL["imp"],
    # hybrid folk
    "hoofed folk": ("leather breastplate", "woven wool cloak", "simple linen wrap") + _VARIANT_MATERIAL["hoofed folk"],
    "minotaur": ("iron-studded leather kilt", "chain-hung war harness") + _VARIANT_MATERIAL["minotaur"],
    "serpent folk": ("bronze scale hauberk", "draped linen robes", "gilded scale hauberk") + _VARIANT_MATERIAL["serpent folk"],
    "winged folk": ("torn linen wrap", "feather-trimmed leather harness") + _VARIANT_MATERIAL["winged folk"],
    "sea folk": ("woven kelp sash", "shell-studded harness") + _VARIANT_MATERIAL["sea folk"],
    "selkie": ("sealskin cloak", "woven kelp sash") + _VARIANT_MATERIAL["selkie"],
    "tree folk": ("woven leaf wrap", "living ivy gown") + _VARIANT_MATERIAL["tree folk"],
    # folk
    "adventurer": _MAT_ADVENTURER + _VARIANT_MATERIAL["adventurer"],
    "knight": ("suit of polished plate armour", "suit of dented plate armour", "chainmail and surcoat") + _VARIANT_MATERIAL["knight"],
    "paladin": ("suit of polished plate armour", "suit of gilded plate armour", "chainmail and surcoat") + _VARIANT_MATERIAL["paladin"],
    "sorcerer": ("flowing embroidered robes", "high-collared silk robes") + _VARIANT_MATERIAL["sorcerer"],
    "necromancer": ("tattered hooded robes", "bone-trimmed dark robes") + _VARIANT_MATERIAL["necromancer"],
    "monk": ("rope-belted wool robe", "wrapped training tunic") + _VARIANT_MATERIAL["monk"],
    "cleric": ("chainmail and surcoat", "hooded vestments") + _VARIANT_MATERIAL["cleric"],
    "druid": ("fur-trimmed hooded robe", "leaf-woven mantle") + _VARIANT_MATERIAL["druid"],
    "hedge witch": ("hooded wool shawl and skirts", "herb-hung layered robes") + _VARIANT_MATERIAL["hedge witch"],
    "blacksmith": ("leather smithing apron", "soot-stained work shirt") + _VARIANT_MATERIAL["blacksmith"],
    "herbalist": ("herb-hung layered robes", "linen smock") + _VARIANT_MATERIAL["herbalist"],
    "travelling merchant": ("fur-trimmed coat", "layered silk robes") + _VARIANT_MATERIAL["travelling merchant"],
    "wandering scholar": ("ink-stained scholar's robe", "travel-worn cloak and tunic") + _VARIANT_MATERIAL["wandering scholar"],
    "gladiator": ("studded leather harness", "scarred leather cuirass and greaves") + _VARIANT_MATERIAL["gladiator"],
    "pirate captain": ("long salt-stained sea coat", "brocade waistcoat and sea coat") + _VARIANT_MATERIAL["pirate captain"],
    "witch hunter": ("long black leather coat", "dark travelling cloak and tunic") + _VARIANT_MATERIAL["witch hunter"],
    "elf": ("suit of leaf-patterned silk armour", "silver-thread robes", "fitted dark leathers") + _VARIANT_MATERIAL["elf"],
    # A mage in fighting leathers with a rapier read as a duellist (#1072).
    "high elf mage": ("silver-thread robes", "hooded star-embroidered robes") + _VARIANT_MATERIAL["high elf mage"],
    "dwarf": ("suit of rune-etched plate armour", "fur-lined mail coat", "leather smithing apron") + _VARIANT_MATERIAL["dwarf"],
    "orc": ("suit of spiked iron armour", "bone-studded leathers", "heavy fur mantle")
    + _VARIANT_MATERIAL["orc"],
    "halfling": ("snug wool waistcoat", "soft leather jerkin", "hooded travelling cloak") + _VARIANT_MATERIAL["halfling"],
    # spirit or elemental
    "fire elemental": ("living flame", "roaring white-hot flame") + _VARIANT_MATERIAL["fire elemental"],
    "water elemental": ("churning seawater", "glassy flowing water") + _VARIANT_MATERIAL["water elemental"],
    "air elemental": ("whirling wind and dust", "spiralling storm vapour") + _VARIANT_MATERIAL["air elemental"],
    "storm elemental": ("crackling storm cloud", "rain-lashed storm vapour")
    + _VARIANT_MATERIAL["storm elemental"],
    "ice elemental": ("jagged ice shards", "frost crystal") + _VARIANT_MATERIAL["ice elemental"],
    "earth elemental": ("boulders and packed earth", "cracked granite") + _VARIANT_MATERIAL["earth elemental"],
    "magma elemental": ("molten rock and cinders", "cooling black magma crust")
    + _VARIANT_MATERIAL["magma elemental"],
    "will-o'-wisp": ("pale drifting light", "flickering cold fire") + _VARIANT_MATERIAL["will-o'-wisp"],
    "sylph": ("swirling air and silk", "translucent wind-woven veils") + _VARIANT_MATERIAL["sylph"],
    "undine": ("flowing clear water", "rippling seawater") + _VARIANT_MATERIAL["undine"],
    "forest spirit": ("moss and woven branches", "bark and living leaves") + _VARIANT_MATERIAL["forest spirit"],
    # undead
    "walking dead": ("yellowed bone", "rotting rags", "rusted chainmail", "grave-stained robes") + _VARIANT_MATERIAL["walking dead"],
    # A lich is a sorcerer, not a soldier: chainmail and a longsword read as a death knight (#930, #1074).
    "lich": ("grave-stained robes", "moth-eaten funeral robes") + _VARIANT_MATERIAL["lich"],
    "death knight": ("blackened steel plate", "rusted black plate armour") + _VARIANT_MATERIAL["death knight"],
    "mummy": ("linen burial wrappings", "resin-stiffened wrappings") + _VARIANT_MATERIAL["mummy"],
    "drowned revenant": ("sodden rags and weed", "barnacle-crusted rags") + _VARIANT_MATERIAL["drowned revenant"],
    "restless spirit": ("tattered spectral cloth", "translucent grave shroud") + _VARIANT_MATERIAL["restless spirit"],
    # construct
    # One pool for both gave a clay golem a body of cast iron.
    "stone golem": ("rough-hewn granite", "carved basalt", "weathered limestone blocks")
    + _VARIANT_MATERIAL["stone golem"],
    "clay golem": ("baked river clay", "straw-flecked clay") + _VARIANT_MATERIAL["clay golem"],
    "iron golem": ("riveted cast iron", "blackened wrought iron") + _VARIANT_MATERIAL["iron golem"],
    "crystal golem": ("faceted quartz crystal", "cloudy crystal") + _VARIANT_MATERIAL["crystal golem"],
    "bronze colossus": ("verdigris bronze", "polished bronze") + _VARIANT_MATERIAL["bronze colossus"],
    "animated armour": ("dented steel plate", "blackened steel plate") + _VARIANT_MATERIAL["animated armour"],
    "clockwork guardian": ("brass gears and plating", "copper plating and cogs") + _VARIANT_MATERIAL["clockwork guardian"],
    "living statue": ("polished marble", "weathered limestone") + _VARIANT_MATERIAL["living statue"],
    "gargoyle": ("weathered stone", "lichen-spotted stone") + _VARIANT_MATERIAL["gargoyle"],
    "brass beast": ("riveted plating over turning gears", "overlapping plates and exposed cogs",
                    "hammered plating", "polished riveted plating") + _VARIANT_MATERIAL["brass beast"],
    # structure
    "fortification": ("rough fieldstone", "dressed limestone blocks", "basalt blocks") + _VARIANT_MATERIAL["fortification"],
    "sacred site": ("white marble", "dressed limestone blocks", "moss-covered stone") + _VARIANT_MATERIAL["sacred site"],
    "standing stone circle": ("lichen-spotted granite", "weathered sandstone") + _VARIANT_MATERIAL["standing stone circle"],
    "arcane tower": ("basalt blocks", "carved living wood", "enchanted crystal") + _VARIANT_MATERIAL["arcane tower"],
    "crystal spire": ("enchanted crystal", "clear faceted quartz") + _VARIANT_MATERIAL["crystal spire"],
    # A tree palace of whitewashed plaster was a cottage; a dwarven gate of living wood was elven (#934, #1052).
    "dwelling": ("timber and whitewashed plaster", "rough fieldstone") + _VARIANT_MATERIAL["dwelling"],
    # 1003 render test: the dwelling and structure pools gave a hut crests, gargoyles
    # and balconies, so it read as a manor.
    "witch's hut": ("rough timber and wattle", "moss-grown fieldstone") + _VARIANT_MATERIAL["witch's hut"],
    "elven tree palace": ("carved living wood", "silver-barked living wood") + _VARIANT_MATERIAL["elven tree palace"],
    "dwarven stronghold gate": ("basalt blocks", "rough fieldstone", "dressed limestone blocks") + _VARIANT_MATERIAL["dwarven stronghold gate"],
    # vessel
    "sailing ship": ("tarred oak planking", "clinker-built pine planks", "gilded carved timber") + _VARIANT_MATERIAL["sailing ship"],
    "flying ship": ("varnished oak planking", "brass-banded timber", "weathered canvas and timber") + _VARIANT_MATERIAL["flying ship"],
    "land vehicle": ("iron-banded oak", "gilded carved timber", "weathered canvas and timber") + _VARIANT_MATERIAL["land vehicle"],
    "war chariot": ("iron-banded oak", "gilded carved timber", "bronze-plated timber") + _VARIANT_MATERIAL["war chariot"],
    "siege tower": ("iron-banded oak", "hide-covered timber") + _VARIANT_MATERIAL["siege tower"],
    # artifact
    "relic": ("hammered gold", "tarnished silver", "polished obsidian", "rough-cut stone",
              "clear crystal", "ancient bronze", "carved bone", "dragonscale leather",
              "enchanted glass") + _VARIANT_MATERIAL["relic"],
    # A book, crown, orb or mirror is not rough-cut stone.
    "enchanted tome": ("tooled leather and vellum", "iron-bound leather", "dragonscale leather") + _VARIANT_MATERIAL["enchanted tome"],
    "staff of power": ("gnarled black wood", "carved bone", "ancient bronze") + _VARIANT_MATERIAL["staff of power"],
    "singing harp": ("carved dark wood", "gilded carved timber", "ancient bronze") + _VARIANT_MATERIAL["singing harp"],
    "bubbling cauldron": ("pitted cast iron", "soot-caked iron", "riveted iron plates") + _VARIANT_MATERIAL["bubbling cauldron"],
    "skeletal dragon": ("tatters of dried hide", "grave dirt and creeping moss", "scraps of leathery wing skin")
    + _VARIANT_MATERIAL["skeletal dragon"],
    "nine-tailed fox": ("sleek silky fur", "dense plush fur") + _VARIANT_MATERIAL["nine-tailed fox"],
    "flying carpet": ("thick knotted wool", "finely woven silk") + _VARIANT_MATERIAL["flying carpet"],
    "jewelled crown": ("hammered gold", "tarnished silver", "ancient bronze") + _VARIANT_MATERIAL["jewelled crown"],
    "jewelled chalice": ("hammered gold", "tarnished silver", "ancient bronze") + _VARIANT_MATERIAL["jewelled chalice"],
    "crystal orb": ("clear crystal", "enchanted glass", "polished obsidian") + _VARIANT_MATERIAL["crystal orb"],
    "magic mirror": ("tarnished silver", "ancient bronze", "polished obsidian") + _VARIANT_MATERIAL["magic mirror"],
    "ancient hourglass": ("ancient bronze", "enchanted glass", "carved bone") + _VARIANT_MATERIAL["ancient hourglass"],
    "monument": ("rough-cut stone", "polished obsidian", "ancient bronze", "carved bone",
                 "blackened iron", "weathered granite") + _VARIANT_MATERIAL["monument"],
    # Round XXXII
    "giant toad": ("slick warty skin", "mottled rubbery hide") + _VARIANT_MATERIAL["giant toad"],
    "beast folk": ("scavenged hide vest", "rough fur mantle", "bone-toggled leather harness") + _VARIANT_MATERIAL["beast folk"],
    "queen": ("ermine-trimmed velvet gown", "jewelled brocade gown") + _VARIANT_MATERIAL["queen"],
    "court jester": ("patchwork motley suit", "bell-hung tunic") + _VARIANT_MATERIAL["court jester"],
    "fisher": ("oilskin coat", "patched wool smock") + _VARIANT_MATERIAL["fisher"],
    "farmer": ("homespun linen smock", "patched wool tunic") + _VARIANT_MATERIAL["farmer"],
    "djinn": ("dark rolling smoke", "blue-tinged smoke and cinders") + _VARIANT_MATERIAL["djinn"],
    "celestial guardian": ("burnished gold and white feathers", "translucent crystal and gold") + _VARIANT_MATERIAL["celestial guardian"],
    "hot-air balloon": ("stitched silk and wicker", "painted canvas and wicker") + _VARIANT_MATERIAL["hot-air balloon"],
    "snow sled": ("iron-shod birchwood", "rawhide-lashed ashwood", "painted carved pine") + _VARIANT_MATERIAL["snow sled"],
    # Content ideas round -- subkind-specific materials (neutral values + variant looks).
    "bone-cage colossus": ("grave-stained bones", "heaped bones and iron bands") + _VARIANT_MATERIAL["bone-cage colossus"],
    "coloured-glass knight": ("translucent glass", "faceted translucent glass") + _VARIANT_MATERIAL["coloured-glass knight"],
    "wicker harvest giant": ("woven willow wicker", "twined willow and straw") + _VARIANT_MATERIAL["wicker harvest giant"],
    "porcelain court sentinel": ("glossy glazed porcelain", "crackle-glazed porcelain") + _VARIANT_MATERIAL["porcelain court sentinel"],
    "brass owl": ("layered brass feather plates", "hammered feather plates over iron cogs") + _VARIANT_MATERIAL["brass owl"],
    "antlered frost hound": ("thick winter fur", "frost-dusted wolf coat") + _VARIANT_MATERIAL["antlered frost hound"],
    "obsidian-feathered raven": ("jagged volcanic-glass feathers", "glossy razor-edged feathers") + _VARIANT_MATERIAL["obsidian-feathered raven"],
    "anglerfish-headed serpent": ("slick abyssal scales", "wrinkled deep-water hide") + _VARIANT_MATERIAL["anglerfish-headed serpent"],
    "mushroom creature": ("spongy fungal flesh", "velvety mushroom skin") + _VARIANT_MATERIAL["mushroom creature"],
    "bog sprite": ("wet lily-leaf wrap", "waterweed-woven tunic") + _VARIANT_MATERIAL["bog sprite"],
    "moss-backed giant tortoise": ("mossy shell plates", "thick mossy shell and wrinkled hide") + _VARIANT_MATERIAL["moss-backed giant tortoise"],
}


# ---------------------------------------------------------------------------
# Colour -- the subject's own, never the light's
# ---------------------------------------------------------------------------

_COLOR_SCALE = (
    "crimson", "emerald green", "cobalt blue", "gold", "bronze", "copper", "deep black",
    "stark white", "silver", "violet", "ash grey", "deep teal", "burnt orange", "deep scarlet",
)
_COLOR_COAT = (
    "pure white", "raven black", "dappled grey", "chestnut", "tawny gold", "silver grey",
    "russet", "cream", "earth brown", "slate grey",
)
_COLOR_SKIN = (
    "grey-green", "mottled brown", "slate grey", "olive green", "clay red", "pale blue-grey",
    "ochre", "ashen",
)
_COLOR_GARB = (
    "deep crimson", "forest green", "cobalt blue", "black", "pale beige", "ochre", "burgundy",
    "silver-grey", "earth brown", "sky blue", "violet",
)
_COLOR_STONE = ("granite grey", "pale tan", "black", "white", "weathered bronze", "lichen grey")
_COLOR_SPIRIT = ("pale blue", "soft orange", "blue-green", "silver-white", "violet", "storm grey")

PRIMARY_COLOR_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: _COLOR_GARB,
    "dragon": _COLOR_SCALE,
    "mythic beast": _COLOR_COAT,
    # A coat's dapples and pure white read as a mammal on a scorpion.
    "giant scorpion": ("ochre", "black", "deep amber", "russet", "ash grey"),
    "giant-kin": _COLOR_SKIN,
    "small folk": _COLOR_GARB,
    "hybrid folk": _COLOR_GARB,
    "folk": _COLOR_GARB,
    "spirit or elemental": _COLOR_SPIRIT,
    "water elemental": ("sea green", "pale blue", "deep teal"),
    "undine": ("sea green", "pale blue", "deep teal"),
    "ice elemental": ("pale blue", "silver-white"),
    "air elemental": ("storm grey", "pale blue", "silver-white"),
    "earth elemental": ("granite grey", "earth brown", "ochre", "slate grey"),
    "storm elemental": ("storm grey", "violet", "silver-white"),
    "undead": ("stark white", "ashen", "grave-soil brown", "black", "pale grey"),
    "giant toad": ("olive green", "mottled brown", "ochre", "clay red"),
    "skeletal dragon": ("ashen", "pale grey", "black", "earth brown"),
    "nine-tailed fox": ("pure white", "russet", "raven black", "silver grey", "tawny gold", "cream"),
    "bubbling cauldron": ("black", "weathered bronze", "ash grey"),
    "flying carpet": ("deep crimson", "cobalt blue", "emerald green", "burgundy", "violet"),
    "construct": _COLOR_STONE,
    "clay golem": ("earth brown", "ochre", "russet", "ash grey", "black", "pale beige"),
    "brass beast": ("gold", "bronze", "copper", "weathered bronze"),
    "bone-cage colossus": ("ashen", "pale grey", "black", "earth brown"),
    "coloured-glass knight": ("cobalt blue", "deep crimson", "emerald green", "gold", "violet", "deep teal"),
    "wicker harvest giant": ("ochre", "earth brown", "pale beige", "russet"),
    "porcelain court sentinel": ("stark white", "cream", "cobalt blue", "gold", "silver-grey"),
    "brass owl": ("gold", "bronze", "copper", "weathered bronze"),
    "antlered frost hound": ("pure white", "silver grey", "pale blue", "slate grey"),
    "obsidian-feathered raven": ("deep black", "raven black", "slate grey"),
    "anglerfish-headed serpent": ("deep black", "deep teal", "slate grey", "cobalt blue"),
    "structure": _COLOR_STONE,
    "vessel": ("black", "earth brown", "crimson", "cobalt blue", "gold", "weathered grey"),
    "artifact": ("gold", "silver", "black", "deep scarlet", "deep violet", "stark white"),
    "bog sprite": ("forest green", "olive green", "earth brown", "ochre"),
    "mushroom creature": ("cream", "russet", "ochre", "deep crimson", "pale beige", "earth brown"),
    "moss-backed giant tortoise": ("olive green", "granite grey", "earth brown", "lichen grey"),
}
PRIMARY_COLOR_POOL: tuple[str, ...] = tuple(
    dict.fromkeys(v for pool in PRIMARY_COLOR_POOLS.values() for v in pool)
)
ACCENT_COLOR_POOL: tuple[str, ...] = (
    "gold", "silver", "crimson", "black", "stark white", "bronze", "deep blue", "emerald green",
    "violet", "copper", "burgundy", "teal", "ochre", "pewter", "rust red", "forest green",
)
EMITTER_COLOR_POOL: tuple[str, ...] = (
    # "fey green" drew leaves on a skull (#1219), "wisp blue" loose wisps of lightning
    # (#1241), "royal" a crown (#1320): a colour name must not name a thing.
    "arcane violet", "vivid green", "deep orange", "cold blue", "golden", "pale silver",
    "deep scarlet", "blue-green", "white-gold", "amber", "crimson", "pale cyan", "spectral teal",
    "verdant green", "deep purple", "copper orange",
)
EMITTER_COLOR_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: EMITTER_COLOR_POOL,
    "fire elemental": ("ember orange", "white-gold", "amber"),
    "magma elemental": ("ember orange", "amber", "blood red"),
    "water elemental": ("sea green", "frost blue", "pale silver"),
    "undine": ("sea green", "frost blue", "pale silver"),
    "ice elemental": ("frost blue", "pale silver"),
    "phoenix": ("ember orange", "golden", "white-gold"),
    "hellhound": ("ember orange", "blood red", "amber"),
}


# ---------------------------------------------------------------------------
# Markings and surface detail
# ---------------------------------------------------------------------------
#
# ``markings`` carries no readable text: a model garbles lettering, and a rune
# is a shape here only outside this field.

MARKINGS_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("painted heraldry", "carved spiral patterning", "banded trim"),
    "dragon": ("tiger-striped scale banding", "spotted flank patterning", "pale underbelly banding",
               "darker dorsal banding", "old battle scars in parallel rows"),
    "mythic beast": ("dappled flank spots", "pale facial markings", "striped flank banding",
                     "silver-tipped fur"),
    "winged beast": ("barred wing feathers", "pale facial markings", "dappled flank spots"),
    "giant cave spider": ("pale banded leg rings", "jagged back patterning"),
    "giant scorpion": ("pale banded leg rings", "jagged back patterning"),
    "woolly mammoth": ("dark saddle patch", "grey-streaked flanks"),
    "giant toad": ("jagged back patterning", "pale throat banding"),
    "skeletal dragon": ("faded burial runes across its skull", "old sword cuts across its ribs"),
    "nine-tailed fox": ("swirling facial markings", "flame-shaped shoulder markings", "dark-tipped ears"),
    "bubbling cauldron": ("carved crescent moons", "old runes ringing its rim"),
    "flying carpet": ("interlocking star patterning", "broad geometric borders", "woven peacock motifs"),
    "sea beast": ("mottled shell patterning", "pale ridge banding"),
    "giant-kin": ("ochre war paint", "blue woad swirls", "tribal knotted-twine charms"),
    "small folk": ("smeared war paint", "stolen heraldic badges", "bead-and-feather charms"),
    "hybrid folk": ("painted spiral tattoos", "gold arm bands", "braided hair beads"),
    # Painted tattoos opened the robe to the waist.
    "lamia": ("gold arm bands", "braided hair beads", "etched bronze scale trim"),
    "folk": ("embroidered heraldry", "stitched heraldic badge", "woven clan tartan",
             "tooled leather patterning", "silver clan jewellery"),
    # A fisherman or a farmer in heraldry and clan silver is a lord.
    "fisher": ("darned woollen patches", "faded woven stripes", "knotted rope trim"),
    "farmer": ("darned woollen patches", "faded woven stripes", "coarse cross-stitched hems"),
    "spirit or elemental": ("slowly shifting spiral patterning", "rippling bands of colour",
                            "veins of colour running through the body", "faint drifting motes"),
    "undead": ("faded heraldry", "tarnished funeral jewellery", "grave-dirt streaking"),
    "construct": ("carved spiral patterning", "inlaid gold lines", "chiselled geometric banding"),
    "brass beast": ("etched scrollwork along its flanks", "inlaid copper banding", "engraved vine banding"),
    "structure": ("hanging heraldic banners", "carved relief friezes", "painted crests above the gate"),
    "arcane tower": ("carved relief friezes", "inlaid silver bands"),
    # A hut with crests and banners read as a manor house.
    "witch's hut": ("carved spiral patterning", "bead-and-feather charms"),
    "sailing ship": ("painted serpent designs", "striped sails", "heraldic pennants",
                     "gilded stern carvings"),
    "flying ship": ("painted serpent designs", "striped sails", "heraldic pennants",
                    "gilded stern carvings"),
    "land vehicle": ("painted scrollwork panels", "heraldic pennants", "painted flower garlands"),
    "river ferry": ("painted scrollwork panels", "faded painted stripes"),
    "hot-air balloon": ("painted star patterning", "broad painted stripes", "painted heraldry"),
    "snow sled": ("painted scrollwork panels", "carved spiral patterning", "banded trim"),
    # Garlands are a carriage's or a caravan's, not a war machine's.
    "war chariot": ("painted scrollwork panels", "heraldic pennants", "painted war sigils"),
    "siege tower": ("heraldic pennants", "painted war sigils"),
    "artifact": ("filigree scrollwork", "carved dragon motifs", "inlaid star pattern"),
    "mushroom creature": ("pale cap spots", "darker rings around the cap"),
    "bog sprite": ("dappled frog-skin spots", "bead-and-feather charms"),
    "bone-cage colossus": ("faded burial runes across its skull", "old sword cuts across its ribs"),
    "coloured-glass knight": ("diamond-leaded patterning", "painted heraldic panels"),
    "wicker harvest giant": ("braided spiral patterning", "wound ribbon banding"),
    "porcelain court sentinel": ("painted peacock motifs", "fine gold filigree"),
    "moss-backed giant tortoise": ("ringed shell-plate patterning", "pale neck banding"),
}

SURFACE_DETAIL_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("weathered wear", "fine carved detail", "chipped edges"),
    "dragon": ("battle scarring", "cracked plating along one flank", "moss grown into old scars",
               "gleaming polished scales", "barnacle crusting", "cracked claw tips"),
    "mythic beast": ("old claw scars", "fresh battle wounds", "mud-caked flanks",
                     "healed arrow scars", "sleek well-fed flanks"),
    # Flanks and fur are a mammal's; a scorpion shows its scars.
    "giant scorpion": ("old claw scars", "fresh battle wounds", "healed arrow scars"),
    "giant toad": ("old claw scars", "glistening wet skin", "mud-caked legs"),
    "skeletal dragon": ("cracked claw tips", "moss grown between its ribs", "grave dirt packed between its ribs"),
    "nine-tailed fox": ("old claw scars", "snow caught in its fur", "groomed gleaming hair"),
    "bubbling cauldron": ("dried brew crusted down its sides", "soot caked around its base"),
    "flying carpet": ("wind-frayed edges", "sand caught in its weave", "faded patches"),
    "beast folk": ("old battle scars", "old claw scars", "travel dust"),
    "hoofed beast": ("burrs matted into the coat", "groomed gleaming hair", "mud-caked legs"),
    "winged beast": ("singed feather tips", "ruffled feathers", "old claw scars"),
    "giant-kin": ("leathery weathered skin", "old pale scars", "caked river mud", "cracked knuckles",
                  "ritual scarification"),
    "small folk": ("dirt-smudged cheeks", "soot-blackened fingers", "torn hems"),
    "hybrid folk": ("sun-weathered skin", "braided hair", "old battle scars"),
    # A jester and a farmer wore battle-dented armour.
    "queen": ("gold-thread embroidery", "pearl-sewn hem", "intricately braided hair"),
    "court jester": ("smeared face paint", "patched elbows", "jingling silver bells"),
    "fisher": ("silver fish scales stuck to the sleeves", "salt-stained cuffs", "rain-soaked clothing"),
    "farmer": ("mud-spattered boots", "patched knees", "straw caught in the hair"),
    "folk": ("travel dust", "battle-dented armour", "mud-spattered boots", "weathered skin",
             "neatly mended seams", "rain-soaked clothing"),
    "spirit or elemental": ("constantly shifting ripples", "trailing sparks of light"),
    "earth elemental": ("chipped edges", "weathered wear", "moss in the seams"),
    "undead": ("exposed ribs", "peeling grave-worn skin", "rusted buckles", "cobwebbed joints"),
    "restless spirit": ("frayed translucent edges", "slowly rippling folds"),
    "construct": ("cracks sealed with gold", "moss in the seams", "chipped carving", "rust streaks"),
    "brass beast": ("tarnished seams", "soot-stained joints", "scuffed plating", "oil-stained joints"),
    "structure": ("ivy climbing the walls", "crumbling battlements", "weathered stonework",
                  "fresh whitewash", "arrow-scarred walls"),
    "witch's hut": ("moss in the seams", "weathered wear", "smoke-blackened eaves"),
    "sailing ship": ("salt-stained timbers", "fresh paint along the hull", "barnacled waterline",
                     "rain-darkened canvas"),
    "flying ship": ("fresh paint along the hull", "rain-darkened canvas", "wind-scoured timbers"),
    "hot-air balloon": ("patched seams", "rain-darkened canvas", "wind-faded stripes"),
    "snow sled": ("snow-caked runners", "scuffed runners", "dust-dry weathered timber"),
    "land vehicle": ("mud-caked wheels", "fresh paint along the sides", "rain-darkened canvas",
                     "dust-coated panels"),
    "artifact": ("surface worn smooth with age", "chipped gilding", "dust in the carvings", "hairline cracks"),
    "mushroom creature": ("clinging leaf litter", "beads of dew", "torn cap edges"),
    "bog sprite": ("mud-caked legs", "beads of water on their skin", "duckweed-tangled hair"),
    "bone-cage colossus": (
        "cobwebbed joints", "grave dirt packed between its ribs", "old arrows lodged between its ribs",
    ),
    "coloured-glass knight": ("hairline cracks", "chipped glass edges", "dust in the lead seams"),
    "wicker harvest giant": (
        "frayed willow ends", "loose straw at every joint", "birds' nests tucked in its shoulders",
    ),
    "porcelain court sentinel": ("cracks sealed with gold", "fine crackled glaze", "chipped glaze"),
    "moss-backed giant tortoise": ("moss spilling over its shell rim", "mud-caked legs", "old claw scars"),
    "antlered frost hound": ("snow caught in its fur", "old claw scars", "healed arrow scars"),
    "anglerfish-headed serpent": ("barnacle crusting", "battle scarring"),
}

# ---------------------------------------------------------------------------
# Components -- appendages, emitters, armament, sensors, aperture, extras
# ---------------------------------------------------------------------------
#
# A count noun is singular with its head last ("spiral horn"), and every one of
# them is classified in ``CARDINALITY`` below: a unicorn has one horn whatever
# the count dropdown would have liked.

APPENDAGE_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("carved finial", "hanging chain"),
    # dragon
    "winged dragon": ("curved horn", "swept-back horn", "leathery wing", "tattered wing",
                      "spiked tail", "dorsal spine", "neck frill", "cheek spike"),
    "serpent wyrm": ("curved horn", "dorsal spine", "neck frill", "spiked tail", "fin-like cheek frill"),
    "sea wyrm": ("dorsal fin", "fin crest", "spiked tail", "fin-like cheek frill"),
    "many-headed dragon": ("serpent-headed neck", "dorsal spine", "spiked tail"),
    # mythic beast
    "unicorn": ("spiral horn", "feathered fetlock", "flowing tail"),
    "nightmare steed": ("flowing mane", "feathered fetlock"),
    "kelpie": ("weed-tangled mane", "webbed hoof"),
    "silver stag": ("branching antler", "short tail"),
    "pegasus": ("feathered wing", "flowing tail"),
    "hippogriff": ("feathered wing", "taloned foreleg"),
    "winged beast": ("broad wing", "tail plume", "plumed crest", "taloned foot"),
    "manticore": ("scorpion tail", "bat wing", "shaggy mane"),
    "chimera": ("goat head", "serpent tail", "shaggy mane"),
    "sphinx": ("feathered wing", "braided mane"),
    "great beast": ("hackled mane", "long tail", "clawed forepaw"),
    # A bear has no long tail: "a cave bear ... features a single long tail".
    "cave bear": ("clawed forepaw", "bony shoulder hump", "stubby tail"),
    "dire wolf": ("hackled mane", "bushy tail", "clawed forepaw"),
    "great tusked boar": ("curved tusk", "bristle crest"),
    "basilisk": ("crested spine", "clawed forepaw"),
    "behemoth": ("curved horn", "curved tusk", "armoured tail"),
    "giant cave spider": ("long leg", "hooked pedipalp"),
    "woolly mammoth": ("long tusk", "bony shoulder hump", "stubby tail"),
    "giant scorpion": ("scorpion tail", "hooked pedipalp"),
    "giant toad": ("webbed foreleg", "bony brow ridge"),
    "skeletal dragon": ("curved horn", "swept-back horn", "tattered wing", "dorsal spine"),
    "nine-tailed fox": ("tall pointed ear", "clawed forepaw", "ruff of thick fur"),
    "flying carpet": ("knotted gold tassel", "braided corner cord"),
    "treant": ("branch arm", "root leg", "leafy crown"),
    "kraken": ("sucker-lined tentacle", "long hooked tentacle"),
    "hippocamp": ("finned tail", "webbed foreleg"),
    "giant sea turtle": ("broad flipper", "ridged tail"),
    # giant-kin
    "troll": ("long tusk", "pointed ear", "matted hair tangle"),
    "ogre-kin": ("jutting tusk", "heavy brow ridge"),
    "giant": ("braided beard", "thick iron arm ring", "heavy chain belt"),
    "cyclops": ("heavy brow ridge", "thick iron arm ring"),
    # small folk
    "goblinoid": ("large pointed ear", "long hooked nose"),
    "kobold": ("short horn", "whip tail"),
    "gnome-kin": ("long braided beard", "tall pointed cap"),
    # The form already names the wings; a wing appendage drew a second pair.
    "pixie": ("flower-petal cap", "feathery antenna"),
    "sprite": ("thistle-tuft hair", "feathery antenna"),
    "bog sprite": ("reed-tuft hair", "feathery antenna", "water-lily cap"),
    "imp": ("bat wing", "curved horn", "barbed tail"),
    # hybrid folk
    "centaur": ("long braid", "thick iron arm ring"),
    "satyr": ("curling ram horn", "tufted tail"),
    "faun": ("short horn", "tufted tail"),
    "minotaur": ("bull horn", "tufted tail"),
    "gorgon": ("hissing viper",),
    # A cobra hood and a braided tail made the naga a snake holding a sword.
    "naga": ("long braid", "jewelled arm band"),
    "harpy": ("feathered arm", "taloned foot"),
    "lamia": ("long braid", "jewelled arm band"),
    "werewolf": ("pointed ear", "bushy tail"),
    "lizardfolk warrior": ("cheek spike", "bony brow ridge"),
    "sea folk": ("fin-edged ear", "webbed hand"),
    "dryad": ("hair woven with living leaves", "twig antler"),
    # folk -- what is worn over the body
    "adventurer": ("fur-trimmed pauldron", "tattered cape", "leather bracer", "hooded mantle",
                   "feathered hat"),
    # A monk in a feathered hat and a druid with a raised visor: armour is the
    # armoured roles', and a robed caster wears a mantle.
    "knight": ("fur-trimmed pauldron", "steel gauntlet", "winged helm", "tattered cape"),
    "paladin": ("fur-trimmed pauldron", "steel gauntlet", "winged helm", "tattered cape"),
    "warlord": ("fur-trimmed pauldron", "steel gauntlet", "winged helm", "tattered cape"),
    "gladiator": ("fur-trimmed pauldron", "steel gauntlet", "leather bracer"),
    "pirate captain": ("feathered hat", "tattered cape", "leather bracer"),
    "witch hunter": ("hooded mantle", "feathered hat", "leather bracer"),
    "queen": ("tall jewelled crown", "flowing cape"),
    "court jester": ("belled cap", "ruffled collar"),
    "fisher": ("hooded mantle", "broad straw hat"),
    "farmer": ("broad straw hat", "patched neck scarf"),
    "druid": ("hooded mantle", "tattered cape", "leather bracer"),
    "monk": ("hooded mantle", "tattered cape", "leather bracer"),
    "cleric": ("hooded mantle", "tattered cape", "leather bracer"),
    "sorcerer": ("hooded mantle", "tattered cape", "leather bracer"),
    "hedge witch": ("hooded mantle", "tattered cape", "leather bracer"),
    "necromancer": ("hooded mantle", "tattered cape", "leather bracer"),
    "wandering scholar": ("hooded mantle", "tattered cape", "leather bracer"),
    "herbalist": ("hooded mantle", "tattered cape", "leather bracer"),
    "potion-brewer": ("hooded mantle", "tattered cape", "leather bracer"),
    "elf": ("leaf-shaped pauldron", "flowing cape", "silver circlet", "leather bracer"),
    "dwarf": ("horned helm", "braided beard clasp", "steel gauntlet"),
    "orc": ("bone pauldron", "spiked collar", "fur mantle"),
    "halfling": ("hooded mantle", "feathered hat"),
    # spirit or elemental
    "elemental": ("trailing tendril", "whirling arm", "streaming tail"),
    "earth elemental": ("boulder fist", "jagged stone shoulder"),
    "magma elemental": ("boulder fist", "jagged stone shoulder"),
    "fey spirit": ("trailing tendril", "streaming tail", "branching antler"),
    "djinn": ("thick iron arm ring", "long braid"),
    "celestial guardian": ("silver circlet", "flowing cape"),
    # undead
    "walking dead": ("tattered cape", "rusted pauldron", "dangling chain"),
    "lich": ("iron crown", "tattered cape"),
    "restless spirit": ("trailing tatter", "manacle chain trailing from its wrists"),
    # construct
    "golem": ("boulder fist", "carved shoulder plate", "moss-grown shoulder"),
    "animated armour": ("plumed helm crest", "tattered surcoat"),
    # A "crest of spinning brass cogs" drew a great gear haloed behind the head
    # (#1248), the gear-crest trap of round XXIII again.
    "clockwork guardian": ("set of exposed brass gears along each arm", "piston arm"),
    "brass hound": ("armoured tail", "exposed gear train along its flank"),
    "brass stag": ("branching antler", "short tail"),
    "brass spider": ("hooked pedipalp", "plated abdomen"),
    "brass falcon": ("plated wing", "exposed gear train along its flank"),
    "brass owl": ("layered brass wing", "exposed gear train along its flank"),
    "coloured-glass knight": ("leaded glass shoulder plate", "faceted glass helm crest"),
    "wicker harvest giant": ("wheat-sheaf shoulder bundle", "tattered harvest sash"),
    "porcelain court sentinel": ("painted porcelain pauldron", "silk court sash"),
    "brass bull": ("curved horn", "armoured tail", "exposed gear train along its flank"),
    "living statue": ("carved laurel crown", "draped stone cloak"),
    "gargoyle": ("stone wing", "curled horn"),
    # structure
    "fortification": ("round tower", "square turret", "drawbridge", "curtain wall"),
    "watchtower": ("crenellated parapet", "arrow-slit window"),
    "sacred site": ("carved stone pinnacle", "slender spire", "colonnade", "domed roof"),
    "standing stone circle": ("capstone lintel", "fallen outlier stone"),
    "arcane tower": ("slender spire", "floating stone ring", "open balcony"),
    "dwelling": ("stone chimney", "open balcony", "turf roof"),
    "witch's hut": ("crooked stone chimney", "turf roof"),
    "elven tree palace": ("open balcony", "hanging rope bridge", "spiral stair around the trunk"),
    "dwarven stronghold gate": ("square turret", "carved stone pinnacle"),
    "windmill": ("lattice sail", "stone chimney"),
    "lighthouse": ("lantern gallery", "stone chimney"),
    # vessel
    "sailing ship": ("tall mast", "square sail", "carved figurehead", "long oar", "lateen sail"),
    "flying ship": ("canvas wing", "rudder fin", "tall mast"),
    "river ferry": ("long steering pole", "mooring post"),
    "hot-air balloon": ("trailing mooring rope", "banner pole"),
    "snow sled": ("curled runner tip", "tall wicker seat back"),
    "land vehicle": ("banner pole", "canvas canopy", "iron-rimmed wheel"),
    "war chariot": ("iron-rimmed wheel", "banner pole"),
    "siege tower": ("banner pole", "iron-rimmed wheel"),
    # artifact
    # Every relic grew claws and handles; a staff's claws lay beside it.
    "relic": (),
    "jewelled chalice": ("bird-shaped handle", "jewelled finial"),
    "black grail": ("bird-shaped handle", "jewelled finial"),
    "staff of power": ("jewelled finial",),
    "magic mirror": ("jewelled finial",),
    "monument": ("carved capstone", "worn stone base"),
    "mushroom creature": ("frilled gill collar", "cluster of tiny mushrooms on one shoulder"),
    "bone-cage colossus": ("dangling chain", "rusted iron shoulder spike"),
    "moss-backed giant tortoise": ("stubby tail", "heavy brow ridge"),
    "antlered frost hound": ("bushy tail", "hackled mane"),
    "obsidian-feathered raven": ("broad wing", "tail plume", "ragged throat hackle"),
}

EMITTER_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("enchanted gem", "luminous rune tracery"),
    "dragon": ("ember-hot throat", "smouldering nostril", "molten scale seam", "luminous eye"),
    "sea wyrm": ("luminous eye", "luminous gill slit", "luminous spot"),
    "mythic beast": ("luminous eye", "luminous stripe along its flank"),
    "unicorn": ("luminous horn", "star-flecked mane"),
    "phoenix": ("burning plume", "ember tail feather"),
    "hellhound": ("ember eye", "smouldering paw"),
    "thunderbird": ("crackling feather", "luminous eye"),
    "giant-kin": ("luminous runic tattoo", "ember eye"),
    "fire giant": ("smouldering brand", "ember eye"),
    "small folk": ("luminous eye", "enchanted gem"),
    # A gnome's "pair of golden enchanted gems" was one glowing gem on the chest.
    "gnome-kin": (),
    "winged fey": ("luminous wing vein", "enchanted gem"),
    "imp": ("ember eye", "smouldering horn tip"),
    "hybrid folk": ("luminous eye", "enchanted gem"),
    "dryad": ("luminous blossom", "luminous eye"),
    # Gems stuck to a druid's face and runes floating round a monk: a
    # non-caster wears one gem on an amulet; the casters keep their magic.
    "folk": ("enchanted gem amulet",),
    "sorcerer": ("enchanted gem amulet", "luminous rune tracery", "crackling spell orb"),
    "hedge witch": ("enchanted gem amulet", "luminous rune tracery", "crackling spell orb"),
    "druid": ("enchanted gem amulet", "luminous rune tracery", "crackling spell orb"),
    "necromancer": ("enchanted gem amulet", "luminous rune tracery", "crackling spell orb"),
    "cleric": ("enchanted gem amulet", "luminous rune tracery", "crackling spell orb"),
    "high elf mage": ("enchanted gem amulet", "luminous rune tracery", "crackling spell orb"),
    "orc shaman": ("enchanted gem amulet", "luminous rune tracery", "crackling spell orb"),
    "dwarf runesmith": ("enchanted gem amulet", "luminous rune tracery", "crackling spell orb"),
    "potion-brewer": ("enchanted gem amulet", "luminous rune tracery", "crackling spell orb"),
    "wandering scholar": ("enchanted gem amulet", "luminous rune tracery", "crackling spell orb"),
    "spirit or elemental": ("core of pale light in its chest", "pulsing orb of light in its chest",
                            "knot of swirling light at its centre"),
    "will-o'-wisp": ("floating light orb",),
    "skeletal dragon": ("ember eye socket", "cold luminous eye", "spectral flame burning in its ribcage"),
    "nine-tailed fox": ("floating ball of ghostly foxfire", "luminous tail tip"),
    "flying carpet": ("hanging paper lantern",),
    "bubbling cauldron": ("luminous rune tracery",),
    # A floating orb on an earth elemental was drawn as one molten eye.
    "earth elemental": ("luminous crystal", "core of pale light in its chest"),
    "fire elemental": ("white-hot core", "crackling spark"),
    "magma elemental": ("white-hot core", "molten crack"),
    "undead": ("ember eye socket", "cold luminous eye", "spectral flame burning in its chest"),
    "construct": ("luminous rune seam", "enchanted gem core", "ember eye"),
    "clockwork guardian": ("luminous furnace grate", "enchanted gem core"),
    "brass beast": ("luminous furnace grate", "enchanted gem core"),
    "structure": ("luminous arched window", "enchanted beacon", "luminous crystal"),
    "sailing ship": ("brazier burning on its deck", "enchanted gem", "luminous rune tracery"),
    "flying ship": ("brazier burning on its deck", "enchanted gem", "luminous rune tracery"),
    "land vehicle": ("hanging paper lantern", "enchanted gem"),
    "hot-air balloon": ("hanging paper lantern",),
    "snow sled": ("hanging paper lantern",),
    "artifact": ("enchanted gem", "luminous rune tracery"),
    "mushroom creature": ("luminous cap spot",),
    "coloured-glass knight": ("warm light shining through its glass chest",),
    "wicker harvest giant": (
        "small fire smouldering deep in its hollow chest", "bed of embers in its hollow chest",
    ),
    "porcelain court sentinel": ("enchanted gem core",),
    "moss-backed giant tortoise": ("luminous eye",),
    "anglerfish-headed serpent": ("dangling luminous lure", "luminous spot"),
}

ARMAMENT_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("longsword", "spear"),
    "dragon": ("raking claw", "barbed tail spike", "curved fang"),
    "mythic beast": ("raking claw", "curved fang"),
    "hoofed beast": ("iron-shod hoof",),
    "pegasus": ("iron-shod hoof",),
    "winged beast": ("hooked talon", "tearing beak"),
    "griffin": ("hooked talon", "tearing beak"),
    "roc": ("hooked talon", "tearing beak"),
    "great tusked boar": ("goring tusk",),
    "giant cave spider": ("venomous fang",),
    "woolly mammoth": ("goring tusk",),
    "giant scorpion": ("barbed tail spike",),
    "giant toad": ("long sticky tongue",),
    "flying carpet": (),
    "kraken": ("barbed tentacle club",),
    "giant-kin": ("tree-trunk club", "iron-banded war maul", "great throwing stone", "stone-headed axe",
                  "rusted cleaver", "broad hunting knife"),
    "small folk": ("notched short blade", "crude spear", "Y-shaped wooden slingshot", "rusty dagger"),
    "goblin shaman": ("crooked bone staff", "rusty dagger"),
    "winged fey": ("thorn spear", "tiny bow", "curved thorn dagger"),
    "imp": ("barbed pitchfork",),
    "hybrid folk": ("longbow", "hunting spear", "curved sword"),
    "minotaur": ("double-bladed axe", "iron-bound club"),
    "sea folk": ("coral trident", "bone spear"),
    # A werewolf's claws are its hands; in a carry sentence they were held in them.
    "werewolf": (),
    "lizardfolk warrior": ("bone spear", "hunting spear"),
    # A harpy's talons are her feet ("taloned foot"); in a carry sentence they
    # read as a talon held in the hand.
    "winged folk": (),
    "folk": ("longsword", "war hammer", "longbow", "dagger", "quarterstaff", "battle axe",
             "crossbow", "flanged mace", "rapier", "kite shield", "gnarled staff", "flail"),
    "elf": ("longbow", "rapier", "slender curved blade"),
    "wood elf archer": ("longbow",),
    "dwarf": ("battle axe", "war hammer", "crossbow"),
    "orc": ("flail", "battle axe", "heavy cleaver") + _VARIANT_ARMAMENT["orc"],
    "halfling": ("dagger", "Y-shaped wooden slingshot"),
    "knight": ("longsword", "kite shield", "war hammer"),
    "paladin": ("longsword", "flanged mace", "kite shield"),
    "cleric": ("flanged mace", "war hammer"),
    "archer": ("longbow", "recurve bow"),
    "ranger": ("longbow", "dagger"),
    "rogue": ("dagger", "rapier", "crossbow"),
    "bard": ("rapier", "dagger"),
    "monk": ("quarterstaff",),
    "sorcerer": ("gnarled staff", "dagger"),
    # A necromancer carried a pair of daggers and a lute (#1217).
    "necromancer": ("gnarled staff", "bone staff"),
    "hedge witch": ("gnarled staff", "dagger"),
    "druid": ("gnarled staff", "quarterstaff"),
    "wandering scholar": ("quarterstaff", "dagger"),
    "herbalist": ("dagger",),
    "travelling merchant": ("dagger", "crossbow"),
    "gladiator": ("battle axe", "flail", "flanged mace", "dagger"),
    "pirate captain": ("rapier", "dagger", "crossbow"),
    "witch hunter": ("crossbow", "longsword", "dagger"),
    "queen": ("longsword", "dagger"),
    "court jester": ("dagger",),
    "fisher": ("long fishing gaff", "dagger"),
    "farmer": ("hay pitchfork", "harvest sickle"),
    "undead": ("rusted longsword", "notched axe", "cracked shield", "reaping scythe", "bone staff"),
    "lich": ("bone staff", "gnarled staff"),
    "high elf mage": ("gnarled staff",),
    "potion-brewer": ("dagger",),
    "gnome-kin": ("Y-shaped wooden slingshot", "tinker's hammer"),
    # A halberd drew as a sword grown onto an axe (#1234, #1308).
    "construct": ("rune-etched greatsword", "long war spear", "war hammer", "great stone maul"),
    # A made animal's weapons are its own body, never carried.
    "brass hound": ("curved fang", "raking claw"),
    "brass stag": ("iron-shod hoof",),
    "brass spider": ("curved fang",),
    "brass falcon": ("hooked talon",),
    "brass bull": ("iron-shod hoof",),
    "brass owl": ("hooked talon",),
    "crystal golem": ("jagged crystal club", "crystal-tipped spear"),
    "mummy": ("bronze sickle-sword", "gilded crook staff"),
    "clockwork guardian": ("brass war hammer", "brass-bladed spear"),
    "animated armour": ("rune-etched greatsword", "long war spear", "war hammer"),
    # A gargoyle on all fours leaned on a war spear.
    "gargoyle": (),
    "fortification": ("ballista", "trebuchet", "mounted crossbow"),
    # A shrine, a tower or a mill has no defences of its own. Without these a
    # native subject fell through to the stranger's longsword and spear, and a
    # wizard's tower "had a single spear" (validator check 32).
    "sacred site": (), "arcane tower": (), "dwelling": (),
    # Round XV: scoped by what the vessel is. A kind-wide pool bolted stern lanterns
    # and bolt throwers onto a siege tower, and anchors onto wagons.
    "sailing ship": ("deck-mounted bolt thrower", "boarding ram"),
    "flying ship": ("deck-mounted bolt thrower", "mounted crossbow"),
    "river ferry": (), "hot-air balloon": (), "snow sled": (),
    "land vehicle": (),
    "war chariot": ("bladed wheel hub",),
    "siege tower": ("iron-capped battering ram", "mounted crossbow"),
    "mushroom creature": ("crude spear", "thorn spear"),
    "bone-cage colossus": ("tree-trunk club", "great stone maul"),
    "coloured-glass knight": ("long glass sword", "long war spear"),
    "wicker harvest giant": ("reaping scythe", "hay pitchfork"),
    "porcelain court sentinel": ("slender curved blade", "long war spear"),
    "moss-backed giant tortoise": (),
    "anglerfish-headed serpent": ("curved fang",),
    "obsidian-feathered raven": ("hooked talon",),
}

SENSOR_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("keen eye",),
    "dragon": ("slit-pupiled eye", "hooded eye", "heat-sensing pit"),
    "mythic beast": ("keen eye", "large dark eye", "golden eye"),
    "giant cave spider": ("many-faceted eye",),
    "giant scorpion": ("beady eye",),
    "giant toad": ("golden eye", "large dark eye"),
    "skeletal dragon": ("dark eye socket",),
    "nine-tailed fox": ("golden eye", "narrow amber eye"),
    "flying carpet": (),
    "giant-kin": ("small sunken eye", "rheumy yellowed eye"),
    "cyclops": ("great central eye",),
    "small folk": ("beady eye", "large yellow eye"),
    "hybrid folk": ("keen eye", "dark heavy-lidded eye"),
    "serpent folk": ("unblinking serpent eye", "keen eye"),
    "werewolf": ("golden eye", "keen eye"),
    "lizardfolk warrior": ("unblinking serpent eye", "keen eye"),
    "folk": ("keen eye", "scarred eye", "squinting eye"),
    "undead": ("dark eye socket", "pinpoint luminous eye"),
    "construct": ("gem-set eye", "carved stone eye"),
    "brass beast": ("gem-set eye", "polished crystal eye", "faceted crystal eye"),
    "crystal golem": ("faceted crystal eye", "gem-set eye"),
    "clockwork guardian": ("polished crystal eye", "gem-set eye"),
    "animated armour": ("gem-set eye",),
    "sailing ship": ("crow's nest",),
    "flying ship": ("crow's nest",),
    "land vehicle": (), "river ferry": (), "hot-air balloon": (), "snow sled": (),
    "mushroom creature": ("beady eye", "large dark eye"),
    "wicker harvest giant": ("dark eye socket",),
    "porcelain court sentinel": ("painted porcelain eye",),
    "coloured-glass knight": ("gem-set eye",),
}

APERTURE_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("hinged lid", "arched opening"),
    "dragon": ("fanged maw", "long toothed jaw", "hissing maw"),
    "mythic beast": ("snarling muzzle", "fanged maw"),
    "hoofed beast": ("soft muzzle", "flaring nostrils"),
    "woolly mammoth": ("soft muzzle", "flaring nostrils"),
    "giant scorpion": ("clicking mouthparts",),
    "giant toad": ("wide lipless mouth",),
    "skeletal dragon": ("long toothed jaw",),
    "nine-tailed fox": ("snarling muzzle", "slender muzzle"),
    "bubbling cauldron": ("broad rolled rim",),
    "flying carpet": (),
    "pegasus": ("soft muzzle", "flaring nostrils"),
    "winged beast": ("hooked beak", "curved beak"),
    "sphinx": ("serene human mouth",),
    "sea beast": ("hooked black beak",),
    "hippocamp": ("soft muzzle", "flaring nostrils"),
    "giant-kin": ("gap-toothed mouth", "tusked underbite"),
    "small folk": ("needle-toothed grin", "gap-toothed grin"),
    "hybrid folk": ("grim-set mouth", "sharp-toothed smile"),
    "minotaur": ("flared bull nostrils", "ringed bull muzzle"),
    # A snake's mouth drew a snake's head on a naga meant to have a human face (#755).
    "serpent folk": ("thin-lipped fanged smile", "coldly smiling mouth"),
    "werewolf": ("snarling muzzle", "fanged maw"),
    "lizardfolk warrior": ("long toothed jaw",),
    "folk": ("hooded face", "scarf-wrapped face", "weathered bare face"),
    "knight": ("open-faced helm", "closed visor", "raised visor"),
    "paladin": ("open-faced helm", "closed visor", "raised visor"),
    "queen": ("proud fierce face", "veiled face"),
    "court jester": ("painted smiling face", "weathered bare face"),
    "warlord": ("open-faced helm", "closed visor", "raised visor"),
    "dwarf axe-warden": ("open-faced helm", "closed visor", "raised visor"),
    "orc warchief": ("open-faced helm", "closed visor", "raised visor"),
    # A "rusted visor" glowed like a robot's on a drowned revenant (#1197).
    "undead": ("grinning skull jaw", "lipless rictus grin", "gaping jaw"),
    "lich": ("grinning skull jaw", "gaping jaw"),
    "mummy": ("linen-wrapped face", "gaping wrapped jaw"),
    "construct": ("carved grille mouth", "open visor slit"),
    "brass hound": ("hinged steel-toothed jaw",),
    "brass stag": ("steam-venting muzzle",),
    "brass spider": ("pincer-like mandibles",),
    "brass falcon": ("hooked metal beak",),
    "brass bull": ("steam-venting muzzle",),
    "structure": ("arched gateway", "portcullis gate", "great oak door", "round stained-glass window"),
    "witch's hut": ("low crooked door", "small round window"),
    # A ring of stones and a niche on a post have no gate or door; the dwarven gate is one.
    "standing stone circle": (), "wayside shrine": (), "dwarven stronghold gate": (),
    "sailing ship": ("stern cabin window", "open cargo hatch", "boarding gangway"),
    "flying ship": ("stern cabin window", "open cargo hatch"),
    "river ferry": (), "hot-air balloon": (), "snow sled": (),
    "land vehicle": ("curtained side window", "open rear door"),
    # An open war chariot drew a "curtained side window".
    "war chariot": (),
    # A lid and a keyhole belong to a box; a crown or a tome had a "hinged lid".
    "artifact": ("gem socket",),
    "reliquary": ("hinged lid", "keyhole"),
    "enchanted tome": ("brass clasp", "gem-set clasp"),
    "dragon egg": ("hatching crack",),
    "mushroom creature": ("small round mouth", "gap-toothed grin"),
    "coloured-glass knight": (),
    "wicker harvest giant": ("gaping woven mouth",),
    "porcelain court sentinel": ("painted smiling mouth",),
    "brass owl": ("hooked metal beak",),
    "moss-backed giant tortoise": ("hooked black beak",),
    "anglerfish-headed serpent": ("fanged maw", "long toothed jaw"),
    "obsidian-feathered raven": ("heavy black beak", "long curved beak"),
}

EXTRAS_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("iron chain", "carved pedestal"),
    "dragon": ("broken chain collar", "old arrow shafts in its hide", "war saddle", "coins wedged between its scales"),
    "mythic beast": ("war saddle", "jewelled bridle", "broken chain collar", "rider's harness"),
    "skeletal dragon": ("broken chain collar", "rusted sword lodged between its ribs", "crow's nest wedged in its ribcage"),
    "nine-tailed fox": ("string of prayer beads around its neck", "small brass bell on a silk cord"),
    # A bridle and a saddle belong to a mount (#1122).
    "hellhound": ("broken chain collar", "spiked iron collar"),
    "giant-kin": ("necklace of carved bone beads", "bundle of logs", "iron chain belt", "sack slung over one shoulder"),
    "small folk": ("stolen coin purse", "sack of loot", "necklace of carved bone beads", "pouch of shiny buttons"),
    # A tinkerer with a thief's purse and a notched blade (#1029).
    "gnome-kin": ("pouch of shiny buttons", "leather satchel", "tinker's tool roll"),
    "winged fey": ("tiny woven satchel", "thistledown pouch", "stolen silver thimble"),
    # Carried, never worn: this slot is spoken "they carry ...".
    "hybrid folk": ("quiver of arrows", "leather satchel", "waterskin", "bone-carved talisman"),
    "beast folk": ("bone-carved talisman", "necklace of carved bone beads", "sack slung over one shoulder"),
    # Panpipes are a satyr's and a faun's; a minotaur and a harpy carrying reed
    # pipes into a fight were drawn holding two bamboo flutes.
    "satyr": ("set of panpipes", "wineskin", "leather satchel"),
    "faun": ("set of panpipes", "wineskin", "leather satchel"),
    # A lute is the bard's: a gladiator swung a flail with a lute in the other hand.
    "folk": ("leather satchel", "rolled map", "quiver of arrows", "coin purse", "hooded lantern",
             "chained spellbook", "herb pouch", "hunting horn", "bedroll"),
    "bard": ("lute", "leather satchel", "coin purse", "rolled map"),
    "gladiator": ("coin purse", "hunting horn"),
    "pirate captain": ("rolled map", "coin purse", "hooded lantern"),
    "witch hunter": ("hooded lantern", "leather satchel", "herb pouch"),
    "queen": ("rolled map", "wax-sealed scroll", "folded silk fan"),
    "court jester": ("painted wooden puppet", "coin purse"),
    "fisher": ("coil of tarred rope", "basket of silver fish", "hooded lantern"),
    "farmer": ("sack of grain", "basket of apples", "waterskin"),
    "necromancer": ("grinning skull", "chained spellbook", "bone-carved talisman", "pouch of grave dirt"),
    # A standard is a martial subkind's item, not every undead's: a lich (a
    # solitary spellcaster) carrying a banner read as a flag lashed to a bare
    # skeleton. Kept on the two subkinds that plausibly lead troops.
    "undead": ("rusted manacle", "cracked burial urn", "bone-carved talisman"),
    "skeleton warrior": ("rusted manacle", "tattered banner", "cracked burial urn"),
    "death knight": ("rusted manacle", "tattered banner", "cracked burial urn"),
    "construct": ("chain leash", "broken iron shackle", "carved rune plate"),
    "structure": ("hanging banner", "courtyard well", "row of stone gargoyles"),
    "witch's hut": ("iron cauldron by the door", "bundles of drying herbs", "string of hanging bones"),
    # "furled" (rolled up) rendered as literal fur fringe on the banners --
    # the same substance-word-collision class as "forked" tongue -> fork.
    "sailing ship": ("rolled banner", "cargo of barrels", "ship's boat", "iron anchor"),
    "flying ship": ("rolled banner", "cargo of barrels", "hanging sandbag ballast"),
    "river ferry": ("cargo of barrels", "stack of wicker crates", "coil of mooring rope"),
    "hot-air balloon": ("hanging sandbag ballast", "coil of mooring rope"),
    "flying carpet": ("heap of silk cushions", "brass-bound travel trunk", "basket of figs"),
    "bubbling cauldron": ("heap of burning logs", "ring of blackened hearthstones", "iron stand over a low fire"),
    "snow sled": ("bundle of thick furs", "cargo of barrels", "lashed-down travel trunks"),
    "land vehicle": ("rolled banner", "cargo of barrels", "lashed-down travel trunks"),
    # What the object rests on or stands among, spoken as such: "bears a carved
    # pedestal" left a small relic floating in the air. "velvet cushion" and
    # "silk-draped table" are indoor/furnished surfaces -- gated below
    # (VALUE_NEEDS) so an hourglass no longer rests on a velvet cushion in a
    # reed marsh; the stone/plinth surfaces stay place-neutral.
    "relic": ("velvet cushion", "carved stone pedestal", "moss-covered altar stone",
              "square stone plinth", "silk-draped table", "flat standing stone",
              "kelp-draped boulder"),
    "monument": ("heap of old offerings", "carpet of thick moss", "scatter of melted candle stubs",
                 "circle of trampled earth", "bed of broken coral"),
    "mushroom creature": ("tiny woven satchel", "acorn-shell bowl", "pouch of shiny buttons"),
    "bone-cage colossus": ("heap of rusted helmets on a chain", "bundle of broken spears"),
    "coloured-glass knight": ("ring of old iron keys",),
    "wicker harvest giant": ("sheaf of golden wheat", "basket of apples"),
    "porcelain court sentinel": ("folded silk fan", "ring of palace keys", "folded paper parasol"),
    "brass owl": ("rolled message tied to its leg", "tiny leather satchel on its back"),
    "moss-backed giant tortoise": (
        "small stone shrine on top of its shell", "ring of standing stones on top of its shell",
    ),
    "antlered frost hound": ("broken chain collar", "spiked iron collar"),
    "obsidian-feathered raven": ("rolled message tied to its leg", "broken chain on one leg"),
    "anglerfish-headed serpent": (
        "broken harpoon stuck in its flank", "length of torn fishing net caught on its fins",
    ),
}

OMITTED_POOLS: frozenset[tuple[str, str]] = frozenset({
    ("armament", "sacred site"), ("armament", "arcane tower"), ("armament", "dwelling"),
    ("armament", "land vehicle"), ("sensors", "land vehicle"), ("armament", "winged folk"),
    ("appendages", "relic"),
    ("emitters", "gnome-kin"),
    ("armament", "snow sled"), ("sensors", "snow sled"), ("aperture", "snow sled"),
})


# ---------------------------------------------------------------------------
# Condition and scale
# ---------------------------------------------------------------------------

CONDITION_POOLS: dict[str, tuple[str, ...]] = {
    "skeletal dragon": ("ancient", "battle-scarred", "moss-crusted", "venerable"),
    "bubbling cauldron": ("ancient", "cursed", "tarnished", "soot-blackened"),
    "flying carpet": ("ancient", "threadbare", "weathered", "gleaming"),
    "fisher": ("young", "grizzled", "weathered", "elderly", "stout", "sun-browned", "travel-worn"),
    "farmer": ("young", "grizzled", "weathered", "elderly", "stout", "sun-browned", "travel-worn"),
    POOL_DEFAULT_KEY: ("ancient", "weathered", "battle-scarred", "gleaming"),
    "dragon": ("ancient", "young", "battle-scarred", "slumbering", "petrified", "gaunt",
               "venerable", "moss-crusted", "gleaming"),
    "mythic beast": ("young", "ancient", "battle-scarred", "slumbering", "petrified", "wild-eyed",
                     "sleek", "gaunt", "grizzled", "untamed"),
    # "moss-covered" grew moss over a living ettin's skin (#1199).
    "giant-kin": ("ancient", "battle-scarred", "slumbering", "petrified", "gaunt", "grizzled",
                  "wart-covered", "hulking"),
    "small folk": ("young", "battle-scarred", "ragged", "sly", "mischievous", "grizzled"),
    "hybrid folk": ("young", "ancient", "battle-scarred", "weathered", "proud", "wild-eyed"),
    "folk": ("young", "grizzled", "battle-weary", "travel-worn", "veteran", "weathered", "noble",
             "exiled"),
    "spirit or elemental": ("raging", "calm", "ancient", "newly summoned", "flickering", "towering"),
    "undead": ("ancient", "freshly risen", "crumbling", "battle-worn", "dormant", "grave-worn"),
    "construct": ("ancient", "dormant", "cracked", "battle-worn", "moss-covered", "newly forged",
                  "rune-scarred", "gleaming"),
    "structure": ("ruined", "abandoned", "ancient", "newly built", "moss-covered", "fortified",
                  "weathered", "overgrown", "frost-rimed"),
    "vessel": ("weathered", "battle-scarred", "newly launched", "gilded", "wrecked", "abandoned",
               "storm-battered"),
    # A sled is drawn with its team and reads as well kept; a worn one read as a wreck.
    "snow sled": ("gilded", "gleaming", "frost-rimed"),
    "artifact": ("ancient", "cursed", "tarnished", "gleaming", "cracked", "dormant", "pristine",
                 "dust-covered"),
    "coloured-glass knight": ("ancient", "dormant", "cracked", "battle-worn", "gleaming"),
    "wicker harvest giant": ("ancient", "dormant", "battle-worn", "weathered"),
    "porcelain court sentinel": ("ancient", "dormant", "cracked", "battle-worn", "gleaming"),
    "moss-backed giant tortoise": ("ancient", "battle-scarred", "slumbering", "petrified", "weathered"),
}

SCALE_POOLS: dict[str, tuple[str, ...]] = {
    "skeletal dragon": ("large", "huge", "colossal"),
    "flying carpet": ("small", "large", "huge"),
    POOL_DEFAULT_KEY: ("small", "large"),
    "dragon": ("small", "large", "huge", "colossal", "titanic"),
    "mythic beast": ("tiny", "small", "large", "huge", "colossal"),
    "troll": ("nine-foot-tall", "twelve-foot-tall"),
    "ogre-kin": ("ten-foot-tall", "fourteen-foot-tall"),
    "giant": ("twenty-foot-tall", "forty-foot-tall"),
    "goblinoid": ("three-foot-tall", "two-foot-tall"),
    "gnome-kin": ("three-foot-tall", "two-foot-tall"),
    "winged fey": ("six-inch-tall", "ten-inch-tall"),
    "hybrid folk": ("small", "large"),
    # A small lamia was drawn as a child.
    "lamia": ("large",),
    "beast folk": ("large",),
    # A small centaur rendered as a dwarfed pony-man blend.
    "centaur": ("large",),
    "folk": ("small", "large"),
    "spirit or elemental": ("tiny", "small", "large", "huge", "colossal"),
    "greater spirit": ("large", "huge", "colossal"),
    "undead": ("small", "large", "huge"),
    "construct": ("small", "large", "huge", "colossal", "titanic"),
    "brass beast": ("small", "large", "huge"),
    "brass falcon": ("tiny", "small", "large"),
    "structure": ("small", "large", "huge", "colossal"),
    # A huge or colossal hut is a manor.
    "witch's hut": ("small", "tiny"),
    "vessel": ("small", "large", "huge", "colossal"),
    "artifact": ("tiny", "small", "large", "huge"),
    "coloured-glass knight": ("small", "large", "huge"),
    "porcelain court sentinel": ("small", "large"),
    "wicker harvest giant": ("large", "huge", "colossal"),
    "brass owl": ("tiny", "small", "large"),
    "antlered frost hound": ("large", "huge"),
    "bone-cage colossus": ("huge", "colossal"),
    "moss-backed giant tortoise": ("huge", "colossal"),
    "anglerfish-headed serpent": ("large", "huge", "colossal"),
    "obsidian-feathered raven": ("small", "large", "huge"),
}


# ---------------------------------------------------------------------------
# Counts and cardinality
# ---------------------------------------------------------------------------
#
# A count field asks its noun before its kind, so every count noun declares how
# many of it there can be. The classes are statements about bodies:
#
#   a lone part    -- there is one: a unicorn's horn, a figurehead, a crown
#   a matched pair -- bilateral: wings, eyes, fetlocks, pauldrons
#   a small set    -- a handful: towers, masts, gems
#   a limb set     -- limbs and heads, where a high count is the point
#   a body row     -- repeated down a body: spines, runic tattoos, spots
#   an array       -- genuinely many: windows, rune seams, lanterns
#   a crown        -- three at the least: a hydra's necks, a gorgon's vipers
#   a hand weapon  -- one in the hand
#   a paired arm   -- one or two: daggers, claws of a fist

COUNT_POOL: tuple[str, ...] = (
    "a single", "a pair of", "three", "four", "six", "eight", "a dozen", "a ring of",
    "a cluster of", "a fan of",
)

CARDINALITY_COUNTS: dict[str, tuple[str, ...]] = {
    "a lone part": ("a single",),
    "a matched pair": ("a pair of",),
    "a small set": ("a single", "a pair of", "three", "four"),
    "a limb set": ("a single", "a pair of", "three", "four", "six", "eight"),
    "a body row": ("a single", "a pair of", "three", "four", "six", "a cluster of", "a fan of"),
    "an array": ("a pair of", "three", "four", "six", "eight", "a dozen", "a ring of",
                 "a cluster of"),
    # "a crown of" read as a literal jewelled headpiece (a gorgon in an
    # actual crown), the render-trap-word class -- "a ring of" says the same
    # arrangement without the object noun.
    "a crown": ("three", "six", "eight", "a ring of"),
    "a hand weapon": ("a single",),
    "a paired arm": ("a single", "a pair of"),
}

APPENDAGE_COUNT_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("a single", "a pair of", "three"), **CARDINALITY_COUNTS,
}
EMITTER_COUNT_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("a single", "a pair of", "three"), **CARDINALITY_COUNTS,
}
ARMAMENT_COUNT_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("a single", "a pair of"), **CARDINALITY_COUNTS,
}
SENSOR_COUNT_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("a single", "a pair of"), **CARDINALITY_COUNTS,
}


def _cardinality(*groups: tuple[str, tuple[str, ...]]) -> dict[str, str]:
    """Invert ``(class, values)`` pairs into ``{value: class}``; a value has one class."""
    out: dict[str, str] = {}
    for class_name, values in groups:
        for value in values:
            if value in out:
                raise ValueError(f"{value!r} is in two cardinality classes")
            out[value] = class_name
    return out


CARDINALITY: dict[str, dict[str, str]] = {
    "appendages": _cardinality(
        ("a lone part", (
            "long braid", "carved capstone", "crooked stone chimney", "worn stone base", "tall mast",
            "carved finial", "spiral horn", "flowing tail", "flowing mane", "weed-tangled mane",
            "short tail", "tail plume", "plumed crest", "scorpion tail", "shaggy mane",
            "goat head", "serpent tail", "braided mane", "hackled mane", "long tail",
            "bristle crest", "crested spine", "armoured tail", "leafy crown", "finned tail",
            "ridged tail", "matted hair tangle", "heavy brow ridge", "braided beard",
            "heavy chain belt", "long hooked nose", "whip tail", "long braided beard",
            "tall pointed cap", "barbed tail", "tufted tail",
            "tattered cape", "winged helm", "hooded mantle", "feathered hat",
            "flowing cape", "silver circlet", "horned helm", "braided beard clasp", "spiked collar",
            "fur mantle", "streaming tail", "iron crown", "plumed helm crest", "tattered surcoat",
            "set of exposed brass gears along each arm", "carved laurel crown", "draped stone cloak", "drawbridge",
            "curtain wall", "domed roof", "colonnade", "capstone lintel", "turf roof",
            "lantern gallery", "carved figurehead", "rudder fin", "canvas canopy", "spiked tail",
            "dorsal spine", "neck frill", "dorsal fin", "fin crest", "jewelled finial",
            "bird-shaped handle", "hair woven with living leaves", "moss-grown shoulder", "crenellated parapet",
            "arrow-slit window",
            "ruff of thick fur",
            "bony shoulder hump", "stubby tail", "bushy tail", "flower-petal cap",
            "thistle-tuft hair", "exposed gear train along its flank", "plated abdomen",
            "tall jewelled crown", "belled cap", "ruffled collar", "broad straw hat", "patched neck scarf",
            "bony brow ridge", "reed-tuft hair", "frilled gill collar", 
            "faceted glass helm crest", "silk court sash", "tattered harvest sash", "water-lily cap",
            "cluster of tiny mushrooms on one shoulder", "ragged throat hackle",
        )),
        ("a matched pair", (
            "layered brass wing", "leaded glass shoulder plate", "painted porcelain pauldron",
            "rusted iron shoulder spike", "wheat-sheaf shoulder bundle",
            "jewelled arm band", "tall pointed ear",
            "curved horn", "swept-back horn", "leathery wing", "tattered wing", "cheek spike",
            "fin-like cheek frill", "branching antler", "feathered wing", "bat wing", "broad wing",
            "taloned foreleg", "webbed hoof", "clawed forepaw", "curved tusk", "hooked pedipalp",
            "webbed foreleg", "broad flipper", "long tusk", "pointed ear", "jutting tusk",
            "thick iron arm ring", "large pointed ear", "short horn",
            "feathery antenna", "curling ram horn", "bull horn", "feathered arm",
            "fin-edged ear", "webbed hand", "twig antler", "fur-trimmed pauldron", "steel gauntlet",
            "leather bracer", "leaf-shaped pauldron", "bone pauldron", "rusted pauldron",
            "boulder fist", "jagged stone shoulder", "carved shoulder plate", "piston arm",
            "stone wing", "curled horn", "canvas wing", "taloned foot", "feathered fetlock", "plated wing",
            # "four spectral chains" hung from the ceiling (#1313); a chain on each wrist does not.
            "manacle chain trailing from its wrists", "curled runner tip", "tall wicker seat back",
        )),
        ("a small set", (
            "knotted gold tassel", "braided corner cord", "banner pole",
            "iron-rimmed wheel",
            "hanging chain", "round tower", "square turret", "carved stone pinnacle",
            "slender spire",
            "floating stone ring", "open balcony", "stone chimney", "square sail",
            "lateen sail", "fallen outlier stone", "lattice sail",
            "dangling chain", "trailing tatter", "mooring post", "trailing mooring rope",
        )),
        ("a limb set", (
            "long leg", "branch arm", "root leg", "sucker-lined tentacle", "long hooked tentacle",
            "trailing tendril", "whirling arm", "long oar", "long steering pole",
        )),
        ("a crown", ("serpent-headed neck", "hissing viper")),
    ),
    "emitters": _cardinality(
        ("a lone part", (
            "ember-hot throat", "luminous horn", "star-flecked mane", "spectral flame burning in its ribcage",
            "crackling spell orb", "brazier burning on its deck", "core of pale light in its chest", "pulsing orb of light in its chest", "knot of swirling light at its centre",
            "white-hot core", "spectral flame burning in its chest",
            "enchanted gem amulet",
            "enchanted gem core", "enchanted beacon", "smouldering brand", "luminous furnace grate",
            "warm light shining through its glass chest",
            "small fire smouldering deep in its hollow chest", "bed of embers in its hollow chest", "dangling luminous lure",
        )),
        ("a matched pair", (
            "smouldering nostril", "luminous eye", "ember eye", "cold luminous eye",
            "ember eye socket", "smouldering horn tip",
        )),
        ("a small set", (
            "hanging paper lantern", "luminous tail tip", "floating ball of ghostly foxfire",
            "enchanted gem", "luminous crystal", "luminous blossom",
            "smouldering paw", "ember tail feather",
        )),
        ("a body row", (
            "luminous gill slit",
            "molten scale seam", "luminous spot", "luminous stripe along its flank", "burning plume",
            "crackling feather", "luminous runic tattoo", "luminous wing vein", "floating light orb",
            "crackling spark", "molten crack", "luminous cap spot",
        )),
        ("an array", ("luminous rune tracery", "luminous rune seam", "luminous arched window")),
    ),
    "armament": _cardinality(
        ("a hand weapon", (
            "tinker's hammer", "rune-etched greatsword", "great stone maul", "iron-capped battering ram",
            "longsword", "spear", "tree-trunk club", "iron-banded war maul", "great throwing stone",
            "stone-headed axe", "rusted cleaver", "broad hunting knife", "notched short blade", "crude spear", "Y-shaped wooden slingshot",
            "thorn spear", "tiny bow", "barbed pitchfork", "longbow", "hunting spear",
            "curved sword", "double-bladed axe", "iron-bound club", "coral trident", "bone spear",
            "war hammer", "brass war hammer", "quarterstaff", "battle axe", "crossbow", "flanged mace", "rapier",
            "kite shield", "gnarled staff", "flail", "rusted longsword", "notched axe",
            "slender curved blade", "heavy cleaver", "recurve bow", "crooked bone staff",
            "jagged crystal club", "bronze sickle-sword", "gilded crook staff",
            "cracked shield", "reaping scythe", "bone staff", "long war spear", "crystal-tipped spear",
            "brass-bladed spear", "barbed tail spike",
            "barbed tentacle club", "tearing beak", "goring tusk", "boarding ram",
            "long sticky tongue", "long fishing gaff", "hay pitchfork", "harvest sickle",
            "long glass sword",
        )),
        ("a paired arm", ("bladed wheel hub", "rusty dagger", "dagger", "curved thorn dagger")),
        ("a matched pair", ("raking claw", "curved fang", "iron-shod hoof", "hooked talon", "venomous fang")),
        ("a small set", ("ballista", "trebuchet", "mounted crossbow", "deck-mounted bolt thrower")),
    ),
    "sensors": _cardinality(
        ("a lone part", ("great central eye", "crow's nest", "heat-sensing pit")),
        ("a matched pair", (
            "keen eye", "slit-pupiled eye", "narrow amber eye", "hooded eye", "large dark eye", "golden eye",
            "small sunken eye", "rheumy yellowed eye", "beady eye", "large yellow eye",
            "unblinking serpent eye", "scarred eye", "dark eye socket", "pinpoint luminous eye",
            "gem-set eye", "polished crystal eye", "carved stone eye", "dark heavy-lidded eye",
            "squinting eye", "faceted crystal eye", "painted porcelain eye",
        )),
        ("a limb set", ("many-faceted eye",)),
    ),
}

#: Count pools per group: ``GenrePack`` expands ``value_cardinality`` into the
#: count fields' groups, so only the control fields are declared here.
POOL_GROUPS: dict[str, dict[str, tuple[str, ...]]] = {
    "subkind": SUBKIND_GROUPS,
    "environment": ENVIRONMENT_BANDS,
}

# ---------------------------------------------------------------------------
# Situations -- authored in buckets
# ---------------------------------------------------------------------------
#
# Every value opens with a gerund, is legible in one still frame, and needs no
# actor the scene has not described beyond a small plural one. A bucket is one
# tuple whose values share a tier, a filter tag, the place they need, the stance
# they take and whether a dormant or sleeping thing can be doing them; the
# registry ``_BUCKETS`` below derives ``SITUATION_TIERS``, the tags, the needs,
# the stances and the two liveness lists from it. Pools concatenate buckets.

# --- dragon ---
_S_DRAGON_EV_WAR = (
    "rearing up to strike", "lashing out with a snapping bite", "coiling to strike",
    "lashing its tail in fury", "raking the air with a clawed swipe", "snapping at a spear hurled straight at it",
)
_S_DRAGON_EV_BREATH = (
    "spewing a torrent of flame", "unleashing a gout of roaring fire",
)
_S_DRAGON_EV_AIR = (
    "bristling with broken arrow shafts along its flank", "breathing a stream of crackling lightning",
)
#: Freezing breath where the place is cold; in a warm place it iced everything over.
_S_DRAGON_EV_COLD = ("exhaling a blast of freezing breath",)
_S_DRAGON_EV = ("roaring with its jaws flung wide", "drawing itself up to its full height")
_S_DRAGON_ACT = (
    "stretching its long neck", "sniffing the air with flared nostrils", "flicking a cloven tongue",
    "trailing a curl of smoke from its nostrils", "baring a row of long teeth",
    "staring down at something far below", "swinging its head slowly from side to side",
    "shifting its great weight",
)
_S_DRAGON_IDLE = ("resting with its head lowered", "blinking slowly", "watching with narrowed eyes")
_S_DRAGON_CALM = ("grooming its scales with a long tongue",)
#: A nest needs somewhere wild to nest -- a market square is not one, "hydra
#: guarding eggs in a cobbled market square" was drawn as a stall-holder's
#: neighbour.
_S_DRAGON_NEST = ("guarding a clutch of eggs",)
_S_WINGED_EV = ("unfurling its wings to their full span", "sweeping its tail in a wide arc")
_S_WINGED_EV_SKY = (
    "beating its wings to climb into the air", "banking hard on one wingtip",
)
_S_WINGED_EV_SKY_WAR = ("diving with its wings folded back",)
_S_WINGED_ACT_SKY = ("circling overhead on broad wings",)
_S_WINGED_EV_LAND = ("landing hard in a spray of earth",)
_S_WINGED_EV_LAND_WAR = ("snatching a bleating goat from a hillside",)
_S_WINGED_ACT = ("folding its wings along its flanks",)
_S_WINGED_IDLE_CRAG = ("perched on a jagged crag",)
_S_WINGED_EV_WALLS = ("tearing the roof from a stone tower", "raking a castle rampart with its claws")
_S_WYRM_EV_GROUND = ("burrowing up through broken earth", "rising out of a deep crevasse")
_S_WYRM_EV_GROUND_WAR = ("crushing a wagon in its coils",)
_S_WYRM_ACT_GROUND = ("slithering across the ground in wide loops", "wrapping its coils around a boulder")
_S_WYRM_ACT_WALLS = ("coiling around a toppled pillar",)
_S_SEA_EV_SHORE = ("surging up out of the waves", "breaking the surface in a spray of foam")
_S_SEA_EV_SHORE_WAR = ("crushing a longship in its coils",)
_S_SEA_ACT_SHORE = ("circling just below the surface",)
_S_SEA_ACT_DEEP = ("gliding through the depths", "sliding past a sunken column")
_S_SEA_EV_DEEP = ("rising from a bed of kelp",)
_S_SEA_IDLE_DEEP = ("coiling among the rocks of the seabed",)
_S_HYDRA_EV_WAR = ("striking with several heads at once", "lunging with its longest neck",
                   "tangling its necks in fury")
_S_HYDRA_ACT = ("hissing from every head",)
_S_HYDRA_ACT_SHORE = ("wading through the shallows",)
_S_HYDRA_EV_SHORE = ("rising from a stagnant pool",)

# --- beasts, giants and anything that can be petrified or put to sleep ---
_S_STONE_DORMANT = (
    "standing locked mid-roar", "streaked with lichen and weather",
    "standing with a cracked stony flank", "crumbling at one edge",
)
_S_STONE_DORMANT_LIFE = ("wreathed in creeping ivy", "sprouting a young tree from one cracked flank")
_S_STONE_DORMANT_DEEP = ("crusted with sea growth on the seabed",)
_S_SLEEP = (
    "sleeping curled in a loose heap", "sleeping with one eye half open",
    "dozing with eyes shut",
)
_S_SLEEP_DRAGON = ("dozing with a curl of smoke above its nostrils", "sleeping on a mound of spilled coins")
_S_SLEEP_LIFE = ("snoring beneath a drift of fallen leaves",)

# --- mythic beast ---
_S_BEAST_EV_WAR = (
    "charging headlong", "rearing up in fury", "lunging with a savage snarl",
    "turning at bay with a warning bellow",
    # Round XXII: the charge now needs ground; the sky, the void and the deep
    # keep their event floor.
    "whirling round to face a sudden threat",
)
_S_BEAST_EV_WAR_LIFE = ("thrashing through tangled undergrowth",)
_S_BEAST_EV_AIR_WAR = ("bristling with broken arrow shafts along its flank",)
_S_BEAST_EV = ("bolting in sudden alarm", "bellowing a warning")
_S_BEAST_EV_AIR = ("leaping clear over a fallen log",)
_S_BEAST_ACT = (
    "standing alert with its head raised", "shaking its head", "stalking slowly forward",
    "sniffing the air", "circling warily", "turning to look back", "freezing mid-step",
    "limping from an old wound", "scenting something on the wind", "baring its teeth in warning",
    "turning in a slow circle",
)
_S_BEAST_IDLE = ("resting with its eyes half closed", "watching with unblinking eyes")
_S_BEAST_CALM_LIFE = ("grazing quietly",)
_S_BEAST_CALM_SHORE = ("drinking from a still pool",)
_S_HOOF_EV_GROUND = ("galloping across open ground",)
_S_HOOF_EV = ("rearing high on its hind legs",)
_S_HOOF_ACT_GROUND = ("striking the ground with a hoof",)
_S_WINGBEAST_EV_SKY = ("taking wing in a burst of feathers",)
_S_WINGBEAST_EV_SKY_WAR = ("diving on prey with talons spread",)
_S_WINGBEAST_ACT_SKY = ("soaring on outstretched wings",)
_S_WINGBEAST_EV_LAND = ("landing on a high crag",)
_S_WINGBEAST_IDLE = ("preening a feathered wing",)
_S_CHIMERA_ACT = ("lashing its tail", "pacing back and forth")
_S_CHIMERA_EV_WAR = ("crouching to spring",)
_S_CHIMERA_EV_SKY = (
    "swooping through a flock of scattering geese",
    "clawing at the back of a shrieking hippogriff",
)
_S_CHIMERA_ACT_SKY = ("wheeling through a break in the clouds",)
_S_GREAT_ACT_GROUND = ("tearing at a fallen log", "digging into the ground with its claws")
_S_GREAT_EV_LIFE = ("crashing through thick undergrowth",)
_S_GREAT_ACT = ("rearing up to make itself look bigger",)
_S_SCORPION_EV_WAR = (
    "raising its stinger high over its back", "lunging with pincers spread wide",
    "stabbing its sting down at a fallen shield", "charging with its tail arched over its back",
)
_S_SCORPION_EV = (
    "clacking its pincers at an intruder", "rearing back with its claws raised",
    "spinning round to face a sudden threat",
)
_S_SCORPION_ACT = (
    "scuttling sideways across the rocks", "creeping forward with its tail curled",
    "tapping a stone with one pincer", "turning slowly to track movement",
    "picking its way over loose stones", "testing the air with its pincers",
    "lurking in a crack in the rock with its pincers raised",
    "drumming its legs on the stone in warning",
)
_S_SCORPION_ACT_DUST = (
    "pushing up out of loose sand", "dragging its kill toward a burrow",
    "seizing a desert lizard in its pincers",
    "half-buried in sand with only its stinger showing",
)
_S_SCORPION_IDLE = ("watching with its pincers folded",)
_S_SCORPION_SLEEP = ("lying still with its legs drawn in",)
_S_SEABEAST_EV_DEEP = ("rising from the depths",)
_S_SEABEAST_ACT_DEEP = ("gliding along the seabed", "trailing a cloud of silt")
_S_SEABEAST_EV_SHORE = ("surfacing beside a rocky shore",)
_S_SEABEAST_EV_SHORE_WAR = ("dragging a fishing boat beneath the waves",)

# --- giant-kin ---
_S_GIANT_EV_WAR = (
    "swinging their massive weapon in a wide arc", "grabbing for a fleeing adventurer", "hurling a great stone",
    "smashing a wooden cart to splinters", "roaring a challenge", "stamping forward in a rage",
)
_S_GIANT_EV_AIR_WAR = ("bellowing in pain with two arrows jutting from their shoulder",)
_S_GIANT_EV = ("heaving a fallen log aside", "tripping over their own feet")
_S_GIANT_ACT = (
    "scratching their head in slow confusion", "gnawing on a huge bone", "sniffing the air",
    "squinting down at something small", "hefting a great stone onto one shoulder",
    "counting stolen coins on thick fingers", "picking their teeth with a splinter",
    "bellowing with laughter", "stirring a huge iron cauldron",
)
_S_GIANT_IDLE = ("sitting slumped against a rock", "resting their chin on one fist")
#: "tearing a sapling out by the roots" drew a giant splitting a trunk (#1242).
_S_GIANT_EV_LIFE = ("swinging an uprooted young tree like a club",)
_S_GIANT_ACT_SHORE = ("wading knee-deep into a river",)
_S_GIANT_ACT_WALLS = ("ducking beneath a low archway",)
_S_GIANT_ACT_COLD = ("brushing snow from their shoulders",)

# --- small folk ---
_S_SMALL_EV_WAR = (
    "springing an ambush", "hurling a rusty dagger", "slashing wildly in a frenzy",
    "shrieking a war cry",
)
_S_SMALL_EV = ("fleeing with a stolen trinket", "scrambling away in panic", "tumbling head over heels",
              "diving for cover")
_S_SMALL_ACT = (
    "counting stolen coins", "sharpening their crooked weapon", "juggling three pebbles",
    "sniffing a strange root", "grinning with too many teeth",
    "tinkering with a tiny contraption", "stirring a bubbling potion", "peering out from a hiding place",
    "polishing a stolen trinket on their sleeve", "rummaging through a sack of loot",
)
_S_SMALL_IDLE = ("sitting cross-legged on a stone", "yawning hugely")
_S_SMALL_EV2 = (
    "tumbling out of a toppled barrel", "setting off their own clumsy trap", "bursting out of a pile of sacks",
    "springing out of a hiding place with a gleeful shriek",
)
_S_SMALL_ACT2 = (
    "sneaking along with a stolen chicken", "drawing crude pictures in the dirt",
    "fitting a stolen ring onto a finger", "arguing with their own reflection",
)
_S_SMALL_ACT_LIFE = ("hiding behind a giant mushroom", "whispering into a knothole")
_S_SMALL_ACT_WALLS = ("picking a lock", "peering around a corner")
_S_FEY_ACT_AIR = ("hovering on buzzing wings",)
_S_FEY_EV_AIR = ("darting away in a zigzag",)
_S_FEY_CALM = ("sprinkling a trail of sparkling dust",)

# --- hybrid folk ---
_S_HYBRID_EV_WAR = (
    "brandishing their weapon high", "charging with their weapon lowered", "lunging forward with a battle cry",
)
#: A gust needs air: merfolk raised an arm against one on the seabed.
_S_HYBRID_EV_WAR_AIR = ("raising an arm against a gust of grit",)
_S_HYBRID_EV = ("recoiling in alarm", "ducking back into cover", "spinning to face a sudden threat")
_S_HYBRID_ACT = (
    "turning sharply at a sudden sound", "standing guard with folded arms", "calling out a warning",
    "tracing a pattern in the air with one hand", "glaring with narrowed eyes",
    "raising a hand in warning", "honing their weapon", "murmuring a spell over cupped hands",
)
_S_HYBRID_CALM = (
    "offering a gift with open hands", "laughing with their head thrown back",
    "weaving a garland", "bowing low in greeting",
)
_S_FAUN_CALM = ("playing a haunting tune on a set of panpipes",)
_S_HYBRID_IDLE = ("resting with their eyes closed", "sitting on a mossy stone lost in thought")
_S_HYBRID_EV2 = ("vaulting over a fallen log", "snatching a dagger thrown at them out of the air")
_S_HYBRID_EV2_WAR = ("springing from a crouch to strike", "shouting a war cry")
_S_HYBRID_ACT2 = ("braiding flowers into their hair", "carving a small wooden totem",
                  "tracing the stars with an outstretched finger")
_S_GORGON_EV_WAR = ("turning a charging warrior to stone with a glance",)
_S_MINOTAUR_EV_WAR = ("charging with horns lowered",)
_S_NAGA_EV = ("rising up on coiled tail",)
_S_CENTAUR_EV_GROUND = ("galloping across a meadow",)
_S_SEAFOLK_EV_SHORE = ("surfacing with a flick of the tail",)
_S_SEAFOLK_ACT_DEEP = (
    "gliding through a kelp forest", "riding a giant seahorse through the current",
    "twirling a shoal of fish around one raised hand",
)
_S_HARPY_EV_SKY_WAR = ("swooping down with talons outstretched",)
_S_SELKIE_ACT_SHORE = ("shedding a sealskin at the water's edge",)
_S_DRYAD_EV_LIFE = ("stepping out from the bark of an oak",)

# --- folk ---
_S_FOLK_EV_WAR = (
    "raising their weapon high with a flourish", "loosing an arrow at full draw", "raising their weapon into a guard",
    "charging forward with a battle cry", "diving into a forward roll", "casting a crackling spell",
    "rallying defenders with their weapon raised", "leaping into a desperate lunge",
)
_S_FOLK_EV_FIRE = ("diving aside from a blast of flame",)
_S_FOLK_EV = ("sprinting forward in long strides", "snatching up a satchel mid-stride", "reeling back from a sudden blinding flash",
             "unleashing a burst of arcane power")
_S_FOLK_ACT = (
    "studying a weathered map", "sharpening their weapon on a whetstone", "stringing a longbow",
    "counting coins into a pouch", "murmuring an incantation with eyes closed", "mixing a potion in a glass flask",
    "bandaging a wounded arm", "scanning the horizon with a spyglass", "leading a horse by the reins",
    "poring over an ancient tome", "shouldering a heavy pack", "testing the edge of their weapon",
)
_S_FOLK_CALM = ("strumming a lute", "kneeling in prayer", "laughing and slapping one knee")
_S_FOLK_IDLE = ("pausing to catch their breath", "resting with their arms folded")
_S_FOLK_EV_FIRE_CAMP = ("stamping out a campfire",)
_S_FOLK_ACT_GROUND = ("tracking footprints in the mud", "planting a banner in the earth")
_S_FOLK_ACT_WALLS = ("vaulting over a stack of crates", "sitting on a stone stair")
_S_FOLK_IDLE_LIFE = ("resting against a tree",)
#: Round XXIX: weather the subject is caught in, so it fills the frame.
_S_FOLK_ACT_COLD = ("pressing on through driving snow",)
_S_FOLK_ACT_DUST = ("shielding their eyes against blowing sand",)
_S_BEAST_ACT_COLD = ("pushing head-down through driving snow",)
_S_BEAST_ACT_DUST = ("hunkering low against blowing sand",)
_S_DWARF_ACT = ("hefting their heavy weapon onto one shoulder",)
#: "Interior" (an apothecary's workshop, a tavern) has no rock face to hammer.
_S_DWARF_ACT_GROUND = ("hammering at a rock face",)
_S_ELF_ACT_LIFE = ("loosing arrows from a high branch",)
_S_ORC_EV_WAR = ("beating a war drum",)
_S_HALFLING_ACT = ("tiptoeing past a sleeping hound",)
_S_SMITH_ACT = ("hammering a red-hot blade on an anvil", "quenching a blade in a hissing trough")
_S_BARD_CALM = ("singing to a gathered crowd",)
_S_DRUID_CALM_LIFE = ("coaxing vines from a withered stump",)
_S_NECRO_EV_WAR = ("raising skeletons from the earth",)
#: A necromancer's own work, now that a rogue's roll and a bard's lute are not theirs (#1217).
_S_NECRO_ACT = ("binding a pale spirit inside a circle of bone chalk",
                "holding a grinning skull up to whisper to it")
_S_NECRO_EV_GROUND = ("drawing a ghostly figure up out of the ground with a raised staff",)
_S_HERBALIST_CALM_LIFE = ("gathering herbs into a basket",)

# --- spirit or elemental ---
_S_SPIRIT_EV = (
    "swelling to twice its size", "swelling into a towering column", "spinning into a howling vortex",
    "twisting into a tight spiral", "reforming from scattered fragments",
    "seeping through a narrow crack", "bursting apart and reforming", "flaring up in a sudden surge",
)
_S_SPIRIT_EV_WAR = (
    "lashing out at an intruder", "crashing down onto the rocks below",
    "gathering itself before a strike", "raging in a tight whirl",
)
_S_SPIRIT_ACT = (
    "drifting in a slow spiral", "flickering in and out of sight", "trailing a stream of sparks",
    "circling an intruder", "shrinking to a faint flicker", "pulsing slowly", "swirling around a fallen banner",
    "stretching into a thin ribbon", "curling around a toppled statue", "rippling like disturbed water",
)
_S_SPIRIT_IDLE = ("hanging motionless in the air",)
_S_SPIRIT_EV2 = (
    "erupting in a sudden flare", "shattering a toppled statue with a crack of force",
    "drawing loose stones into its body", "lashing a nearby banner to shreds",
)
_S_SPIRIT_ACT2 = (
    "sending ripples through the air around it", "coiling around a toppled column",
    "resting in a slow swirl",
)
_S_SPIRIT_EV_LIFE = ("whipping up a spiral of leaves",)
_S_SPIRIT_ACT_LIFE = ("parting a curtain of hanging moss",)
_S_SPIRIT_ACT_SHORE = ("hovering over a still pool",)
_S_SPIRIT_ACT_GROUND = ("hovering just above the ground",)

# --- undead ---
_S_UNDEAD_EV_WAR = (
    "raising a rusted weapon high", "lurching forward with grasping hands",
    "swinging its weapon in a wide arc",
)
#: A barricade that is not in the frame was drawn as a tombstone being hacked at.
_S_UNDEAD_EV_WAR_WALLS = ("hacking at a barricade",)
_S_UNDEAD_EV = ("gaping its jaw wide", "shuddering as it rises", "flickering between two places at once")
_S_UNDEAD_ACT = (
    "dragging a rusted chain", "gathering a swirl of dust", "standing sentinel",
    "clutching a tarnished locket", "tilting its head at a sound", "straightening a rusted helm",
    "trailing tattered burial cloth",
    # Was "weeping with its face in its hands" -- both hands are only free
    # to cover a face if nothing else is drawn into them, and this kind's
    # archetype keeps armament in the fixed head, so a revenant clawing out
    # of a coffin with a scythe already in hand needed a third arm.
    "hunched over in silent grief",
    "dragging a rusted chain behind it",
)
#: A candle stands somewhere: a death knight reached for one in a desert of dunes.
_S_UNDEAD_CANDLE_WALLS = ("reaching for a guttering candle",)
_S_BONES_EV = ("collapsing into a heap of bones and rising again", "turning its skull with a jerk")
_S_BONES_ACT = ("pointing a bony finger", "shuffling in a slow circle")
_S_UNDEAD_EV_DECK = ("hauling itself over the ship's rail",)
_S_UNDEAD_EV_GROUND = ("clawing up out of a shallow grave",)
#: Round XXXII: a coffin is in a tomb and a row of bars is in a gaol or a gate.
_S_UNDEAD_EV_TOMB = ("clawing out of a stone coffin",)
_S_UNDEAD_EV_BARS = ("reaching through iron bars",)
_S_UNDEAD_ACT_WALLS = ("kneeling before a toppled throne",)
_S_WALKDEAD_EV = ("shambling forward with arms outstretched",)
#: Roots grow in earth: a drowned revenant tore loose from them at a deep-sea vent (#1197).
_S_WALKDEAD_EV_LIFE = ("tearing loose from a tangle of roots",)
_S_UNDEAD_DEEP = (
    "drifting slowly through the dark water", "trailing strands of weed from its limbs",
    "lifting slowly off the seabed", "stirring a slow cloud of silt as it moves",
    "turning slowly in a cold current",
)
_S_UNDEAD_ACT2 = ("raising a tarnished goblet in a toast", "brushing old dust from its shoulders")
_S_RESTLESS_EV = ("wailing with its mouth stretched wide", "reaching out with translucent hands",
                  "fading into a curl of vapour")
_S_RESTLESS_ACT_WALLS = ("drifting through a stone wall",)
_S_UNDEAD_DORMANT = ("resting beneath a layer of dust",)
_S_BONES_DORMANT = ("lying in a heap of bones",)
_S_UNDEAD_DORMANT_WALLS = ("lying still in an open sarcophagus", "standing motionless in an alcove")
#: A dormant undead on an open seabed had no act: dust needs air and the other two a wall.
_S_UNDEAD_DORMANT_DEEP = ("half-buried in drifting silt", "draped in swaying strands of weed")

# --- construct ---
_S_CONSTRUCT_EV_WAR = (
    "smashing a massive fist down", "sweeping a heavy arm in a wide arc",
    "cracking under a heavy blow", "stamping forward with broken arrows jutting from its body",
)
_S_CONSTRUCT_EV = (
    # "rock chips" off a clay or iron golem (#1308); "grinding to a halt" drew an
    # angle grinder in round XXV and had survived here.
    "marching forward in heavy steps", "raising both fists high",
    "splitting along a fresh crack in its body",
    "lurching to a stop mid-stride", "reassembling from scattered pieces",
)
_S_CONSTRUCT_ACT = (
    "turning its head in slow jerks", "kneeling to lift a fallen stone", "pointing the way with an outstretched arm",
    "carrying a heavy stone block", "flexing stiff fingers", "standing guard", "stepping over a fallen column",
    "brushing dust from its shoulders", "shifting its weight with a heavy lurch",
    "tilting its head to study an intruder",
)
_S_CONSTRUCT_IDLE = ("standing sentinel on a plinth", "kneeling in a posture of prayer")
_S_CONSTRUCT_EV2 = ("crumbling a stone block in its grip", "flaring into motion with a surge of runes")
_S_CONSTRUCT_EV2_WAR = ("punching through a wooden barricade",)  # needs built walls
_S_CONSTRUCT_ACT2 = ("sweeping rubble aside with one arm", "holding a lantern aloft")
_S_CONSTRUCT_EV_WALLS = ("stepping out of a wall niche", "stepping through a shattered doorway")
_S_CONSTRUCT_ACT_WALLS = ("patrolling a long corridor",)
_S_GARGOYLE_EV_SKY = ("launching from a rooftop",)
_S_GARGOYLE_EV_WAR = (
    "dangling a screaming thief by the collar",
    "pinning a fallen knight under one stone claw",
    "biting through the shaft of a guard's spear",
)
_S_GARGOYLE_EV = (
    "cracking out of a shell of old stone",
    "spreading both stone wings over a cowering monk",
)
_S_GARGOYLE_ACT = (
    "crouching on a broken pillar with its wings half open",
    "dragging its claws down a carved column",
)
_S_CONSTRUCT_DORMANT = ("standing motionless under a coat of dust", "half-buried in rubble")
_S_CONSTRUCT_DORMANT_LIFE = ("covered in climbing ivy",)
# --- brass beasts (Round XXIX) ---
# A made animal that only stands there is a statue; every act moves it or a witness.
# No sound word, no "grinding" (it drew an angle grinder), nothing wound up by a key.
_S_BRASS_EV = (
    "snapping a heavy chain in a burst of sparks",
    "shaking off a weighted net thrown by a band of hunters",
    "bursting out of a crate in a spray of splintered planks",
    "lunging at a startled burglar",
)
_S_BRASS_EV_WAR = (
    "staggering as a crossbow bolt sparks off its plating",
    "venting a scalding blast of steam at a cowering thief",
)
_S_BRASS_ACT = (
    "having a loose plate hammered back into place by a tinker",
    "being led on a chain by a gnome artificer",
)
_S_BRASS_EV_WALK = (
    "lunging forward with steam blasting from every joint",
    "charging headlong with its pistons pumping",
    "rounding on a fleeing squire with steam jetting from its vents",
    "bounding after a fleeing goblin",
)
_S_BRASS_EV_WALK_WAR = ("pinning a fallen knight beneath one plated foot",)
_S_BRASS_ACT_WALK = (
    "following at the heels of an armoured knight", "dragging a loaded sledge on a heavy chain",
    "pacing in slow circles with steam curling from its vents",
    "limping forward with sparks spraying from a jammed knee joint",
    "keeping pace beside a mounted knight",
    "sniffing at a trail of footprints with its plated head low",
)
_S_BRASS_FALCON_EV = (
    "unfolding its plated wings in a burst of steam", "launching into the air in a puff of steam",
    "swooping low over the heads of a startled crowd",
)
_S_BRASS_FALCON_EV_WAR = ("raking a fleeing poacher with its talons",)
_S_BRASS_FALCON_EV_ANY = ("flaring its plated wings wide at an approaching stranger",)
_S_BRASS_FALCON_ACT_AIR = ("flying ahead of a lost traveller to show the way",)
_S_BRASS_FALCON_ACT_SKY = ("circling overhead trailing a thin plume of steam",)
_S_BRASS_FALCON_ACT = (
    "perching on a falconer's gauntlet as gears turn in its wings",
    "folding its plated wings with a shiver of turning gears",
    "tilting its head at a curious child", "carrying a sealed scroll case in its talons",
)

# --- structure ---
_S_STRUCTURE_EV = (
    "weathering a lashing storm", "being struck by a bolt of lightning", "standing firm in a driving rainstorm",
)
_S_STRUCTURE_ACT = (
    "being repaired under wooden scaffolding", "being decked out with festival garlands",
    "flying a long prayer pennant", "welcoming a procession at its entrance",
    "drawing a trickle of travellers", "sheltering a flock of sheep in its lee",
)
_S_STRUCTURE_IDLE = ("standing tall against the sky", "standing firm in a stiff wind")
_S_STRUCTURE_DORMANT = ("crumbling at one corner", "shedding loose stones from one side", "standing roofless and silent")
_S_STRUCTURE_DORMANT_LIFE = ("half-swallowed by the forest",)
_S_STRUCTURE_IDLE_CRAG = ("perched on a high crag",)
_S_STRUCTURE_IDLE_SHORE = ("reflected in a still lake",)
_S_FORT_EV = ("raising its drawbridge", "throwing open its gates", "sending up a signal fire")
_S_FORT_EV_WAR = (
    "lowering its portcullis with a crash", "bristling with archers along its battlements",
    "holding firm against a siege ladder assault",
)
_S_FORT_ACT = ("flying banners from every tower", "hosting a bustling market at its foot")
_S_FORT_IDLE = ("towering over a cluster of cottages", "rising above a sea of rooftops")
_S_SACRED_EV = (
    "raising the great banner of its order", "trembling as its carvings blaze with light", "blazing with a column of holy fire",
)
_S_SACRED_ACT = (
    "housing a line of patient pilgrims", "gathering a crowd of kneeling worshippers",
    "trailing incense smoke from its roof",
)
_S_ARCANE_EV = (
    "crackling with arcs of stray magic", "venting a plume of coloured smoke from its peak",
    "drawing a storm into a spiral above it",
)
_S_ARCANE_EV_WAR = ("hurling a bolt of lightning from its peak",)
_S_ARCANE_ACT = ("spinning a ring of floating stones around its peak", "throbbing with slow surges of power")
_S_DWELLING_EV = (
    "catching a sudden gust across its roof", "sheltering a crowd from a sudden downpour",
    "shedding loose shingles in a squall",
)
_S_DWELLING_ACT = ("trailing smoke from its chimneys", "drying a line of washing in the breeze",
                   "hanging lanterns along its eaves")
#: A gate in a cliff has no roof, shingles, eaves or washing line.
_S_DWARF_GATE_EV = (
    "grinding open on a hall full of forge light", "shaking dust from its carvings as its doors slam shut",
)
_S_DWARF_GATE_EV_WAR = ("withstanding an ogre swinging a battering ram",)
_S_DWARF_GATE_ACT = (
    "sending out a marching column of armoured dwarves", "opening its doors to a weary trader leading a mule",
    "burning tall braziers on either side of its doors",
)
_S_WINDMILL_ACT = ("turning its sails in a steady wind",)
_S_LIGHTHOUSE_ACT_SHORE = ("sweeping a lantern beam across the waves",)
_S_CITADEL_ACT_SKY = ("drifting slowly among the clouds",)
_S_CITADEL_EV_SKY = ("trailing waterfalls from its floating rock",)

# --- vessel ---
_S_VESSEL_EV = (
    "ploughing ahead at full speed", "turning sharply to avoid a collision",
    "shedding cargo as it lurches", "lurching onto one side", "swaying under a sudden gust",
    "shuddering to a sudden stop",
)
_S_VESSEL_EV_WAR = ("bristling with armed defenders", "burning fiercely along its whole deck",
                    "breaking apart under a heavy blow")
_S_VESSEL_ACT = (
    "flying a long pennant", "riding low under a heavy load", "carrying a crowd of cheering passengers",
    "being loaded by a line of porters", "flying the colours of a distant kingdom",
    "packed with sacks and crates",
)
#: Only a hull with rigging and a rail: a wagon trailed torn sailcloth.
_S_VESSEL_ACT_HULL = ("trailing long ribbons of torn sailcloth", "dropping a rope ladder over the side")
_S_VESSEL_IDLE = ("gleaming with fresh gilding",)
_S_SHIP_EV_SHORE = (
    "cutting through heavy seas under full sail", "tacking hard into the wind",
    "running before a storm", "rowing hard with every oar", "listing heavily with a torn sail",
)
_S_SHIP_EV_SHORE_WAR = ("being boarded by pirates", "loosing a ballista at a pursuing ship")
_S_SHIP_ACT_SHORE = ("lowering a boat over the side", "gliding into a sheltered cove")
_S_SHIP_IDLE_DOCK = ("riding at anchor in a sheltered harbour",)
_S_AIRSHIP_EV_SKY = (
    "rising through the clouds", "fighting a buffeting wind",
    "banking hard around a spire of rock", "venting steam as it climbs",
)
_S_AIRSHIP_ACT_SKY = (
    "gliding low over the treetops", "dropping ballast in a stream of sand",
    "climbing steadily into open sky", "hanging motionless in still air",
    "cresting a bank of cloud", "skimming just above the canopy",
)
#: A flying ship's own events, said in the air: the shared vessel acts ("lurching
#: onto one side") put a skiff on a stream and a galleon on a flooded street (#1131, #1120).
_S_AIRSHIP_EV_ANY = (
    "heeling hard over in a sudden gust", "diving steeply out of the clouds",
    "swinging hard about in mid-air", "shedding cargo crates into the air as it lurches",
)
_S_AIRSHIP_ACT_ANY = (
    "trailing long streamers of torn sailcloth across the sky",
    "carrying a crowd of cheering passengers across the sky", "lowering a long rope ladder over the side",
)
_S_AIRSHIP_ACT_RIGGED = (
    "flying a long pennant from its stern mast", "riding a strong wind with its canvas wings spread",
)
_S_AIRSHIP_EV_WAR = (
    "bristling with crossbowmen along its rails", "burning as it drifts across the sky",
    "breaking apart high in the air under a heavy blow",
)
#: Rigging, not a gasbag: a sky galleon and a cloud skiff have none. On a floor, so a
#: paved quay or courtyard holds the wreck too.
_S_AIRSHIP_DORMANT = ("lying wrecked in a tangle of torn rigging",)
#: A dead flying ship in a sky place had no act at all. An intact one drifts; a wreck falls.
_S_AIRSHIP_DORMANT_SKY = ("drifting crewless on the wind",)
#: Only a body that can fall does this, so a torn gasbag reaches the sky by it alone.
_S_AIRSHIP_FALL_SKY = ("plunging out of the sky trailing torn rigging",)
_S_CART_ACT_GROUND = ("rumbling along a rutted road behind a team of horses", "drawing up at a crossroads behind a team of horses")
_S_CART_EV_GROUND = ("bouncing over rough ground behind a straining team of horses", "stuck axle-deep in mud")
_S_CART_EV_GROUND_WAR = ("charging headlong across a battlefield behind armoured horses",)
_S_CART_ACT_WALLS = ("rolling through a city gate behind a team of horses",)
_S_CART_ACT_FLOOR = ("rolling across worn cobbles behind a team of horses",)
_S_CART_IDLE_FLOOR = ("waiting beside a busy stall",)
_S_SIEGE_EV_GROUND = ("being shoved forward by a crowd of straining soldiers",)
_S_SIEGE_ACT_GROUND = ("creaking forward behind a line of pushing soldiers",)
_S_VESSEL_DORMANT = ("standing abandoned with its paint peeling",)
_S_VESSEL_DORMANT_SHORE = ("lying beached on its side", "rotting in the shallows")
_S_VESSEL_DORMANT_LIFE = ("overgrown by creeping vines",)
_S_VESSEL_DORMANT_GROUND = ("lying toppled and smashed on its side",)
_S_VESSEL_DORMANT_FLOOR = ("half-covered by a rotting canvas sheet",)

# --- artifact ---
# A relic flaring, sparking or swirling embers on its own happened "for no apparent
# reason", and "as someone reaches for it" drew a lone disembodied hand (#914, #1064,
# #1078): a relic's act shows who wields it, what it defends against, or what it does
# to the place around it.
#: Round XXVI: light "for no reason" drew a lightning bolt through a reliquary (#1202) and
#: a staff pouring light on a plinth (#1311): the light falls on someone.
_S_ARTIFACT_EV = (
    "cracking open to spill golden light over a kneeling knight",
    "blinding a startled thief with a burst of golden light",
    "splitting open to reveal a great staring eye of light",
    "splitting with a crack of white light as a robed priest recoils",
)
_S_ARTIFACT_WIELD = (
    # "blazing" drew a chalice full of fire (#1251).
    "held aloft by a young mage as its power erupts",
    "shining white as a kneeling knight lifts it high above his head",
    "bathing an awestruck pilgrim in golden light", "drawing a hooded thief toward it against his will",
    "being lifted from its resting place by a wide-eyed squire",
    "whispering to a hooded sorceress bent close over it",
)
_S_ARTIFACT_WIELD_WAR = (
    "hurling a masked looter back in a burst of light",
    "turning a greedy knight to stone as he reaches for it",
    "scattering a pack of snarling wolves with a blast of light",
)
_S_ARTIFACT_GUARDED = ("resting beside an old monk keeping vigil over it",)
_S_ARTIFACT_SEALED = ("bound in chains hung with warding charms", "locked inside a rune-etched iron cage")
_S_ARTIFACT_LIFE = ("withering the grass in a spreading circle around it",)
#: A singing harp that only stood on a stone read as a harp left out (#1003).
_S_HARP_EV = ("lulling a band of armed raiders to sleep around it",
              "playing a slow lament as a weeping bard kneels before it")
_S_HARP_LIFE = ("drawing a ring of entranced deer close around it",)
_S_HARP_ACT = ("playing itself, its strings shimmering with light",
               "sending rings of pale light rippling out from its strings")
_S_ARTIFACT_RUBBLE = ("lifting the fallen stones around it into a slow spiral",)
_S_ARTIFACT_RUBBLE_WAR = ("calling skeletons clawing up out of the earth around it",)
_S_ARTIFACT_SKY = ("drawing a spiralling storm down out of the sky",)
#: Rime only where the place is cold: in a forest it was drawn as ice on everything.
_S_ARTIFACT_EV_COLD = ("coating everything near it in rime",)
_S_ARTIFACT_ACT_COLD = ("freezing the air around it into a glittering ribbon of rime",)
_S_MONUMENT_ACT = (
    "shining along every carved rune", "drawing a slow spiral of dust around its base",
    "lifting a ring of small stones into a slow orbit",
    "pulsing with slow surges of power",
)
_S_MONUMENT_WITNESS = (
    "standing over a lone pilgrim kneeling before it", "towering over a lone traveller who stares up at it",
    "flaring at the touch of a lone knight's gauntlet",
)
_S_SWORD_STONE = ("resisting a young squire straining to pull it free",)
_S_PORTAL = ("letting a hooded figure step through its shimmering opening",)
_S_IDOL_WAR = ("weeping blood as a terrified priest backs away from it",)
_S_MONUMENT_IDLE = ("sitting among withered offerings",)
_S_MONUMENT_IDLE_LIFE = ("standing silent in a ring of trampled grass",)
_S_ARTIFACT_EV_WAR = ("unleashing a burst of raw power", "blasting out a wave of warding light")
_S_ARTIFACT_ACT = (
    "pulsing brighter as a wary knight edges closer", "crackling with violet lightning that arcs toward a nervous apprentice",
    "spilling slow ribbons of light around a dozing guard",
)
_S_ARTIFACT_IDLE = ("lying wrapped in a moth-eaten cloth", "sitting among withered offerings",
                    "gathering dust on a forgotten shelf")
_S_ARTIFACT_EV2 = (
    "raising a halo of floating stones around itself", "pulling a thread of lightning down from above",
    "levitating in a storm of whirling sparks",
    "trembling as hairline cracks spread across it",
)
#: Flame needs air: a relic burst into cold fire at the bottom of a coral grotto.
_S_ARTIFACT_EV_FLAME = ("bursting into a halo of cold blue flame",)
_S_ARTIFACT_ACT2 = ("turning slowly on its pedestal toward the sound of footsteps",)
_S_ARTIFACT_EV_GROUND = ("half-sunk into the ground and still sinking",
                         "cracking the ground around it with pulses of force")
_S_ARTIFACT_IDLE_WALLS = ("embedded in a stone altar",)
_S_ARTIFACT_EV_SHORE = ("emerging from a pool of still water",)
#: The seabed lost its dust, candles and sparks to the air they need; these are
#: what a relic does there instead.
_S_ARTIFACT_EV_DEEP = (
    "scattering a shoal of silver fish with a burst of light",
    "cracking the seabed open beneath it in a rush of bubbles",
)
_S_ARTIFACT_EV_DEEP_WAR = (
    "turning a terrified merman to stone as he grasps it",
    "hurling a circling shark back in a blast of bubbles",
)
_S_ARTIFACT_ACT_DEEP = (
    "drawing a coral-crowned merman close with a soft pulse of light",
    "trailing a thin stream of silver bubbles", "pulsing with light that ripples through the water around it",
    "sending a slow ring of ripples through the water", "shedding a faint cloud of glittering silt",
)
_S_ARTIFACT_DORMANT_DEEP = (
    "half-buried in drifting silt", "crusted with pale barnacles", "draped in swaying strands of weed",
    "circled by a slow shoal of small silver fish", "resting on the seabed among pale anemones",
)
_S_ARTIFACT_DORMANT = ("resting under a thick layer of dust", "lying forgotten among old bones",
                       "wrapped in cobwebs")


# --- Round XXXIII: the new types' own acts ---
_S_BONEDRAKE_EV = (
    "rattling every bone as it shakes off a shroud of old dust",
    "scattering a flock of crows from inside its ribs",
    "pulling its scattered bones back together",
)
_S_BONEDRAKE_EV_GROUND = ("clawing its way up out of a collapsed burial mound",)
_S_BONEDRAKE_EV_WAR = (
    "breathing ghostly blue fire over a line of fleeing soldiers",
    "snapping a lance in its bare jaws",
    "scattering a line of shield-bearers with one sweep of its wing",
    "looming over a lone knight who raises a shield",
)
_S_BONEDRAKE_ACT = (
    "bowing its skull low before a robed necromancer",
    "carrying a skeletal rider between its shoulder blades",
    "dragging one broken wing behind it",
    "turning its bare skull toward a frightened torchbearer",
)
_S_BONEDRAKE_IDLE = ("coiled around the armour of its last challenger",)
_S_FOX_EV = (
    "leaping through a ring of floating foxfire",
    "pouncing on a whole roasted goose with both forepaws",
    "wreathing a kneeling monk in ghostly foxfire",
    "bounding away with a stolen scroll in its jaws",
)
_S_FOX_EV_WAR = (
    "swatting a hail of arrows aside with its tails",
)
_S_FOX_ACT = (
    "fanning out all nine tails", "licking a forepaw clean", "holding a luminous pearl in its jaws",
    "bowing its head to a small girl holding out a rice cake",
    "guiding the way with a floating ball of foxfire",
)
_S_FOX_CALM = ("curling its tails around a sleeping child",)
_S_FOX_IDLE = ("sitting upright with its tails wrapped around its paws",)
_S_CAULDRON_EV = (
    "boiling over in a spill of green foam",
    "belching up a cloud of violet smoke shaped like a skull",
    "erupting in a tall fountain of sparks",
    "bubbling over as a bare skull bobs up through the brew",
    "spilling over with a flood of hopping frogs",
    "cracking down one side as green brew gushes out",
)
_S_CAULDRON_ACT = (
    "being stirred by a hunched witch with a long wooden ladle",
    "being fed a handful of toadstools by three cackling crones",
    "showing a distant castle in its brew to a hooded king",
    "spilling thick green steam over its rim",
    "stirring itself with a floating wooden ladle",
    "drawing a ring of croaking frogs close around it",
    "being tasted from a long spoon by a nervous apprentice",
    "being filled from a wooden bucket by a small goblin",
)
_S_CAULDRON_IDLE = ("simmering beside a witch asleep in her chair",)
_S_CARPET_EV_SKY = (
    "banking hard with two shrieking riders aboard",
    "looping the loop as its rider clings on tight",
    "racing a flock of wild geese",
    "skimming low with a laughing prince aboard",
    "diving steeply with a whooping girl aboard",
    "bucking like a wild horse with a frightened wizard aboard",
)
_S_CARPET_EV_WAR = (
    "dodging a hail of arrows with a crouching archer aboard",
    "outracing a swooping dragon with a terrified rider aboard",
)
_S_CARPET_ACT_SKY = (
    "flying with a cross-legged sorcerer aboard",
    "ferrying an old couple taking tea",
    "carrying a scholar who is sketching the view below",
    "carrying a sleeping child home under a blanket",
    "ferrying a merchant perched on a heap of cushions",
    "rippling from end to end like a wave",
    "carrying a cat curled up at its centre",
    "dipping one corner to greet its waiting rider",
    "flying with a musician playing a lute aboard",
    "carrying a laughing young couple",
    "shaking a cloud of dust out of its weave",
)
_S_CARPET_IDLE = ("drifting on the breeze with nobody aboard",)
_S_CARPET_IDLE_GROUND = ("hovering an arm's length above the ground",)

# --- Round XXXII: the new types' own acts ---
_S_LAMIA_EV = (
    "rearing up to block the way",
    "uncoiling from the top of a toppled column",
    "snatching a purse from a startled merchant",
    "shedding a long papery skin",
)
_S_LAMIA_EV_WAR = (
    "crushing a struggling swordsman in their coils",
    "sweeping a guard off his feet with their tail",
    "lunging at a thief who stumbles backwards",
)
_S_LAMIA_ACT = (
    "beckoning a wary traveller closer",
    "combing out long dark hair with a bone comb",
    "cupping the chin of a spellbound soldier in one hand",
    "winding around a heap of gold coins",
    "pouring wine for a nervous traveller",
    "admiring their own face in a bronze mirror",
    "whispering into the ear of an entranced knight",
    "stroking a hooded cobra",
    "playing a small harp for a spellbound shepherd",
    "threading a string of pearls",
)
_S_LAMIA_IDLE = (
    "sunk low on a heap of their own coils",
    "dozing with their chin on folded arms",
)
_S_WEREWOLF_EV = (
    "tearing out of a ripped shirt mid-change",
    "throwing their head back in a howl",
    "snapping a heavy chain stretched between their wrists",
    "shaking a spray of water from their fur",
    "wrestling a huge grey wolf",
)
_S_WEREWOLF_EV_WAR = (
    "leaping at a watchman who drops his torch",
    "lifting a guardsman off his feet by the collar",
    "scattering a band of torch-bearing villagers",
    "biting through the shaft of a hunter's spear",
)
_S_WEREWOLF_EV_WALLS = (
    "clawing through a splintering wooden door",
)
_S_WEREWOLF_EV_GROUND = (
    "bounding forward on all fours",
)
_S_WEREWOLF_ACT = (
    "sniffing at a torn scrap of cloth",
    "staring in horror at their own clawed hands",
    "crouching over a slain deer",
    "dragging a broken shackle from one ankle",
    "licking a wounded paw",
    "gnawing on a huge bone",
    "tearing at a silver collar around their neck",
    "clutching a torn silver locket",
    "circling a wary hunter",
)
_S_WEREWOLF_ACT_LIFE = (
    "raking deep furrows into a tree trunk",
    "digging up a buried bundle of clothes",
)
_S_WEREWOLF_ACT_SHORE = (
    "drinking from the water on all fours",
)
_S_WEREWOLF_CALM = (
    "carrying a lost child home on their shoulders",
)
_S_WEREWOLF_IDLE = (
    "sitting hunched with their arms around their knees",
)
_S_LIZARD_EV = (
    "snapping a thick bone in their jaws",
    "leaping up with a furious hiss",
    "shaking off a rope thrown by a band of hunters",
)
_S_LIZARD_EV_WAR = (
    "throwing a wide rope net over a charging boar",
    "knocking a swordsman down with a sweep of the tail",
    "wrestling a huge snapping crocodile",
    "biting through the shaft of a soldier's spear",
    "pinning a struggling soldier down with one clawed foot",
    "roaring into the face of a frightened guard",
)
_S_LIZARD_EV_SHORE = (
    "hauling a giant catfish up the bank",
    "bursting out of the shallows in a sheet of spray",
)
_S_LIZARD_ACT = (
    "daubing war paint across their snout",
    "teaching a hatchling to hold a tiny spear",
    "flicking out a tongue to taste the air",
    "guarding a clutch of speckled eggs",
    "threading teeth onto a leather cord",
    "stretching a hide across a wooden frame",
    "beating a hide drum with both palms",
    "trading a string of fish with a wary merchant",
    "carrying a hatchling on one shoulder",
    "sharpening a bone spearhead on a flat stone",
    "wringing the water out of a fishing net",
    "prying open a giant clam with a knife",
    "facing down a growling hound with bared teeth",
)
_S_LIZARD_ACT_FIRE = (
    "roasting a whole fish over a campfire",
)
_S_LIZARD_ACT_SHORE = (
    "spearing a fish in the shallows",
)
_S_LIZARD_CALM = (
    "basking flat on a sun-warmed rock",
)
_S_LIZARD_IDLE = (
    "squatting with their tail curled around their feet",
)
_S_EAGLE_EV_SKY = ("carrying a whooping rider across the sky", "stooping on a fleeing mountain goat")
_S_EAGLE_ACT = ("feeding strips of meat to a fluffy chick",)
_S_TOAD_EV = (
    "snapping up a huge beetle with its tongue",
    "leaping clean over a startled goose",
    "snatching the hat off a startled goblin with its tongue",
)
_S_TOAD_ACT = (
    "puffing out its throat like a bellows",
    "wearing a lily pad like a hat",
    "carrying three small goblins on its back",
)
_S_QUEEN_EV = (
    "tearing a treaty in two before a shocked envoy",
    "rising in fury before a kneeling traitor",
    "slapping a scroll out of a herald's hands",
    "sweeping every dish off a banquet table",
    "snatching a sealed letter from a nervous messenger",
)
_S_QUEEN_EV_WAR = (
    "levelling a sword at a kneeling usurper",
    "knocking the dagger from an assassin's hand",
)
_S_QUEEN_ACT = (
    "sweeping past a row of bowing courtiers",
    "handing down a judgement with a raised hand",
    "placing a medal around a kneeling warrior's neck",
    "whispering behind a fan to a smirking advisor",
    "accepting a jewelled box from a bowing ambassador",
    "inspecting a line of armoured guards",
    "pushing carved soldiers across a war table beside two generals",
    "feeding a strip of meat to a falcon on their wrist",
    "leading a leopard on a golden chain",
    "pouring wine for a wounded knight",
    "dropping a gold ring into a beggar's cupped hands",
)
_S_QUEEN_CALM = (
    "placing a wreath of laurel on a young hero",
    "dancing with a blushing young squire",
    "accepting a daisy from a small child",
)
_S_QUEEN_IDLE = (
    "sitting bolt upright beside a yawning page boy",
    "waiting with both hands clasped at the waist",
)
_S_JESTER_EV = (
    "turning a cartwheel before a crowd of onlookers",
    "toppling off a pair of stilts",
    "diving through a hoop held by a laughing child",
    "snatching the wig off a startled nobleman",
    "leaping over the backs of three kneeling courtiers",
)
_S_JESTER_EV_FIRE = (
    "breathing a plume of fire before a gasping crowd",
)
_S_JESTER_ACT = (
    "juggling four painted balls",
    "balancing a tall stack of plates",
    "mimicking a scowling guard",
    "riding a pig backwards past laughing guards",
    "dancing a wooden puppet before two giggling children",
    "pulling a string of scarves from a startled merchant's ear",
    "walking on their hands past a row of clapping servants",
    "playing a tiny fiddle for a weeping baron",
    "bowing so low that their cap brushes the floor",
    "tossing apples to a scrambling crowd of children",
    "whispering a joke into a bishop's ear",
    "walking a tightrope above a gaping crowd",
    "banging a tambourine beside a dancing dog",
)
_S_JESTER_IDLE = (
    "slumped on a barrel with their chin in both hands",
)
_S_FISHER_EV_SHORE = (
    "hauling a bulging net out of the water",
    "wrestling a thrashing fish half their own size",
    "heaving a huge leaping fish out of the water with a long gaff",
    "dragging a giant catfish out of the water by its gills",
    "hauling a dripping sea chest up in a net",
)
_S_FISHER_EV = (
    "holding a huge silver fish aloft in triumph",
    "wrestling a writhing eel into a bucket",
    "fending off a huge snapping fish with an oar",
    "beating back a flock of thieving gulls with an oar",
)
_S_FISHER_ACT = (
    "mending a torn fishing net",
    "gutting a fish on an upturned crate",
    "baiting a row of iron hooks",
    "untangling a knotted fishing net",
    "hanging silver fish on a drying rack",
    "tossing a fish to a begging cat",
    "weighing a huge fish on a hanging scale",
    "selling a basket of silver fish to a haggling cook",
)
_S_FISHER_ACT_SHORE = (
    "casting a wide round net over the water",
    "lifting a wicker trap full of crabs out of the water",
    "reeling in an old boot on a fishing line",
)
_S_FISHER_IDLE_SHORE = (
    "sitting on an upturned crate with a fishing line in the water",
)
_S_FARMER_EV = (
    "wrestling a squealing pig",
    "heaving a giant prize pumpkin onto a cart",
    "leaping over a wooden fence ahead of a charging bull",
    "chasing a fox with a hen in its jaws",
    "hauling on the halter of a stubborn donkey",
    "toppling off a loaded hay cart",
)
_S_FARMER_EV_GROUND = (
    "pulling a bleating calf out of a muddy ditch",
)
_S_FARMER_ACT = (
    "herding a flock of honking geese",
    "pushing a wheelbarrow heaped with turnips",
    "milking a brown cow into a wooden bucket",
    "shearing a struggling sheep",
    "carrying a lamb across their shoulders",
    "feeding a crowd of clucking hens",
    "stacking hay onto a loaded cart",
    "carrying two full buckets on a wooden yoke",
    "haggling with a merchant over a basket of eggs",
    "leading a huge shaggy ox by a rope",
    "cracking open a walnut for a tame crow",
    "polishing a prize red apple on a sleeve",
    "carrying a squealing piglet under one arm",
)
_S_FARMER_ACT_LIFE = (
    "scattering seed from a canvas sling",
    "guiding a plough behind two oxen",
    "filling a basket with red apples",
)
_S_FARMER_IDLE = (
    "leaning on a fence post with a straw between their teeth",
)
_S_DJINN_EV = (
    "pouring out of an overturned brass lamp",
    "conjuring a heap of gold coins for a wide-eyed merchant",
    "bursting out of a brass lamp held by a terrified thief",
    "lifting a screaming merchant into the air on a column of smoke",
    "turning a greedy thief into a golden statue",
    "looming out of a cracked jar over a frightened potter",
)
_S_DJINN_EV_WAR = (
    "sweeping a band of raiders away in a spinning sandstorm",
    "catching a swung sword in one smoky fist",
)
_S_DJINN_EV_SKY = (
    "chasing a terrified sorcerer on a flying carpet",
    "whirling a flock of geese around itself in a spiral of smoke",
)
_S_DJINN_ACT_SKY = (
    "carrying a small domed palace through the clouds on one shoulder",
    "juggling three small storm clouds from hand to hand",
)
_S_DJINN_ACT = (
    "bowing low to a ragged young thief",
    "stirring a tiny sandstorm in the palm of one hand",
    "holding out a golden crown to a ragged beggar",
    "balancing a brass lamp on one fingertip",
    "pouring a stream of jewels from one hand to the other",
    "carrying a laughing princess on one open palm",
    "laughing over a trembling merchant",
    "playing chess with an old vizier",
    "holding a flying carpet steady for a nervous boy",
    "spinning a ring of gold coins in the air",
    "whispering into a sultan's ear",
    "holding up three fingers to a wide-eyed fisherman",
    "unrolling a bolt of shimmering silk before a young bride",
)
_S_DJINN_IDLE = (
    "floating with folded arms above a brass lamp",
)
_S_GUARDIAN_EV = (
    "unfurling its wings over a kneeling pilgrim",
    "barring the way with an outstretched hand",
    "breaking a prisoner's chains with a touch",
    "catching a falling climber in its arms",
    "stepping between two duelling knights",
    "staying a headsman's axe with one hand",
    "shielding a cowering family behind one spread wing",
    "lifting a wounded knight out of the rubble",
)
_S_GUARDIAN_EV_WAR = (
    "driving back a horned fiend with a wave of light",
    "breaking a demon's spear in both hands",
)
_S_GUARDIAN_EV_SKY = (
    "descending toward a crowd of upturned faces",
    "holding a rescued knight tightly in both arms",
    "parting a black storm cloud with both hands",
)
_S_GUARDIAN_ACT_SKY = (
    "carrying a frightened child down through the clouds",
    "holding up a battered wooden ship with both hands",
)
_S_GUARDIAN_ACT = (
    "weighing a small stone heart on golden scales",
    "helping a weary pilgrim stand",
    "cupping a small golden flame in both hands",
    "turning the pages of a great book of names",
    "spreading its arms wide",
    "blowing a long golden horn",
    "lowering its gaze to a kneeling knight",
    "pointing the way for a lost traveller",
    "stooping to hear a small child speak",
)
_S_GUARDIAN_CALM = (
    "laying a hand on a bowed head",
    "keeping watch over a sleeping knight",
    "carrying a sleeping child in its arms",
)
_S_GUARDIAN_IDLE = (
    "waiting with folded wings and a bowed head",
)
_S_BALLOON_EV = (
    "straining at its ropes above a cheering crowd", "spinning slowly in a fierce crosswind",
    "snapping its ropes and lurching into the air",
)
_S_BALLOON_ACT = ("carrying a mapmaker leaning out with a spyglass", "lifting off with a nervous goat in its basket")
_S_FERRY_EV_SHORE = (
    "tipping as a frightened horse rears on its deck",
    "bumping hard against the bank as its passengers stumble",
    "swinging sideways on the current as its ferryman strains at the pole",
    "taking on water as its passengers bail with buckets",
    "sinking low under a loaded hay cart",
    "sticking fast on a mudbank as its passengers push",
    "pulling away from a shouting man on the bank",
)
_S_FERRY_ACT_SHORE = (
    "carrying a farmer and his cow across the water",
    "waiting at the bank for a hurrying traveller",
    "carrying a knight and his horse across the water",
    "carrying a row of hooded pilgrims across the water",
    "landing a flock of bleating sheep on the bank",
    "being hauled across the water by two men on a rope",
    "taking a coin from a cloaked stranger at the bank",
    "being loaded with barrels by two porters",
    "carrying a wedding party with a fiddler across the water",
)
_S_SLED_EV = (
    "careening down a snowy slope",
    "overturning in a spray of snow",
    "skidding sideways across the ice",
    "bursting through a snowdrift",
    "leaping a crack in the ice",
    "racing neck and neck with a rival team",
    "plunging over the lip of a snowbank",
    "ploughing through deep snow in a spray of white",
)
_S_SLED_EV_WAR = (
    "charging past a snarling white bear",
)
_S_SLED_ACT = (
    "threading between tall snowdrifts",
    "carrying a driver bundled in furs",
    "being dug out of deep snow",
    "being loaded with furs and supplies",
    "pulling up beside a smoking campfire",
    "towing a smaller cargo sled behind it",
    "climbing a steep snowy slope",
    "being pushed uphill by its bundled driver",
    "carrying a wounded knight under a heap of furs",
)
_S_SLED_IDLE = (
    "resting in the snow with its driver asleep under furs",
)
_S_DOGSLED_EV = (
    "flying over the snow with its driver leaning into the turn",
    "being dragged sideways as its huskies chase a hare",
)
_S_DOGSLED_ACT = (
    "waiting as its huskies curl up in the snow",
    "stopping as its driver tosses meat to the huskies",
)
_S_SLEIGH_EV = (
    "dashing over the snow with its bells swinging",
    "lurching as one reindeer rears up",
)
_S_SLEIGH_ACT = (
    "standing ready as a driver feeds the reindeer",
    "carrying a laughing couple wrapped in furs",
)
#: A ship's deck: the place a sailor stands, not the ship itself.
_S_FOLK_EV_DECK = ("hauling on a rope as the deck heaves",)

#: The registry. ``(values, tier, tag, needs, stances, life)``: tag is ``c``
#: conflict, ``p`` peaceful, ``n`` neutral; life is ``d`` for what a dormant,
#: petrified or ruined thing can do, ``s`` for what a sleeping one can, and
#: empty for everything alive and awake.
_A = frozenset()
_AIR = frozenset({"air"})
_GROUND = frozenset({"ground"})
_SKY = frozenset({"sky"})
_SHORE = frozenset({"shoreline"})
_DEEP = frozenset({"submerged"})
_WALLS = frozenset({"structure"})
_LIFE = frozenset({"life"})
_COLD = frozenset({"cold"})
_DUST = frozenset({"dust"})
_DOCK = frozenset({"dock"})
_TOMB = frozenset({"tomb"})
_BARS = frozenset({"bars"})
_TOWER = frozenset({"tower"})
_DECK = frozenset({"deck"})
_FLY = frozenset({"flies"})
_SWIM = frozenset({"swims"})
_WALK = frozenset({"walks"})
_SLITHER = frozenset({"slithers"})
_SAIL = frozenset({"sails"})
_ROLL = frozenset({"rolls"})
_FLOAT = frozenset({"floats", "hovers", "flies"})

_OWN_ANIMATED_0 = (
    "standing sentinel beside a doorway",
)

_OWN_ANIMATED_1 = (
    "grinding its joints as it lurches into motion",
)

_OWN_ANIMATED_2 = (
    "turning its blank face toward a sound",
    "holding a rigid guard pose",
)

_OWN_ANIMATED_3 = (
    "shedding flakes of old paint and dust",
)

_OWN_ANIMATED_4 = (
    "stepping down from its plinth",
)

_OWN_GOLEM_0 = (
    "crushing a heap of stones in its fists",
    "pressing a cracked piece of its body back into place",
)

_OWN_GOLEM_1 = (
    "heaving a toppled statue upright",
)

_OWN_GOLEM_2 = (
    "trudging along a fixed patrol path",
)

_OWN_GOLEM_3 = (
    "kneeling motionless to await a command",
)

_OWN_GOLEM_4 = (
    "smashing through a wall in a burst of rubble",
)

_OWN_GIANT_0 = (
    "stepping over a town wall",
)

_OWN_GIANT_1 = (
    "wading through a river up to their knees",
)

_OWN_GIANT_2 = (
    "sitting on a hilltop to rest",
)

_OWN_GIANT_3 = (
    "bellowing a challenge across the valley",
)

_OWN_GIANT_4 = (
    "roasting an ox over a bonfire",
)

_OWN_GIANT_5 = (
    "pulling up a pine tree by the roots",
)

_OWN_TROLL_0 = (
    "gnawing on a knuckle bone",
    "squatting beneath a mossy stone arch",
)

_OWN_TROLL_1 = (
    "sniffing the air for the scent of prey",
)

_OWN_TROLL_2 = (
    "demanding a toll with an outstretched claw",
)

_OWN_TROLL_3 = (
    "regrowing a wound as it watches",
)

_OWN_TROLL_4 = (
    "wallowing in a muddy pool",
)

_OWN_OGRE_KIN_0 = (
    "stirring a bubbling cauldron of stew",
)

_OWN_OGRE_KIN_1 = (
    "scraping gristle from their teeth with a dagger",
)

_OWN_OGRE_KIN_2 = (
    "counting looted coins with thick fingers",
    "dragging a sack of plunder",
)

_OWN_OGRE_KIN_3 = (
    "belching after a huge meal",
)

_OWN_OGRE_KIN_4 = (
    "breaking up a cart for firewood",
)

_OWN_GOBLINOID_0 = (
    "setting a snare across a path",
    "sneaking along a ditch",
)

_OWN_GOBLINOID_1 = (
    "squabbling over a shiny trinket",
)

_OWN_GOBLINOID_2 = (
    "cackling over a stolen purse",
)

_OWN_GOBLINOID_3 = (
    "peering out from behind a rock",
)

_OWN_GOBLINOID_4 = (
    "daubing crude marks on a wall",
)

_OWN_GNOME_KIN_0 = (
    "tinkering with a tiny brass songbird",
    "tidying a cluttered workbench",
    "tending a row of tiny lanterns",
)

_OWN_GNOME_KIN_1 = (
    "sharing a pipe and a tall tale",
)

_OWN_GNOME_KIN_2 = (
    "hiding under a broad leaf",
)

_OWN_GNOME_KIN_3 = (
    "mending a pair of boots beside the fire",
)

_OWN_ELF_0 = (
    "slipping silently between tree trunks",
)

_OWN_ELF_1 = (
    "listening to the wind with closed eyes",
)

_OWN_ELF_2 = (
    "singing an old lament",
)

_OWN_ELF_3 = (
    "balancing on a high branch",
)

_OWN_ELF_4 = (
    "tracing an ancient rune with a fingertip",
)

_OWN_DWARF_0 = (
    "tapping a rock wall to judge the seam",
)

_OWN_DWARF_1 = (
    "toasting with a foaming tankard",
)

_OWN_HALFLING_0 = (
    "puffing smoke rings from a long pipe",
)

_OWN_HALFLING_1 = (
    "picking a lock with a bent pin",
)

_OWN_HALFLING_2 = (
    "darting between the legs of a crowd",
)

_OWN_HALFLING_3 = (
    "unpacking a picnic from a basket",
)

_OWN_HALFLING_4 = (
    "hiding behind a barrel",
)

_OWN_ORC_0 = (
    "roaring a war cry with their tusks bared",
)

_OWN_ORC_1 = (
    "daubing war stripes across their face",
)

_OWN_ORC_2 = (
    "kicking over a cooking pot",
)

_OWN_ORC_3 = (
    "sharpening their tusks on a whetstone",
)

_OWN_ORC_4 = (
    "dragging a captured banner through the mud",
)

_OWN_CHIMERIC_BEAST_0 = (
    "lashing its tail and snarling",
)

_OWN_CHIMERIC_BEAST_1 = (
    "guarding a heap of gnawed bones",
)

_OWN_CHIMERIC_BEAST_2 = (
    "licking a wound on its flank",
)

_OWN_HOOFED_BEAST_0 = (
    "rearing up with its forelegs flailing",
)

_OWN_HOOFED_BEAST_1 = (
    "lowering its muzzle to the water",
)

_OWN_HOOFED_BEAST_2 = (
    "pawing the ground and snorting",
)

_OWN_HOOFED_FOLK_0 = (
    "squaring up and shouting a challenge",
)

_OWN_HOOFED_FOLK_1 = (
    "drinking deeply from a wineskin",
)

_OWN_HOOFED_FOLK_2 = (
    "raising an arm and calling out a warning",
)

_OWN_RESTLESS_SPIRIT_0 = (
    "drifting through a closed door",
)

_OWN_RESTLESS_SPIRIT_1 = (
    "repeating the moment of its death",
)

_OWN_SEA_BEAST_0 = (
    "surfacing beside a fishing boat",
)

_OWN_SEA_FOLK_0 = (
    "combing their wet hair on a rock",
)

_OWN_SEA_FOLK_1 = (
    "singing to a passing ship",
)

_OWN_SEA_FOLK_2 = (
    "diving beneath the waves",
)

_OWN_SERPENT_FOLK_0 = (
    "coiling around a temple pillar",
)

_OWN_SERPENT_FOLK_1 = (
    "hissing a warning with their tongue flickering",
)

_OWN_SERPENT_FOLK_2 = (
    "tasting the air with a forked tongue",
)

_OWN_TREE_FOLK_0 = (
    "stepping out of a tree trunk",
    "shielding a fawn behind a curtain of branches",
)

_OWN_TREE_FOLK_1 = (
    "coaxing a sapling to grow taller",
    "weaving leaves into a crown",
)

_OWN_TREE_FOLK_2 = (
    "sinking rootlike toes into the earth",
)

_OWN_WINGED_BEAST_0 = (
    "ruffling its feathers into place",
)

_OWN_WINGED_FEY_0 = (
    "stealing a ring from a sleeping traveller",
)

_OWN_WINGED_FEY_1 = (
    "tying knots in a horse's mane",
)

_OWN_WINGED_FEY_2 = (
    "darting around a candle flame",
)

_OWN_WINGED_FOLK_0 = (
    "shrieking with both wings flung wide",
)

_OWN_WINGED_FOLK_1 = (
    "snatching up a glittering necklace",
)

_OWN_WINGED_FOLK_2 = (
    "perching hunched with folded wings",
)

_OWN_WINGED_FOLK_3 = (
    "tearing at a carcass with their talons",
)

_OWN_WINGED_FOLK_4 = (
    "circling over a shipwreck",
)

_OWN_ELEMENTAL_0 = (
    "rising from its element in a tall column",
    "shrinking to a knee-high wisp of itself",
    "answering a summoner's call",
)

_OWN_FIRE_ELEMENTAL_0 = (
    "setting a dry hedge ablaze",
)

_OWN_FIRE_ELEMENTAL_1 = (
    "scorching a wooden cart until it blackens",
    "dancing over a bed of coals",
)

_OWN_WATER_ELEMENTAL_0 = (
    "rising out of a puddle in a towering column",
)

_OWN_WATER_ELEMENTAL_1 = (
    "washing over a flight of steps",
    "drawing a puddle up into its body",
)

_OWN_AIR_ELEMENTAL_0 = (
    "tearing the thatch from a roof",
)

_OWN_AIR_ELEMENTAL_1 = (
    "spinning the weathervane on top of a barn",
    "lifting a cloak from a washing line",
)

_OWN_STORM_ELEMENTAL_0 = (
    "hurling a bolt of lightning at a tower",
)

_OWN_STORM_ELEMENTAL_1 = (
    "rumbling with distant thunder",
)

_OWN_STORM_ELEMENTAL_2 = (
    "drenching a field in a sudden downpour",
)

_OWN_ICE_ELEMENTAL_0 = (
    "freezing a terrified knight solid with one touch",
)

_OWN_ICE_ELEMENTAL_1 = (
    "coating a toppled statue in thick rime",
)

_OWN_ICE_ELEMENTAL_2 = (
    "crackling as its body shifts",
)

_OWN_EARTH_ELEMENTAL_0 = (
    "heaving up a ridge of rock",
)

_OWN_EARTH_ELEMENTAL_1 = (
    "sinking slowly into the ground",
)

_OWN_EARTH_ELEMENTAL_2 = (
    "shaking loose a small landslide",
)

_OWN_MAGMA_ELEMENTAL_0 = (
    "spitting gobs of slag",
)

_OWN_MAGMA_ELEMENTAL_1 = (
    "boiling a puddle away in a cloud of steam",
    "searing a black handprint onto a shield",
)

_OWN_WILL_O_WISP_0 = (
    "bobbing ahead along a marsh path",
)

_OWN_WILL_O_WISP_1 = (
    "winking out and reappearing further off",
)

_OWN_SYLPH_0 = (
    "riding a gust over a cliff edge",
    "tugging playfully at a traveller's cloak",
)

_OWN_UNDINE_0 = (
    "rising from a fountain basin",
)

_OWN_UNDINE_1 = (
    "pouring itself over a mill wheel",
)

_OWN_FOREST_SPIRIT_0 = (
    "awakening a ring of mushrooms",
)

_OWN_FOREST_SPIRIT_1 = (
    "leading a stag through the undergrowth",
)
#: Something each of these visibly runs from, for a locked "fleeing from".
_S_DRAGON_RETREAT = ("shrinking back from a knight holding up a blazing torch",)
_S_GIANT_RETREAT = ("flailing away from a swarm of angry bees",)
_S_UNDEAD_RETREAT = ("shrinking back from a priest holding up a blazing lantern",)
_S_CONSTRUCT_RETREAT = ("staggering back from a knight swinging a heavy hammer",)
_S_DRAGON_RETREAT_SKY = ("wheeling away from a burst of wild magic",)
_S_GIANT_RETREAT_CAVE = ("staggering back from a dwarf swinging a burning torch",)
_S_RETREAT_DEEP = ("backing away into a cloud of stirred-up silt",)
_S_GUARDIAN_RETREAT = ("reeling back from a horned demon's burning whip",)
_S_DJINN_RETREAT = (
    "pouring back into a brass lamp in a rush of smoke", "recoiling from a sorcerer holding up a brass lamp",
)
_S_FALCON_RETREAT = ("flapping away from a cook swinging a broom",)
_S_WEREWOLF_RETREAT = ("cringing away from a hunter's silver dagger",)
_S_FOLK_RETREAT = ("running in fear with a look over one shoulder",)
# Acts for the types whose bodies the shared pools do not fit.
_S_MUSHROOM_EV = ("puffing out a cloud of pale spores at a startled fox",)
_S_MUSHROOM_ACT = (
    "sheltering a wet hedgehog under one broad cap", "leaving a trail of tiny mushrooms with every step",
)
_S_BOG_EV_SHORE = ("riding a leaping bullfrog across a row of lily pads",)
_S_BOG_ACT_SHORE = ("steering a floating leaf with a long reed", "skimming low over the dark water")
_S_CAGE_EV_WAR = (
    "cramming a struggling knight into its barred ribcage", "swatting a line of spearmen aside with one bony arm",
    "swinging a captured soldier by one leg",
)
_S_CAGE_EV_WALLS = ("tearing a gate out of a stone wall",)
_S_CAGE_EV = (
    "hauling itself upright out of a field of scattered bones", "crushing a wagon beneath one skeletal foot",
    "reaching down toward a screaming squire", "striding over a crowd of fleeing villagers",
)
_S_CAGE_ACT = (
    "carrying three howling prisoners inside its barred ribcage", "rattling the bars of its own ribcage",
    "picking through a heap of old armour", "dragging an iron cage full of prisoners on a chain",
    "adding a fresh skull to the heap across its shoulders", "stepping over a line of overturned carts",
)
_S_CAGE_ACT_WALLS = ("stooping to peer through a broken doorway",)
_S_CAGE_IDLE_SKY = ("standing motionless under a circling flock of crows",)
_S_GLASS_EV = ("shattering one arm against a knight's shield",)
_S_GLASS_ACT = (
    "kneeling to let a small child touch its glass hand", "casting coloured light across a kneeling monk",
    "raising one see-through hand to stop a charging horseman",
)
_S_WICKER_EV = (
    "catching fire along one woven arm", "scattering a flock of crows with one sweep of its arm",
    "tearing loose from a ring of stakes and ropes", "stepping over a barn with straw raining off it",
    "chasing a band of thieves out of a wheat field", "lifting a cheering farmer onto its shoulder",
)
_S_WICKER_ACT = (
    "carrying a sheaf of wheat taller than a man", "being decked with ribbons by laughing children",
    "shedding loose straw with every step", "bending low under a row of perched crows",
    "leading a line of dancing villagers", "bowing to a crowd of farmers",
    "being stuffed with fresh straw by two farmers",
)
_S_PORCELAIN_EV = (
    "catching a thief by the wrist in one smooth hand", "catching a flying arrow in one smooth hand",
)
_S_PORCELAIN_ACT = (
    "snapping a painted fan open before a bowing courtier", "pouring tea for a startled duchess",
    "bowing stiffly to an old king",
)
_S_RAVEN_EV = (
    "slashing the air with razor-edged feathers", "beating its wings in a storm of loose feathers",
    "opening its beak in a harsh scream",
)
_S_RAVEN_EV_FLOOR = (
    "shedding splinters of volcanic glass at a charging knight", "snatching a gold crown from a startled king",
)
_S_RAVEN_EV_FLY = ("wheeling sharply on one wingtip",)
_S_RAVEN_EV_AIR = (
    "diving through a rain of arrows with its wings folded", "scattering a flock of white doves",
    "striking a hunting hawk out of the air", "plunging with its talons stretched forward",
)
_S_RAVEN_ACT = (
    "cawing a hoarse warning", "carrying a gold locket in its beak",
    "clutching a sealed letter in its talons",
)
_S_RAVEN_ACT_FLOOR = (
    "dropping a silver ring at a kneeling witch's feet", "picking over a pile of old bones",
    "letting a hooded witch stroke its glassy feathers", "sharpening its long beak on a stone",
)
_S_RAVEN_ACT_AIR = (
    "circling over a band of weary soldiers", "gliding with its glassy wings spread wide",
    "wheeling in slow lazy circles",
)
_S_HOUND_EV_COLD = ("racing a pack of white wolves through deep snow",)
_S_HOUND_ACT_COLD = ("howling with frost streaming from its jaws",)
_S_ANGLER_EV_DEEP = ("snapping its jaws shut on a giant squid", "lunging out of the dark at a fleeing merman")
_S_ANGLER_ACT_DEEP = (
    "dangling its luminous lure before a school of silver fish", "coiling around a sunken galleon",
)
_S_DRAGON_EV_WALLS_IDEAS = ("clinging to the side of a castle tower",)
_S_DRAGON_ACT_WALLS_IDEAS = ("curling tightly around a castle tower",)
_S_DRAGON_ACT_SHORE_IDEAS = ("dragging a shattered longship across the shallows",)
_S_CONSTRUCT_EV_WALLS_IDEAS = ("heaving a fallen stone column upright",)
_S_CONSTRUCT_EV_GROUND_IDEAS = ("splitting a boulder in two with one fist",)
_S_ARTIFACT_EV_STONE_IDEAS = ("splitting the stone floor around it with luminous cracks",)
_S_ARTIFACT_EV_WATER_IDEAS = ("freezing the water around it in jagged spreading rings",)
_S_TORTOISE_EV = (
    "rising out of a hollow with earth cascading off its shell",
    "shaking boulders loose from the ridges of its shell", "stamping down one huge foot in a burst of dust",
    "opening its broad beak in a booming bellow", "pulling its head in as arrows clatter off its shell",
    "crushing a wooden fence flat under one foot", "snapping at a knight who climbs its shell on a rope",
    "tipping a line of scrambling climbers off its shell",
)
_S_TORTOISE_ACT = (
    "plodding forward with a tiny grove swaying on its back",
    "craning its long neck down to a curious child", "carrying a cluster of tiny houses on its shell",
    "lowering its head to let a small child climb on", "turning one broad shoulder into the wind",
    "letting a flock of white birds settle along its shell", "bearing a robed pilgrim on top of its shell",
    "scraping its shell against a tall boulder", "turning its wrinkled head to look back",
    "being hung with garlands by a crowd of villagers",
)
_S_TORTOISE_IDLE = ("resting like a moss-grown hill with its legs drawn in",)
_S_CLOCK_OWL_EV_SKY = (
    "swooping down on whirring brass wings toward a fleeing mouse",
    "launching off a stone ledge with its wing plates fanning open",
)
_S_CLOCK_OWL_ACT = (
    "turning its head almost all the way around", "ruffling its brass wing plates",
    "pecking at the sleeve of a meddling apprentice", "stretching one jointed talon forward",
    "dropping a silver key into an old scholar's palm", "spreading both jointed wings wide",
    "winking one shuttered crystal eye at a startled apprentice",
)
_S_CLOCK_OWL_ACT_HOVER = ("hovering on beating brass wings",)
_S_CLOCK_OWL_IDLE = ("perched stiffly with its wings folded",)
_BUCKETS = (
    (_S_MUSHROOM_EV, "event", "n", _LIFE, _A, ""),
    (_S_MUSHROOM_ACT, "activity", "n", _LIFE, _A, ""),
    (_S_BOG_EV_SHORE, "event", "n", _SHORE, _A, ""),
    (_S_BOG_ACT_SHORE, "activity", "n", _SHORE, _A, ""),
    (_S_CAGE_EV_WAR, "event", "c", _GROUND, _A, ""),
    (_S_CAGE_EV_WALLS, "event", "n", _WALLS, _A, ""),
    (_S_CAGE_EV, "event", "n", _GROUND, _A, ""),
    (_S_CAGE_ACT, "activity", "n", _GROUND, _A, ""),
    (_S_CAGE_ACT_WALLS, "activity", "n", _WALLS, _A, ""),
    (_S_CAGE_IDLE_SKY, "idle", "n", _SKY, _A, "d"),
    (_S_GLASS_EV, "event", "c", _A, _A, ""),
    (_S_GLASS_ACT, "activity", "n", frozenset({"floor"}), _A, ""),
    (_S_WICKER_EV, "event", "n", _GROUND, _A, ""),
    (_S_WICKER_ACT, "activity", "n", _GROUND, _A, ""),
    (_S_PORCELAIN_EV, "event", "n", frozenset({"floor"}), _A, ""),
    (_S_PORCELAIN_ACT, "activity", "n", frozenset({"floor"}), _A, ""),
    (_S_RAVEN_EV, "event", "n", _A, _A, ""),
    (_S_RAVEN_EV_AIR, "event", "n", _AIR, _FLY, ""),
    (_S_RAVEN_EV_FLOOR, "event", "n", frozenset({"floor"}), _A, ""),
    (_S_RAVEN_EV_FLY, "event", "n", _A, _FLY, ""),
    (_S_RAVEN_ACT, "activity", "n", _A, _A, ""),
    (_S_RAVEN_ACT_FLOOR, "activity", "n", frozenset({"floor"}), _A, ""),
    (_S_RAVEN_ACT_AIR, "activity", "n", _AIR, _FLY, ""),
    (_S_HOUND_EV_COLD, "event", "n", _COLD, _A, ""),
    (_S_HOUND_ACT_COLD, "activity", "n", _COLD, _A, ""),
    (_S_ANGLER_EV_DEEP, "event", "n", _DEEP, _A, ""),
    (_S_ANGLER_ACT_DEEP, "activity", "n", _DEEP, _A, ""),
    (_S_DRAGON_EV_WALLS_IDEAS, "event", "n", _WALLS | _TOWER, _A, ""),
    (_S_DRAGON_ACT_WALLS_IDEAS, "activity", "n", _WALLS | _TOWER, _A, ""),
    (_S_DRAGON_ACT_SHORE_IDEAS, "activity", "n", _SHORE | frozenset({"navigable"}), _A, ""),
    (_S_CONSTRUCT_EV_WALLS_IDEAS, "event", "n", _WALLS | frozenset({"floor"}), _A, ""),
    (_S_CONSTRUCT_EV_GROUND_IDEAS, "event", "n", _GROUND, _A, ""),
    (_S_ARTIFACT_EV_STONE_IDEAS, "event", "n", _WALLS | frozenset({"floor"}), _A, ""),
    (_S_ARTIFACT_EV_WATER_IDEAS, "event", "n", _SHORE | _AIR, _A, ""),
    (_S_TORTOISE_EV, "event", "n", _GROUND, _WALK, ""),
    (_S_TORTOISE_ACT, "activity", "n", _GROUND, _WALK, ""),
    (_S_TORTOISE_IDLE, "idle", "n", _GROUND, _A, "d"),
    (_S_CLOCK_OWL_EV_SKY, "event", "n", _SKY, _FLY, ""),
    (_S_CLOCK_OWL_ACT, "activity", "n", _A, _A, ""),
    (_S_CLOCK_OWL_ACT_HOVER, "activity", "n", _A, frozenset({"hovers"}), ""),
    (_S_CLOCK_OWL_IDLE, "idle", "n", _A, _A, "d"),
    (_S_DRAGON_RETREAT, "event", "n", frozenset({"air", "floor"}), _A, ""),
    (_S_GIANT_RETREAT, "event", "n", frozenset({"sky", "floor"}), _A, ""),
    (_S_UNDEAD_RETREAT, "event", "n", frozenset({"air", "floor"}), _A, ""),
    (_S_CONSTRUCT_RETREAT, "event", "c", frozenset({"air", "floor"}), _A, ""),
    (_S_DRAGON_RETREAT_SKY, "event", "n", frozenset({"vast"}), frozenset({"flies"}), ""),
    (_S_GIANT_RETREAT_CAVE, "event", "n", frozenset({"air", "floor"}), _A, ""),
    (_S_RETREAT_DEEP, "event", "n", frozenset({"submerged"}), _A, ""),
    (_S_GUARDIAN_RETREAT, "event", "c", _AIR, _A, ""),
    (_S_DJINN_RETREAT, "event", "n", _AIR, _A, ""),
    (_S_FALCON_RETREAT, "event", "n", frozenset({"air", "floor"}), _A, ""),
    (_S_WEREWOLF_RETREAT, "event", "c", frozenset({"air", "floor"}), _A, ""),
    (_S_FOLK_RETREAT, "event", "n", frozenset({"air", "floor"}), _A, ""),
    (_S_BONEDRAKE_EV, "event", "n", _A, _A, ""),
    (_S_BONEDRAKE_EV_GROUND, "event", "n", _GROUND, _A, ""),
    (_S_BONEDRAKE_EV_WAR, "event", "c", _AIR, _A, ""),
    (_S_BONEDRAKE_ACT, "activity", "n", _A, _A, ""),
    (_S_BONEDRAKE_IDLE, "idle", "n", _A, _A, ""),
    (_S_FOX_EV, "event", "n", _A, _A, ""),
    (_S_FOX_EV_WAR, "event", "c", _A, _A, ""),
    (_S_FOX_ACT, "activity", "n", _A, _A, ""),
    (_S_FOX_CALM, "activity", "p", _A, _A, ""),
    (_S_FOX_IDLE, "idle", "n", _A, _A, ""),
    (_S_CAULDRON_EV, "event", "n", _AIR, _A, ""),
    (_S_CAULDRON_ACT, "activity", "n", _AIR, _A, ""),
    (_S_CAULDRON_IDLE, "idle", "n", _AIR, _A, ""),
    (_S_CARPET_EV_SKY, "event", "n", _SKY, _FLY, ""),
    (_S_CARPET_EV_WAR, "event", "c", _SKY, _FLY, ""),
    (_S_CARPET_ACT_SKY, "activity", "n", _SKY, _FLY, ""),
    (_S_CARPET_IDLE, "idle", "n", _SKY, _A, ""),
    (_S_CARPET_IDLE_GROUND, "idle", "n", _SKY | _GROUND, frozenset({"hovers"}), ""),
    (_S_DRAGON_EV_WAR, "event", "c", _A, _A, ""),
    (_S_DRAGON_EV_BREATH, "event", "c", _AIR, _A, ""),
    (_S_DRAGON_EV_AIR, "event", "c", _AIR, _A, ""),
    (_S_DRAGON_EV_COLD, "event", "c", _AIR | _COLD, _A, ""),
    (_S_DRAGON_EV, "event", "n", _A, _A, ""),
    (_S_DRAGON_ACT, "activity", "n", _A, _A, ""),
    (_S_DRAGON_IDLE, "idle", "n", _A, _A, ""),
    (_S_DRAGON_CALM, "activity", "p", _A, _A, ""),
    (_S_DRAGON_NEST, "activity", "p", _LIFE, _A, ""),
    (_S_WINGED_EV, "event", "n", _AIR, _A, ""),
    (_S_WINGED_EV_SKY, "event", "n", _SKY, _FLY, ""),
    (_S_WINGED_EV_SKY_WAR, "event", "c", _SKY, _FLY, ""),
    (_S_WINGED_ACT_SKY, "activity", "n", _SKY, _FLY, ""),
    (_S_WINGED_EV_LAND, "event", "n", _GROUND | _SKY, _FLY, ""),
    (_S_WINGED_EV_LAND_WAR, "event", "c", _GROUND | _SKY, _FLY, ""),
    (_S_WINGED_ACT, "activity", "n", _A, _A, ""),
    (_S_WINGED_IDLE_CRAG, "idle", "n", _GROUND, _A, ""),
    (_S_WINGED_EV_WALLS, "event", "c", _WALLS | _SKY, _A, ""),
    (_S_WYRM_EV_GROUND, "event", "n", _GROUND, _SLITHER, ""),
    (_S_WYRM_EV_GROUND_WAR, "event", "c", _GROUND, _SLITHER, ""),
    (_S_WYRM_ACT_GROUND, "activity", "n", _GROUND, _SLITHER, ""),
    (_S_WYRM_ACT_WALLS, "activity", "n", _WALLS, _SLITHER, ""),
    (_S_SEA_EV_SHORE, "event", "n", _SHORE, _SWIM, ""),
    (_S_SEA_EV_SHORE_WAR, "event", "c", _SHORE, _SWIM, ""),
    (_S_SEA_ACT_SHORE, "activity", "n", _SHORE, _SWIM, ""),
    (_S_SEA_ACT_DEEP, "activity", "n", _DEEP, _SWIM, ""),
    (_S_SEA_EV_DEEP, "event", "n", _DEEP, _SWIM, ""),
    # An activity, not idle: at idle weight a sea serpent on the seabed was
    # the rarest draw in the pack and the reach gate missed it.
    (_S_SEA_IDLE_DEEP, "activity", "n", _DEEP, _A, ""),
    (_S_HYDRA_EV_WAR, "event", "c", _A, _A, ""),
    (_S_HYDRA_ACT, "activity", "n", _A, _A, ""),
    (_S_HYDRA_ACT_SHORE, "activity", "n", _SHORE, _WALK, ""),
    (_S_HYDRA_EV_SHORE, "event", "n", _SHORE, _A, ""),
    (_S_STONE_DORMANT, "idle", "n", _A, _A, "d"),
    (_S_STONE_DORMANT_LIFE, "idle", "n", _LIFE, _A, "d"),
    (_S_STONE_DORMANT_DEEP, "idle", "n", _DEEP, _A, "d"),
    (_S_SLEEP, "idle", "n", _A, _A, "s"),
    (_S_SLEEP_DRAGON, "idle", "n", _A, _A, "s"),
    (_S_SLEEP_LIFE, "idle", "n", _LIFE, _A, "s"),
    (_S_BEAST_EV_WAR, "event", "c", _A, _A, ""),
    (_S_BEAST_EV_WAR_LIFE, "event", "c", _LIFE, _A, ""),
    (_S_BEAST_EV_AIR_WAR, "event", "c", _AIR, _A, ""),
    (_S_BEAST_EV, "event", "n", _A, _A, ""),
    (_S_BEAST_EV_AIR, "event", "n", _AIR, _A, ""),
    (_S_BEAST_ACT, "activity", "n", _A, _A, ""),
    (_S_BEAST_IDLE, "idle", "n", _A, _A, ""),
    (_S_SCORPION_EV_WAR, "event", "c", _A, _A, ""),
    (_S_SCORPION_EV, "event", "n", _A, _A, ""),
    (_S_SCORPION_ACT, "activity", "n", _A, _A, ""),
    (_S_SCORPION_ACT_DUST, "activity", "n", frozenset({"dust"}), _A, ""),
    (_S_SCORPION_IDLE, "idle", "n", _A, _A, ""),
    (_S_SCORPION_SLEEP, "idle", "n", _A, _A, "s"),
    (_S_BEAST_CALM_LIFE, "activity", "p", _LIFE, _A, ""),
    (_S_BEAST_CALM_SHORE, "activity", "p", _SHORE, _A, ""),
    (_S_HOOF_EV_GROUND, "event", "n", _GROUND, _WALK, ""),
    (_S_HOOF_EV, "event", "n", _AIR, _A, ""),
    (_S_HOOF_ACT_GROUND, "activity", "n", _GROUND, _A, ""),
    (_S_WINGBEAST_EV_SKY, "event", "n", _SKY, _FLY, ""),
    (_S_WINGBEAST_EV_SKY_WAR, "event", "c", _SKY, _FLY, ""),
    (_S_WINGBEAST_ACT_SKY, "activity", "n", _SKY, _FLY, ""),
    (_S_WINGBEAST_EV_LAND, "event", "n", _GROUND | _SKY, _FLY, ""),
    (_S_WINGBEAST_IDLE, "idle", "n", _A, _A, ""),
    (_S_CHIMERA_ACT, "activity", "n", _A, _A, ""),
    (_S_CHIMERA_EV_SKY, "event", "n", _SKY, _FLY, ""),
    (_S_CHIMERA_ACT_SKY, "activity", "n", _SKY, _FLY, ""),
    (_S_CHIMERA_EV_WAR, "event", "c", _A, _A, ""),
    (_S_GREAT_ACT_GROUND, "activity", "n", _GROUND, _A, ""),
    (_S_GREAT_EV_LIFE, "event", "n", _LIFE, _A, ""),
    (_S_GREAT_ACT, "activity", "n", _A, _A, ""),
    (_S_SEABEAST_EV_DEEP, "event", "n", _DEEP, _SWIM, ""),
    (_S_SEABEAST_ACT_DEEP, "activity", "n", _DEEP, _SWIM, ""),
    (_S_SEABEAST_EV_SHORE, "event", "n", _SHORE, _SWIM, ""),
    (_S_SEABEAST_EV_SHORE_WAR, "event", "c", _SHORE, _SWIM, ""),
    (_S_GIANT_EV_WAR, "event", "c", _A, _A, ""),
    (_S_GIANT_EV_AIR_WAR, "event", "c", _AIR, _A, ""),
    (_S_GIANT_EV, "event", "n", _A, _A, ""),
    (_S_GIANT_ACT, "activity", "n", _A, _A, ""),
    (_S_GIANT_IDLE, "idle", "n", _A, _A, ""),
    (_S_GIANT_EV_LIFE, "event", "n", _LIFE, _A, ""),
    (_S_GIANT_ACT_SHORE, "activity", "n", _SHORE, _WALK, ""),
    (_S_GIANT_ACT_WALLS, "activity", "n", _WALLS, _A, ""),
    (_S_GIANT_ACT_COLD, "activity", "n", _COLD, _A, ""),
    (_S_SMALL_EV_WAR, "event", "c", _A, _A, ""),
    (_S_SMALL_EV, "event", "n", _A, _A, ""),
    (_S_SMALL_ACT, "activity", "n", _A, _A, ""),
    (_S_SMALL_IDLE, "idle", "n", _A, _A, ""),
    (_S_SMALL_EV2, "event", "n", _A, _A, ""),
    (_S_SMALL_ACT2, "activity", "n", _A, _A, ""),
    (_S_SMALL_ACT_LIFE, "activity", "n", _LIFE, _A, ""),
    (_S_SMALL_ACT_WALLS, "activity", "n", _WALLS, _A, ""),
    (_S_FEY_ACT_AIR, "activity", "n", _AIR, _FLOAT, ""),
    (_S_FEY_EV_AIR, "event", "n", _AIR, _FLOAT, ""),
    (_S_FEY_CALM, "activity", "p", _A, _A, ""),
    (_S_HYBRID_EV_WAR, "event", "c", _A, _A, ""),
    (_S_HYBRID_EV_WAR_AIR, "event", "c", _AIR, _A, ""),
    (_S_HYBRID_EV, "event", "n", _A, _A, ""),
    (_S_HYBRID_ACT, "activity", "n", _A, _A, ""),
    (_S_HYBRID_CALM, "activity", "p", _A, _A, ""),
    (_S_FAUN_CALM, "activity", "p", _A, _A, ""),
    (_S_HYBRID_IDLE, "idle", "n", _A, _A, ""),
    (_S_HYBRID_EV2, "event", "n", _AIR, _A, ""),
    (_S_HYBRID_EV2_WAR, "event", "c", _A, _A, ""),
    (_S_HYBRID_ACT2, "activity", "p", _A, _A, ""),
    (_S_GORGON_EV_WAR, "event", "c", _A, _A, ""),
    (_S_MINOTAUR_EV_WAR, "event", "c", _A, _A, ""),
    (_S_NAGA_EV, "event", "n", _A, _A, ""),
    (_S_CENTAUR_EV_GROUND, "event", "n", _GROUND | _LIFE, _WALK, ""),
    (_S_SEAFOLK_EV_SHORE, "event", "n", _SHORE, _SWIM, ""),
    (_S_SEAFOLK_ACT_DEEP, "activity", "n", _DEEP, _SWIM, ""),
    (_S_HARPY_EV_SKY_WAR, "event", "c", _SKY, _FLY, ""),
    (_S_SELKIE_ACT_SHORE, "activity", "n", _SHORE, _A, ""),
    (_S_DRYAD_EV_LIFE, "event", "n", _LIFE, _A, ""),
    (_S_FOLK_EV_WAR, "event", "c", _A, _A, ""),
    (_S_FOLK_EV_FIRE, "event", "c", _AIR, _A, ""),
    (_S_FOLK_EV, "event", "n", _A, _A, ""),
    (_S_FOLK_ACT, "activity", "n", _A, _A, ""),
    (_S_FOLK_CALM, "activity", "p", _A, _A, ""),
    (_S_FOLK_IDLE, "idle", "n", _A, _A, ""),
    (_S_FOLK_EV_FIRE_CAMP, "event", "n", _GROUND | _AIR, _A, ""),
    (_S_FOLK_ACT_GROUND, "activity", "n", _GROUND, _A, ""),
    (_S_FOLK_ACT_WALLS, "activity", "n", _WALLS, _A, ""),
    (_S_FOLK_IDLE_LIFE, "idle", "n", _LIFE, _A, ""),
    (_S_FOLK_ACT_COLD, "activity", "n", _GROUND | _COLD, _A, ""),
    (_S_FOLK_ACT_DUST, "activity", "n", _GROUND | _DUST, _A, ""),
    (_S_BEAST_ACT_COLD, "activity", "n", _GROUND | _COLD, _WALK, ""),
    (_S_BEAST_ACT_DUST, "activity", "n", _GROUND | _DUST, _A, ""),
    (_S_DWARF_ACT, "activity", "n", _A, _A, ""),
    (_S_DWARF_ACT_GROUND, "activity", "n", _GROUND, _A, ""),
    (_S_ELF_ACT_LIFE, "activity", "c", _LIFE, _A, ""),
    (_S_ORC_EV_WAR, "event", "c", _A, _A, ""),
    (_S_HALFLING_ACT, "activity", "n", _A, _A, ""),
    (_S_SMITH_ACT, "activity", "n", _AIR, _A, ""),
    (_S_BARD_CALM, "activity", "p", _A, _A, ""),
    (_S_DRUID_CALM_LIFE, "activity", "p", _LIFE, _A, ""),
    (_S_NECRO_EV_WAR, "event", "c", _GROUND, _A, ""),
    (_S_NECRO_ACT, "activity", "n", _A, _A, ""),
    (_S_NECRO_EV_GROUND, "event", "n", _GROUND, _A, ""),
    (_S_HERBALIST_CALM_LIFE, "activity", "p", _LIFE, _A, ""),
    (_S_SPIRIT_EV, "event", "n", _A, _A, ""),
    (_S_SPIRIT_EV_WAR, "event", "c", _A, _A, ""),
    (_S_SPIRIT_ACT, "activity", "n", _A, _A, ""),
    (_S_SPIRIT_IDLE, "idle", "n", _A, _FLOAT, ""),
    (_S_SPIRIT_ACT_GROUND, "activity", "n", _GROUND, _FLOAT, ""),
    (_S_SPIRIT_EV2, "event", "n", _A, _A, ""),
    (_S_SPIRIT_ACT2, "activity", "n", _A, _A, ""),
    (_S_SPIRIT_EV_LIFE, "event", "n", _LIFE, _A, ""),
    (_S_SPIRIT_ACT_LIFE, "activity", "n", _LIFE, _A, ""),
    (_S_SPIRIT_ACT_SHORE, "activity", "n", _SHORE, _FLOAT, ""),
    (_S_UNDEAD_EV_WAR, "event", "c", _A, _A, ""),
    (_S_UNDEAD_EV_WAR_WALLS, "event", "c", _WALLS, _A, ""),
    (_S_UNDEAD_EV, "event", "n", _A, _A, ""),
    (_S_UNDEAD_ACT, "activity", "n", _A, _A, ""),
    (_S_UNDEAD_CANDLE_WALLS, "activity", "n", _WALLS, _A, ""),
    (_S_UNDEAD_EV_DECK, "event", "n", _DECK, _A, ""),
    (_S_UNDEAD_EV_GROUND, "event", "n", _GROUND, _A, ""),
    (_S_BONES_EV, "event", "n", _A, _A, ""),
    (_S_BONES_ACT, "activity", "n", _A, _A, ""),
    (_S_BONES_DORMANT, "idle", "n", _A, _A, "d"),
    (_S_UNDEAD_EV_TOMB, "event", "n", _WALLS | _TOMB, _A, ""),
    (_S_UNDEAD_EV_BARS, "event", "n", _WALLS | _BARS, _A, ""),
    (_S_UNDEAD_ACT_WALLS, "activity", "n", _WALLS, _A, ""),
    (_S_UNDEAD_ACT2, "activity", "n", _A, _A, ""),
    (_S_WALKDEAD_EV, "event", "c", _A, _WALK, ""),
    (_S_WALKDEAD_EV_LIFE, "event", "c", _GROUND | _LIFE, _WALK, ""),
    (_S_RESTLESS_EV, "event", "n", _A, _A, ""),
    (_S_UNDEAD_DEEP, "activity", "n", _DEEP, _A, ""),
    (_S_RESTLESS_ACT_WALLS, "activity", "n", _WALLS, _FLOAT, ""),
    (_S_UNDEAD_DORMANT, "idle", "n", _A, _A, "d"),
    (_S_UNDEAD_DORMANT_WALLS, "idle", "n", _WALLS, _A, "d"),
    (_S_UNDEAD_DORMANT_DEEP, "idle", "n", _DEEP, _A, "d"),
    (_S_CONSTRUCT_EV_WAR, "event", "c", _A, _A, ""),
    (_S_CONSTRUCT_EV, "event", "n", _A, _A, ""),
    (_S_CONSTRUCT_ACT, "activity", "n", _A, _A, ""),
    (_S_CONSTRUCT_IDLE, "idle", "n", _A, _A, ""),
    (_S_CONSTRUCT_EV2, "event", "n", _A, _A, ""),
    (_S_CONSTRUCT_EV2_WAR, "event", "c", _WALLS, _A, ""),
    (_S_CONSTRUCT_ACT2, "activity", "n", _A, _A, ""),
    (_S_CONSTRUCT_EV_WALLS, "event", "n", _WALLS, _A, ""),
    (_S_CONSTRUCT_ACT_WALLS, "activity", "n", _WALLS, _A, ""),
    (_S_GARGOYLE_EV_SKY, "event", "n", _SKY | _WALLS, _FLY, ""),
    (_S_CONSTRUCT_DORMANT, "idle", "n", _A, _A, "d"),
    (_S_CONSTRUCT_DORMANT_LIFE, "idle", "n", _LIFE, _A, "d"),
    (_S_BRASS_EV, "event", "n", _A, _A, ""),
    (_S_BRASS_EV_WAR, "event", "c", _A, _A, ""),
    (_S_BRASS_ACT, "activity", "n", _A, _A, ""),
    (_S_BRASS_EV_WALK, "event", "n", _A, _WALK, ""),
    (_S_BRASS_EV_WALK_WAR, "event", "c", _A, _WALK, ""),
    (_S_BRASS_ACT_WALK, "activity", "n", _A, _WALK, ""),
    (_S_BRASS_FALCON_EV, "event", "n", _AIR, _FLY, ""),
    (_S_BRASS_FALCON_EV_WAR, "event", "c", _AIR, _FLY, ""),
    (_S_BRASS_FALCON_EV_ANY, "event", "n", _A, _A, ""),
    (_S_BRASS_FALCON_ACT_AIR, "activity", "n", _AIR, _FLY, ""),
    (_S_BRASS_FALCON_ACT_SKY, "activity", "n", _SKY, _FLY, ""),
    (_S_BRASS_FALCON_ACT, "activity", "n", _A, _A, ""),
    (_S_STRUCTURE_EV, "event", "n", _AIR, _A, ""),
    (_S_STRUCTURE_ACT, "activity", "p", _AIR, _A, ""),
    (_S_FORT_EV, "event", "n", _AIR, _A, ""),
    (_S_FORT_EV_WAR, "event", "c", _AIR, _A, ""),
    (_S_FORT_ACT, "activity", "n", _AIR, _A, ""),
    (_S_FORT_IDLE, "idle", "n", _AIR, _A, ""),
    (_S_SACRED_EV, "event", "n", _AIR, _A, ""),
    (_S_SACRED_ACT, "activity", "p", _AIR, _A, ""),
    (_S_ARCANE_EV, "event", "n", _AIR, _A, ""),
    (_S_ARCANE_EV_WAR, "event", "c", _AIR, _A, ""),
    (_S_ARCANE_ACT, "activity", "n", _AIR, _A, ""),
    (_S_DWELLING_EV, "event", "n", _AIR, _A, ""),
    (_S_DWELLING_ACT, "activity", "n", _AIR, _A, ""),
    (_S_DWARF_GATE_EV, "event", "n", _AIR, _A, ""),
    (_S_DWARF_GATE_EV_WAR, "event", "c", _AIR, _A, ""),
    (_S_DWARF_GATE_ACT, "activity", "n", _AIR, _A, ""),
    (_S_WINDMILL_ACT, "activity", "n", _AIR, _A, ""),
    (_S_LIGHTHOUSE_ACT_SHORE, "activity", "n", _SHORE, _A, ""),
    (_S_STRUCTURE_IDLE, "idle", "n", _AIR, _A, ""),
    (_S_STRUCTURE_DORMANT, "idle", "n", _A, _A, "d"),
    (_S_STRUCTURE_DORMANT_LIFE, "idle", "n", _LIFE, _A, "d"),
    (_S_STRUCTURE_IDLE_CRAG, "idle", "n", _GROUND, _A, ""),
    (_S_STRUCTURE_IDLE_SHORE, "idle", "n", _SHORE, _A, ""),
    (_S_CITADEL_ACT_SKY, "activity", "n", _SKY, _A, ""),
    (_S_CITADEL_EV_SKY, "event", "n", _SKY, _A, ""),
    (_S_VESSEL_EV, "event", "n", _A, _A, ""),
    (_S_VESSEL_EV_WAR, "event", "c", _AIR, _A, ""),
    (_S_VESSEL_ACT, "activity", "n", _A, _A, ""),
    (_S_VESSEL_ACT_HULL, "activity", "n", _A, _A, ""),
    (_S_VESSEL_IDLE, "idle", "n", _A, _A, ""),
    (_S_SHIP_EV_SHORE, "event", "n", _SHORE, _SAIL, ""),
    (_S_SHIP_EV_SHORE_WAR, "event", "c", _SHORE, _SAIL, ""),
    (_S_SHIP_ACT_SHORE, "activity", "n", _SHORE, _SAIL, ""),
    (_S_SHIP_IDLE_DOCK, "idle", "n", _SHORE, _SAIL, ""),
    (_S_AIRSHIP_EV_SKY, "event", "n", _SKY, _FLY, ""),
    (_S_AIRSHIP_ACT_SKY, "activity", "n", _SKY, _FLY, ""),
    (_S_AIRSHIP_EV_ANY, "event", "n", _SKY, _FLY, ""),
    (_S_AIRSHIP_ACT_ANY, "activity", "n", _SKY, _FLY, ""),
    (_S_AIRSHIP_ACT_RIGGED, "activity", "n", _SKY, _FLY, ""),
    (_S_AIRSHIP_EV_WAR, "event", "c", _SKY, _FLY, ""),
    (_S_AIRSHIP_DORMANT, "idle", "n", frozenset({"floor"}), _A, "d"),
    (_S_AIRSHIP_DORMANT_SKY, "idle", "n", _SKY, _A, "d"),
    (_S_AIRSHIP_FALL_SKY, "idle", "n", _SKY, frozenset({"falls"}), "d"),
    (_S_CART_ACT_GROUND, "activity", "n", _GROUND, _ROLL, ""),
    (_S_CART_EV_GROUND, "event", "n", _GROUND, _ROLL, ""),
    (_S_CART_EV_GROUND_WAR, "event", "c", _GROUND, _ROLL, ""),
    (_S_CART_ACT_WALLS, "activity", "n", _WALLS, _ROLL, ""),
    (_S_CART_ACT_FLOOR, "activity", "n", frozenset({"floor"}), _ROLL, ""),
    (_S_CART_IDLE_FLOOR, "idle", "n", frozenset({"floor"}), _A, ""),
    (_S_SIEGE_EV_GROUND, "event", "n", _GROUND, _ROLL, ""),
    (_S_SIEGE_ACT_GROUND, "activity", "n", _GROUND, _ROLL, ""),
    (_S_VESSEL_DORMANT, "idle", "n", _A, _A, "d"),
    (_S_VESSEL_DORMANT_SHORE, "idle", "n", _SHORE, _A, "d"),
    (_S_VESSEL_DORMANT_LIFE, "idle", "n", _LIFE, _A, "d"),
    (_S_VESSEL_DORMANT_GROUND, "idle", "n", _GROUND, _A, "d"),
    (_S_VESSEL_DORMANT_FLOOR, "idle", "n", frozenset({"floor"}), _A, "d"),
    (_S_ARTIFACT_EV, "event", "n", _A, _A, ""),
    (_S_ARTIFACT_WIELD, "event", "n", _AIR | frozenset({"floor"}), _A, ""),
    (_S_ARTIFACT_WIELD_WAR, "event", "c", _AIR | frozenset({"floor"}), _A, ""),
    (_S_ARTIFACT_GUARDED, "activity", "p", _AIR | frozenset({"floor"}), _A, ""),
    (_S_ARTIFACT_SEALED, "idle", "n", _A, _A, "d"),
    (_S_ARTIFACT_LIFE, "event", "n", _GROUND | _LIFE, _A, ""),
    (_S_HARP_EV, "event", "n", _AIR | frozenset({"floor"}), _A, ""),
    (_S_HARP_ACT, "event", "n", _AIR, _A, ""),
    (_S_HARP_LIFE, "event", "n", _GROUND | _LIFE, _A, ""),
    (_S_ARTIFACT_RUBBLE, "event", "n", _GROUND, _A, ""),
    (_S_ARTIFACT_RUBBLE_WAR, "event", "c", _GROUND, _A, ""),
    (_S_ARTIFACT_SKY, "event", "n", _SKY, _A, ""),
    (_S_MONUMENT_WITNESS, "event", "n", _AIR | frozenset({"floor"}), _A, ""),
    (_S_SWORD_STONE, "event", "n", _AIR | frozenset({"floor"}), _A, ""),
    (_S_PORTAL, "event", "n", _AIR | frozenset({"floor"}), _A, ""),
    (_S_IDOL_WAR, "event", "c", _AIR | frozenset({"floor"}), _A, ""),
    (_S_ARTIFACT_EV_WAR, "event", "c", _A, _A, ""),
    (_S_ARTIFACT_ACT, "activity", "n", _A, _A, ""),
    (_S_ARTIFACT_IDLE, "idle", "n", _A, _A, ""),
    (_S_ARTIFACT_EV2, "event", "n", _A, _A, ""),
    (_S_ARTIFACT_EV_FLAME, "event", "n", _AIR, _A, ""),
    (_S_ARTIFACT_ACT2, "activity", "n", _A, _A, ""),
    (_S_ARTIFACT_EV_GROUND, "event", "n", _GROUND, _A, ""),
    (_S_ARTIFACT_IDLE_WALLS, "idle", "n", _WALLS, _A, ""),
    (_S_ARTIFACT_EV_SHORE, "event", "n", _SHORE, _A, ""),
    (_S_ARTIFACT_EV_DEEP, "event", "n", _DEEP, _A, ""),
    (_S_ARTIFACT_EV_DEEP_WAR, "event", "c", _DEEP, _A, ""),
    (_S_ARTIFACT_ACT_DEEP, "activity", "n", _DEEP, _A, ""),
    (_S_ARTIFACT_DORMANT_DEEP, "idle", "n", _DEEP, _A, "d"),
    (_S_ARTIFACT_DORMANT, "idle", "n", _A, _A, "d"),
    (_S_ARTIFACT_EV_COLD, "event", "n", _COLD, _A, ""),
    (_S_ARTIFACT_ACT_COLD, "event", "n", _COLD, _A, ""),
    (_S_MONUMENT_ACT, "activity", "n", _A, _A, ""),
    (_S_MONUMENT_IDLE, "idle", "n", _A, _A, ""),
    (_S_MONUMENT_IDLE_LIFE, "idle", "n", _GROUND | _LIFE, _A, ""),
    (_OWN_ANIMATED_0, "idle", "n", _WALLS, _A, ""),
    (_OWN_ANIMATED_1, "event", "n", _A, _A, ""),
    (_OWN_ANIMATED_2, "idle", "n", _A, _A, ""),
    (_OWN_ANIMATED_3, "activity", "n", _A, _A, ""),
    (_OWN_ANIMATED_4, "event", "n", _A, _WALK, ""),
    (_OWN_GOLEM_0, "activity", "n", _A, _A, ""),
    (_OWN_GOLEM_1, "activity", "p", _A, _A, ""),
    (_OWN_GOLEM_2, "activity", "n", _GROUND, _WALK, ""),
    (_OWN_GOLEM_3, "idle", "n", _A, _A, ""),
    (_OWN_GOLEM_4, "event", "c", _WALLS, _A, ""),
    (_OWN_GIANT_0, "event", "n", _WALLS, _WALK, ""),
    (_OWN_GIANT_1, "activity", "n", _SHORE, _WALK, ""),
    (_OWN_GIANT_2, "idle", "p", _GROUND, _A, ""),
    (_OWN_GIANT_3, "event", "c", _AIR, _A, ""),
    (_OWN_GIANT_4, "activity", "p", _AIR, _A, ""),
    (_OWN_GIANT_5, "event", "n", _LIFE, _A, ""),
    (_OWN_TROLL_0, "idle", "n", _A, _A, ""),
    (_OWN_TROLL_1, "activity", "n", _AIR, _A, ""),
    (_OWN_TROLL_2, "event", "c", _A, _A, ""),
    (_OWN_TROLL_3, "event", "n", _A, _A, ""),
    (_OWN_TROLL_4, "activity", "n", _SHORE, _A, ""),
    (_OWN_OGRE_KIN_0, "activity", "p", _AIR, _A, ""),
    (_OWN_OGRE_KIN_1, "idle", "n", _A, _A, ""),
    (_OWN_OGRE_KIN_2, "activity", "n", _A, _A, ""),
    (_OWN_OGRE_KIN_3, "idle", "n", _AIR, _A, ""),
    (_OWN_OGRE_KIN_4, "event", "n", _A, _A, ""),
    (_OWN_GOBLINOID_0, "activity", "n", _GROUND, _A, ""),
    (_OWN_GOBLINOID_1, "event", "n", _A, _A, ""),
    (_OWN_GOBLINOID_2, "idle", "n", _AIR, _A, ""),
    (_OWN_GOBLINOID_3, "idle", "n", _A, _A, ""),
    (_OWN_GOBLINOID_4, "activity", "n", _WALLS, _A, ""),
    (_OWN_GNOME_KIN_0, "activity", "p", _A, _A, ""),
    (_OWN_GNOME_KIN_1, "idle", "p", _AIR, _A, ""),
    (_OWN_GNOME_KIN_2, "idle", "n", _LIFE, _A, ""),
    (_OWN_GNOME_KIN_3, "activity", "p", _AIR, _A, ""),
    (_OWN_ELF_0, "activity", "n", _LIFE, _WALK, ""),
    (_OWN_ELF_1, "idle", "p", _AIR, _A, ""),
    (_OWN_ELF_2, "activity", "p", _AIR, _A, ""),
    (_OWN_ELF_3, "idle", "n", _LIFE, _A, ""),
    (_OWN_ELF_4, "activity", "p", _A, _A, ""),
    (_OWN_DWARF_0, "activity", "n", _WALLS, _A, ""),
    (_OWN_DWARF_1, "activity", "p", _A, _A, ""),
    (_OWN_HALFLING_0, "idle", "p", _AIR, _A, ""),
    (_OWN_HALFLING_1, "activity", "n", _A, _A, ""),
    (_OWN_HALFLING_2, "event", "n", _A, _A, ""),
    (_OWN_HALFLING_3, "activity", "p", _A, _A, ""),
    (_OWN_HALFLING_4, "idle", "n", _A, _A, ""),
    (_OWN_ORC_0, "event", "c", _AIR, _A, ""),
    (_OWN_ORC_1, "activity", "n", _A, _A, ""),
    (_OWN_ORC_2, "event", "c", _A, _A, ""),
    (_OWN_ORC_3, "idle", "n", _A, _A, ""),
    (_OWN_ORC_4, "event", "c", _GROUND, _A, ""),
    (_OWN_CHIMERIC_BEAST_0, "event", "c", _A, _A, ""),
    (_OWN_CHIMERIC_BEAST_1, "idle", "n", _GROUND, _A, ""),
    (_OWN_CHIMERIC_BEAST_2, "idle", "n", _A, _A, ""),
    (_OWN_HOOFED_BEAST_0, "event", "n", _A, _WALK, ""),
    (_OWN_HOOFED_BEAST_1, "idle", "p", _SHORE, _A, ""),
    (_OWN_HOOFED_BEAST_2, "event", "n", _GROUND, _WALK, ""),
    (_OWN_HOOFED_FOLK_0, "event", "c", _GROUND, _A, ""),
    (_OWN_HOOFED_FOLK_1, "activity", "p", _A, _A, ""),
    (_OWN_HOOFED_FOLK_2, "event", "n", _AIR, _A, ""),
    (_OWN_RESTLESS_SPIRIT_0, "event", "n", _WALLS, _A, ""),
    (_OWN_RESTLESS_SPIRIT_1, "event", "n", _A, _A, ""),
    (_OWN_SEA_BEAST_0, "event", "n", _SHORE, _SWIM, ""),
    (_OWN_SEA_FOLK_0, "idle", "p", _SHORE, _A, ""),
    (_OWN_SEA_FOLK_1, "activity", "n", _AIR, _A, ""),
    (_OWN_SEA_FOLK_2, "event", "n", _SHORE, _SWIM, ""),
    (_OWN_SERPENT_FOLK_0, "idle", "n", _WALLS, _SLITHER, ""),
    (_OWN_SERPENT_FOLK_1, "event", "c", _AIR, _A, ""),
    (_OWN_SERPENT_FOLK_2, "idle", "n", _AIR, _A, ""),
    (_OWN_TREE_FOLK_0, "event", "n", _LIFE, _A, ""),
    (_OWN_TREE_FOLK_1, "activity", "p", _LIFE, _A, ""),
    (_OWN_TREE_FOLK_2, "activity", "p", _GROUND, _A, ""),
    (_OWN_WINGED_BEAST_0, "idle", "n", _A, _A, ""),
    (_OWN_WINGED_FEY_0, "event", "n", _A, _A, ""),
    (_OWN_WINGED_FEY_1, "activity", "n", _A, _A, ""),
    (_OWN_WINGED_FEY_2, "activity", "n", _AIR, _FLOAT, ""),
    (_OWN_WINGED_FOLK_0, "event", "c", _AIR, _A, ""),
    (_OWN_WINGED_FOLK_1, "event", "n", _A, _A, ""),
    (_OWN_WINGED_FOLK_2, "idle", "n", _A, _A, ""),
    (_OWN_WINGED_FOLK_3, "activity", "n", _A, _A, ""),
    (_OWN_WINGED_FOLK_4, "activity", "n", _SKY, _FLY, ""),
    (_OWN_ELEMENTAL_0, "event", "n", _A, _A, ""),
    (_OWN_FIRE_ELEMENTAL_0, "event", "c", _AIR, _A, ""),
    (_OWN_FIRE_ELEMENTAL_1, "activity", "n", _AIR, _A, ""),
    (_OWN_WATER_ELEMENTAL_0, "event", "n", _A, _A, ""),
    (_OWN_WATER_ELEMENTAL_1, "activity", "n", _A, _A, ""),
    (_OWN_AIR_ELEMENTAL_0, "event", "c", _AIR, _A, ""),
    (_OWN_AIR_ELEMENTAL_1, "activity", "n", _AIR, _A, ""),
    (_OWN_STORM_ELEMENTAL_0, "event", "c", _AIR, _A, ""),
    (_OWN_STORM_ELEMENTAL_1, "idle", "n", _AIR, _A, ""),
    (_OWN_STORM_ELEMENTAL_2, "event", "n", _AIR, _A, ""),
    (_OWN_ICE_ELEMENTAL_0, "event", "n", _AIR, _A, ""),
    (_OWN_ICE_ELEMENTAL_1, "activity", "n", _AIR, _A, ""),
    (_OWN_ICE_ELEMENTAL_2, "event", "n", _A, _A, ""),
    (_OWN_EARTH_ELEMENTAL_0, "event", "n", _GROUND, _A, ""),
    (_OWN_EARTH_ELEMENTAL_1, "activity", "n", _GROUND, _A, ""),
    (_OWN_EARTH_ELEMENTAL_2, "event", "c", _GROUND, _A, ""),
    (_OWN_MAGMA_ELEMENTAL_0, "activity", "n", _AIR, _A, ""),
    (_OWN_MAGMA_ELEMENTAL_1, "event", "n", _AIR, _A, ""),
    (_OWN_WILL_O_WISP_0, "activity", "n", _A, _A, ""),
    (_OWN_WILL_O_WISP_1, "event", "n", _A, _A, ""),
    (_OWN_SYLPH_0, "activity", "n", _AIR, _A, ""),
    (_OWN_UNDINE_0, "event", "n", _A, _A, ""),
    (_OWN_UNDINE_1, "activity", "n", _A, _A, ""),
    (_OWN_FOREST_SPIRIT_0, "event", "p", _LIFE, _A, ""),
    (_OWN_FOREST_SPIRIT_1, "activity", "p", _LIFE, _A, ""),
    (_S_LAMIA_EV, "event", "n", _A, _A, ""),
    (_S_GARGOYLE_EV_WAR, "event", "c", _A, _A, ""),
    (_S_GARGOYLE_EV, "event", "n", _A, _A, ""),
    (_S_GARGOYLE_ACT, "activity", "n", _WALLS, _A, ""),
    (_S_LAMIA_EV_WAR, "event", "c", _A, _A, ""),
    (_S_LAMIA_ACT, "activity", "n", _A, _A, ""),
    (_S_LAMIA_IDLE, "idle", "n", _A, _A, ""),
    (_S_WEREWOLF_EV, "event", "n", _A, _A, ""),
    (_S_WEREWOLF_EV_WAR, "event", "c", _AIR, _A, ""),
    (_S_WEREWOLF_EV_WALLS, "event", "c", _WALLS, _A, ""),
    (_S_WEREWOLF_EV_GROUND, "event", "n", _GROUND, _WALK, ""),
    (_S_WEREWOLF_ACT, "activity", "n", _A, _A, ""),
    (_S_WEREWOLF_ACT_LIFE, "activity", "n", _GROUND | _LIFE, _A, ""),
    (_S_WEREWOLF_ACT_SHORE, "activity", "n", _SHORE, _A, ""),
    (_S_WEREWOLF_CALM, "activity", "p", _A, _A, ""),
    (_S_WEREWOLF_IDLE, "idle", "n", _A, _A, ""),
    (_S_LIZARD_EV, "event", "n", _A, _A, ""),
    (_S_LIZARD_EV_WAR, "event", "c", _A, _A, ""),
    (_S_LIZARD_EV_SHORE, "event", "n", _SHORE, _A, ""),
    (_S_LIZARD_ACT, "activity", "n", _A, _A, ""),
    (_S_LIZARD_ACT_FIRE, "activity", "n", _AIR, _A, ""),
    (_S_LIZARD_ACT_SHORE, "activity", "n", _SHORE, _A, ""),
    (_S_LIZARD_CALM, "idle", "p", _GROUND | frozenset({"sunlight"}), _A, ""),
    (_S_LIZARD_IDLE, "idle", "n", _A, _A, ""),
    (_S_TOAD_EV, "event", "n", _A, _A, ""),
    (_S_TOAD_ACT, "activity", "n", _A, _A, ""),
    (_S_QUEEN_EV, "event", "n", _A, _A, ""),
    (_S_QUEEN_EV_WAR, "event", "c", _A, _A, ""),
    (_S_QUEEN_ACT, "activity", "n", _A, _A, ""),
    (_S_QUEEN_CALM, "activity", "p", _A, _A, ""),
    (_S_QUEEN_IDLE, "idle", "n", _A, _A, ""),
    (_S_JESTER_EV, "event", "n", _A, _A, ""),
    (_S_JESTER_EV_FIRE, "event", "n", _AIR, _A, ""),
    (_S_JESTER_ACT, "activity", "n", _A, _A, ""),
    (_S_JESTER_IDLE, "idle", "n", _A, _A, ""),
    (_S_FISHER_EV_SHORE, "event", "n", _SHORE, _A, ""),
    (_S_FISHER_EV, "event", "n", _A, _A, ""),
    (_S_FISHER_ACT, "activity", "n", _A, _A, ""),
    (_S_FISHER_ACT_SHORE, "activity", "n", _SHORE, _A, ""),
    (_S_FISHER_IDLE_SHORE, "idle", "n", _SHORE, _A, ""),
    (_S_FARMER_EV, "event", "n", _A, _A, ""),
    (_S_FARMER_EV_GROUND, "event", "n", _GROUND, _A, ""),
    (_S_FARMER_ACT, "activity", "n", _A, _A, ""),
    (_S_FARMER_ACT_LIFE, "activity", "p", _GROUND | _LIFE, _A, ""),
    (_S_FARMER_IDLE, "idle", "n", _A, _A, ""),
    (_S_DJINN_EV, "event", "n", _AIR, _A, ""),
    (_S_DJINN_EV_WAR, "event", "c", _AIR, _A, ""),
    (_S_DJINN_EV_SKY, "event", "n", _SKY, _FLY, ""),
    (_S_DJINN_ACT_SKY, "activity", "n", _SKY, _FLY, ""),
    (_S_DJINN_ACT, "activity", "n", _AIR, _A, ""),
    (_S_DJINN_IDLE, "idle", "n", _AIR, _A, ""),
    (_S_GUARDIAN_EV, "event", "n", _A, _A, ""),
    (_S_GUARDIAN_EV_WAR, "event", "c", _A, _A, ""),
    (_S_GUARDIAN_EV_SKY, "event", "n", _SKY, _FLY, ""),
    (_S_GUARDIAN_ACT_SKY, "activity", "n", _SKY, _FLY, ""),
    (_S_GUARDIAN_ACT, "activity", "n", _A, _A, ""),
    (_S_GUARDIAN_CALM, "activity", "p", _A, _A, ""),
    (_S_GUARDIAN_IDLE, "idle", "n", _A, _A, ""),
    (_S_FERRY_EV_SHORE, "event", "n", _SHORE, _A, ""),
    (_S_FERRY_ACT_SHORE, "activity", "n", _SHORE, _A, ""),
    (_S_SLED_EV, "event", "n", _COLD, _A, ""),
    (_S_SLED_EV_WAR, "event", "c", _COLD, _A, ""),
    (_S_SLED_ACT, "activity", "n", _COLD, _A, ""),
    (_S_SLED_IDLE, "idle", "n", _COLD, _A, ""),
    (_S_DOGSLED_EV, "event", "n", _COLD, _A, ""),
    (_S_DOGSLED_ACT, "activity", "n", _COLD, _A, ""),
    (_S_SLEIGH_EV, "event", "n", _COLD, _A, ""),
    (_S_SLEIGH_ACT, "activity", "n", _COLD, _A, ""),
    (_S_EAGLE_EV_SKY, "event", "n", _SKY, _FLY, ""),
    (_S_EAGLE_ACT, "activity", "p", _GROUND, _A, ""),
    (_S_BALLOON_EV, "event", "n", _SKY, _FLY, ""),
    (_S_BALLOON_ACT, "activity", "n", _SKY, _FLY, ""),
    (_S_FOLK_EV_DECK, "event", "n", _DECK, _A, ""),
)

# Shared compositions, as literal concatenations.
_S_DRAGON_CORE = _S_DRAGON_RETREAT + _S_DRAGON_RETREAT_SKY + (
    _S_DRAGON_EV_WAR + _S_DRAGON_EV_BREATH + _S_DRAGON_EV_AIR + _S_DRAGON_EV_COLD + _S_DRAGON_EV
    + _S_DRAGON_EV_WALLS_IDEAS + _S_DRAGON_ACT_WALLS_IDEAS + _S_DRAGON_ACT_SHORE_IDEAS
    + _S_DRAGON_ACT
    + _S_DRAGON_IDLE + _S_DRAGON_CALM + _S_DRAGON_NEST + _S_STONE_DORMANT + _S_STONE_DORMANT_LIFE
    + _S_SLEEP + _S_SLEEP_DRAGON + _S_SLEEP_LIFE
)
_S_BEAST_CORE = (
    _S_BEAST_EV_WAR + _S_BEAST_EV_WAR_LIFE + _S_BEAST_EV_AIR_WAR + _S_BEAST_EV + _S_BEAST_EV_AIR + _S_BEAST_ACT
    + _S_BEAST_IDLE + _S_BEAST_CALM_SHORE + _S_STONE_DORMANT
    + _S_STONE_DORMANT_LIFE + _S_SLEEP + _S_SLEEP_LIFE + _S_BEAST_ACT_COLD + _S_BEAST_ACT_DUST
)
_S_GIANT_CORE = _S_GIANT_RETREAT + _S_GIANT_RETREAT_CAVE + (
    _S_GIANT_EV_WAR + _S_GIANT_EV_AIR_WAR + _S_GIANT_EV + _S_GIANT_ACT + _S_GIANT_IDLE
    + _S_GIANT_EV_LIFE + _S_GIANT_ACT_SHORE + _S_GIANT_ACT_WALLS + _S_GIANT_ACT_COLD
    + _S_STONE_DORMANT + _S_STONE_DORMANT_LIFE + _S_SLEEP + _S_SLEEP_LIFE
)
_S_SMALL_CORE = (
    _S_SMALL_EV_WAR + _S_SMALL_EV + _S_SMALL_ACT + _S_SMALL_IDLE + _S_SMALL_ACT_LIFE
    + _S_SMALL_ACT_WALLS + _S_SMALL_EV2 + _S_SMALL_ACT2
)
_S_HYBRID_CORE = (
    _S_HYBRID_EV_WAR + _S_HYBRID_EV_WAR_AIR + _S_HYBRID_EV + _S_HYBRID_ACT + _S_HYBRID_CALM + _S_HYBRID_IDLE + _S_HYBRID_EV2
    + _S_HYBRID_EV2_WAR + _S_HYBRID_ACT2
)
_S_FOLK_CORE = (
    _S_FOLK_EV_WAR + _S_FOLK_EV_FIRE + _S_FOLK_EV + _S_FOLK_ACT + _S_FOLK_CALM + _S_FOLK_IDLE
    + _S_FOLK_EV_FIRE_CAMP + _S_FOLK_ACT_GROUND + _S_FOLK_ACT_WALLS + _S_FOLK_IDLE_LIFE
    + _S_FOLK_ACT_COLD + _S_FOLK_ACT_DUST + _S_FOLK_EV_DECK
)
_S_UNDEAD_CORE = _S_UNDEAD_RETREAT + (
    _S_UNDEAD_EV_WAR + _S_UNDEAD_EV_WAR_WALLS + _S_UNDEAD_EV + _S_UNDEAD_ACT + _S_UNDEAD_CANDLE_WALLS + _S_UNDEAD_EV_GROUND + _S_UNDEAD_EV_TOMB
    + _S_UNDEAD_EV_BARS + _S_UNDEAD_EV_DECK
    + _S_UNDEAD_ACT_WALLS + _S_UNDEAD_DORMANT + _S_UNDEAD_DORMANT_WALLS + _S_UNDEAD_DORMANT_DEEP
    + _S_UNDEAD_ACT2
)
_S_CONSTRUCT_CORE = _S_CONSTRUCT_RETREAT + (
    _S_CONSTRUCT_EV_WAR + _S_CONSTRUCT_EV + _S_CONSTRUCT_ACT + _S_CONSTRUCT_IDLE + _S_CONSTRUCT_EV2
    + _S_CONSTRUCT_EV2_WAR + _S_CONSTRUCT_ACT2
    + _S_CONSTRUCT_EV_WALLS_IDEAS + _S_CONSTRUCT_EV_GROUND_IDEAS
    + _S_CONSTRUCT_EV_WALLS + _S_CONSTRUCT_ACT_WALLS + _S_CONSTRUCT_DORMANT
    + _S_CONSTRUCT_DORMANT_LIFE
)
_S_STRUCTURE_CORE = (
    _S_STRUCTURE_EV + _S_STRUCTURE_ACT + _S_STRUCTURE_IDLE
    + _S_STRUCTURE_DORMANT + _S_STRUCTURE_DORMANT_LIFE + _S_STRUCTURE_IDLE_CRAG
    + _S_STRUCTURE_IDLE_SHORE
)
_S_VESSEL_CORE = (
    _S_VESSEL_EV + _S_VESSEL_EV_WAR + _S_VESSEL_ACT + _S_VESSEL_IDLE + _S_VESSEL_DORMANT
    + _S_VESSEL_DORMANT_SHORE + _S_VESSEL_DORMANT_LIFE + _S_VESSEL_DORMANT_GROUND
    + _S_VESSEL_DORMANT_FLOOR
)

SITUATION_POOLS: dict[str, tuple[str, ...]] = {
    #: The cross-genre fall-through: true of almost anything, so a foreign entity acts.
    POOL_DEFAULT_KEY: (
        "turning to look back", "standing alert with its head raised", "circling warily",
        "recoiling in alarm", "drawing itself up to its full height", "resting with its head lowered",
        "bristling with broken arrow shafts along its flank", "charging headlong",
    ),
    "dragon": _S_DRAGON_CORE,
    "winged dragon": (
        _S_DRAGON_CORE + _S_WINGED_EV + _S_WINGED_EV_SKY + _S_WINGED_EV_SKY_WAR + _S_WINGED_ACT_SKY
        + _S_WINGED_EV_LAND + _S_WINGED_EV_LAND_WAR + _S_WINGED_ACT + _S_WINGED_IDLE_CRAG
        + _S_WINGED_EV_WALLS
    ),
    "serpent wyrm": (
        _S_DRAGON_CORE + _S_WYRM_EV_GROUND + _S_WYRM_EV_GROUND_WAR + _S_WYRM_ACT_GROUND
        + _S_WYRM_ACT_WALLS
    ),
    "sea wyrm": (
        _S_DRAGON_CORE + _S_SEA_EV_SHORE + _S_SEA_EV_SHORE_WAR + _S_SEA_ACT_SHORE + _S_SEA_ACT_DEEP
        + _S_SEA_EV_DEEP + _S_SEA_IDLE_DEEP + _S_STONE_DORMANT_DEEP
    ),
    "many-headed dragon": (
        _S_DRAGON_CORE + _S_RETREAT_DEEP + _S_HYDRA_EV_WAR + _S_HYDRA_ACT + _S_HYDRA_ACT_SHORE + _S_HYDRA_EV_SHORE
    ),
    "mythic beast": _S_BEAST_CORE,
    "hoofed beast": _S_BEAST_CORE + _S_BEAST_CALM_LIFE + _S_HOOF_EV_GROUND + _S_HOOF_EV + _S_HOOF_ACT_GROUND + _OWN_HOOFED_BEAST_0 + _OWN_HOOFED_BEAST_1 + _OWN_HOOFED_BEAST_2,
    "winged beast": (
        _S_BEAST_CORE + _S_WINGBEAST_EV_SKY + _S_WINGBEAST_EV_SKY_WAR + _S_WINGBEAST_ACT_SKY
        + _S_WINGBEAST_EV_LAND + _S_WINGBEAST_IDLE + _OWN_WINGED_BEAST_0
    ),
    "chimeric beast": _S_BEAST_CORE + _S_CHIMERA_ACT + _S_CHIMERA_EV_WAR + _S_CHIMERA_EV_SKY + _S_CHIMERA_ACT_SKY + _OWN_CHIMERIC_BEAST_0 + _OWN_CHIMERIC_BEAST_1 + _OWN_CHIMERIC_BEAST_2,
    "great beast": _S_BEAST_CORE + _S_GREAT_ACT_GROUND + _S_GREAT_EV_LIFE + _S_GREAT_ACT,
    "giant scorpion": (
        _S_SCORPION_EV_WAR + _S_SCORPION_EV + _S_SCORPION_ACT + _S_SCORPION_ACT_DUST
        + _S_SCORPION_IDLE + _S_SCORPION_SLEEP + _S_STONE_DORMANT
    ),
    "sea beast": (
        _S_BEAST_CORE + _S_SEABEAST_EV_DEEP + _S_SEABEAST_ACT_DEEP + _S_SEABEAST_EV_SHORE
        + _S_SEABEAST_EV_SHORE_WAR + _S_STONE_DORMANT_DEEP + _OWN_SEA_BEAST_0
    ),
    "giant-kin": _S_GIANT_CORE,
    "small folk": _S_SMALL_CORE,
    "winged fey": _S_SMALL_CORE + _S_FEY_ACT_AIR + _S_FEY_EV_AIR + _S_FEY_CALM + _OWN_WINGED_FEY_0 + _OWN_WINGED_FEY_1 + _OWN_WINGED_FEY_2,
    "hybrid folk": _S_HYBRID_CORE,
    "gorgon": _S_HYBRID_CORE + _S_GORGON_EV_WAR + _S_NAGA_EV + _OWN_SERPENT_FOLK_0 + _OWN_SERPENT_FOLK_1 + _OWN_SERPENT_FOLK_2,
    "naga": _S_HYBRID_CORE + _S_NAGA_EV + _S_SEAFOLK_ACT_DEEP + _OWN_SERPENT_FOLK_0 + _OWN_SERPENT_FOLK_1 + _OWN_SERPENT_FOLK_2,
    "minotaur": _S_HYBRID_CORE + _S_MINOTAUR_EV_WAR + _OWN_HOOFED_FOLK_0 + _OWN_HOOFED_FOLK_1 + _OWN_HOOFED_FOLK_2,
    "satyr": _S_HYBRID_CORE + _S_FAUN_CALM + _OWN_HOOFED_FOLK_0 + _OWN_HOOFED_FOLK_1 + _OWN_HOOFED_FOLK_2,
    "faun": _S_HYBRID_CORE + _S_FAUN_CALM + _OWN_HOOFED_FOLK_0 + _OWN_HOOFED_FOLK_1 + _OWN_HOOFED_FOLK_2,
    "centaur": _S_HYBRID_CORE + _S_CENTAUR_EV_GROUND + _OWN_HOOFED_FOLK_0 + _OWN_HOOFED_FOLK_1 + _OWN_HOOFED_FOLK_2,
    "sea folk": _S_HYBRID_CORE + _S_SEAFOLK_EV_SHORE + _S_SEAFOLK_ACT_DEEP + _OWN_SEA_FOLK_0 + _OWN_SEA_FOLK_1 + _OWN_SEA_FOLK_2,
    "selkie": _S_HYBRID_CORE + _S_SEAFOLK_EV_SHORE + _S_SEAFOLK_ACT_DEEP + _S_SELKIE_ACT_SHORE + _OWN_SEA_FOLK_0 + _OWN_SEA_FOLK_1 + _OWN_SEA_FOLK_2,
    "winged folk": _S_HYBRID_CORE + _S_HARPY_EV_SKY_WAR + _OWN_WINGED_FOLK_0 + _OWN_WINGED_FOLK_1 + _OWN_WINGED_FOLK_2 + _OWN_WINGED_FOLK_3 + _OWN_WINGED_FOLK_4,
    "tree folk": _S_HYBRID_CORE + _S_DRYAD_EV_LIFE + _OWN_TREE_FOLK_0 + _OWN_TREE_FOLK_1 + _OWN_TREE_FOLK_2,
    "folk": _S_FOLK_CORE,
    "dwarf": _S_FOLK_CORE + _S_DWARF_ACT + _S_DWARF_ACT_GROUND + _OWN_DWARF_0 + _OWN_DWARF_1,
    "elf": _S_FOLK_CORE + _S_ELF_ACT_LIFE + _OWN_ELF_0 + _OWN_ELF_1 + _OWN_ELF_2 + _OWN_ELF_3 + _OWN_ELF_4,
    "orc": _S_FOLK_CORE + _S_ORC_EV_WAR + _OWN_ORC_0 + _OWN_ORC_1 + _OWN_ORC_2 + _OWN_ORC_3 + _OWN_ORC_4,
    "halfling": _S_FOLK_CORE + _S_HALFLING_ACT + _OWN_HALFLING_0 + _OWN_HALFLING_1 + _OWN_HALFLING_2 + _OWN_HALFLING_3 + _OWN_HALFLING_4,
    "blacksmith": _S_FOLK_CORE + _S_SMITH_ACT,
    "mountain dwarf smith": _S_FOLK_CORE + _S_DWARF_ACT + _S_SMITH_ACT + _OWN_DWARF_0 + _OWN_DWARF_1,
    "bard": _S_FOLK_CORE + _S_BARD_CALM,
    "druid": _S_FOLK_CORE + _S_DRUID_CALM_LIFE,
    "necromancer": _S_FOLK_CORE + _S_NECRO_EV_WAR + _S_NECRO_ACT + _S_NECRO_EV_GROUND,
    "herbalist": _S_FOLK_CORE + _S_HERBALIST_CALM_LIFE + _S_DRUID_CALM_LIFE,
    # A hedge witch tends growing things as a druid does; sharing the act keeps a very
    # rare druid-only value drawn within the reach audit's 30000 seeds.
    "hedge witch": _S_FOLK_CORE + _S_DRUID_CALM_LIFE,
    "spirit or elemental": (
        _S_SPIRIT_EV + _S_SPIRIT_EV_WAR + _S_SPIRIT_ACT + _S_SPIRIT_IDLE + _S_SPIRIT_ACT_GROUND
        + _S_SPIRIT_EV2 + _S_SPIRIT_ACT2 + _S_SPIRIT_EV_LIFE + _S_SPIRIT_ACT_LIFE + _S_SPIRIT_ACT_SHORE
    ),
    "undead": _S_UNDEAD_CORE + _S_BONES_EV + _S_BONES_ACT + _S_BONES_DORMANT,
    # A heap of bones is a skeleton's; a mummy "lying in a heap of bones" drew one.
    "walking dead": _S_UNDEAD_CORE + _S_RETREAT_DEEP + _S_WALKDEAD_EV + _S_WALKDEAD_EV_LIFE + _S_UNDEAD_DEEP,
    "skeleton warrior": (
        _S_UNDEAD_CORE + _S_WALKDEAD_EV + _S_WALKDEAD_EV_LIFE + _S_BONES_EV + _S_BONES_ACT
        + _S_BONES_DORMANT
    ),
    "restless spirit": _S_UNDEAD_CORE + _S_RESTLESS_EV + _S_RESTLESS_ACT_WALLS + _S_UNDEAD_DEEP + _OWN_RESTLESS_SPIRIT_0 + _OWN_RESTLESS_SPIRIT_1,
    "construct": _S_CONSTRUCT_CORE,
    "gargoyle": _S_CONSTRUCT_CORE + _S_GARGOYLE_EV_SKY + _S_GARGOYLE_EV_WAR + _S_GARGOYLE_EV + _S_GARGOYLE_ACT + _OWN_ANIMATED_0 + _OWN_ANIMATED_1 + _OWN_ANIMATED_2 + _OWN_ANIMATED_3 + _OWN_ANIMATED_4,
    # A made animal has no fists or fingers: the construct core is a humanoid's.
    "brass beast": (
        _S_CONSTRUCT_RETREAT + _S_BRASS_EV + _S_BRASS_EV_WAR + _S_BRASS_ACT + _S_BRASS_EV_WALK + _S_BRASS_EV_WALK_WAR
        + _S_BRASS_ACT_WALK + _S_CONSTRUCT_DORMANT + _S_CONSTRUCT_DORMANT_LIFE
    ),
    "brass falcon": (
        _S_FALCON_RETREAT + _S_DRAGON_RETREAT_SKY + _S_BRASS_EV + _S_BRASS_EV_WAR + _S_BRASS_ACT + _S_BRASS_FALCON_EV + _S_BRASS_FALCON_EV_WAR
        + _S_BRASS_FALCON_EV_ANY + _S_BRASS_FALCON_ACT_AIR + _S_BRASS_FALCON_ACT_SKY
        + _S_BRASS_FALCON_ACT + _S_CONSTRUCT_DORMANT + _S_CONSTRUCT_DORMANT_LIFE
    ),
    "structure": _S_STRUCTURE_CORE,
    "fortification": _S_STRUCTURE_CORE + _S_FORT_EV + _S_FORT_EV_WAR + _S_FORT_ACT + _S_FORT_IDLE,
    "sacred site": _S_STRUCTURE_CORE + _S_SACRED_EV + _S_SACRED_ACT,
    "arcane tower": _S_STRUCTURE_CORE + _S_ARCANE_EV + _S_ARCANE_EV_WAR + _S_ARCANE_ACT,
    "floating citadel": (
        _S_STRUCTURE_CORE + _S_ARCANE_EV + _S_ARCANE_EV_WAR + _S_ARCANE_ACT + _S_CITADEL_ACT_SKY
        + _S_CITADEL_EV_SKY
    ),
    "dwelling": _S_STRUCTURE_CORE + _S_DWELLING_EV + _S_DWELLING_ACT,
    "dwarven stronghold gate": _S_STRUCTURE_CORE + _S_DWARF_GATE_EV + _S_DWARF_GATE_EV_WAR + _S_DWARF_GATE_ACT,
    "windmill": _S_STRUCTURE_CORE + _S_DWELLING_EV + _S_DWELLING_ACT + _S_WINDMILL_ACT,
    "lighthouse": _S_STRUCTURE_CORE + _S_DWELLING_EV + _S_DWELLING_ACT + _S_LIGHTHOUSE_ACT_SHORE,
    # Round XXXII
    "lamia": (
        _S_DRAGON_RETREAT + _S_LAMIA_EV + _S_LAMIA_EV_WAR + _S_LAMIA_ACT + _S_LAMIA_IDLE + _S_NAGA_EV + _OWN_SERPENT_FOLK_0
        + _OWN_SERPENT_FOLK_1
    ),
    "werewolf": (
        _S_WEREWOLF_RETREAT + _S_WEREWOLF_EV + _S_WEREWOLF_EV_WAR + _S_WEREWOLF_EV_WALLS + _S_WEREWOLF_EV_GROUND + _S_WEREWOLF_ACT
        + _S_WEREWOLF_ACT_LIFE + _S_WEREWOLF_ACT_SHORE + _S_WEREWOLF_CALM + _S_WEREWOLF_IDLE
    ),
    "lizardfolk warrior": (
        _S_DRAGON_RETREAT + _S_LIZARD_EV + _S_LIZARD_EV_WAR + _S_LIZARD_EV_SHORE + _S_LIZARD_ACT + _S_LIZARD_ACT_FIRE
        + _S_LIZARD_ACT_SHORE + _S_LIZARD_CALM + _S_LIZARD_IDLE
    ),
    "giant eagle": (
        _S_BEAST_CORE + _S_WINGBEAST_EV_SKY + _S_WINGBEAST_EV_SKY_WAR + _S_WINGBEAST_ACT_SKY
        + _S_WINGBEAST_EV_LAND + _S_WINGBEAST_IDLE + _OWN_WINGED_BEAST_0 + _S_EAGLE_EV_SKY + _S_EAGLE_ACT
    ),
    # Round XXXIII
    "skeletal dragon": (
        _S_DRAGON_RETREAT + _S_DRAGON_RETREAT_SKY + _S_BONEDRAKE_EV + _S_BONEDRAKE_EV_GROUND + _S_BONEDRAKE_EV_WAR + _S_BONEDRAKE_ACT + _S_BONEDRAKE_IDLE
        + _S_DRAGON_EV_WAR + _S_DRAGON_EV + _S_WINGED_EV + _S_WINGED_EV_SKY + _S_WINGED_EV_SKY_WAR
        + _S_WINGED_ACT_SKY + _S_WINGED_EV_LAND + _S_WINGED_ACT + _S_WINGED_IDLE_CRAG + _S_WINGED_EV_WALLS
    ),
    "nine-tailed fox": (
        _S_BEAST_CORE + _S_FOX_EV + _S_FOX_EV_WAR + _S_FOX_ACT + _S_FOX_CALM + _S_FOX_IDLE
    ),
    "bubbling cauldron": (
        _S_CAULDRON_EV + _S_CAULDRON_ACT + _S_CAULDRON_IDLE + _S_ARTIFACT_EV_WAR
        + _S_ARTIFACT_EV_FLAME + _S_ARTIFACT_SEALED + _S_ARTIFACT_LIFE
    ),
    # Nothing this size bolts, stalks or freezes mid-step.
    "moss-backed giant tortoise": (
        _S_TORTOISE_EV + _S_TORTOISE_ACT + _S_TORTOISE_IDLE + _S_BEAST_IDLE + _S_BEAST_CALM_LIFE
        + _S_BEAST_CALM_SHORE + _S_STONE_DORMANT + _S_STONE_DORMANT_LIFE + _S_SLEEP + _S_SLEEP_LIFE + (
            "bellowing a warning", "turning at bay with a warning bellow", "standing alert with its head raised",
            "sniffing the air",
        )
    ),
    "mushroom creature": (
        _S_SMALL_CORE + _S_MUSHROOM_EV + _S_MUSHROOM_ACT + _OWN_GNOME_KIN_1 + _OWN_GNOME_KIN_2
    ),
    "bog sprite": (
        _S_SMALL_CORE + _S_FEY_ACT_AIR + _S_FEY_EV_AIR + _S_BOG_EV_SHORE + _S_BOG_ACT_SHORE
        + _OWN_WINGED_FEY_0 + _OWN_WINGED_FEY_1
    ),
    # The shared undead acts are a man-sized corpse's: a goblet, a locket, a coffin.
    "bone-cage colossus": (
        _S_UNDEAD_RETREAT + _S_CAGE_EV_WAR + _S_CAGE_EV_WALLS + _S_CAGE_EV + _S_CAGE_ACT + _S_CAGE_ACT_WALLS
        + _S_CAGE_IDLE_SKY + _S_UNDEAD_EV + _S_BONES_EV + _S_BONES_DORMANT + _S_UNDEAD_DORMANT + (
            "dragging a rusted chain", "standing sentinel", "tilting its head at a sound",
            "gathering a swirl of dust",
        )
    ),
    # Glass and porcelain do not smash barricades.
    "coloured-glass knight": (
        _S_GLASS_EV + _S_GLASS_ACT + _OWN_ANIMATED_2 + _OWN_ANIMATED_4 + (
            "staggering back from a knight swinging a heavy hammer", "cracking under a heavy blow",
            "splitting along a fresh crack in its body", "lurching to a stop mid-stride",
            "reassembling from scattered pieces", "turning its head in slow jerks",
            "pointing the way with an outstretched arm", "flexing stiff fingers", "standing guard",
            "tilting its head to study an intruder", "standing sentinel on a plinth",
            "kneeling in a posture of prayer", "flaring into motion with a surge of runes",
            "stepping out of a wall niche", "stepping through a shattered doorway",
            "patrolling a long corridor", "standing motionless under a coat of dust", "half-buried in rubble",
        )
    ),
    "porcelain court sentinel": (
        _S_PORCELAIN_EV + _S_PORCELAIN_ACT + _OWN_ANIMATED_0 + _OWN_ANIMATED_2 + _OWN_ANIMATED_4 + (
            "staggering back from a knight swinging a heavy hammer", "cracking under a heavy blow",
            "splitting along a fresh crack in its body", "lurching to a stop mid-stride",
            "reassembling from scattered pieces", "turning its head in slow jerks",
            "pointing the way with an outstretched arm", "flexing stiff fingers", "standing guard",
            "tilting its head to study an intruder", "standing sentinel on a plinth",
            "kneeling in a posture of prayer", "flaring into motion with a surge of runes",
            "stepping out of a wall niche", "stepping through a shattered doorway",
            "patrolling a long corridor", "standing motionless under a coat of dust", "half-buried in rubble",
        )
    ),
    # A bird has no teeth to bare and no bellow.
    "obsidian-feathered raven": (
        _S_RAVEN_EV + _S_RAVEN_EV_FLOOR + _S_RAVEN_EV_FLY + _S_RAVEN_EV_AIR + _S_RAVEN_ACT + _S_RAVEN_ACT_FLOOR
        + _S_RAVEN_ACT_AIR + _S_WINGBEAST_EV_SKY + _S_WINGBEAST_EV_SKY_WAR + _S_WINGBEAST_ACT_SKY
        + _S_WINGBEAST_EV_LAND + _S_WINGBEAST_IDLE + _S_BEAST_IDLE
        + _S_BEAST_CALM_SHORE + _S_STONE_DORMANT + _S_STONE_DORMANT_LIFE + _S_SLEEP + (
            "whirling round to face a sudden threat", "bolting in sudden alarm", "standing alert with its head raised",
            "turning to look back", "hunkering low against blowing sand", "pushing head-down through driving snow",
        )
    ),
    # Wicker has no stone to crack and no fists to smash with.
    "wicker harvest giant": (
        _S_CONSTRUCT_RETREAT + _S_WICKER_EV + _S_WICKER_ACT + _S_CONSTRUCT_DORMANT_LIFE + _OWN_ANIMATED_2 + (
            "sweeping a heavy arm in a wide arc", "stamping forward with broken arrows jutting from its body",
            "raising both fists high", "turning its head in slow jerks", "standing guard",
            "pointing the way with an outstretched arm",
            "tilting its head to study an intruder", "standing motionless under a coat of dust",
        )
    ),
    "antlered frost hound": (
        _S_BEAST_CORE + _S_GREAT_ACT_GROUND + _S_GREAT_EV_LIFE + _S_GREAT_ACT + _S_HOUND_EV_COLD + _S_HOUND_ACT_COLD
    ),
    "anglerfish-headed serpent": (
        _S_DRAGON_CORE + _S_SEA_ACT_DEEP + _S_SEA_EV_DEEP + _S_SEA_IDLE_DEEP + _S_STONE_DORMANT_DEEP
        + _S_ANGLER_EV_DEEP + _S_ANGLER_ACT_DEEP
    ),
    "brass owl": (
        _S_FALCON_RETREAT + _S_DRAGON_RETREAT_SKY + _S_CLOCK_OWL_EV_SKY + _S_CLOCK_OWL_ACT
        + _S_CLOCK_OWL_ACT_HOVER + _S_CLOCK_OWL_IDLE
        + _S_BRASS_FALCON_EV + _S_BRASS_FALCON_EV_WAR + _S_BRASS_FALCON_EV_ANY
        + _S_BRASS_FALCON_ACT_AIR + _S_BRASS_FALCON_ACT_SKY + _S_BRASS_FALCON_ACT
        + _S_CONSTRUCT_DORMANT + _S_CONSTRUCT_DORMANT_LIFE
    ),
    "flying carpet": _S_CARPET_EV_SKY + _S_CARPET_EV_WAR + _S_CARPET_ACT_SKY + _S_CARPET_IDLE + _S_CARPET_IDLE_GROUND,
    "giant toad": _S_BEAST_CORE + _S_GREAT_EV_LIFE + _S_TOAD_EV + _S_TOAD_ACT,
    "queen": (
        _S_FOLK_RETREAT + _S_QUEEN_EV + _S_QUEEN_EV_WAR + _S_QUEEN_ACT + _S_QUEEN_CALM + _S_QUEEN_IDLE
    ),
    "court jester": (
        _S_FOLK_RETREAT + _S_JESTER_EV + _S_JESTER_EV_FIRE + _S_JESTER_ACT + _S_JESTER_IDLE
    ),
    "fisher": (
        _S_FOLK_RETREAT + _S_FISHER_EV_SHORE + _S_FISHER_EV + _S_FISHER_ACT + _S_FISHER_ACT_SHORE + _S_FISHER_IDLE_SHORE
    ),
    "farmer": (
        _S_FARMER_EV + _S_FARMER_EV_GROUND + _S_FARMER_ACT + _S_FARMER_ACT_LIFE
        + _S_FARMER_IDLE + _S_FOLK_IDLE_LIFE
    ),
    "djinn": (
        _S_DJINN_RETREAT + _S_DJINN_EV + _S_DJINN_EV_WAR + _S_DJINN_EV_SKY + _S_DJINN_ACT_SKY + _S_DJINN_ACT + _S_DJINN_IDLE + _S_SPIRIT_IDLE
    ),
    "celestial guardian": (
        _S_GUARDIAN_RETREAT + _S_GUARDIAN_EV + _S_GUARDIAN_EV_WAR + _S_GUARDIAN_EV_SKY + _S_GUARDIAN_ACT_SKY + _S_GUARDIAN_ACT + _S_GUARDIAN_CALM
        + _S_GUARDIAN_IDLE + _S_SPIRIT_IDLE
    ),
    "river ferry": (
        _S_FERRY_EV_SHORE + _S_FERRY_ACT_SHORE + _S_VESSEL_DORMANT + _S_VESSEL_DORMANT_SHORE
        + _S_VESSEL_DORMANT_LIFE + _S_SHIP_IDLE_DOCK
    ),
    "hot-air balloon": (
        _S_AIRSHIP_EV_SKY + _S_AIRSHIP_ACT_SKY + _S_AIRSHIP_EV_ANY + _S_AIRSHIP_ACT_ANY + _S_VESSEL_IDLE
        + _S_AIRSHIP_DORMANT + _S_AIRSHIP_DORMANT_SKY + _S_VESSEL_DORMANT_LIFE + _S_VESSEL_DORMANT_GROUND
        + _S_BALLOON_EV + _S_BALLOON_ACT
    ),
    "dog sled": (
        _S_SLED_EV + _S_SLED_EV_WAR + _S_SLED_ACT + _S_SLED_IDLE + _S_DOGSLED_EV + _S_DOGSLED_ACT
    ),
    "reindeer sleigh": (
        _S_SLED_EV + _S_SLED_EV_WAR + _S_SLED_ACT + _S_SLED_IDLE + _S_SLEIGH_EV + _S_SLEIGH_ACT
    ),
    "vessel": _S_VESSEL_CORE,
    "sailing ship": (
        _S_VESSEL_CORE + _S_VESSEL_ACT_HULL + _S_SHIP_EV_SHORE + _S_SHIP_EV_SHORE_WAR + _S_SHIP_ACT_SHORE + _S_SHIP_IDLE_DOCK
    ),
    "flying ship": (
        _S_AIRSHIP_EV_SKY + _S_AIRSHIP_ACT_SKY + _S_AIRSHIP_EV_ANY + _S_AIRSHIP_ACT_ANY + _S_AIRSHIP_ACT_RIGGED
        + _S_AIRSHIP_EV_WAR
        + _S_VESSEL_IDLE + _S_AIRSHIP_DORMANT + _S_AIRSHIP_DORMANT_SKY + _S_AIRSHIP_FALL_SKY
        + _S_VESSEL_DORMANT_LIFE
        + _S_VESSEL_DORMANT_GROUND
    ),
    "land vehicle": (
        _S_VESSEL_CORE + _S_CART_ACT_GROUND + _S_CART_EV_GROUND + _S_CART_EV_GROUND_WAR
        + _S_CART_ACT_WALLS + _S_CART_ACT_FLOOR + _S_CART_IDLE_FLOOR + _S_SIEGE_EV_GROUND
        + _S_SIEGE_ACT_GROUND
    ),
    "artifact": (
        _S_ARTIFACT_EV + _S_ARTIFACT_EV_WAR + _S_ARTIFACT_ACT + _S_ARTIFACT_IDLE
        + _S_ARTIFACT_IDLE_WALLS + _S_ARTIFACT_EV_SHORE + _S_ARTIFACT_DORMANT + _S_ARTIFACT_EV2 + _S_ARTIFACT_EV_FLAME
        + _S_ARTIFACT_ACT2 + _S_ARTIFACT_EV_GROUND + _S_ARTIFACT_EV_COLD + _S_ARTIFACT_ACT_COLD
        + _S_ARTIFACT_EV_DEEP + _S_ARTIFACT_EV_DEEP_WAR
        + _S_ARTIFACT_ACT_DEEP + _S_ARTIFACT_DORMANT_DEEP + _S_ARTIFACT_WIELD + _S_ARTIFACT_WIELD_WAR
        + _S_ARTIFACT_GUARDED + _S_ARTIFACT_SEALED + _S_ARTIFACT_LIFE + _S_ARTIFACT_RUBBLE
        + _S_ARTIFACT_RUBBLE_WAR + _S_ARTIFACT_SKY
        + _S_ARTIFACT_EV_STONE_IDEAS + _S_ARTIFACT_EV_WATER_IDEAS
    ),
    "singing harp": (
        _S_HARP_EV + _S_HARP_ACT + _S_HARP_LIFE + _S_ARTIFACT_EV + _S_ARTIFACT_EV2 + _S_ARTIFACT_EV_FLAME
        + _S_ARTIFACT_WIELD + _S_ARTIFACT_ACT + _S_ARTIFACT_GUARDED + _S_ARTIFACT_SEALED + _S_ARTIFACT_IDLE
        + _S_ARTIFACT_DORMANT + _S_ARTIFACT_EV_DEEP + _S_ARTIFACT_EV_DEEP_WAR
        + _S_ARTIFACT_ACT_DEEP + _S_ARTIFACT_DORMANT_DEEP + _S_ARTIFACT_EV_SHORE
        + _S_ARTIFACT_EV_GROUND + _S_ARTIFACT_IDLE_WALLS + _S_ARTIFACT_ACT2
    ),
    "monument": (
        _S_ARTIFACT_EV + _S_ARTIFACT_EV_WAR + _S_ARTIFACT_EV2 + _S_ARTIFACT_EV_FLAME + _S_ARTIFACT_EV_GROUND
        + _S_ARTIFACT_EV_COLD + _S_ARTIFACT_ACT_COLD + _S_MONUMENT_ACT + _S_MONUMENT_IDLE + _S_MONUMENT_IDLE_LIFE
        + _S_ARTIFACT_DORMANT + _S_ARTIFACT_EV_DEEP + _S_ARTIFACT_EV_DEEP_WAR
        + _S_ARTIFACT_ACT_DEEP + _S_ARTIFACT_DORMANT_DEEP + _S_MONUMENT_WITNESS
        + _S_ARTIFACT_SEALED + _S_ARTIFACT_LIFE + _S_ARTIFACT_RUBBLE + _S_ARTIFACT_RUBBLE_WAR + _S_ARTIFACT_SKY
    ),
    "sword in the stone": (
        _S_ARTIFACT_EV + _S_ARTIFACT_EV_WAR + _S_ARTIFACT_EV2 + _S_ARTIFACT_EV_FLAME + _S_ARTIFACT_EV_GROUND
        + _S_ARTIFACT_EV_COLD + _S_ARTIFACT_ACT_COLD + _S_MONUMENT_ACT + _S_MONUMENT_IDLE + _S_MONUMENT_IDLE_LIFE
        + _S_ARTIFACT_DORMANT + _S_ARTIFACT_EV_DEEP + _S_ARTIFACT_EV_DEEP_WAR
        + _S_ARTIFACT_ACT_DEEP + _S_ARTIFACT_DORMANT_DEEP + _S_MONUMENT_WITNESS
        + _S_ARTIFACT_SEALED + _S_ARTIFACT_LIFE + _S_ARTIFACT_RUBBLE + _S_ARTIFACT_SKY + _S_SWORD_STONE
    ),
    "portal arch": (
        _S_ARTIFACT_EV + _S_ARTIFACT_EV_WAR + _S_ARTIFACT_EV2 + _S_ARTIFACT_EV_FLAME + _S_ARTIFACT_EV_GROUND
        + _S_ARTIFACT_EV_COLD + _S_ARTIFACT_ACT_COLD + _S_MONUMENT_ACT + _S_MONUMENT_IDLE + _S_MONUMENT_IDLE_LIFE
        + _S_ARTIFACT_DORMANT + _S_ARTIFACT_EV_DEEP + _S_ARTIFACT_EV_DEEP_WAR
        + _S_ARTIFACT_ACT_DEEP + _S_ARTIFACT_DORMANT_DEEP + _S_MONUMENT_WITNESS
        + _S_ARTIFACT_SEALED + _S_ARTIFACT_LIFE + _S_ARTIFACT_RUBBLE + _S_ARTIFACT_RUBBLE_WAR
        + _S_ARTIFACT_SKY + _S_PORTAL
    ),
    "weeping idol": (
        _S_ARTIFACT_EV + _S_ARTIFACT_EV_WAR + _S_ARTIFACT_EV2 + _S_ARTIFACT_EV_FLAME + _S_ARTIFACT_EV_GROUND
        + _S_ARTIFACT_EV_COLD + _S_ARTIFACT_ACT_COLD + _S_MONUMENT_ACT + _S_MONUMENT_IDLE + _S_MONUMENT_IDLE_LIFE
        + _S_ARTIFACT_DORMANT + _S_ARTIFACT_EV_DEEP + _S_ARTIFACT_EV_DEEP_WAR
        + _S_ARTIFACT_ACT_DEEP + _S_ARTIFACT_DORMANT_DEEP + _S_MONUMENT_WITNESS
        + _S_ARTIFACT_SEALED + _S_ARTIFACT_LIFE + _S_ARTIFACT_RUBBLE + _S_ARTIFACT_RUBBLE_WAR
        + _S_ARTIFACT_SKY + _S_IDOL_WAR
    ),
    "animated": _S_CONSTRUCT_CORE + _OWN_ANIMATED_0 + _OWN_ANIMATED_1 + _OWN_ANIMATED_2 + _OWN_ANIMATED_3 + _OWN_ANIMATED_4,
    "golem": _S_CONSTRUCT_CORE + _OWN_GOLEM_0 + _OWN_GOLEM_1 + _OWN_GOLEM_2 + _OWN_GOLEM_3 + _OWN_GOLEM_4,
    "giant": _S_GIANT_CORE + _OWN_GIANT_0 + _OWN_GIANT_1 + _OWN_GIANT_2 + _OWN_GIANT_3 + _OWN_GIANT_4 + _OWN_GIANT_5,
    "troll": _S_GIANT_CORE + _OWN_TROLL_0 + _OWN_TROLL_1 + _OWN_TROLL_2 + _OWN_TROLL_3 + _OWN_TROLL_4,
    "ogre-kin": _S_GIANT_CORE + _OWN_OGRE_KIN_0 + _OWN_OGRE_KIN_1 + _OWN_OGRE_KIN_2 + _OWN_OGRE_KIN_3 + _OWN_OGRE_KIN_4,
    "goblinoid": _S_SMALL_CORE + _OWN_GOBLINOID_0 + _OWN_GOBLINOID_1 + _OWN_GOBLINOID_2 + _OWN_GOBLINOID_3 + _OWN_GOBLINOID_4,
    "gnome-kin": _S_SMALL_CORE + _OWN_GNOME_KIN_0 + _OWN_GNOME_KIN_1 + _OWN_GNOME_KIN_2 + _OWN_GNOME_KIN_3,
    "fire elemental": _S_SPIRIT_EV + _S_SPIRIT_EV_WAR + _S_SPIRIT_ACT + _S_SPIRIT_IDLE + _S_SPIRIT_ACT_GROUND + _S_SPIRIT_EV2 + _S_SPIRIT_ACT2 + _S_SPIRIT_EV_LIFE + _S_SPIRIT_ACT_LIFE + _S_SPIRIT_ACT_SHORE + _OWN_FIRE_ELEMENTAL_0 + _OWN_FIRE_ELEMENTAL_1 + _OWN_ELEMENTAL_0,
    "water elemental": _S_SPIRIT_EV + _S_SPIRIT_EV_WAR + _S_SPIRIT_ACT + _S_SPIRIT_IDLE + _S_SPIRIT_ACT_GROUND + _S_SPIRIT_EV2 + _S_SPIRIT_ACT2 + _S_SPIRIT_EV_LIFE + _S_SPIRIT_ACT_LIFE + _S_SPIRIT_ACT_SHORE + _OWN_WATER_ELEMENTAL_0 + _OWN_WATER_ELEMENTAL_1 + _OWN_ELEMENTAL_0,
    "air elemental": _S_SPIRIT_EV + _S_SPIRIT_EV_WAR + _S_SPIRIT_ACT + _S_SPIRIT_IDLE + _S_SPIRIT_ACT_GROUND + _S_SPIRIT_EV2 + _S_SPIRIT_ACT2 + _S_SPIRIT_EV_LIFE + _S_SPIRIT_ACT_LIFE + _S_SPIRIT_ACT_SHORE + _OWN_AIR_ELEMENTAL_0 + _OWN_AIR_ELEMENTAL_1 + _OWN_ELEMENTAL_0,
    "storm elemental": _S_SPIRIT_EV + _S_SPIRIT_EV_WAR + _S_SPIRIT_ACT + _S_SPIRIT_IDLE + _S_SPIRIT_ACT_GROUND + _S_SPIRIT_EV2 + _S_SPIRIT_ACT2 + _S_SPIRIT_EV_LIFE + _S_SPIRIT_ACT_LIFE + _S_SPIRIT_ACT_SHORE + _OWN_STORM_ELEMENTAL_0 + _OWN_STORM_ELEMENTAL_1 + _OWN_STORM_ELEMENTAL_2 + _OWN_ELEMENTAL_0,
    "ice elemental": _S_SPIRIT_EV + _S_SPIRIT_EV_WAR + _S_SPIRIT_ACT + _S_SPIRIT_IDLE + _S_SPIRIT_ACT_GROUND + _S_SPIRIT_EV2 + _S_SPIRIT_ACT2 + _S_SPIRIT_EV_LIFE + _S_SPIRIT_ACT_LIFE + _S_SPIRIT_ACT_SHORE + _OWN_ICE_ELEMENTAL_0 + _OWN_ICE_ELEMENTAL_1 + _OWN_ICE_ELEMENTAL_2 + _OWN_ELEMENTAL_0,
    "earth elemental": _S_SPIRIT_EV + _S_SPIRIT_EV_WAR + _S_SPIRIT_ACT + _S_SPIRIT_IDLE + _S_SPIRIT_ACT_GROUND + _S_SPIRIT_EV2 + _S_SPIRIT_ACT2 + _S_SPIRIT_EV_LIFE + _S_SPIRIT_ACT_LIFE + _S_SPIRIT_ACT_SHORE + _OWN_EARTH_ELEMENTAL_0 + _OWN_EARTH_ELEMENTAL_1 + _OWN_EARTH_ELEMENTAL_2 + _OWN_ELEMENTAL_0,
    "magma elemental": _S_SPIRIT_EV + _S_SPIRIT_EV_WAR + _S_SPIRIT_ACT + _S_SPIRIT_IDLE + _S_SPIRIT_ACT_GROUND + _S_SPIRIT_EV2 + _S_SPIRIT_ACT2 + _S_SPIRIT_EV_LIFE + _S_SPIRIT_ACT_LIFE + _S_SPIRIT_ACT_SHORE + _OWN_MAGMA_ELEMENTAL_0 + _OWN_MAGMA_ELEMENTAL_1 + _OWN_ELEMENTAL_0,
    "will-o'-wisp": _S_SPIRIT_EV + _S_SPIRIT_EV_WAR + _S_SPIRIT_ACT + _S_SPIRIT_IDLE + _S_SPIRIT_ACT_GROUND + _S_SPIRIT_EV2 + _S_SPIRIT_ACT2 + _S_SPIRIT_EV_LIFE + _S_SPIRIT_ACT_LIFE + _S_SPIRIT_ACT_SHORE + _OWN_WILL_O_WISP_0 + _OWN_WILL_O_WISP_1,
    "sylph": _S_SPIRIT_EV + _S_SPIRIT_EV_WAR + _S_SPIRIT_ACT + _S_SPIRIT_IDLE + _S_SPIRIT_ACT_GROUND + _S_SPIRIT_EV2 + _S_SPIRIT_ACT2 + _S_SPIRIT_EV_LIFE + _S_SPIRIT_ACT_LIFE + _S_SPIRIT_ACT_SHORE + _OWN_SYLPH_0,
    "undine": _S_SPIRIT_EV + _S_SPIRIT_EV_WAR + _S_SPIRIT_ACT + _S_SPIRIT_IDLE + _S_SPIRIT_ACT_GROUND + _S_SPIRIT_EV2 + _S_SPIRIT_ACT2 + _S_SPIRIT_EV_LIFE + _S_SPIRIT_ACT_LIFE + _S_SPIRIT_ACT_SHORE + _OWN_UNDINE_0 + _OWN_UNDINE_1,
    "forest spirit": _S_SPIRIT_EV + _S_SPIRIT_EV_WAR + _S_SPIRIT_ACT + _S_SPIRIT_IDLE + _S_SPIRIT_ACT_GROUND + _S_SPIRIT_EV2 + _S_SPIRIT_ACT2 + _S_SPIRIT_EV_LIFE + _S_SPIRIT_ACT_LIFE + _S_SPIRIT_ACT_SHORE + _OWN_FOREST_SPIRIT_0 + _OWN_FOREST_SPIRIT_1,
}


TIER_WEIGHTS: dict[str, float] = {"event": 3.0, "activity": 1.0, "idle": 0.25}


# ---------------------------------------------------------------------------
# Relations
# ---------------------------------------------------------------------------

RELATION_POOL: tuple[str, ...] = (
    "attacking", "hunting", "fleeing from", "facing", "watching", "ignoring", "guarding",
    "riding", "creeping toward", "looming over", "towering over", "bowing before", "duelling",
    "protecting", "stalking", "confronting", "parleying with", "following", "hiding from",
    "leading", "taming", "healing", "challenging", "charging at", "approaching",
    "dwarfed by", "side by side with", "just out of reach of",
    "cornering",
)
RELATION_POSITION_POOL: tuple[str, ...] = (
    "from behind", "from above", "from below", "in the background", "in the foreground",
    "at a distance", "directly ahead", "alongside", "to one side", "close alongside",
    "in the middle distance",
)

# ---------------------------------------------------------------------------
# Labels
# ---------------------------------------------------------------------------

_BEASTLY = ("dragon", "mythic beast")
_PEOPLE = ("giant-kin", "small folk", "hybrid folk", "folk")


def _labels(**by_kind: str) -> dict[str, str]:
    """Expand ``beasts=`` and ``people=`` shorthands into per-kind labels."""
    out: dict[str, str] = {}
    for key, label in by_kind.items():
        if key == "beasts":
            out.update({kind: label for kind in _BEASTLY})
        elif key == "people":
            out.update({kind: label for kind in _PEOPLE})
        else:
            out[key.replace("_", " ")] = label
    return out


LABELS: dict[str, dict[str, str]] = {
    "subkind": _labels(dragon="Dragon type", mythic_beast="Beast type", people="Folk type",
                       spirit_or_elemental="Spirit type", undead="Undead type",
                       construct="Construct type", structure="Structure type",
                       vessel="Vessel type", artifact="Artifact type"),
    "scale": _labels(beasts="Size", people="Size", undead="Size"),
    "condition": _labels(beasts="Age and state", people="State", undead="Decay and state"),
    "form": _labels(beasts="Body plan", people="Build", spirit_or_elemental="Shape",
                    undead="Frame", construct="Body", structure="Silhouette", vessel="Hull",
                    artifact="Object shape"),
    "material": _labels(dragon="Scales", mythic_beast="Hide or coat", people="Garb",
                        spirit_or_elemental="Substance", undead="Remains and garb",
                        construct="Material", structure="Stonework", vessel="Timber",
                        artifact="Substance"),
    "primary_color": _labels(dragon="Scale colour", mythic_beast="Coat colour", people="Garb colour",
                             spirit_or_elemental="Colour", undead="Colour", construct="Colour",
                             structure="Stone colour", vessel="Hull colour", artifact="Colour"),
    "markings": _labels(beasts="Patterning", people="Heraldry and paint", structure="Banners and carving",
                        vessel="Livery", artifact="Ornament"),
    "appendages": _labels(beasts="Horns, wings and tails", people="Worn and grown features",
                          structure="Towers and walls", vessel="Masts and rigging",
                          artifact="Projections"),
    "emitters": _labels(beasts="Inner fire and magic", people="Magic", spirit_or_elemental="Core",
                        undead="Unnatural light", construct="Rune light", structure="Lights",
                        vessel="Lanterns", artifact="Magic"),
    "emitter_color": _labels(beasts="Magic colour", people="Magic colour", artifact="Magic colour"),
    "armament": _labels(beasts="Natural weapons", people="Weapons", undead="Weapons",
                        construct="Weapons", structure="Defences", vessel="Weapons"),
    "sensors": _labels(beasts="Eyes", people="Eyes", undead="Eyes", construct="Eyes", vessel="Lookout"),
    "aperture": _labels(beasts="Maw", people="Face", undead="Face", construct="Face",
                        structure="Gateway", vessel="Hatch", artifact="Opening"),
    "extras": _labels(beasts="Trappings", people="Carried gear", undead="Remnants",
                      structure="Other features", vessel="Cargo", artifact="Setting"),
}

# ---------------------------------------------------------------------------
# Placement and place state (0.8.0)
# ---------------------------------------------------------------------------

#: Placement says where the first subject is *in the place* -- how far off, beside
#: what -- and never where it sits in the picture. Pose and heading stay the act's.
_STG_SOME = ("some distance away",)
_STG_WILDS = _STG_SOME + (
    "far off across the open ground", "on a low rise a little way off",
    "at the foot of a rocky outcrop", "partway along a winding track",
    "on the far side of a shallow gully", "beside a lone weathered boulder",
)
_STG_FOREST = _STG_SOME + (
    "at the edge of a small clearing", "between two massive trunks", "beside a fallen trunk",
    "some way off along a path through the trees", "at the foot of a moss-covered bank",
)
_STG_MOUNTAIN = _STG_SOME + (
    "on a narrow ledge above the path", "partway up a steep boulder-strewn slope",
    "far off along the ridge", "beside a cairn of piled stones", "at the foot of a sheer rock face",
)
_STG_SHORE = _STG_SOME + (
    "at the water's edge", "far along the shoreline", "on a flat rock just above the water",
    "on a low rise back from the shore", "beside a tangle of driftwood",
)
_STG_UNDERWATER = _STG_SOME + (
    "far off across the sea floor", "beside a towering pinnacle of rock",
    "at the edge of a deep drop-off", "partly screened by swaying weed",
)
_STG_SKY = _STG_SOME + (
    "far off across the open sky", "near a drifting bank of cloud",
    "between two towering banks of cloud", "high above the cloud tops",
)
_STG_UNDERGROUND = _STG_SOME + (
    "at the far end of the chamber", "on a broad ledge above the floor",
    "beside a thick stone column", "at the top of a short slope of rubble",
    "in the mouth of a side passage",
)
_STG_SETTLEMENT = _STG_SOME + (
    "in front of a weathered stone wall", "beside a stack of barrels and crates",
    "at the top of a short flight of steps", "at the far side of the open space",
)
_STG_INTERIOR = (
    "at the far end of the room", "in a far corner of the room", "against the back wall",
    "just inside the doorway", "beside a heavy stone pillar", "partway up a broad stair",
)
_STG_OTHERWORLD = _STG_SOME + (
    "far off across the barren ground", "beside a lone standing stone", "on a low rise",
    "at the edge of a deep chasm",
)
_STG_DECK = (
    "some distance away", "up in the bow", "beside the main mast", "at the far end of the deck",
    "against the ship's railing", "on the raised afterdeck",
)
STAGING_POOLS: dict[str, tuple[str, ...]] = {
    "wilds": _STG_WILDS,
    "ancient oak forest": _STG_FOREST,
    "enchanted forest glade": _STG_FOREST,
    "bramble-choked valley": _STG_FOREST,
    "towering bamboo forest": _STG_SOME + (
        "half-hidden among the bamboo stalks", "some way off along a mossy path",
        "at the edge of a small clearing", "beside a moss-covered boulder",
    ),
    "forest of giant mushrooms": _STG_SOME + (
        "between two towering mushroom stalks", "beside a ring of smaller mushrooms",
        "some way off along a mossy path", "at the foot of a towering mushroom",
    ),
    "valley of colossal dragon bones": _STG_SOME + (
        "between two towering ribs", "beneath the jaws of a colossal dragon skull",
        "beside a half-buried vertebra", "on a low rise a little way off",
    ),
    "desert of shifting dunes": _STG_SOME + (
        "on the crest of a far dune", "in the hollow between two dunes", "far off across the sand",
        "beside a wind-carved rock spire",
    ),
    "high mountain pass": _STG_MOUNTAIN,
    "snowbound mountain peak": _STG_MOUNTAIN,
    "glacier valley": _STG_MOUNTAIN,
    "waterside": _STG_SHORE,
    "reed marsh": _STG_SOME + (
        "half-hidden among the tall reeds", "on a hummock of firmer ground",
        "far off across the marsh", "at the water's edge",
    ),
    "mangrove fen": _STG_SOME + (
        "among the tangled mangrove roots", "on a hummock of firmer ground",
        "far off across the fen", "at the water's edge",
    ),
    "frozen lake shore": _STG_SOME + (
        "out on the frozen lake", "at the edge of the ice", "far along the shoreline",
        "beside a tangle of driftwood",
    ),
    "underwater": _STG_UNDERWATER,
    "sunken temple ruins": _STG_UNDERWATER + (
        "among the toppled columns", "beside a fallen carved idol",
    ),
    "drowned city streets": _STG_UNDERWATER + (
        "among the toppled columns", "in the mouth of a ruined doorway",
    ),
    "sky": _STG_SKY,
    "floating island archipelago": _STG_SKY + (
        "on the rim of a floating island", "beside a waterfall spilling off an island's edge",
    ),
    "wind-carved stone spire above the clouds": _STG_SOME + (
        "at the wind-scoured edge of the spire", "on a narrow shelf of wind-worn rock",
        "partway up steps cut into the rock",
    ),
    "chained floating citadel rampart": _STG_SOME + (
        "beside a crenellated parapet", "at the foot of a round stone turret",
        "at the top of a stair along the rampart",
    ),
    "sky-dock lashed to a drifting crag": _STG_SOME + (
        "at the outer end of the pier", "beside a wooden loading crane", "beside a coil of thick mooring rope",
    ),
    "cataract spilling off a sky island": _STG_SOME + (
        "on a wet rock shelf above the drop", "at the edge of the falling water",
        "at the foot of a mossy rock face",
    ),
    "giant ribcage reef": _STG_UNDERWATER + ("beside a huge sea-worn skull",),
    "flooded bell tower": _STG_SOME + (
        "on a sunken timber landing", "among fallen roof beams", "at the foot of drowned stone steps",
    ),
    "thermal vent field of black chimneys": _STG_UNDERWATER + ("at the edge of a smoking fissure",),
    "bioluminescent pearl grotto": _STG_UNDERWATER + ("beneath a low arch of pale stone",),
    "arched stone aqueduct": _STG_SETTLEMENT + ("beside a fallen keystone block",),
    "sunken bathhouse courtyard": _STG_SOME + (
        "at the top of a short flight of steps", "in front of a weathered stone wall",
        "beside a stone bathing bench",
    ),
    "artificer's clock-tower workshop": (
        "at the far end of the room", "in a far corner of the room", "just inside the doorway",
        "beneath a slanting timber rafter",
    ),
    "mirror-still salt sea of reflections": _STG_SOME + (
        "far off across the gleaming flats", "on a pale crust just above the still water",
        "beside a low ridge of salt",
    ),
    "endless stepped brass-gear terrace": _STG_SOME + (
        "on a broad landing above a flight of steps", "beside a thick upright iron axle",
        "at the foot of a long flight of steps",
    ),
    "forest of towering glass trees": _STG_SOME + (
        "at the edge of a small clearing", "some way off along a glittering path", "beside a cracked glass stump",
    ),
    "slender silver bridge over a bottomless chasm": _STG_SOME + (
        "at the crown of the bridge", "at the near end of the bridge", "beside a carved silver post",
    ),
    "underground": _STG_UNDERGROUND,
    "settlement": _STG_SETTLEMENT,
    "village of mushroom-capped cottages": _STG_SOME + (
        "in front of a round cottage door", "at the foot of a towering mushroom",
        "partway along a path of flat stones", "beside a stack of barrels and crates",
    ),
    "harbour town quay": _STG_SETTLEMENT + ("at the far end of the quay", "beside a stack of lobster pots"),
    "bustling night market": _STG_SOME + (
        "between two market stalls", "at the far end of a row of stalls",
        "at the top of a short flight of steps", "at the far side of the open space",
    ),
    "canal city of arched bridges": _STG_SETTLEMENT + (
        "at the foot of an arched bridge", "at the edge of the canal",
    ),
    "weathered ship deck at sea": _STG_DECK,
    "cobbled market square": _STG_SETTLEMENT + ("at the far side of the square", "between two market stalls"),
    "gladiatorial arena": _STG_SOME + (
        "at the far side of the arena floor", "near the arena wall", "in front of a weathered stone wall",
        "at the top of a short flight of steps",
    ),
    "tournament jousting field": _STG_SOME + (
        "at the far end of the lists", "beside the tilt barrier", "far off across the open ground",
        "beside a stack of barrels and crates",
    ),
    "elven treetop village": _STG_SOME + (
        "out on a rope bridge between the trees", "on a platform high in the branches",
        "at the top of a short flight of steps", "beside a stack of barrels and crates",
    ),
    "castle courtyard": _STG_SETTLEMENT + ("beside the courtyard well", "at the foot of the keep steps"),
    "interior": _STG_INTERIOR,
    "otherworld": _STG_OTHERWORLD,
    "fairy ring glade": _STG_SOME + (
        "at the edge of the fairy ring", "beside a moss-covered stump", "at the edge of the trees",
        "on the far side of the glade",
    ),
    "astral void between worlds": _STG_SOME + (
        "far off in the open void", "beside a drifting shard of rock",
        "between two slowly turning islets of stone", "far out among the drifting stars",
    ),
    "blazing elemental plane": _STG_SOME + (
        "far off across the burning plain", "on a spur of black rock",
        "beside a fissure spilling flame", "at the edge of a lava channel",
    ),
    "frozen realm of the frost giants": _STG_MOUNTAIN + (
        "beside a jagged spire of ice", "far off across the ice field",
    ),
}

#: Night over an open-air place.
_ASP_NIGHT = ("at night", "at night in the rain", "under a full moon")
#: Place state: weather, season, night, and what has happened to the place. Never any
#: other hour and never the light -- those belong to Stylebook.
_ASP_RAIN = ("in driving rain", "in a thin cold drizzle")
_ASP_SKY = _ASP_RAIN + ("beneath a gathering storm", "in a gusting wind", "in swirling snow", "in a howling gale") + _ASP_NIGHT + (
    "under a night sky streaked with falling stars",
)
_ASP_SNOW = ("under a fresh fall of snow", "under a hard frost")
_ASP_COLD = ("in the teeth of a blizzard", "in deep drifts of snow")
_ASP_SEASON = (
    "strewn with fallen autumn leaves", "carpeted in spring wildflowers",
    "thick with lush summer growth", "in the bare grip of winter",
)
_ASP_GROUND = (
    "scorched by a recent wildfire", "littered with the wreckage of a battle",
    "churned to mud by many hooves", "strewn with fallen rock from a recent rockslide",
    "strewn with shattered siege timbers",
)
_ASP_DRY = ("in a fierce sandstorm", "half-buried in drifted sand")
_ASP_SHORE = (
    "at a low tide that has bared the rocks", "battered by a heavy surf",
    "swollen with spring floodwater", "strewn with storm-tossed wreckage",
)
_ASP_ROOM = (
    "freshly ransacked", "thick with cobwebs", "barricaded with stacked furniture",
    "strewn with the debris of a struggle", "with rainwater pooled across the floor", "under repair, with scaffolding along one wall",
)
_ASP_FEAST = ("decked out for a feast",)
_ASP_CAVE = (
    "half-flooded", "partly collapsed, with fallen rock across the floor", "hung with old cobwebs",
    "strewn with old bones", "littered with the wreckage of a battle", "dripping with water from above",
)
_ASP_DEEP = (
    "swept by a strong current", "strewn with wreckage from a recent storm",
    "overgrown with fresh weed", "littered with broken shells", "stirred by a slow swell",
    "carpeted in drifting sand", "scattered with fallen masonry",
)
_ASP_TOWN = (
    "decked with festival bunting", "strewn with the debris of a riot", "scorched by a recent fire",
    "busy with a market-day crowd", "strewn with shattered siege timbers",
)
_ASP_DECK = (
    "awash with seawater", "littered with snapped rigging", "scorched by a recent boarding fight",
    "crowded with lashed-down cargo",
)
ASPECT_POOLS: dict[str, tuple[str, ...]] = {
    "weathered ship deck at sea": _ASP_SKY + _ASP_DECK,
    "grand palace ballroom": _ASP_ROOM + _ASP_FEAST,
    "castle kitchen": _ASP_ROOM + _ASP_FEAST,
    "wilds": _ASP_SKY + _ASP_SNOW + _ASP_COLD + _ASP_SEASON + _ASP_GROUND + _ASP_DRY,
    "volcanic ashlands": _ASP_SKY + _ASP_GROUND + _ASP_DRY + ("dusted with fresh volcanic ash",),
    "waterside": _ASP_SKY + _ASP_SNOW + _ASP_COLD + _ASP_SEASON + _ASP_SHORE,
    "underwater": _ASP_DEEP,
    "sky": _ASP_SKY,
    "floating island archipelago": _ASP_SKY + _ASP_SNOW + _ASP_SEASON,
    "underground": _ASP_CAVE,
    "settlement": _ASP_SKY + _ASP_SNOW + _ASP_SEASON + _ASP_TOWN,
    "interior": _ASP_ROOM,
    "royal throne room": _ASP_ROOM + _ASP_FEAST,
    "castle great hall": _ASP_ROOM + _ASP_FEAST,
    "tavern common room": _ASP_ROOM + _ASP_FEAST,
    "otherworld": _ASP_SKY + _ASP_SNOW + _ASP_COLD + ("strewn with old bones", "torn by a fresh rift"),
    "fairy ring glade": _ASP_SKY + _ASP_SNOW + _ASP_SEASON + ("ringed with fresh toadstools",),
    "astral void between worlds": (
        "strewn with drifting rubble", "torn by a jagged rift",
        "littered with the wreckage of a shattered world", "crossed by a slow drift of stardust",
        "crackling with a storm of wild magic", "scattered with the fragments of a fallen star",
    ),
    "blazing elemental plane": (
        "under a rain of falling cinders", "torn by fresh lava fissures", "swept by a howling firestorm",
        "half-buried in drifted ash", "cracked by recent quakes", "strewn with blackened bones",
    ),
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
    "appendage_count": APPENDAGE_COUNT_POOLS,
    "emitter_count": EMITTER_COUNT_POOLS,
    "armament_count": ARMAMENT_COUNT_POOLS,
    "sensor_count": SENSOR_COUNT_POOLS,
    SITUATION_FIELD: SITUATION_POOLS,
    RELATION_FIELD: {POOL_DEFAULT_KEY: RELATION_POOL},
    RELATION_POSITION_FIELD: {POOL_DEFAULT_KEY: RELATION_POSITION_POOL},
}


# ---------------------------------------------------------------------------
# Relations: roles and rules
# ---------------------------------------------------------------------------

KIND_CAPABILITIES: dict[str, frozenset[str]] = {
    "dragon": frozenset({"agent", "mobile", "massive", "mount", "target"}),
    "mythic beast": frozenset({"agent", "mobile", "mount", "target"}),
    "giant-kin": frozenset({"agent", "mobile", "massive", "sapient", "target"}),
    "small folk": frozenset({"agent", "mobile", "sapient", "rider", "target"}),
    "hybrid folk": frozenset({"agent", "mobile", "sapient", "rider", "target"}),
    "folk": frozenset({"agent", "mobile", "sapient", "rider", "target"}),
    "spirit or elemental": frozenset({"agent", "mobile", "target"}),
    "undead": frozenset({"agent", "mobile", "rider", "target"}),
    "construct": frozenset({"agent", "mobile", "target"}),
    "structure": frozenset({"massive", "target"}),
    "vessel": frozenset({"mobile", "massive", "target"}),
    "artifact": frozenset(),
}

RELATION_ROLES: dict[str, tuple[frozenset[str], frozenset[str]]] = {
    "attacking": (frozenset({"agent"}), frozenset({"target"})),
    "hunting": (frozenset({"mobile", "agent"}), frozenset({"mobile"})),
    "fleeing from": (frozenset({"mobile"}), frozenset({"agent"})),
    "facing": (frozenset({"agent"}), frozenset()),
    "watching": (frozenset({"agent"}), frozenset()),
    "ignoring": (frozenset({"agent"}), frozenset({"agent"})),
    "guarding": (frozenset({"agent"}), frozenset()),
    "riding": (frozenset({"rider"}), frozenset({"mount"})),
    # Stealth is intent: a balloon moves, but it does not stalk.
    "creeping toward": (frozenset({"mobile", "agent"}), frozenset()),
    "looming over": (frozenset({"massive"}), frozenset()),
    "towering over": (frozenset({"massive"}), frozenset()),
    "bowing before": (frozenset({"sapient"}), frozenset({"agent"})),
    "duelling": (frozenset({"sapient"}), frozenset({"sapient"})),
    "protecting": (frozenset({"agent"}), frozenset()),
    "stalking": (frozenset({"mobile", "agent"}), frozenset({"mobile"})),
    "confronting": (frozenset({"agent"}), frozenset({"agent"})),
    "parleying with": (frozenset({"sapient"}), frozenset({"sapient"})),
    "following": (frozenset({"mobile"}), frozenset({"mobile"})),
    "hiding from": (frozenset({"mobile", "agent"}), frozenset({"agent"})),
    "leading": (frozenset({"sapient"}), frozenset({"mobile"})),
    "taming": (frozenset({"sapient"}), frozenset({"mount"})),
    "healing": (frozenset({"sapient"}), frozenset({"agent"})),
    "challenging": (frozenset({"agent"}), frozenset({"agent"})),
    "charging at": (frozenset({"mobile"}), frozenset()),
    "approaching": (frozenset({"mobile"}), frozenset()),
    # What a sleeping, stone or ruined thing can still be to another.
    "dwarfed by": (frozenset(), frozenset({"massive"})),
    "side by side with": (frozenset(), frozenset()),
    "just out of reach of": (frozenset(), frozenset({"agent"})),
    "cornering": (frozenset({"agent", "mobile"}), frozenset({"mobile"})),
}

#: A rider sits on the mount: only a position that can be true of that reads.
_RIDING_POSITIONS: tuple[str, ...] = (
    "from behind", "from below", "in the background", "at a distance", "directly ahead",
    "to one side", "in the middle distance", "in the foreground",
)
#: What only a creature turned to stone can be doing. Stated plainly ("wreathed in
#: creeping ivy") and made true by the condition: a stone act requires the
#: petrified condition, and every other condition excludes it. Worded as its own
#: petrification, it read "a petrified boar is standing petrified"; left to chance,
#: a live ogre was "wreathed in creeping ivy".
_STONE_ACTS: tuple[str, ...] = (
    "standing locked mid-roar", "streaked with lichen and weather", "standing with a cracked stony flank",
    "crumbling at one edge", "wreathed in creeping ivy", "sprouting a young tree from one cracked flank",
    "crusted with sea growth on the seabed",
)
_LIVING_CONDITIONS: tuple[str, ...] = tuple(
    value for key in ("dragon", "mythic beast", "giant-kin") for value in CONDITION_POOLS[key]
    if value != "petrified"
)

CONSTRAINTS: tuple[ConstraintRule, ...] = (
    ConstraintRule(
        type=RULE_REQUIRE, field=f"entity*.{SITUATION_FIELD}", values=_STONE_ACTS,
        requires_field="entity*.condition", requires_values=("petrified",),
        reason="only a creature turned to stone does nothing but weather",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field="entity*.condition", values=tuple(dict.fromkeys(_LIVING_CONDITIONS)),
        excludes_field=f"entity*.{SITUATION_FIELD}", excludes_values=_STONE_ACTS,
        reason="a living creature is not weathering like stone",
    ),
    *(
        ConstraintRule(
            type=RULE_EXCLUDE, field=RELATION_ANY, value=relation,
            excludes_field=RELATION_ANY_POSITION, excludes_values=("from below",),
            reason="a thing that towers over another is not below it",
        )
        for relation in ("towering over", "looming over")
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field=RELATION_ANY, value="riding",
        excludes_field=RELATION_ANY_POSITION, excludes_values=_RIDING_POSITIONS,
        reason="a rider sits on the mount it is riding",
    ),
)


# ---------------------------------------------------------------------------
# Places: what each one affords, and how a body can stand in it
# ---------------------------------------------------------------------------
#
# ``ground`` natural footing; ``floor`` anything to stand on; ``structure`` built
# surroundings; ``shoreline`` water with air above it; ``submerged`` under water;
# ``sky`` room to fly; ``cloud-deck`` above the clouds; ``void`` the starry void
# between worlds; ``dock`` a berth for a ship; ``vast`` room for something huge;
# ``sunlight``, ``cold``, ``heat``, ``dust``, ``life``, ``dark``. ``gravity`` and
# ``air`` are derived below.

PLACE_AFFORDANCES: dict[str, frozenset[str]] = {
    # --- bands ---
    "wilds": frozenset({"ground", "floor", "sky", "vast", "sunlight"}),
    "waterside": frozenset({"ground", "floor", "sky", "vast", "sunlight", "shoreline"}),
    "underwater": frozenset({"submerged"}),
    "sky": frozenset({"sky", "vast", "sunlight"}),
    "underground": frozenset({"ground", "floor", "dark"}),
    "settlement": frozenset({"ground", "floor", "structure", "sky", "sunlight"}),
    "interior": frozenset({"floor", "structure"}),
    "otherworld": frozenset({"ground", "floor", "sky", "vast"}),
    # --- wilds ---
    "ancient oak forest": frozenset({"ground", "floor", "sky", "vast", "sunlight", "life"}),
    "enchanted forest glade": frozenset({"ground", "floor", "sky", "vast", "sunlight", "life"}),
    "valley of colossal dragon bones": frozenset({"ground", "floor", "sky", "vast", "sunlight", "open-ground"}),
    "village of mushroom-capped cottages": frozenset({
        "ground", "floor", "structure", "sky", "sunlight", "life", "open-ground",
    }),
    "windswept moorland": frozenset({"ground", "floor", "sky", "vast", "sunlight", "life", "open-ground"}),
    "rolling highland hills": frozenset({"ground", "floor", "sky", "vast", "sunlight", "life", "open-ground"}),
    "high mountain pass": frozenset({"ground", "floor", "sky", "vast", "sunlight", "cold"}),
    "snowbound mountain peak": frozenset({"ground", "floor", "sky", "vast", "sunlight", "cold"}),
    "glacier valley": frozenset({"ground", "floor", "sky", "vast", "sunlight", "cold"}),
    "red sandstone canyon": frozenset({"ground", "floor", "sky", "vast", "sunlight", "dust"}),
    "desert of shifting dunes": frozenset({"ground", "floor", "sky", "vast", "sunlight", "dust", "open-ground"}),
    "salt-crusted wasteland": frozenset({"ground", "floor", "sky", "vast", "sunlight", "dust", "open-ground"}),
    "volcanic ashlands": frozenset({"ground", "floor", "sky", "vast", "sunlight", "dust", "heat"}),
    "petrified forest": frozenset({"ground", "floor", "sky", "vast", "sunlight", "dust"}),
    "wildflower meadow": frozenset({"ground", "floor", "sky", "vast", "sunlight", "life", "open-ground"}),
    "bramble-choked valley": frozenset({"ground", "floor", "sky", "vast", "sunlight", "life"}),
    "forest of giant mushrooms": frozenset({"ground", "floor", "sky", "vast", "life"}),
    "overgrown elven ruins": frozenset({"ground", "floor", "sky", "vast", "sunlight", "life", "structure"}),
    "thorn-wrapped hillside of barrow mounds": frozenset({"ground", "floor", "sky", "vast", "life"}),
    "field of standing stones": frozenset({"ground", "floor", "sky", "vast", "sunlight", "open-ground"}),
    # A jungle canopy has no room for something huge; an oasis is dry land around a spring,
    # not a shore, so nothing that needs open water is drawn there.
    "jungle temple ruins": frozenset({"ground", "floor", "sky", "sunlight", "life", "structure"}),
    "desert oasis": frozenset({"ground", "floor", "sky", "vast", "sunlight", "dust", "life"}),
    "towering bamboo forest": frozenset({"ground", "floor", "sky", "sunlight", "life"}),
    "terraced hillside vineyard": frozenset({"ground", "floor", "sky", "vast", "sunlight", "life",
                                             "open-ground"}),
    "old battlefield of rusted banners": frozenset({"ground", "floor", "sky", "vast", "sunlight",
                                                    "open-ground"}),
    # --- waterside ---
    # ``navigable``: water deep and open enough for a ship; a longship in a
    # shallow river ford was a boat in a creek.
    "storm-lashed sea cliffs": frozenset({"ground", "floor", "sky", "vast", "sunlight", "shoreline",
                                          "navigable"}),
    "black sand beach": frozenset({"ground", "floor", "sky", "vast", "sunlight", "shoreline",
                                   "navigable"}),
    "lake shore below a waterfall": frozenset({"ground", "floor", "sky", "vast", "sunlight",
                                               "shoreline", "navigable"}),
    "rocky coast of a stormy sea": frozenset({"ground", "floor", "sky", "vast", "sunlight",
                                              "shoreline", "navigable"}),
    # ``open-ground``: flat, open land a wheel can cross.
    "shallow river ford": frozenset({"ground", "floor", "sky", "vast", "sunlight", "shoreline",
                                     "open-ground"}),
    "frozen lake shore": frozenset({"ground", "floor", "sky", "vast", "sunlight", "shoreline", "cold"}),
    "pirate cove": frozenset({"ground", "floor", "sky", "vast", "sunlight", "shoreline", "navigable"}),
    "reed marsh": frozenset({"ground", "floor", "sky", "vast", "sunlight", "shoreline", "life"}),
    "mangrove fen": frozenset({"ground", "floor", "sky", "vast", "shoreline", "life"}),
    "plunging waterfall gorge": frozenset({"ground", "floor", "sky", "vast", "sunlight", "shoreline", "life"}),
    # --- underwater ---
    "kelp forest depths": frozenset({"submerged", "life"}),
    "coral reef grotto": frozenset({"submerged", "life"}),
    "sunken temple ruins": frozenset({"submerged"}),
    "drowned city streets": frozenset({"submerged"}),
    "giant ribcage reef": frozenset({"submerged", "life"}),
    "flooded bell tower": frozenset({"submerged"}),
    "thermal vent field of black chimneys": frozenset({"submerged"}),
    "bioluminescent pearl grotto": frozenset({"submerged", "life"}),
    # --- sky ---
    "sea of clouds": frozenset({"sky", "vast", "sunlight", "cloud-deck"}),
    "floating island archipelago": frozenset({"sky", "vast", "sunlight", "ground", "floor", "life"}),
    "wind-carved stone spire above the clouds": frozenset({"sky", "vast", "sunlight", "ground", "floor"}),
    "chained floating citadel rampart": frozenset({"sky", "vast", "sunlight", "floor", "structure", "cloud-deck"}),
    "sky-dock lashed to a drifting crag": frozenset({"sky", "vast", "sunlight", "floor", "structure", "dock", "cloud-deck"}),
    "cataract spilling off a sky island": frozenset({"sky", "vast", "sunlight", "ground", "floor", "shoreline"}),
    "stormy sky above a mountain range": frozenset({"sky", "vast", "cloud-deck"}),
    # --- underground ---
    "dwarven great hall": frozenset({"floor", "structure", "dark", "vast"}),
    "dragon's hoard cavern": frozenset({"ground", "floor", "dark", "vast"}),
    "magma cavern": frozenset({"ground", "floor", "dark", "heat"}),
    "catacomb crypt": frozenset({"floor", "structure", "dark"}),
    "abandoned mine tunnels": frozenset({"ground", "floor", "structure", "dark"}),
    "underground river cavern": frozenset({"ground", "floor", "dark", "shoreline"}),
    "fungal grotto": frozenset({"ground", "floor", "dark", "life"}),
    # --- settlement ---
    "cobbled market square": frozenset({"floor", "structure", "sky", "sunlight", "open-ground"}),
    "harbour town quay": frozenset({"floor", "structure", "sky", "sunlight", "shoreline", "dock",
                                    "navigable", "open-ground"}),
    "walled city gate": frozenset({"ground", "floor", "structure", "sky", "sunlight", "open-ground"}),
    "village green": frozenset({"ground", "floor", "structure", "sky", "sunlight", "life", "open-ground"}),
    "castle courtyard": frozenset({"floor", "structure", "sky", "sunlight", "open-ground"}),
    "elven treetop village": frozenset({"floor", "structure", "sky", "sunlight", "life"}),
    "dwarven mountain stronghold gate": frozenset({"ground", "floor", "structure", "sky", "cold"}),
    "ruined city plaza": frozenset({"ground", "floor", "structure", "sky", "sunlight", "life", "open-ground"}),
    "gladiatorial arena": frozenset({"floor", "structure", "sky", "sunlight", "open-ground"}),
    "bustling night market": frozenset({"floor", "structure", "sky", "open-ground"}),
    "canal city of arched bridges": frozenset({"floor", "structure", "sky", "sunlight", "shoreline",
                                               "dock"}),
    # ``deck``: a ship under the feet. ``water`` is all around it, so a drowned thing can climb aboard.
    "weathered ship deck at sea": frozenset({"floor", "sky", "sunlight", "deck", "water"}),
    "tournament jousting field": frozenset({"ground", "floor", "structure", "sky", "sunlight", "life",
                                            "open-ground"}),
    "arched stone aqueduct": frozenset({"floor", "structure", "sky", "sunlight", "water", "open-ground"}),
    "sunken bathhouse courtyard": frozenset({"floor", "structure", "sky", "sunlight", "water", "open-ground"}),
    # --- interior ---
    "artificer's clock-tower workshop": frozenset({"floor", "structure"}),
    "blacksmith's forge": frozenset({"floor", "structure", "heat"}),
    "dungeon cell block": frozenset({"floor", "structure", "dark"}),
    "treasure vault": frozenset({"floor", "structure", "dark"}),
    "ice palace hall": frozenset({"floor", "structure", "cold"}),
    # --- otherworld ---
    "fairy ring glade": frozenset({"ground", "floor", "sky", "sunlight", "life"}),
    "astral void between worlds": frozenset({"void", "vast"}),
    "blazing elemental plane": frozenset({"ground", "floor", "vast", "heat"}),
    "realm of endless night": frozenset({"ground", "floor", "sky", "vast", "dark"}),
    "frozen realm of the frost giants": frozenset({"ground", "floor", "sky", "vast", "cold"}),
    "mirror-still salt sea of reflections": frozenset({"ground", "floor", "sky", "vast", "sunlight", "dust", "open-ground"}),
    "endless stepped brass-gear terrace": frozenset({"floor", "structure", "sky", "vast", "sunlight", "open-ground"}),
    "forest of towering glass trees": frozenset({"ground", "floor", "sky", "vast", "sunlight", "dust"}),
    # Not "vast" or "open-ground": a mammoth reared up on it and a wagon would not fit.
    "slender silver bridge over a bottomless chasm": frozenset({"floor", "structure", "sky"}),
}
#: Round XXXII: where a coffin can stand, and where there are bars to reach through.
for _place in ("catacomb crypt", "temple sanctum", "jungle temple ruins", "overgrown elven ruins"):
    PLACE_AFFORDANCES[_place] = PLACE_AFFORDANCES.get(_place, PLACE_AFFORDANCES["interior"]) | _TOMB
for _place in ("dungeon cell block", "gladiatorial arena", "walled city gate", "castle courtyard", "treasure vault"):
    PLACE_AFFORDANCES[_place] = PLACE_AFFORDANCES[_place] | _BARS
#: A tower tall enough for a dragon to climb.
for _place in ("walled city gate", "castle courtyard", "ruined city plaza", "dwarven mountain stronghold gate",
               "chained floating citadel rampart"):
    PLACE_AFFORDANCES[_place] = PLACE_AFFORDANCES[_place] | _TOWER
_GRAVITY_SOURCES = frozenset({"ground", "floor", "sky", "shoreline", "submerged"})
_AIR_EXCLUDED = frozenset({"submerged", "void"})
#: Open water at a shore or all around: a water spirit is at home in either.
_WATER_SOURCES = frozenset({"shoreline", "submerged"})
PLACE_AFFORDANCES = {
    place: (
        affordances
        | ({"gravity"} if affordances & _GRAVITY_SOURCES else set())
        | ({"air"} if not affordances & _AIR_EXCLUDED else set())
        | ({"water"} if affordances & _WATER_SOURCES else set())
    )
    for place, affordances in PLACE_AFFORDANCES.items()
}

#: ``{affordance: stances the place supports}``.
PLACE_STANCES: dict[str, frozenset[str]] = {
    "ground": frozenset({"rests", "walks", "rolls", "slithers"}),
    "floor": frozenset({"rests", "walks", "rolls", "slithers", "hovers", "floats"}),
    "structure": frozenset({"rests", "walks", "rolls", "slithers", "hovers", "floats"}),
    "sky": frozenset({"flies", "hovers", "floats", "falls"}),
    "submerged": frozenset({"swims", "floats", "rests"}),
    "shoreline": frozenset({"rests", "walks", "rolls", "swims", "slithers", "sails", "hovers"}),
    "dock": frozenset({"sails", "rests"}),
    "void": frozenset({"floats", "flies"}),
}

_WALK_FLY = frozenset({"walks", "flies"})
_WALK_SWIM = frozenset({"walks", "swims"})
_FEY = frozenset({"flies", "hovers", "walks"})
_SPIRIT = frozenset({"floats", "hovers", "flies"})
_STILL = frozenset({"rests"})
_OBJECT = frozenset({"rests", "floats", "hovers"})

#: How each form holds itself up, by the pool key that authors it. A form listed
#: under two keys takes the union.
_FORM_KEY_STANCES: dict[str, frozenset[str]] = {
    "winged dragon": _WALK_FLY, "serpent wyrm": _SLITHER, "sea wyrm": _SWIM,
    "many-headed dragon": _WALK_SWIM,
    "unicorn": _WALK, "nightmare steed": _WALK, "kelpie": _WALK_SWIM, "silver stag": _WALK,
    "pegasus": _WALK_FLY, "hippogriff": _WALK_FLY, "griffin": _WALK_FLY, "roc": _WALK_FLY,
    "phoenix": _WALK_FLY, "thunderbird": _WALK_FLY, "cockatrice": _WALK_FLY,
    "manticore": _WALK, "chimera": _WALK, "sphinx": _WALK, "dire wolf": _WALK, "cave bear": _WALK,
    "great tusked boar": _WALK, "basilisk": frozenset({"walks", "slithers"}), "behemoth": _WALK,
    "giant cave spider": _WALK, "hellhound": _WALK, "treant": _WALK,
    "woolly mammoth": _WALK, "giant scorpion": _WALK,
    "kraken": _SWIM, "hippocamp": _SWIM, "giant sea turtle": _SWIM,
    "troll": _WALK, "ogre-kin": _WALK, "giant": _WALK, "ettin": _WALK,
    "goblinoid": _WALK, "kobold": _WALK, "gnome-kin": _WALK, "pixie": _FEY, "sprite": _FEY, "imp": _FEY,
    "bog sprite": _FEY,
    "centaur": _WALK, "satyr": _WALK, "faun": _WALK, "minotaur": _WALK,
    "gorgon": frozenset({"walks", "slithers"}), "naga": frozenset({"slithers", "swims"}),
    "harpy": _WALK_FLY, "merfolk": _SWIM, "selkie": _WALK_SWIM, "dryad": _WALK,
    "lamia": _SLITHER, "werewolf": _WALK, "lizardfolk warrior": _WALK,
    "giant eagle": _WALK_FLY, "giant toad": _WALK, "djinn": _SPIRIT,
    "skeletal dragon": _WALK_FLY, "nine-tailed fox": _WALK, "flying carpet": frozenset({"flies", "hovers"}),
    "bubbling cauldron": _STILL,
    "celestial guardian": frozenset({"walks", "flies", "hovers", "floats"}),
    "river ferry": _SAIL, "hot-air balloon": frozenset({"flies", "hovers"}),
    "dog sled": _ROLL, "reindeer sleigh": _ROLL,
    "fisher": _WALK, "adventurer": _WALK, "elf": _WALK, "dwarf": _WALK, "orc": _WALK, "halfling": _WALK,
    "elemental": frozenset({"floats", "hovers", "walks"}), "earth elemental": _WALK,
    "magma elemental": _WALK, "will-o'-wisp": frozenset({"floats", "hovers"}), "sylph": _SPIRIT,
    "undine": frozenset({"floats", "swims"}), "forest spirit": frozenset({"walks", "floats"}),
    "walking dead": _WALK, "death knight": _WALK, "mummy": _WALK, "drowned revenant": _WALK_SWIM,
    "restless spirit": frozenset({"floats", "hovers"}),
    "golem": _WALK, "bronze colossus": _WALK, "animated armour": _WALK, "clockwork guardian": _WALK,
    "living statue": frozenset({"walks", "rests"}), "gargoyle": frozenset({"walks", "flies", "rests"}),
    "brass hound": _WALK, "brass stag": _WALK, "brass spider": _WALK, "brass bull": _WALK,
    "brass falcon": frozenset({"walks", "flies", "rests"}),
    "floating citadel": frozenset({"floats", "hovers"}),
    "galleon": _SAIL, "longship": _SAIL, "war galley": _SAIL, "river barge": _SAIL, "pirate sloop": _SAIL,
    "airship": frozenset({"flies", "hovers"}), "sky galleon": frozenset({"flies", "hovers"}),
    "cloud skiff": frozenset({"flies", "hovers"}),
    "war chariot": _ROLL, "merchant caravan wagon": _ROLL, "royal carriage": _ROLL,
    "siege tower": _ROLL, "painted travelling wagon": _ROLL,
    "mushroom creature": _WALK,
    "bone-cage colossus": _WALK,
    "coloured-glass knight": _WALK, "wicker harvest giant": _WALK,
    "porcelain court sentinel": _WALK, "brass owl": frozenset({"walks", "flies", "hovers", "rests"}),
    "antlered frost hound": _WALK, "moss-backed giant tortoise": _WALK,
    "obsidian-feathered raven": _WALK_FLY, "anglerfish-headed serpent": _SWIM,
}
#: Forms that fly where their siblings only walk.
_FORM_STANCE_OVERRIDES: dict[str, frozenset[str]] = {
    "bat-winged lion body": _WALK_FLY,
    "winged lion body with a human face": _WALK_FLY,
    "lean scorpion-tailed lion body with bat wings": _WALK_FLY,
    "lean lion body with a woman's face and eagle wings": _WALK_FLY,
    "winged lion body with a goat's head": _WALK_FLY,
    # A wreck lies where it came down (#757), or is still coming down.
    "torn gasbag sagging over a broken hull": frozenset({"rests", "falls"}),
    "broken-masted hull trailing torn sails": frozenset({"rests", "falls"}),
    "splintered skiff hull under torn canvas": frozenset({"rests", "falls"}),
}


def _form_stances() -> dict[str, frozenset[str]]:
    out: dict[str, frozenset[str]] = {}
    structures = set(SUBKIND_POOLS["structure"]) - {"floating citadel"}
    artifacts = set(SUBKIND_POOLS["artifact"])
    for key, forms in FORM_POOLS.items():
        if key == POOL_DEFAULT_KEY:
            stances = frozenset()
        elif key in _FORM_KEY_STANCES:
            stances = _FORM_KEY_STANCES[key]
        elif key in structures:
            stances = _STILL
        elif key in artifacts:
            stances = _OBJECT
        else:
            raise ValueError(f"form pool {key!r} declares no stance")
        for form in forms:
            out[form] = out.get(form, frozenset()) | stances
    out.update(_FORM_STANCE_OVERRIDES)
    return out


# ---------------------------------------------------------------------------
# Needs, stances, tiers and tags, derived from the situation buckets
# ---------------------------------------------------------------------------

def _bucket_table(index: int) -> dict[str, object]:
    out: dict[str, object] = {}
    for bucket in _BUCKETS:
        for value in bucket[0]:
            if value in out and out[value] != bucket[index]:
                raise ValueError(f"situation {value!r} is in two buckets that disagree")
            out[value] = bucket[index]
    return out


SITUATION_TIERS: dict[str, str] = _bucket_table(1)  # type: ignore[assignment]
_SITUATION_TAG_CODES: dict[str, str] = _bucket_table(2)  # type: ignore[assignment]
_SITUATION_NEEDS: dict[str, frozenset[str]] = _bucket_table(3)  # type: ignore[assignment]
_SITUATION_STANCES: dict[str, frozenset[str]] = _bucket_table(4)  # type: ignore[assignment]
_SITUATION_LIFE: dict[str, str] = _bucket_table(5)  # type: ignore[assignment]
# Round XXII: a charge is a run across the ground. A kelpie "charging headlong"
# galloped along an abyssal trench; a merfolk charged across a beach on its tail.
_CHARGES = ("charging headlong", "charging with their weapon lowered", "charging forward with a battle cry")
_SITUATION_NEEDS.update({v: _SITUATION_NEEDS.get(v, frozenset()) | {"ground"} for v in _CHARGES})
_SITUATION_STANCES.update({v: frozenset({"walks"}) for v in _CHARGES})

_ALL_SITUATIONS: frozenset[str] = frozenset(
    value for pool in SITUATION_POOLS.values() for value in pool
)
_unbucketed = sorted(_ALL_SITUATIONS - set(SITUATION_TIERS))
if _unbucketed:
    raise ValueError(f"situations with no bucket: {_unbucketed}")

#: What a petrified, dormant, ruined or wrecked thing can be doing. Closed:
#: every other situation is derived ``powered-act``.
DORMANT_ACTS: frozenset[str] = frozenset(v for v, life in _SITUATION_LIFE.items() if life == "d")
#: What a slumbering thing can be doing, beyond the dormant list.
SLEEP_ACTS: frozenset[str] = frozenset(v for v, life in _SITUATION_LIFE.items() if life == "s")

_FLOOR_NEED = frozenset({"floor"})
_SUBKIND_NEEDS: dict[str, frozenset[str]] = {
    **{value: frozenset() for pool in SUBKIND_POOLS.values() for value in pool},
    "river troll": _SHORE,
    "earth elemental": _GROUND,
    "longship": _SHORE | frozenset({"navigable"}),
    "galleon": _SHORE | frozenset({"navigable"}),
    "war galley": _SHORE | frozenset({"navigable"}),
    "pirate sloop": _SHORE | frozenset({"navigable"}),
    "river barge": _SHORE,
    "river ferry": _SHORE,
    "dog sled": _COLD | _GROUND,
    "reindeer sleigh": _COLD | _GROUND,
    "lamia": _FLOOR_NEED, "werewolf": _FLOOR_NEED, "lizardfolk warrior": _FLOOR_NEED,
    "giant toad": _FLOOR_NEED | _LIFE,
    "skeletal dragon": _FLOOR_NEED | _AIR, "nine-tailed fox": _FLOOR_NEED | _AIR,
    "bubbling cauldron": _FLOOR_NEED | _AIR,
    "djinn": _AIR, "celestial guardian": _AIR,
    "anglerfish-headed serpent": frozenset({"submerged"}),
    "bog sprite": _SHORE | _LIFE, "mushroom creature": _LIFE | _AIR,
    # A harvest figure of straw belongs where something grows.
    "wicker harvest giant": _GROUND | _LIFE,
    "coloured-glass knight": _FLOOR_NEED, "porcelain court sentinel": _FLOOR_NEED, "brass owl": _AIR,
    "antlered frost hound": _COLD | _GROUND,
    "moss-backed giant tortoise": _GROUND | _LIFE | frozenset({"vast"}),
    "bone-cage colossus": _GROUND | frozenset({"vast"}),
    **{value: frozenset({"open-ground"}) for value in SUBKIND_GROUPS["land vehicle"]},
    "frost troll": _COLD,
    "frost giant": _COLD | frozenset({"vast"}),
    "hill giant": frozenset({"vast"}),
    "fire giant": frozenset({"vast"}),
    "stone giant": frozenset({"vast"}),
    "cyclops": frozenset({"vast"}),
    "ettin": frozenset({"vast"}),
    "ice elemental": _COLD,
    "magma elemental": frozenset({"heat"}),
    # A spirit of a place is drawn in that place: a forest spirit in a crypt and a
    # wisp in an empty void read as nothing at all.
    "forest spirit": _LIFE,
    "will-o'-wisp": _LIFE,
    "dryad": _LIFE,
    "treant": _LIFE,
    "sylph": _SKY,
    "undine": frozenset({"water"}),
    "water elemental": frozenset({"water"}),
    # The same subkind in the horror pack needs water; wired into a horror
    # chapel, a fantasy one was re-drawn by the host's rule as a bone revenant.
    "drowned revenant": frozenset({"water"}),
    "city gate": _WALLS,
    "dwarven stronghold gate": _WALLS,
    "elven tree palace": _LIFE,
    "lighthouse": _SHORE,
    "windmill": _GROUND,
    # Walk-only forms (no swim, no fly -- see _FORM_KEY_STANCES) reached
    # underwater and astral-void places through the coarse kind-level gate
    # (KIND_POOLS): a unicorn was drawn "charging headlong" through drowned
    # city streets. "ground" is granted by wilds/waterside/settlement/
    # underground alike, so this does not narrow where they legitimately
    # already appear.
    "unicorn": _GROUND, "nightmare steed": _GROUND, "silver stag": _GROUND,
    "centaur": _GROUND, "satyr": _GROUND, "faun": _GROUND, "minotaur": _GROUND,
    "gorgon": _GROUND,
}

VALUE_NEEDS: dict[str, dict[str, frozenset[str]]] = {
    SITUATION_FIELD: dict(_SITUATION_NEEDS),
    "subkind": _SUBKIND_NEEDS,
    "condition": {"frost-rimed": _COLD, "overgrown": _LIFE},
    # A relic's furnished resting surfaces presume an indoor, dry room; a reed
    # marsh and a flooded temple are neither. The stone/altar surfaces stay
    # ungated on purpose -- they already read fine outdoors and underwater.
    "extras": {
        "velvet cushion": _WALLS | _AIR,
        "silk-draped table": _WALLS | _AIR,
        "scatter of melted candle stubs": _AIR,
        "circle of trampled earth": _AIR,
        "kelp-draped boulder": frozenset({"submerged"}),
        "bed of broken coral": frozenset({"submerged"}),
        # Moss does not grow on a stone at the bottom of the sea.
        "moss-covered altar stone": _AIR,
        "carpet of thick moss": _AIR,
    },
    # A context shared by places of different kinds takes the union of their key
    # defaults, which no single place may afford; these say what they really need.
    CONTEXT_FIELD: {
        "heap of spilled gold coins": frozenset({"floor"}),
        "great forge hearth set into the wall": frozenset({"floor", "structure"}),
        "wall of niches stacked with skulls": frozenset({"floor", "structure"}),
        "rusted pickaxe left against the wall": frozenset({"floor", "structure"}),
        "moored fishing boat at the quay": _WALLS | _SHORE | _DOCK,
        "painted rowing boat tied to a post": _WALLS | _SHORE,
        "arched stone bridge over the canal": _WALLS | _SHORE,
        "flight of steps leading down to the water": _WALLS | _SHORE,
        "line of striped mooring poles": _WALLS | _SHORE | _DOCK,
        "weathered statue of a forgotten king": _GROUND,
        "lone ancient oak on a rise": _GROUND | _LIFE,
        "line of wildfire creeping along a far ridge": _GROUND | _LIFE | frozenset({"open-ground"}),
        "sandstorm rolling in from the horizon": _GROUND | _DUST | frozenset({"open-ground"}),
        "tall dust devil whirling past": _GROUND | _DUST,
        "bolt of lightning lancing down from a storm cloud": _SKY,
    },
}

DEFAULT_NEEDS: dict[str, dict[str, frozenset[str]]] = {
    CONTEXT_FIELD: {
        "wilds": _GROUND, "waterside": _SHORE, "underwater": _DEEP, "sky": _SKY,
        "underground": frozenset({"floor"}), "settlement": _WALLS,
        **{place: _GROUND for place in _ENV_WILDS if place in CONTEXT_POOLS},
        **{place: _SHORE for place in _ENV_WATERSIDE if place in CONTEXT_POOLS},
        **{place: frozenset({"floor"}) for place in _ENV_UNDERGROUND if place in CONTEXT_POOLS},
        **{place: _WALLS for place in _ENV_SETTLEMENT + _ENV_INTERIOR if place in CONTEXT_POOLS},
        **{place: _GROUND | _LIFE for place in (
            "ancient oak forest", "enchanted forest glade", "forest of giant mushrooms",
            "bramble-choked valley", "jungle temple ruins", "desert oasis",
            "towering bamboo forest", "terraced hillside vineyard",
        )},
        **{place: _GROUND | _COLD for place in (
            "high mountain pass", "snowbound mountain peak", "glacier valley",
        )},
        "fungal grotto": frozenset({"floor", "life"}),
        "weathered ship deck at sea": frozenset({"deck"}),
        "elven treetop village": _WALLS | _LIFE,
        "fairy ring glade": _LIFE, "astral void between worlds": frozenset({"void"}),
        "blazing elemental plane": frozenset({"heat"}), "realm of endless night": frozenset({"dark"}),
        "frozen realm of the frost giants": _COLD,
        "ice palace hall": _WALLS | _COLD,
        "wind-carved stone spire above the clouds": _SKY,
        "chained floating citadel rampart": _SKY,
        "sky-dock lashed to a drifting crag": _SKY,
        "cataract spilling off a sky island": _SKY,
        "giant ribcage reef": _DEEP,
        "flooded bell tower": _DEEP,
        "thermal vent field of black chimneys": _DEEP,
        "bioluminescent pearl grotto": _DEEP,
        "mirror-still salt sea of reflections": _GROUND,
        "endless stepped brass-gear terrace": _WALLS,
        "forest of towering glass trees": _GROUND,
        "slender silver bridge over a bottomless chasm": _WALLS,
        "arched stone aqueduct": _WALLS,
        "sunken bathhouse courtyard": _WALLS,
        "artificer's clock-tower workshop": _WALLS,
    },
}

VALUE_STANCES: dict[str, dict[str, frozenset[str]]] = {
    "form": _form_stances(),
    SITUATION_FIELD: {v: s for v, s in _SITUATION_STANCES.items() if s},
}


# ---------------------------------------------------------------------------
# Traits and conflicts
# ---------------------------------------------------------------------------

_INHERENTLY_VAST = (
    "elder dragon", "leviathan", "kraken", "roc", "behemoth", "bronze colossus",
    # A type named "giant" is never small ("a small gaunt giant sea turtle").
    "giant sea turtle", "giant cave spider", "giant scorpion", "woolly mammoth", "giant eagle", "giant toad",
    # A portal is a gateway a body walks through; "a small portal arch" was a trinket.
    "portal arch",
)
_INHERENTLY_SMALL = (
    "pixie", "sprite", "imp", "brownie", "will-o'-wisp", "cockatrice", "crystal orb",
    "jewelled crown", "jewelled chalice", "magic mirror", "enchanted tome", "ancient hourglass",
    "dragon egg",
    # A skiff is a small boat; "a colossal cloud skiff" drew a warship.
    "cloud skiff",
)
_HUGE_DEEDS = (
    "tearing the roof from a stone tower", "raking a castle rampart with its claws",
    "sweeping its tail in a wide arc", "crushing a wagon in its coils",
    "crushing a longship in its coils", "dragging a fishing boat beneath the waves",
    "clinging to the side of a castle tower", "curling tightly around a castle tower",
    "dragging a shattered longship across the shallows", "splitting a boulder in two with one fist",
)
_COMBUSTION = (
    "spewing a torrent of flame", "unleashing a gout of roaring fire",
    "diving aside from a blast of flame", "stamping out a campfire", "sending up a signal fire",
    "burning fiercely along its whole deck", "blazing with a column of holy fire",
)
_CIVIL_ROLES = ("blacksmith", "herbalist", "travelling merchant", "wandering scholar", "bard", "potion-brewer",
                "court jester", "fisher", "farmer")

_SELF_COLOURED = (
    "hammered gold", "tarnished silver", "polished obsidian", "ancient bronze", "verdigris bronze",
    "polished bronze", "white marble", "polished marble", "brass gears and plating",
    "copper plating and cogs", "enchanted crystal", "clear faceted quartz", "clear crystal",
    "faceted quartz crystal", "living flame", "roaring white-hot flame", "molten rock and cinders",
    "cooling black magma crust", "blackened steel plate", "blackened wrought iron",
)

VALUE_TRAITS: dict[str, dict[str, tuple[str, ...]]] = {
    "material": {v: ("self-coloured",) for v in _SELF_COLOURED},
    "primary_color": {v: ("states-a-colour",) for pool in PRIMARY_COLOR_POOLS.values() for v in pool},
    "condition": {
        "petrified": ("inactive",), "ruined": ("inactive",), "abandoned": ("inactive",),
        "wrecked": ("inactive",), "dormant": ("inactive",), "slumbering": ("asleep",),
    },
    "scale": {
        "tiny": ("small-scale",), "small": ("small-scale",),
        "huge": ("large-scale",), "colossal": ("large-scale",), "titanic": ("large-scale",),
        "twelve-foot-tall": ("large-scale",), "fourteen-foot-tall": ("large-scale",),
        "twenty-foot-tall": ("large-scale",), "forty-foot-tall": ("large-scale",),
        "three-foot-tall": ("small-scale",), "two-foot-tall": ("small-scale",),
        "six-inch-tall": ("small-scale",), "ten-inch-tall": ("small-scale",),
    },
    "subkind": {
        **{v: ("inherently-vast",) for v in _INHERENTLY_VAST},
        **{v: ("inherently-small",) for v in _INHERENTLY_SMALL},
        "frost troll": ("frost-bound",), "frost giant": ("frost-bound",),
        "ice elemental": ("frost-bound",),
        "fire giant": ("heat-bound",), "hellhound": ("heat-bound",), "phoenix": ("heat-bound",),
        "fire elemental": ("heat-bound", "combustion"),
        "magma elemental": ("heat-bound", "combustion"),
        **{v: ("civil-role",) for v in _CIVIL_ROLES},
    },
    ENVIRONMENT_FIELD: {
        **{v: ("aqueous",) for v in _ENV_UNDERWATER},
        **{v: ("interior-place",) for v in _ENV_INTERIOR},
        # A deck holds nothing the size of the ship.
        "weathered ship deck at sea": ("interior-place",),
        "volcanic ashlands": ("hot-place",), "magma cavern": ("hot-place",),
        "blazing elemental plane": ("hot-place",),
        # A later key replaces an earlier one in a literal: the forge lost ``interior-place``
        # here and admitted huge golems and fire elementals.
        "blacksmith's forge": ("interior-place", "hot-place"),
        "snowbound mountain peak": ("cold-place",), "glacier valley": ("cold-place",),
        "frozen lake shore": ("cold-place",), "frozen realm of the frost giants": ("cold-place",),
        "high mountain pass": ("cold-place",),
    },
    SITUATION_FIELD: {},
    "emitters": {
        value: ("emissive",) for pool in EMITTER_POOLS.values() for value in pool
    },
}

#: 0.8.0: contexts small enough to sit near, so a foreground framing never puts
#: a mountain or a moon in front of the subject.
_NEAR_PROPS = (
    "anvil beside the hearth",
    "barnacle-crusted anchor",
    "brass orrery",
    "bronze offering bowl on a tripod",
    "bubbling alembic",
    "carved boundary stone beside the path",
    "chained book on a stone stand",
    "globe of the known world",
    "heap of drying fishing nets",
    "heap of mouldy straw",
    "heap of spilled gold coins",
    "iron candelabra",
    "iron cauldron on a tripod",
    "jewelled crown on a velvet cushion",
    "mortar and pestle on a scarred bench",
    "moss-covered tree stump",
    "mossy log hollowed by age",
    "overturned rowing boat on the shingle",
    "patch of bluebells",
    "pile of jewelled goblets and crowns",
    "quenching trough",
    "rack of blunted weapons",
    "rack of glass vials",
    "rack of pewter tankards",
    "rack of practice spears",
    "rack of tongs and hammers",
    "rack of tournament lances",
    "reading lectern",
    "row of votive candles",
    "scatter of crumbling burial goods",
    "scatter of old coins in the sand",
    "scatter of silver bones",
    "stack of barrels and crates",
    "stack of dusty spellbooks",
    "stack of lobster pots",
    "stack of silver ingots",
    "stack of weathered barrels",
    "stone cairn marking the pass",
    "suit of armour on a stand",
    "toppled suit of armour half-buried in gold",
    "giant war axe half-buried in snow",
    "giant's frozen war horn",
    "moss-covered stone lantern",
    "line of wicker baskets heaped with grapes",
    "stack of woven baskets",
    "coil of thick rope",
    "row of lashed-down barrels",
    "globe of the night sky on a stand",
    "abandoned mine cart on rusted rails",
    "scatter of bones of past challengers",
)
VALUE_TRAITS.setdefault(CONTEXT_FIELD, {})
for _value in _NEAR_PROPS:
    VALUE_TRAITS[CONTEXT_FIELD][_value] = (*VALUE_TRAITS[CONTEXT_FIELD].get(_value, ()), "near-prop")


def _add_traits(field: str, additions: dict[str, tuple[str, ...]]) -> None:
    table = VALUE_TRAITS.setdefault(field, {})
    for value, added in additions.items():
        table[value] = tuple(dict.fromkeys(tuple(table.get(value, ())) + added))


#: Added, not merged into the literal above: a later ``**{...}`` entry for the same
#: key replaced the earlier one, and the kraken, the leviathan and the giant sea
#: turtle silently lost ``inherently-vast`` -- a "small giant sea turtle" was legal.
_add_traits("subkind", {v: ("water-bound",) for v in (
    "selkie", "merfolk", "undine", "water elemental", "kelpie", "hippocamp", "kraken",
    "giant sea turtle", "sea serpent", "leviathan", "abyssal wyrm", "drowned revenant",
)})
_add_traits(SITUATION_FIELD, {v: ("powered-act",) for v in _ALL_SITUATIONS - DORMANT_ACTS})
_add_traits(SITUATION_FIELD, {v: ("waking-act",) for v in _ALL_SITUATIONS - SLEEP_ACTS})
_add_traits(SITUATION_FIELD, {v: ("huge-deed",) for v in _HUGE_DEEDS})
_add_traits(SITUATION_FIELD, {v: ("combustion",) for v in _COMBUSTION})
_add_traits(SITUATION_FIELD, {
    v: ("violent-act",) for v, code in _SITUATION_TAG_CODES.items() if code == "c"
})

#: Round XV -- an act that names a weapon class needs a weapon of that class.
#: "Charging with a shield raised" was drawn for a druid carrying a quarterstaff,
#: who grew a shield to match. Most acts were reworded to be weapon-neutral; the
#: bow and blade acts are worth keeping and declare what they hold. An entity
#: with no armament described is free to hold whatever the act names.
_BOW_ACTS = ("loosing an arrow at full draw", "stringing a longbow", "loosing arrows from a high branch")
_BLADE_ACTS = (
    "sharpening their weapon on a whetstone", "testing the edge of their weapon", "honing their weapon",
    "sharpening their crooked weapon", "slashing wildly in a frenzy",
    "rallying defenders with their weapon raised",
    # A bow does not "lower" or "brandish" the way a blade does -- a gorgon
    # carrying a longbow, given this act, rendered holding swords instead.
    "brandishing their weapon high", "charging with their weapon lowered",
)
_add_traits(SITUATION_FIELD, {v: ("bow-act",) for v in _BOW_ACTS})
_add_traits(SITUATION_FIELD, {v: ("blade-act",) for v in _BLADE_ACTS})
_add_traits("armament", {
    **{v: ("bow-weapon",) for v in ("longbow", "tiny bow")},
    **{v: ("edged-weapon",) for v in (
        "longsword", "dagger", "battle axe", "rapier", "slender curved blade", "heavy cleaver",
        "curved sword", "double-bladed axe", "notched short blade", "rusty dagger",
        "hunting spear", "crude spear", "thorn spear", "bone spear", "coral trident", "spear",
        "rusted longsword", "notched axe", "reaping scythe", "stone-headed axe", "rusted cleaver",
        "rune-etched greatsword", "long war spear", "crystal-tipped spear", "brass-bladed spear",
    )},
    **{v: ("unbladed-weapon",) for v in (
        "war hammer", "quarterstaff", "flanged mace", "kite shield", "gnarled staff", "flail",
        "crossbow", "iron-bound club", "Y-shaped wooden slingshot", "barbed pitchfork", "tree-trunk club",
        "iron-banded war maul", "great throwing stone", "cracked shield", "bone staff",
        "great stone maul",
    )},
})

#: A new or gleaming thing is not decaying: "a newly launched cloud skiff standing
#: abandoned with its paint peeling".
_PRISTINE_CONDITIONS = (
    "newly launched", "newly built", "newly forged", "gleaming", "pristine", "newly summoned",
)
_NEGLECT_ACTS = (
    "standing abandoned with its paint peeling", "rotting in the shallows",
    "overgrown by creeping vines", "lying toppled and smashed on its side", "lying beached on its side",
    "half-covered by a rotting canvas sheet",
    "crumbling at one corner", "shedding loose stones from one side", "standing roofless and silent",
    "half-swallowed by the forest", "gathering dust on a forgotten shelf",
    "resting under a thick layer of dust", "wrapped in cobwebs", "lying forgotten among old bones",
    "standing motionless under a coat of dust", "half-buried in rubble", "covered in climbing ivy",
    "resting beneath a layer of dust", "streaked with lichen and weather",
    "crumbling at one edge", "wreathed in creeping ivy",
    "sprouting a young tree from one cracked flank",
    # Not "plunging out of the sky": a fall is an event, and a newly launched ship can fall.
    "lying wrecked in a tangle of torn rigging",
)
_add_traits("condition", {v: ("pristine-state",) for v in _PRISTINE_CONDITIONS})
_add_traits(SITUATION_FIELD, {v: ("neglect-act",) for v in _NEGLECT_ACTS})
# A drawn bow needs both hands; a carried lantern rendered strapped to a
# wrist on an archer mid-draw.
_add_traits("extras", {"hooded lantern": ("hand-occupying",)})

# Round XXI -- moss does not grow in fire or ice: a "moss-crusted wyrm" was
# drawn in the frost giants' realm.
_add_traits("condition", {v: ("plant-growth",) for v in ("moss-crusted", "moss-covered", "overgrown")})
_add_traits("subkind", {"moss troll": ("plant-growth",)})
_add_traits("extras", {v: ("plant-growth",) for v in ("carpet of thick moss", "moss-covered altar stone")})
_add_traits("surface_detail", {v: ("plant-growth",) for v in (
    "moss grown into old scars",
)})
# A gleaming thing is not weathered granite ("a small gleaming portal arch ...
# black weathered granite").
_add_traits("material", {
    v: ("aged-material",) for pool in MATERIAL_POOLS.values() for v in pool
    if any(w in v for w in ("weathered", "rusted", "tarnished", "lichen", "moss", "barnacle",
                            "rotting", "dented", "sodden", "cloudy", "grave-stained"))
})
_add_traits("material", {
    v: ("plant-growth",) for pool in MATERIAL_POOLS.values() for v in pool if "moss" in v
})
# Round XXI -- hands. An act that fills both hands leaves none for a held
# lantern, instrument or spell orb, and a great two-handed weapon leaves none
# either: "mixing a potion" while carrying a longbow and a lute, "sharpening a
# blade" with a spell orb in the same hand.
_HANDS_BUSY = (
    "studying a weathered map", "sharpening their weapon on a whetstone", "stringing a longbow",
    "counting coins into a pouch", "mixing a potion in a glass flask", "bandaging a wounded arm",
    "scanning the horizon with a spyglass", "poring over an ancient tome", "testing the edge of their weapon",
    "strumming a lute", "shouldering a heavy pack", "planting a banner in the earth",
    "counting stolen coins", "sharpening their crooked weapon", "juggling three pebbles",
    "tinkering with a tiny contraption", "stirring a bubbling potion", "polishing a stolen trinket on their sleeve",
    "rummaging through a sack of loot", "picking a lock", "fitting a stolen ring onto a finger",
    "honing their weapon", "weaving a garland", "carving a small wooden totem",
    "braiding flowers into their hair", "offering a gift with open hands",
    "hefting their heavy weapon onto one shoulder", "hammering at a rock face",
)
_add_traits(SITUATION_FIELD, {v: ("hands-busy",) for v in _HANDS_BUSY})
_add_traits("extras", {v: ("hand-occupying",) for v in (
    "lute", "chained spellbook", "rolled map", "hunting horn", "set of panpipes",
)})
_add_traits("emitters", {"crackling spell orb": ("hand-occupying",)})
_add_traits("armament", {v: ("two-handed-weapon",) for v in (
    "battle axe", "long war spear", "war hammer", "great stone maul", "double-bladed axe", "reaping scythe",
    "rune-etched greatsword", "iron-banded war maul", "tree-trunk club", "brass war hammer",
)})
_add_traits("armament", {"brass war hammer": ("unbladed-weapon",)})
# Round XXII -- a weapon held while praying, playing or mixing: a merchant knelt
# in prayer with a crossbow in both hands.
_HANDS_TOGETHER = (
    "kneeling in prayer", "mixing a potion in a glass flask", "strumming a lute",
    "counting coins into a pouch", "bandaging a wounded arm", "poring over an ancient tome",
    "studying a weathered map", "scanning the horizon with a spyglass", "weaving a garland",
    "carving a small wooden totem", "braiding flowers into their hair", "offering a gift with open hands",
    "juggling three pebbles", "tinkering with a tiny contraption", "stirring a bubbling potion",
    "polishing a stolen trinket on their sleeve", "rummaging through a sack of loot", "picking a lock",
    "fitting a stolen ring onto a finger", "counting stolen coins",
)
_add_traits(SITUATION_FIELD, {v: ("hands-together",) for v in _HANDS_TOGETHER})
_add_traits("armament", {v: ("two-handed-weapon",) for v in (
    "crossbow", "longbow", "tiny bow", "recurve bow", "jagged crystal club",
)})
_add_traits("armament", {
    "recurve bow": ("bow-weapon",), "crooked bone staff": ("unbladed-weapon",),
    "jagged crystal club": ("unbladed-weapon",), "gilded crook staff": ("unbladed-weapon",),
    "bronze sickle-sword": ("edged-weapon",),
})
# A quiver is carried with a bow (a merfolk carried one with a spear).
_add_traits("extras", {"quiver of arrows": ("archery-kit",)})
# "a calm earth elemental is lashing a banner to shreds".
_add_traits("condition", {"calm": ("placid",)})
# "a large ... hourglass": "large" is a size claim a small thing cannot make.
_add_traits("scale", {"large": ("big-scale",)})
# A towering spirit is large however its scale was said.
_add_traits("condition", {"towering": ("large-scale",)})
_add_traits("appendages", {"moss-grown shoulder": ("plant-growth",)})

TRAIT_CONFLICTS: tuple[tuple[str, str], ...] = (
    ("self-coloured", "states-a-colour"),
    ("inactive", "powered-act"),
    ("asleep", "waking-act"),
    ("inactive", "emissive"),
    ("aqueous", "combustion"),
    ("hot-place", "frost-bound"),
    ("cold-place", "heat-bound"),
    ("hot-place", "water-bound"),
    ("huge-deed", "small-scale"),
    ("inherently-vast", "small-scale"),
    ("inherently-small", "large-scale"),
    ("interior-place", "large-scale"),
    ("civil-role", "violent-act"),
    ("bow-act", "edged-weapon"),
    ("bow-act", "unbladed-weapon"),
    ("blade-act", "bow-weapon"),
    ("blade-act", "unbladed-weapon"),
    ("pristine-state", "neglect-act"),
    ("bow-weapon", "hand-occupying"),
    ("hands-busy", "hand-occupying"),
    ("two-handed-weapon", "hand-occupying"),
    ("cold-place", "plant-growth"),
    ("hot-place", "plant-growth"),
    ("pristine-state", "aged-material"),
    ("hands-together", "two-handed-weapon"),
    ("edged-weapon", "archery-kit"),
    ("unbladed-weapon", "archery-kit"),
    ("placid", "violent-act"),
    ("inherently-small", "big-scale"),
)
TRAIT_REASONS: dict[str, str] = {
    "self-coloured|states-a-colour": "a material that names its own colour fixes it",
    "inactive|powered-act": "a petrified, ruined or dormant thing does not act",
    "asleep|waking-act": "a slumbering thing is asleep",
    "inactive|emissive": "a petrified, ruined or dormant thing shows no light of its own",
    "aqueous|combustion": "nothing burns under water",
    "hot-place|frost-bound": "a creature of frost does not stand in fire",
    "cold-place|heat-bound": "a creature of fire does not stand in ice",
    "hot-place|water-bound": "a creature of the water does not stand in fire",
    "huge-deed|small-scale": "a small body cannot do a giant's deed",
    "inherently-vast|small-scale": "a vast creature is never small",
    "inherently-small|large-scale": "a small thing is never huge",
    "interior-place|large-scale": "a room cannot hold something huge",
    "civil-role|violent-act": "a smith, a scholar or a bard does not fight",
    "bow-act|edged-weapon": "an archer's act needs the bow the entity carries",
    "bow-act|unbladed-weapon": "an archer's act needs the bow the entity carries",
    "blade-act|bow-weapon": "a blade act needs a blade",
    "blade-act|unbladed-weapon": "a blade act needs a blade",
    "pristine-state|neglect-act": "a new or gleaming thing is not decaying",
    "bow-weapon|hand-occupying": "a drawn bow needs both hands",
    "hands-busy|hand-occupying": "both hands are already busy with the act",
    "two-handed-weapon|hand-occupying": "a great weapon needs both hands",
    "cold-place|plant-growth": "moss does not grow in ice",
    "hot-place|plant-growth": "moss does not grow in fire",
    "pristine-state|aged-material": "a gleaming thing is not weathered or rusted",
    "hands-together|two-handed-weapon": "both hands are busy, so the weapon is put away",
    "edged-weapon|archery-kit": "a quiver goes with a bow",
    "unbladed-weapon|archery-kit": "a quiver goes with a bow",
    "placid|violent-act": "a calm thing does not attack",
    "inherently-small|big-scale": "a small thing is never large",
}


def _tag_code(code: str) -> str:
    return {"c": TAG_CONFLICT_ONLY, "p": TAG_PEACEFUL_ONLY}.get(code, TAG_NEUTRAL)


_RELATION_CONFLICT = frozenset({
    "attacking", "hunting", "fleeing from", "creeping toward", "duelling", "stalking",
    "confronting", "challenging", "charging at", "hiding from", "cornering",
})
_RELATION_PEACEFUL = frozenset({"bowing before", "parleying with", "healing", "taming", "leading"})

#: Weapons are carried, not wielded, so they are neutral: a knight keeps a sword
#: in a Peaceful scene. What is *done* with it is what the filter reads.
TAGS: dict[str, dict[str, str]] = {
    "subkind": {v: TAG_NEUTRAL for pool in SUBKIND_POOLS.values() for v in pool},
    "armament": {v: TAG_NEUTRAL for pool in ARMAMENT_POOLS.values() for v in pool},
    "aperture": {v: TAG_NEUTRAL for pool in APERTURE_POOLS.values() for v in pool},
    SITUATION_FIELD: {v: _tag_code(code) for v, code in _SITUATION_TAG_CODES.items()},
    RELATION_FIELD: {
        v: (TAG_CONFLICT_ONLY if v in _RELATION_CONFLICT
            else TAG_PEACEFUL_ONLY if v in _RELATION_PEACEFUL else TAG_NEUTRAL)
        for v in RELATION_POOL
    },
}


# ---------------------------------------------------------------------------
# Lint tables -- place words, stance words, body words, part words, anachronisms
# ---------------------------------------------------------------------------

AFFORDANCE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "ground": ("ground", "earth", "soil", "hillside", "crag", "mud", "crevasse", "boulder", "grave",
               "road", "crossroads", "battlefield"),
    "structure": ("wall", "walls", "door", "gate", "pillar", "archway", "alcove", "coffin",
                  "sarcophagus", "iron bars", "throne", "corridor", "rooftop", "rampart",
                  "stone tower", "altar", "stair", "tower mooring"),
    "shoreline": ("shore", "shallows", "waves", "river", "pool", "cove", "water's edge", "surface",
                  "boat", "longship", "seas"),
    "submerged": ("depths", "seabed", "kelp", "sunken"),
    "sky": ("overhead", "clouds"),
    "life": ("undergrowth", "tree", "sapling", "ivy", "vines", "meadow", "herbs", "leaves", "oak",
             "branch", "mushroom"),
    "cold": ("snow", "frost", "frozen", "ice"),
    "heat": ("lava", "magma"),
    "dock": ("quay", "moored", "mooring"),
}
AFFORDANCE_LINT_FIELDS: tuple[str, ...] = ("situation", "context", "subkind", "staging", "aspect")
AFFORDANCE_ALLOWLIST: frozenset[str] = frozenset({
    # A frost troll and a frost giant need cold, and say so in value_needs; the
    # frozen realm names itself.
    "frozen realm of the frost giants",
})

STANCE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "flies": ("overhead", "soaring", "diving on", "taking wing", "swooping", "launching from",
              "banking", "climb into the air"),
    "swims": ("surfacing", "through the depths", "through a kelp", "along the seabed"),
    "slithers": ("slithering", "burrowing"),
    "walks": ("galloping", "wading", "shambling"),
    "rolls": ("rumbling along", "bouncing over", "rolling"),
    "sails": ("under full sail", "tacking", "rowing"),
    "hovers": ("hovering",),
}

BODY_FEATURES: dict[str, frozenset[str]] = {
    "dragon": frozenset({"jaws", "tail"}),
    "winged dragon": frozenset({"jaws", "tail", "wings"}),
    "serpent wyrm": frozenset({"jaws", "tail"}),
    "sea wyrm": frozenset({"jaws", "tail"}),
    "many-headed dragon": frozenset({"jaws", "tail", "heads"}),
    "mythic beast": frozenset({"jaws"}),
    "hoofed beast": frozenset({"jaws", "hooves", "tail"}),
    "pegasus": frozenset({"jaws", "hooves", "tail", "wings"}),
    "hippogriff": frozenset({"jaws", "hooves", "tail", "wings"}),
    "winged beast": frozenset({"jaws", "tail", "wings"}),
    "chimeric beast": frozenset({"jaws", "tail"}),
    "manticore": frozenset({"jaws", "tail", "wings"}),
    "sphinx": frozenset({"jaws", "tail", "wings"}),
    "great beast": frozenset({"jaws", "tail"}),
    "sea beast": frozenset({"jaws", "tentacles"}),
    "giant-kin": frozenset({"hands", "jaws"}),
    "small folk": frozenset({"hands", "jaws"}),
    "winged fey": frozenset({"hands", "jaws", "wings"}),
    "imp": frozenset({"hands", "jaws", "wings", "tail"}),
    "hybrid folk": frozenset({"hands", "jaws"}),
    "serpent folk": frozenset({"hands", "jaws", "tail"}),
    "beast folk": frozenset({"hands", "jaws"}),
    "werewolf": frozenset({"hands", "jaws", "tail"}),
    "lizardfolk warrior": frozenset({"hands", "jaws", "tail"}),
    "giant toad": frozenset({"jaws"}),
    "greater spirit": frozenset({"hands"}),
    "celestial guardian": frozenset({"hands", "wings"}),
    "hot-air balloon": frozenset(), "flying carpet": frozenset(), "snow sled": frozenset(),
    "nine-tailed fox": frozenset({"jaws", "tail"}),
    "minotaur": frozenset({"hands", "jaws", "horns", "tail"}),
    "sea folk": frozenset({"hands", "jaws", "tail"}),
    "winged folk": frozenset({"hands", "jaws", "wings"}),
    "folk": frozenset({"hands", "jaws"}),
    "spirit or elemental": frozenset(),
    "undead": frozenset({"hands", "jaws"}),
    "restless spirit": frozenset({"hands", "jaws"}),
    "construct": frozenset({"hands"}),
    "gargoyle": frozenset({"hands", "wings"}),
    "brass hound": frozenset({"jaws", "tail"}),
    "brass stag": frozenset({"hooves", "tail"}),
    "brass spider": frozenset({"jaws"}),
    "brass falcon": frozenset({"wings", "tail"}),
    "brass owl": frozenset({"wings", "tail"}),
    "moss-backed giant tortoise": frozenset({"jaws", "tail"}),
    "brass bull": frozenset({"horns", "hooves", "tail", "jaws"}),
    "structure": frozenset(),
    "vessel": frozenset(),
    "sailing ship": frozenset({"keel", "stern", "sails"}),
    "flying ship": frozenset({"wings", "stern", "sails"}),
    "land vehicle": frozenset({"wheels"}),
    "windmill": frozenset({"sails"}),
    "artifact": frozenset(),
}
BODY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "wings": ("wings", "wing"),
    "tail": ("tail",),
    "heads": ("every head", "several heads", "necks", "longest neck"),
    "horns": ("horns",),
    "hooves": ("hoof", "hooves", "hind legs"),
    "hands": ("hands", "hand", "fist", "fists", "fingers", "finger"),
    "jaws": ("jaws", "jaw", "teeth", "bite"),
}
BODY_LINT_FIELDS: tuple[str, ...] = ("situation",)
PART_KEYWORDS: dict[str, tuple[str, ...]] = {
    "wings": ("wing",),
    "hooves": ("hoof",),
    "tentacles": ("tentacle",),
    "wheels": ("wheel", "wheels"),
    # Round XV: what only a hull that floats has, what only a ship has at its back,
    # and what only a rigged hull (or a windmill) carries.
    "keel": ("waterline", "anchor", "barnacled", "oar", "ship's boat", "gangway"),
    "stern": ("stern",),
    "sails": ("mast", "sail", "sails"),
}
PART_LINT_FIELDS: tuple[str, ...] = (
    "appendages", "armament", "extras", "emitters", "sensors", "aperture", "surface_detail",
    "markings",
)

#: Anachronisms: a model draws each of these as the modern thing, and none of them
#: belongs in a fantasy frame.
FOREIGN_NOUNS: tuple[str, ...] = (
    "gun", "guns", "rifle", "pistol", "bullet", "engine", "motor", "neon", "plastic", "laser",
    "robot", "car", "truck", "phone", "screen", "computer", "electric", "chrome", "concrete",
    "asphalt", "jet", "rocket", "satellite", "spaceship", "starship", "cyber", "digital",
    "battery", "radio", "radar", "helicopter", "airplane", "aircraft", "tank", "grenade",
    "missile", "drone", "bicycle", "jeans", "sneakers", "sunglasses", "headphones", "hoodie",
    "zipper", "skyscraper", "factory", "propeller",
)
FOREIGN_NOUN_FIELDS: tuple[str, ...] = (
    "kind", "subkind", "scale", "condition", "form", "material", "primary_color",
    "accent_color", "markings", "surface_detail", "appendages", "emitters",
    "armament", "sensors", "aperture", "extras", "situation", "relation",
    "relation_position", "context", "environment",
)


# ---------------------------------------------------------------------------
# Archetypes -- how each category of thing is spoken
# ---------------------------------------------------------------------------

_SELF_NAMING_HEAD = HeadPhrase(noun=("subkind", "kind"), modifiers=("scale", "condition", "variant"))
_MADE_HEAD = HeadPhrase(
    noun=("subkind", "kind"), modifiers=("scale", "condition", "variant"), apposition="kind"
)

_THEY = dict(
    pronoun="they", pronoun_plural="they", possessive="their", possessive_plural="their",
    pronoun_copula="are", pronoun_object="them", pronoun_object_plural="them",
)

#: A cap counts the head modifiers (scale, condition) as well, and they never spend
#: the allowance, so every cap below is the clause count it speaks plus two.
ARCHETYPES: dict[str, Archetype] = {
    # A dragon or a beast: the type is iconic, so it leads; the body follows.
    "creature": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        detail_cap=12,
        detail_priority=("form", "subkind", "material", "primary_color", "appendages", "sensors",
                         "aperture", "scale"),
        detail_rotation_slots=1,
        detail_rotation={"armament": 1.0, "markings": 1.0, "emitters": 1.0, "extras": 0.5,
                         "surface_detail": 0.6, "accent_color": 0.3},
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} has {form}[, covered in {material}]."),
            Sentence(text="{pronoun} {pronoun_copula} covered in {material}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{pronoun} shows {surface_detail}."),
            Sentence(text="{pronoun} features {appendages, armament, sensors, extras}."),
            Sentence(text="{pronoun} bears {emitters, aperture}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
        ),
    ),
    # A troll or an ogre: a body in its own hide, spoken as a person-like "they".
    "brute": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        detail_cap=11,
        detail_priority=("form", "subkind", "material", "primary_color", "armament", "appendages",
                         "sensors", "scale"),
        detail_rotation_slots=1,
        detail_rotation={"extras": 1.0, "markings": 0.8, "aperture": 0.8, "surface_detail": 0.6,
                         "emitters": 0.4, "accent_color": 0.3},
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} have {form}[, covered in {material}]."),
            Sentence(text="{pronoun} {pronoun_copula} covered in {material}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{pronoun} show {surface_detail}."),
            Sentence(text="{pronoun} carry {armament, extras}."),
            Sentence(text="{possessive} features include {appendages, sensors}."),
            Sentence(text="{pronoun} show {emitters, aperture}."),
            Sentence(text="{possessive} hide bears {markings, accent_color}."),
        ),
        **_THEY,
    ),
    # A giant, a goblin, a centaur: a body that wears garb and carries gear.
    "being": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        detail_cap=11,
        templates={"material": "{a_value}"},
        detail_priority=("form", "subkind", "material", "primary_color", "appendages", "sensors",
                         "armament"),
        detail_rotation_slots=2,
        detail_rotation={"markings": 1.0, "extras": 1.0, "aperture": 0.8, "surface_detail": 0.6,
                         "emitters": 0.6, "scale": 0.6, "accent_color": 0.4},
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} have {form} and wear {material}."),
            Sentence(text="{pronoun} wear {material}."),
            Sentence(text="{pronoun} have {form}."),
            Sentence(text="{possessive} garb is {primary_color}."),
            Sentence(text="{pronoun} show {surface_detail}."),
            Sentence(text="{possessive} gear bears {markings, accent_color}."),
            Sentence(text="{pronoun} carry {armament, extras}."),
            Sentence(text="{possessive} features include {appendages, sensors}."),
            Sentence(text="{pronoun} show {emitters, aperture}."),
        ),
        **_THEY,
    ),
    # A person. Build is in the form, so scale is omitted, like sci-fi's figure.
    "figure": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        omits=frozenset({"scale"}),
        detail_cap=10,
        templates={"material": "{a_value}"},
        detail_priority=("form", "subkind", "material", "primary_color", "armament", "appendages",
                         "markings"),
        detail_rotation_slots=2,
        detail_rotation={"extras": 1.0, "emitters": 0.8, "accent_color": 0.6, "surface_detail": 0.5,
                         "aperture": 0.5, "sensors": 0.5},
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} have {form} and wear {material}."),
            Sentence(text="{pronoun} wear {material}."),
            Sentence(text="{pronoun} have {form}."),
            Sentence(text="{possessive} garb is {primary_color}."),
            Sentence(text="{pronoun} show {surface_detail}."),
            Sentence(text="{possessive} gear bears {markings, accent_color}."),
            Sentence(text="{pronoun} carry {armament, extras}."),
            Sentence(text="{pronoun} wear {appendages}."),
            Sentence(text="{possessive} features include {sensors}."),
            Sentence(text="{pronoun} show {emitters, aperture}."),
        ),
        **_THEY,
    ),
    # An elemental, a wisp, a wraith: a shape made of a substance, nothing carried.
    "spirit": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        omits=frozenset({"armament", "sensors", "aperture", "extras"}),
        detail_cap=10,
        detail_priority=("form", "subkind", "material", "primary_color", "emitters", "appendages"),
        detail_rotation_slots=1,
        detail_rotation={"markings": 1.0, "surface_detail": 0.8, "accent_color": 0.3},
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} takes {form}[, made of {material}]."),
            Sentence(text="{pronoun} {pronoun_copula} made of {material}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{pronoun} shows {surface_detail}."),
            Sentence(text="{pronoun} bears {appendages, emitters}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
        ),
    ),
    # A walking corpse: a frame clad in what it was buried in.
    "undead": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        detail_cap=11,
        detail_priority=("form", "subkind", "material", "primary_color", "armament", "sensors",
                         "condition", "appendages"),
        detail_rotation_slots=1,
        detail_rotation={"extras": 1.0, "emitters": 1.0, "aperture": 0.8, "markings": 0.6,
                         "surface_detail": 0.6, "accent_color": 0.3},
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} has {form}[, clad in {material}]."),
            Sentence(text="{pronoun} {pronoun_copula} clad in {material}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{pronoun} shows {surface_detail}."),
            Sentence(text="{pronoun} carries {armament, extras}."),
            Sentence(text="{pronoun} features {appendages, sensors}."),
            Sentence(text="{pronoun} bears {emitters, aperture}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
        ),
    ),
    # A golem or a gargoyle: made, not born.
    "construct": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        detail_cap=11,
        detail_priority=("form", "subkind", "material", "primary_color", "scale", "emitters",
                         "armament", "appendages"),
        detail_rotation_slots=1,
        detail_rotation={"surface_detail": 1.0, "markings": 0.8, "sensors": 0.8, "extras": 0.6,
                         "aperture": 0.5, "accent_color": 0.3},
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} has {form}[, made of {material}]."),
            Sentence(text="{pronoun} {pronoun_copula} made of {material}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{pronoun} shows {surface_detail}."),
            Sentence(text="{pronoun} carries {armament, extras}."),
            Sentence(text="{pronoun} features {appendages, sensors}."),
            Sentence(text="{pronoun} bears {emitters, aperture}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
        ),
    ),
    # A castle or a shrine: a silhouette, built of one stone, and little else.
    "structure": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        omits=frozenset({"sensors"}),
        detail_cap=8,
        detail_priority=("form", "subkind", "material", "primary_color", "scale", "condition",
                         "appendages"),
        detail_rotation_slots=1,
        detail_rotation={"markings": 1.0, "aperture": 1.0, "surface_detail": 0.8, "extras": 0.6,
                         "emitters": 0.6, "armament": 0.4, "accent_color": 0.3},
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} is built as {form}[, made of {material}]."),
            Sentence(text="{pronoun} is built of {material}."),
            Sentence(text="{possessive} stone is {primary_color}."),
            Sentence(text="{pronoun} shows {surface_detail}."),
            Sentence(text="{pronoun} features {appendages, armament, extras}."),
            Sentence(text="{pronoun} bears {emitters, aperture}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
        ),
    ),
    # A ship, an airship, a wagon.
    "vessel": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        detail_cap=9,
        detail_priority=("form", "subkind", "material", "primary_color", "appendages", "scale",
                         "condition"),
        detail_rotation_slots=1,
        detail_rotation={"markings": 1.0, "armament": 0.8, "extras": 0.8, "emitters": 0.6,
                         "aperture": 0.5, "sensors": 0.5, "surface_detail": 0.5, "accent_color": 0.3},
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} has {form}[, built of {material}]."),
            Sentence(text="{pronoun} is built of {material}."),
            Sentence(text="{possessive} hull is {primary_color}."),
            Sentence(text="{pronoun} shows {surface_detail}."),
            Sentence(text="{pronoun} features {appendages, sensors}."),
            Sentence(text="{pronoun} carries {armament, extras}."),
            Sentence(text="{pronoun} bears {emitters, aperture}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
        ),
    ),
    # An enchanted object: what it was made from is the subject, and what it rests
    # on keeps it out of the air.
    "object": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        omits=frozenset({"armament", "sensors"}),
        detail_cap=8,
        detail_priority=("form", "subkind", "material", "extras", "primary_color", "emitters"),
        detail_rotation_slots=1,
        detail_rotation={"surface_detail": 1.0, "markings": 1.0, "aperture": 0.8,
                         "appendages": 0.6, "accent_color": 0.3},
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} takes the form of {form}, made of {material}."),
            Sentence(text="{pronoun} {pronoun_copula} made of {material}."),
            Sentence(text="{pronoun} takes the form of {form}."),
            Sentence(text="{pronoun} rests on {extras}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{pronoun} shows {surface_detail}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
            Sentence(text="{pronoun} bears {emitters, aperture, appendages}."),
        ),
    ),
    # A standing stone, an altar, a portal: a set piece that stands in the scene.
    "monument": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        omits=frozenset({"armament", "sensors"}),
        detail_cap=8,
        detail_priority=("form", "subkind", "material", "extras", "primary_color", "emitters"),
        detail_rotation_slots=1,
        detail_rotation={"surface_detail": 1.0, "markings": 1.0, "aperture": 0.8,
                         "appendages": 0.6, "accent_color": 0.3},
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} takes the form of {form}, made of {material}."),
            Sentence(text="{pronoun} {pronoun_copula} made of {material}."),
            Sentence(text="{pronoun} takes the form of {form}."),
            Sentence(text="{pronoun} is set amid {extras}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{pronoun} shows {surface_detail}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
            Sentence(text="{pronoun} bears {emitters, aperture, appendages}."),
        ),
    ),
    # The stranger's grammar, for a foreign-genre entity wired into a fantasy scene.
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

ARCHETYPE_OF_KIND: dict[str, str] = {
    "dragon": "creature", "mythic beast": "creature", "giant-kin": "being", "small folk": "being",
    "hybrid folk": "being", "folk": "figure", "spirit or elemental": "spirit", "undead": "undead",
    "construct": "construct", "structure": "structure", "vessel": "vessel", "artifact": "object",
}
ARCHETYPE_OF_SUBKIND: dict[str, str] = {
    **{v: "brute" for v in SUBKIND_GROUPS["troll"] + SUBKIND_GROUPS["ogre-kin"]},
    **{v: "spirit" for v in SUBKIND_GROUPS["restless spirit"]},
    **{v: "monument" for v in SUBKIND_GROUPS["monument"]},
    # A made animal is spoken as an animal: "covered in" its plating, its fangs featured, not carried.
    **{v: "creature" for v in SUBKIND_GROUPS["brass beast"]},
    "queen": "she figure", "hedge witch": "she figure", "lamia": "she being",
    "werewolf": "he being",
    "flying carpet": "textile",
    # Wax and mushroom flesh are the body, not clothes on it.
    "mushroom creature": "bare being",
    # A frame of bones is made of them; "clad in bones" drew armour over a body.
    "bone-cage colossus": "construct",
}
# A rug is woven, not built, and has no hull.
ARCHETYPES["textile"] = replace(
    ARCHETYPES["vessel"],
    omits=frozenset({"armament", "sensors", "aperture"}),
    detail_rotation={"markings": 1.0, "extras": 0.8, "surface_detail": 0.5, "emitters": 0.3},
    sentences=(
        Sentence(text="{subject} {copula} {situation}."),
        Sentence(text="{subject}."),
        Sentence(text="{pronoun} is {form}[, woven of {material}]."),
        Sentence(text="{pronoun} is woven of {material}."),
        Sentence(text="{possessive} weave is {primary_color}."),
        Sentence(text="{pronoun} shows {surface_detail}."),
        Sentence(text="{pronoun} features {appendages}."),
        Sentence(text="{pronoun} carries {extras}."),
        Sentence(text="{pronoun} bears {emitters}."),
        Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
    ),
)
ARCHETYPES["bare being"] = replace(
    ARCHETYPES["being"], templates={}, sentences=tuple(
        replace(s, text=s.text.replace("{form} and wear {material}", "{form}, covered in {material}")
                .replace("{pronoun} wear {material}", "{pronoun} are covered in {material}")
                .replace("{possessive} garb is", "{pronoun} are")
                .replace("{possessive} gear bears", "{possessive} skin bears"))
        for s in ARCHETYPES["being"].sentences
    ),
)
ARCHETYPES["she figure"] = feminine(ARCHETYPES["figure"])
ARCHETYPES["she being"] = feminine(ARCHETYPES["being"])
ARCHETYPES["he being"] = masculine(ARCHETYPES["being"])


# ---------------------------------------------------------------------------
# Spoken forms, motifs
# ---------------------------------------------------------------------------

def _hyphenated(tokens) -> dict[str, str]:
    return {token: token.replace(" ", "-") for token in tokens if " " in token}


#: A type whose bare name a model draws as something else.
_SPOKEN_SUBKIND: dict[str, str] = {
    "drake": "dragon drake",
    "kelpie": "kelpie water horse",
    "roc": "giant roc bird",
    "phoenix": "phoenix firebird",
    "thunderbird": "giant storm thunderbird",
    "behemoth": "horned behemoth",
    "kraken": "kraken sea monster",
    "hippocamp": "hippocamp sea steed",
    "ettin": "two-headed ettin giant",
    "redcap": "redcap goblin",
    "brownie": "brownie hearth sprite",
    "sprite": "fey sprite",
    "harpy": "winged harpy",
    "selkie": "selkie seal-folk",
    "cloud skiff": "flying cloud skiff",
    "forest gnome": "bearded forest gnome",
    "fisher": "fisherman",
    # A sleigh alone on the ice is any old cart: the team is what it is.
    # "armour" takes no article, so the subject needs a noun that does.
    "animated armour": "animated suit of armour",
    "dog sled": "dog sled behind a team of huskies",
    "reindeer sleigh": "sleigh behind two harnessed reindeer",
}

#: In a fantasy frame a type almost always names its own category ("frost troll",
#: "stone golem"), so the pack says each one as itself unless it is overridden
#: above. Declared for every type, because a type that is never declared is one
#: nobody decided about.
_SPOKEN_SUBKIND = {
    **{value: value for pool in SUBKIND_POOLS.values() for value in pool},
    **_SPOKEN_SUBKIND,
}

SPOKEN: dict[str, dict[str, str]] = {
    "subkind": _SPOKEN_SUBKIND,
    "primary_color": _hyphenated(PRIMARY_COLOR_POOL),
    "accent_color": _hyphenated(ACCENT_COLOR_POOL),
    "emitter_color": _hyphenated(EMITTER_COLOR_POOL),
}

MOTIFS: dict[str, tuple[str, ...]] = {
    "fire": ("flame", "ember", "smoulder", "fire", "molten", "burn"),
    "ice": ("frost", "ice", "snow", "frozen", "rime"),
    "gold": ("gold", "gilded", "jewel"),
    "bone": ("bone", "skull", "grave"),
    "growth": ("moss", "ivy", "vine", "leaf", "bark", "root"),
    "stone": ("stone", "granite", "marble", "basalt"),
}


# ---------------------------------------------------------------------------
# Prose
# ---------------------------------------------------------------------------

PROSE = ProseSpec(
    scene_order=("environment", "entities", "relations"),
    narrative_mode=True,
    environment_sentence="A fantasy scene set in {a_value}",
    # A surface is stood on: "set in a glacier plain" is wrong English.
    environment_sentences={
        **dict.fromkeys((
            "windswept moorland",
            "snowbound mountain peak",
            "crystal-studded plateau",
            "old battlefield of rusted banners",
            "thorn-wrapped hillside of barrow mounds",
            "storm-lashed sea cliffs",
            "black sand beach",
            "lake shore below a waterfall",
            "frozen lake shore",
            "rocky coast of a stormy sea",
            "village green",
            "weathered ship deck at sea",
            "harbour town quay",
            "tournament jousting field",
            "terraced hillside vineyard",
            "wind-carved stone spire above the clouds",
            "chained floating citadel rampart",
            "sky-dock lashed to a drifting crag",
            "mirror-still salt sea of reflections",
            "endless stepped brass-gear terrace",
            "slender silver bridge over a bottomless chasm",
        ), "A fantasy scene set on {a_value}"),
        "arched stone aqueduct": "A fantasy scene set at the foot of {a_value}",
        "cataract spilling off a sky island": "A fantasy scene set beside {a_value}",
    },
    scene_field_moves={"staging": "lead", "aspect": "environment"},
    environment_staging=(
        ("submerged", ", deep underwater"),
        ("cloud-deck", ", high above the clouds"),
        ("void", ", adrift among the stars"),
    ),
    context_sentences=(
        Sentence(text="Beyond {pronoun_object}, {a_context} is visible."),
        Sentence(text="Behind {pronoun_object} is {a_context}."),
        Sentence(text="{a_context} is visible behind {pronoun_object}."),
        Sentence(text="Past {pronoun_object}, {a_context} catches the light."),
        Sentence(text="The background shows {a_context}."),
        Sentence(text="In the distance, {a_context} is visible.", needs=frozenset({"vast"})),
        Sentence(text="Further back, {a_context} is visible.", needs=frozenset({"vast"})),
        Sentence(text="Far behind {pronoun_object} is {a_context}.", needs=frozenset({"vast"})),
        Sentence(text="In the foreground is {a_context}.", traits=frozenset({"near-prop"})),
        Sentence(text="Close at hand in the foreground is {a_context}.",
                 traits=frozenset({"near-prop"})),
    ),
    scene_frame="A fantasy scene",
    copula="is",
    copula_plural="are",
    pronoun="it",
    pronoun_plural="they",
    descriptor_lead="with",
    entity_sentences=(),
    entity_clause_order=(
        "kind", "subkind", "scale", "condition", "variant", "form", "material", "primary_color",
        "accent_color", "surface_detail", "markings", "appendages", "emitters", "armament",
        "sensors", "aperture", "extras",
    ),
    head_phrase={
        POOL_DEFAULT_KEY: HeadPhrase(
            noun=("subkind", "kind"), modifiers=("scale", "condition", "variant")
        ),
    },
    detail_priority=(
        "form", "subkind", "variant", "emitters", "primary_color", "condition", "scale", "armament",
        "sensors", "material", "appendages", "aperture", "markings", "surface_detail",
        "accent_color", "extras",
    ),
    adjective_of={"primary_color": ("material", "form")},
    templates={
        ENVIRONMENT_FIELD: "{a_value}",
        SITUATION_FIELD: "{value}",
        RELATION_FIELD: "{first} is {value} {second}",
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
# Round XXIII -- the 923 evening batch
# ---------------------------------------------------------------------------

# ``VALUE_NEEDS`` copied ``_SITUATION_NEEDS`` before round XXII added to it, so
# the floating stones kept rising underwater. A trait, not an air need: the
# astral void has no air and stones float there well enough.
_add_traits(SITUATION_FIELD, {"raising a halo of floating stones around itself": ("floating-debris",)})
# A bow is not loosed, a waterskin not filled and linen not worn at the bottom
# of a kelp forest (#611).
VALUE_NEEDS.setdefault("armament", {}).update({
    v: _AIR for v in ("longbow", "recurve bow", "tiny bow", "crossbow", "Y-shaped wooden slingshot")
})
VALUE_NEEDS["extras"]["waterskin"] = _AIR
VALUE_NEEDS.setdefault("material", {})["draped linen robes"] = _AIR
# Rain on a coat indoors (#629) came in as rain.
VALUE_NEEDS.setdefault("surface_detail", {})["rain-soaked clothing"] = frozenset({"sky"})

# Smoke from a sea serpent's nostrils, ivy and dust on the seabed: acts that
# take place out of the water, and said so only in their words. A trait, since
# the astral void has no air and keeps its dust and sparks.
for _v in (
    "sniffing the air with flared nostrils",
    "trailing a curl of smoke from its nostrils",
    "streaked with lichen and weather",
    "wreathed in creeping ivy",
    "sprouting a young tree from one cracked flank",
    "dozing with a curl of smoke above its nostrils",
    "snoring beneath a drift of fallen leaves",
    "sniffing the air",
    "scenting something on the wind",
    "swinging an uprooted young tree like a club",
    "sprinkling a trail of sparkling dust",
    "tracing a pattern in the air with one hand",
    "braiding flowers into their hair",
    "pausing to catch their breath",
    "resting against a tree",
    "trailing a stream of sparks",
    "hanging motionless in the air",
    "sending ripples through the air around it",
    "whipping up a spiral of leaves",
    "parting a curtain of hanging moss",
    "gathering a swirl of dust",
    "reaching for a guttering candle",
    "resting beneath a layer of dust",
    "brushing old dust from its shoulders",
    "brushing dust from its shoulders",
    "holding a lantern aloft",
    "standing motionless under a coat of dust",
    "covered in climbing ivy",
    "gathering dust on a forgotten shelf",
    "resting under a thick layer of dust",
    "wrapped in cobwebs",
    "drawing a slow spiral of dust around its base",
    "standing silent in a ring of trampled grass",
):
    _add_traits(SITUATION_FIELD, {_v: ("air-borne",)})
# #595 a ranger parried with a longbow; #546 a sling was "drawn with a flourish"
# and became a pistol. A guard and a draw are made with a blade.
_add_traits(SITUATION_FIELD, {v: ("blade-act",) for v in (
    "raising their weapon into a guard", "raising their weapon high with a flourish",
)})
_add_traits("armament", {v: ("edged-weapon",) for v in ("broad hunting knife", "curved thorn dagger")})
_add_traits("armament", {"Y-shaped wooden slingshot": ("unbladed-weapon",)})
# #607 a cleaver held while counting coins; #542 a spear held while tinkering.
# A long or heavy weapon is set down for fine work; a blade stays sheathed.
_FINE_HANDWORK = (
    "tinkering with a tiny contraption", "counting stolen coins", "counting stolen coins on thick fingers",
    "counting coins into a pouch", "picking a lock", "fitting a stolen ring onto a finger",
    "juggling three pebbles", "polishing a stolen trinket on their sleeve", "rummaging through a sack of loot",
    "stirring a bubbling potion", "mixing a potion in a glass flask", "weaving a garland",
    "carving a small wooden totem", "braiding flowers into their hair", "studying a weathered map",
    "poring over an ancient tome", "bandaging a wounded arm", "strumming a lute",
    "offering a gift with open hands", "scanning the horizon with a spyglass",
    "stirring a huge iron cauldron",
)
_add_traits(SITUATION_FIELD, {v: ("fine-handwork",) for v in _FINE_HANDWORK})
_add_traits(SITUATION_FIELD, {"counting stolen coins on thick fingers": ("hands-busy", "hands-together")})
_add_traits("armament", {v: ("long-weapon",) for v in (
    "hunting spear", "crude spear", "thorn spear", "bone spear", "coral trident", "spear",
    "quarterstaff", "gnarled staff", "bone staff", "crooked bone staff", "gilded crook staff",
    "long war spear", "crystal-tipped spear", "brass-bladed spear", "barbed pitchfork", "reaping scythe",
    "tree-trunk club", "iron-banded war maul",
    "great stone maul", "iron-bound club", "battle axe", "double-bladed axe", "stone-headed axe",
    "notched axe", "rusted cleaver", "heavy cleaver", "kite shield", "cracked shield",
    "great throwing stone", "jagged crystal club",
)})
_add_traits("extras", {"stolen silver thimble": ("hand-occupying",)})
# #546 a halfling scout with a chained spellbook.
_CASTERS = (
    "sorcerer", "hedge witch", "druid", "necromancer", "cleric", "high elf mage", "orc shaman",
    "dwarf runesmith", "potion-brewer", "wandering scholar",
)
_add_traits("subkind", {
    v: ("non-caster",)
    for group in ("adventurer", "elf", "dwarf", "orc", "halfling") for v in SUBKIND_GROUPS[group]
    if v not in _CASTERS
})
_add_traits("extras", {"chained spellbook": ("spellbook",)})
# #586 a limbless cave-serpent raked the air with a claw.
_add_traits("form", {v: ("limbless-body",) for v in _FORM_SERPENT_WYRM + _FORM_SEA_SERPENT if "leg" not in v})
_add_traits(SITUATION_FIELD, {v: ("claw-act",) for v in (
    "raking the air with a clawed swipe", "raking a castle rampart with its claws",
    "digging into the ground with its claws",
)})
# #582 a tiny hulking earth elemental seeping through a crack.
_add_traits("form", {
    v: ("inherently-vast",) for pool in FORM_POOLS.values() for v in pool
    if v.split()[0] in ("hulking", "towering")
})
_add_traits("subkind", {"earth elemental": ("solid-body",)})
_add_traits(SITUATION_FIELD, {v: ("fluid-act",) for v in (
    "seeping through a narrow crack", "stretching into a thin ribbon", "rippling like disturbed water",
    "drifting in a slow spiral", "spinning into a howling vortex", "twisting into a tight spiral",
    "raging in a tight whirl", "swirling around a fallen banner", "sending ripples through the air around it",
    "resting in a slow swirl", "coiling around a toppled column", "curling around a toppled statue",
    "whipping up a spiral of leaves", "trailing a stream of sparks", "shrinking to a faint flicker",
    "flickering in and out of sight",
)})
# #615 a calm storm elemental erupting in a sudden flare.
_add_traits(SITUATION_FIELD, {v: ("violent-act",) for v in (
    "erupting in a sudden flare", "flaring up in a sudden surge", "swelling to twice its size",
    "bursting apart and reforming", "spinning into a howling vortex", "raging in a tight whirl",
    "crashing down onto the rocks below", "shattering a toppled statue with a crack of force",
    "lashing a nearby banner to shreds",
)})
# #621 moss on a watchtower in a red sandstone canyon.
_add_traits("surface_detail", {v: ("plant-growth",) for v in ("moss in the seams", "ivy climbing the walls")})
_add_traits(SITUATION_FIELD, {v: ("woodland-act",) for v in SITUATION_TIERS if any(w in v for w in (
    "fallen log", "mossy stone", "marsh path", "undergrowth", "hanging moss", "meadow", "pine tree",
    "tree trunk", "sapling", "puddle", "muddy", "treetops",
))})
_add_traits(ENVIRONMENT_FIELD, {v: ("arid-place",) for v in (
    "red sandstone canyon", "desert of shifting dunes", "salt-crusted wasteland", "volcanic ashlands",
    "petrified forest",
)})

# #27 #30 a water or ice elemental trailing sparks: only fire, magma, storm and fey spirits spark.
_add_traits("subkind", {v: ("sparkless",) for v in (
    "water elemental", "ice elemental", "earth elemental", "air elemental",
)})
_add_traits(SITUATION_FIELD, {"trailing a stream of sparks": ("spark-trail",)})
_add_traits("surface_detail", {"trailing sparks of light": ("spark-trail",)})

TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("fine-handwork", "long-weapon"),
    ("non-caster", "spellbook"),
    ("limbless-body", "claw-act"),
    ("solid-body", "fluid-act"),
    ("sparkless", "spark-trail"),
    ("arid-place", "plant-growth"),
    ("aqueous", "floating-debris"),
    ("aqueous", "plant-growth"),
    ("aqueous", "air-borne"),
)
TRAIT_REASONS.update({
    "fine-handwork|long-weapon": "a long or heavy weapon is set down for fine work",
    "non-caster|spellbook": "a spellbook is a caster's",
    "limbless-body|claw-act": "a body with no limbs has no claws",
    "solid-body|fluid-act": "a body of stone does not seep or swirl",
    "sparkless|spark-trail": "only fire, magma, storm and fey spirits throw sparks",
    "arid-place|plant-growth": "moss does not grow in a desert",
    "aqueous|floating-debris": "stones do not float in water",
    "aqueous|plant-growth": "moss does not grow under the sea",
    "aqueous|air-borne": "smoke, dust and sparks do not hang in water",
})


# ---------------------------------------------------------------------------
# Round XXIV -- the 924 morning batch
# ---------------------------------------------------------------------------

# #744 #824 "rusted banners" drew a field of rust-red flags; a battlefield is
# its blades.
_SPOKEN_ENVIRONMENT = {
    "old battlefield of rusted banners": "old grassy battlefield strewn with rusted blades",
    # A "fairy ring" reads as tiny: a ruined keep there was drawn a dollhouse among fairies.
    "fairy ring glade": "wide forest glade inside a ring of pale mushrooms",
    # A bare "canal city" drew present-day Amsterdam, railings and all.
    "canal city of arched bridges": "medieval walled canal city of arched stone bridges",
    # A bare "flooded" drew waves lapping at the bell.
    "flooded bell tower": "drowned bell tower",
}
SPOKEN["environment"] = _SPOKEN_ENVIRONMENT
# "swell" drew the surface waves of a sea inside the deep water.
SPOKEN["aspect"] = {"stirred by a slow swell": "clouded with stirred-up silt"}
# A subject that fell back to its kind said the label, "a flickering spirit or elemental".
SPOKEN["kind"] = {"spirit or elemental": "spirit"}
# Both lost their article: "rests on moss-covered altar stone", "bears stitched heraldic badge".
SPOKEN["extras"] = {"moss-covered altar stone": "moss-covered stone altar"}
# "a single hair woven with living leaves": hair is a mass noun and cannot be counted.
SPOKEN["appendages"] = {
    "hair woven with living leaves": "mane of hair woven with living leaves",
    "thistle-tuft hair": "shock of thistle-tuft hair",
}
# "in the form of a stone halls clinging to a cliff": a plural head behind a singular article.
SPOKEN["form"] = {
    "stone halls clinging to a sheer cliff": "row of stone halls clinging to a sheer cliff",
    "pagoda-roofed halls on a ridge": "group of pagoda-roofed halls on a ridge",
}
# "They wear a sun-blazoned plate" is a dinner plate.
SPOKEN["material"] = {
    "sun-blazoned plate": "sun-blazoned plate armour",
    "pilgrim-cloaked plate": "plate armour under a pilgrim's cloak",
    "chain-wrapped penitent plate": "plate armour wrapped in penitent's chains",
    "travel-stained plate and tabard": "travel-stained plate armour under a tabard",
    "plumed tourney plate": "plumed tourney plate armour",
    "gold-chased thane's plate": "gold-chased plate armour",
    "slag-crusted forge plate": "slag-crusted plate armour",
    "defaced holy plate": "defaced holy plate armour",
    "rime-crusted plate": "rime-crusted plate armour",
    "spiked hellforged plate": "spiked hellforged plate armour",
}
SPOKEN["markings"] = {"stitched heraldic badge": "stitched heraldic badges"}
# The haggling cook was drawn as a second fisher.
SPOKEN["situation"] = {
    "selling a basket of silver fish to a haggling cook": "holding up a basket of freshly caught silver fish",
    # A tusked boar and a mammoth have no claws to dig with.
    "digging into the ground with its claws": "tearing up the ground in great clods",
}
# #706 a marsh hydra on a snowbound peak.
# A marsh is a shore, not a coral reef.
VALUE_NEEDS["subkind"]["marsh hydra"] = frozenset({"shoreline"})
# Arid ground only: a giant scorpion on a frozen lake shore is a different animal.
# 1003 render test: dust alone kept a scorpion in six deserts. ``warm`` is granted to
# hot dry places, a jungle, and the warm caverns and arenas a scorpion also haunts.
for _p in (
    "red sandstone canyon", "desert of shifting dunes", "salt-crusted wasteland",
    "volcanic ashlands", "petrified forest", "desert oasis", "jungle temple ruins",
    "magma cavern", "dragon's hoard cavern", "gladiatorial arena", "blazing elemental plane",
):
    PLACE_AFFORDANCES[_p] = PLACE_AFFORDANCES[_p] | {"warm"}
VALUE_NEEDS["subkind"]["giant scorpion"] = frozenset({"warm"})
# #739 a bronze colossus filled a wizard's study.
for _v in ("bronze colossus", "behemoth", "elder dragon", "woolly mammoth"):
    VALUE_NEEDS["subkind"][_v] = VALUE_NEEDS["subkind"].get(_v, frozenset()) | frozenset({"vast"})
VALUE_NEEDS.setdefault("scale", {}).update({v: frozenset({"vast"}) for v in ("colossal", "titanic")})
# #748 a river barge on a stormy sea coast.
_add_traits("subkind", {"river barge": ("river-craft",)})
_add_traits(ENVIRONMENT_FIELD, {v: ("open-sea",) for v in (
    "storm-lashed sea cliffs", "black sand beach", "rocky coast of a stormy sea",
)})
# #706 a gaunt hydra with a heavy body.
_add_traits("condition", {"gaunt": ("wasted-state",)})
_add_traits("form", {
    v: ("heavy-build",) for pool in FORM_POOLS.values() for v in pool
    if any(w in v.split() for w in ("hulking", "heavy", "massive", "pot-bellied", "brawny", "stocky"))
    or v.startswith(("heavy-shouldered", "broad-shouldered", "barrel-chested"))
})
# #750 a "small" totem that is a vast skull.
_add_traits("form", {
    v: ("inherently-vast",) for pool in FORM_POOLS.values() for v in pool
    if v.split()[0] in ("vast", "colossal", "enormous")
})
# #715 a troll hurling a great stone with a knife and a bundle of logs in hand;
# #755 a naga offering a gift with open hands and a sword.
_BOTH_HANDS = (
    # 1003 a living statue swept an arm and held a spear: a stone scythe appeared and
    # the spear floated.
    "sweeping a heavy arm in a wide arc",
    "hurling a great stone", "offering a gift with open hands", "carrying a heavy stone block",
    "heaving a fallen log aside", "juggling three pebbles", "playing a haunting tune on a set of panpipes",
    "strumming a lute", "swinging an uprooted young tree like a club", "tearing the roof from a stone tower",
    # #1199 an ettin smashed a cart with a hunting knife in hand.
    "smashing a wooden cart to splinters",
    "stirring a huge iron cauldron", "hammering a red-hot blade on an anvil",
    # 0.9.0 render test: a golem pressing its body back together with a greatsword afloat.
    "crushing a heap of stones in its fists", "pressing a cracked piece of its body back into place",
)
_add_traits(SITUATION_FIELD, {v: ("both-hands-act",) for v in _BOTH_HANDS})
_HELD_KEYS = (
    "giant-kin", "small folk", "goblin shaman", "winged fey", "imp", "hybrid folk", "minotaur",
    "sea folk", "folk", "elf", "wood elf archer", "dwarf", "orc", "halfling", "knight", "paladin",
    "cleric", "archer", "ranger", "rogue", "bard", "monk", "sorcerer", "necromancer", "hedge witch",
    "druid", "wandering scholar", "herbalist", "travelling merchant", "gladiator", "pirate captain",
    "witch hunter", "undead", "construct",
    "queen", "court jester", "fisher", "farmer", "lizardfolk warrior",
    "crystal golem", "mummy", "clockwork guardian", "animated armour",
)
_add_traits("armament", {v: ("held-weapon",) for key in _HELD_KEYS for v in ARMAMENT_POOLS.get(key, ())})
_add_traits("extras", {"bundle of logs": ("held-weapon",)})
# A fist the size of a boulder holds no hilt.
_add_traits("appendages", {"boulder fist": ("fist-hand",)})
# #750 a "pristine" totem worn smooth; a torn gasbag is not new.
_add_traits("condition", {v: ("pristine-state",) for v in (
    "pristine", "gleaming", "newly launched", "newly built", "newly forged",
)})
_WORN_WORDS = ("weathered", "faded", "scuffed", "peeling", "chipped", "worn", "rust", "tarnish",
               "cracked", "cracks", "flaking", "gouged", "scorch", "soot", "grime", "stained", "battered",
               "dust", "moss", "lichen", "scoured", "rain-darkened", "mud")
for _field, _pools in (("surface_detail", SURFACE_DETAIL_POOLS), ("markings", MARKINGS_POOLS)):
    _add_traits(_field, {
        v: ("worn-material",) for pool in _pools.values() for v in pool if any(w in v for w in _WORN_WORDS)
    })
# #757 a wreck's gasbag has come down with it.
_WRECKED_FLYERS = (
    "torn gasbag sagging over a broken hull",
    "broken-masted hull trailing torn sails",
    "splintered skiff hull under torn canvas",
)
_add_traits("form", {v: ("inactive", "worn-material", "wreck-state") for v in _WRECKED_FLYERS})
# A wrecked galleon "under full sail" in a storm had no act left to do.
_add_traits("form", {
    v: ("under-sail",) for key in ("sky galleon", "cloud skiff") for v in FORM_POOLS[key] if v not in _WRECKED_FLYERS
})
_add_traits("form", {v: ("intact-gasbag",) for v in (
    "gasbag above a wooden hull", "twin gasbags above a long hull", "long gasbag above a slung gondola hull",
)})
_add_traits("condition", {"wrecked": ("wreck-state",)})
_add_traits(SITUATION_FIELD, {v: ("wreck-state",) for v in (
    "lying beached on its side", "lying toppled and smashed on its side", "rotting in the shallows",
    "plunging out of the sky trailing torn rigging",
)})
#: Only an intact ship drifts: a wreck or a torn gasbag falls instead. Its own trait,
#: so the wreck wins (a pair's first trait is the trigger, the second is re-drawn).
_add_traits(SITUATION_FIELD, {"drifting crewless on the wind": ("crewless-drift",)})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (("wreck-state", "crewless-drift"),)
TRAIT_REASONS["wreck-state|crewless-drift"] = "a wrecked ship cannot stay aloft"
# #746 a siege tower is pushed, and a cart pulled.
_add_traits("subkind", {"siege tower": ("pushed-vehicle",)})
_add_traits("subkind", {v: ("drawn-vehicle",) for v in (
    "war chariot", "merchant caravan wagon", "royal carriage", "painted travelling wagon",
)})
_add_traits(SITUATION_FIELD, {v: ("team-drawn-act",) for v in (
    "rumbling along a rutted road behind a team of horses",
    "drawing up at a crossroads behind a team of horses",
    "bouncing over rough ground behind a straining team of horses",
    "charging headlong across a battlefield behind armoured horses",
    "rolling through a city gate behind a team of horses",
    "rolling across worn cobbles behind a team of horses",
)})
_add_traits(SITUATION_FIELD, {v: ("pushed-act",) for v in (
    "being shoved forward by a crowd of straining soldiers",
    "creaking forward behind a line of pushing soldiers",
)})

_add_traits(SITUATION_FIELD, {v: ("air-borne",) for v in (
    "levitating in a storm of whirling sparks", "raking the air with a clawed swipe",
)})
# A hydra underwater with "smouldering nostrils".
_add_traits("emitters", {
    v: ("combustion",) for pool in EMITTER_POOLS.values() for v in pool
    if any(w in v for w in ("smoulder", "ember", "flame", "burning", "molten"))
})
# A battle-scarred chariot "gleaming with fresh gilding"; a colossal chariot.
_add_traits(SITUATION_FIELD, {"gleaming with fresh gilding": ("pristine-state",)})
_add_traits("condition", {v: ("worn-material",) for v in (
    "weathered", "battle-scarred", "storm-battered", "wrecked", "abandoned", "ruined", "crumbling",
    "cracked", "tarnished", "dust-covered", "moss-covered", "battle-worn", "grave-worn",
)})
_add_traits("scale", {v: ("huge-scale",) for v in ("huge", "colossal", "titanic")})
_add_traits("subkind", {v: ("cart-sized",) for v in (
    "war chariot", "merchant caravan wagon", "royal carriage", "painted travelling wagon", "cloud skiff",
)})

_add_traits("subkind", {"ruined keep": ("ruined-type",)})

# A known gap since round XX: the one sky place with no rock in view.
_add_traits(ENVIRONMENT_FIELD, {"sea of clouds": ("rockless-sky",)})
_add_traits(SITUATION_FIELD, {"banking hard around a spire of rock": ("rock-act",)})

TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("rockless-sky", "rock-act"),
    ("river-craft", "open-sea"),
    ("wasted-state", "heavy-build"),
    ("both-hands-act", "held-weapon"),
    ("fist-hand", "held-weapon"),
    ("pristine-state", "worn-material"),
    ("intact-gasbag", "wreck-state"),
    ("under-sail", "wreck-state"),
    ("pushed-vehicle", "team-drawn-act"),
    ("drawn-vehicle", "pushed-act"),
    ("cart-sized", "huge-scale"),
    ("ruined-type", "pristine-state"),
)
TRAIT_REASONS.update({
    "rockless-sky|rock-act": "there is no rock to bank around in a sea of clouds",
    "river-craft|open-sea": "a river barge does not put out into a stormy sea",
    "wasted-state|heavy-build": "a gaunt body is not a heavy one",
    "both-hands-act|held-weapon": "both hands are busy, so the weapon is set down",
    "fist-hand|held-weapon": "a fist the size of a boulder holds no hilt",
    "pristine-state|worn-material": "a new or pristine thing shows no wear",
    "intact-gasbag|wreck-state": "a wrecked airship's gasbag has come down with it",
    "under-sail|wreck-state": "a wrecked sky ship is not under full sail",
    "pushed-vehicle|team-drawn-act": "a siege tower is pushed, not drawn by horses",
    "drawn-vehicle|pushed-act": "a cart is drawn by horses, not shoved by soldiers",
    "cart-sized|huge-scale": "a chariot or a wagon is never colossal",
    "ruined-type|pristine-state": "a ruined keep is not newly built",
})


# ---------------------------------------------------------------------------
# Round XXV -- the 924 noon batch
# ---------------------------------------------------------------------------

CARDINALITY["appendages"].update({
    "hanging rope bridge": "a lone part", "spiral stair around the trunk": "a lone part",
})
# #1063 an airship in a catacomb crypt: a flying ship needs open sky.
for _v in SUBKIND_GROUPS["flying ship"]:
    VALUE_NEEDS["subkind"][_v] = VALUE_NEEDS["subkind"].get(_v, frozenset()) | _SKY
# #944 a banshee dragging a chain across a coral reef: she keens on the moors.
_add_traits("subkind", {"banshee": ("land-spirit",)})
# #1132 a staff on a silk-draped table in a village square: an indoor surface
# needs a room, and fantasy had no word for one. Every interior place is a room.
for _place in ("interior", *_ENV_INTERIOR):
    if _place in PLACE_AFFORDANCES:
        PLACE_AFFORDANCES[_place] = PLACE_AFFORDANCES[_place] | {"room"}
# Round XXXII: where a working person belongs. A farmer stood in a treasure vault, a
# fisher on a dry mountain and a ferry at the foot of a waterfall.
_COURT = frozenset({
    "royal throne room", "castle great hall", "grand palace ballroom", "castle courtyard", "ice palace hall",
    "tournament jousting field", "gladiatorial arena", "cobbled market square", "canal city of arched bridges",
})
_HOMES: dict[str, tuple[tuple[str, ...], frozenset[str]]] = {
    "farmland": (("farmer",), frozenset({
        "rolling highland hills", "wildflower meadow", "windswept moorland", "terraced hillside vineyard",
        "village of mushroom-capped cottages",
        "ancient oak forest", "field of standing stones", "bramble-choked valley", "towering bamboo forest",
        "old battlefield of rusted banners", "thorn-wrapped hillside of barrow mounds", "shallow river ford",
        "reed marsh", "village green", "cobbled market square", "walled city gate", "castle courtyard",
        "bustling night market",
    })),
    # A cathedral gargoyle crouched in a bamboo forest: it belongs to a building.
    "stonework": (("gargoyle",), _COURT - {"tournament jousting field", "gladiatorial arena"} | {
        "walled city gate", "ruined city plaza", "temple sanctum", "vaulted library", "dungeon cell block",
        "dwarven mountain stronghold gate", "dwarven great hall", "catacomb crypt", "treasure vault",
        "wizard's tower study", "domed star observatory", "overgrown elven ruins", "jungle temple ruins",
        "realm of endless night",
    }),
    # A lamia was drawn in a castle kitchen: it lairs where people no longer live.
    "serpent-lair": (("lamia",), frozenset({
        "valley of colossal dragon bones",
        "red sandstone canyon", "desert of shifting dunes", "salt-crusted wasteland", "petrified forest",
        "overgrown elven ruins", "field of standing stones", "jungle temple ruins", "desert oasis",
        "mangrove fen", "plunging waterfall gorge", "lake shore below a waterfall", "crystal cavern",
        "dragon's hoard cavern", "catacomb crypt", "underground river cavern", "abandoned mine tunnels",
        "ruined city plaza", "temple sanctum", "treasure vault", "dungeon cell block", "realm of endless night",
    })),
    "wolf-country": (("werewolf",), frozenset({
        "valley of colossal dragon bones",
        "ancient oak forest", "windswept moorland", "rolling highland hills", "high mountain pass",
        "snowbound mountain peak", "glacier valley", "petrified forest", "wildflower meadow",
        "bramble-choked valley", "overgrown elven ruins", "field of standing stones",
        "old battlefield of rusted banners", "thorn-wrapped hillside of barrow mounds", "towering bamboo forest",
        "shallow river ford", "lake shore below a waterfall", "frozen lake shore", "plunging waterfall gorge",
        "catacomb crypt", "abandoned mine tunnels", "village green", "walled city gate", "castle courtyard",
        "cobbled market square", "ruined city plaza", "castle great hall", "dungeon cell block",
        "tavern common room", "realm of endless night",
    })),
    "lizard-country": (("lizardfolk warrior",), frozenset({
        "red sandstone canyon", "desert of shifting dunes", "petrified forest", "overgrown elven ruins",
        "jungle temple ruins", "desert oasis", "towering bamboo forest", "black sand beach",
        "lake shore below a waterfall", "shallow river ford", "reed marsh", "mangrove fen", "pirate cove",
        "plunging waterfall gorge", "underground river cavern", "crystal cavern", "fungal grotto",
        "forest of giant mushrooms", "gladiatorial arena", "ruined city plaza", "bustling night market",
        "dungeon cell block", "temple sanctum", "volcanic ashlands", "old battlefield of rusted banners",
    })),
    "snowfield": (("dog sled", "reindeer sleigh"), frozenset({
        "high mountain pass", "snowbound mountain peak", "glacier valley", "frozen lake shore",
        "frozen realm of the frost giants",
    })),
    "fishing": (("fisher",), frozenset({
        "storm-lashed sea cliffs", "black sand beach", "lake shore below a waterfall", "shallow river ford",
        "reed marsh", "mangrove fen", "frozen lake shore", "rocky coast of a stormy sea", "pirate cove",
        "plunging waterfall gorge", "underground river cavern", "harbour town quay",
        "canal city of arched bridges",
    })),
    "ferry-water": (("river ferry",), frozenset({
        "lake shore below a waterfall", "shallow river ford", "reed marsh", "mangrove fen",
        "underground river cavern", "harbour town quay", "canal city of arched bridges",
    })),
    "revels": (("court jester",), _COURT | {
        "village of mushroom-capped cottages",
        "village green", "walled city gate", "bustling night market", "tavern common room", "castle kitchen",
        "dungeon cell block", "fairy ring glade", "elven treetop village",
    }),
    "realm": (("queen",), _COURT | {
        "old battlefield of rusted banners", "field of standing stones", "storm-lashed sea cliffs",
        "snowbound mountain peak", "enchanted forest glade", "walled city gate", "elven treetop village",
        "dwarven mountain stronghold gate", "dwarven great hall", "ruined city plaza", "temple sanctum",
        "vaulted library", "treasure vault", "domed star observatory", "catacomb crypt",
        "realm of endless night", "frozen realm of the frost giants", "fairy ring glade",
        "weathered ship deck at sea", "dungeon cell block",
    }),
}
for _token, (_types, _places) in _HOMES.items():
    for _place in _places:
        _band = next(b for b, places in ENVIRONMENT_BANDS.items() if _place in places)
        PLACE_AFFORDANCES[_place] = PLACE_AFFORDANCES.get(_place, PLACE_AFFORDANCES[_band]) | {_token}
    for _type in _types:
        VALUE_NEEDS["subkind"][_type] = VALUE_NEEDS["subkind"][_type] | {_token}
for _v in ("velvet cushion", "silk-draped table"):
    VALUE_NEEDS["extras"][_v] = VALUE_NEEDS["extras"][_v] | frozenset({"room"})
# #1035 a fortified bridge spanning nothing on a lava plain: it crosses water.
VALUE_NEEDS["subkind"]["fortified bridge"] = frozenset({"shoreline"})
# #934 an elven tree palace "trailing smoke from its chimneys": a palace in a
# tree or a gate in a mountain is not a cottage with a hearth and a washing line.
_add_traits("subkind", {v: ("grand-dwelling",) for v in ("elven tree palace", "dwarven stronghold gate")})
_add_traits(SITUATION_FIELD, {v: ("cottage-act",) for v in (
    "trailing smoke from its chimneys", "drying a line of washing in the breeze",
)})
# #1131 a skiff "skimming just above the canopy" of a treeless ravine.
for _v in ("skimming just above the canopy", "gliding low over the treetops"):
    VALUE_NEEDS[SITUATION_FIELD][_v] = VALUE_NEEDS[SITUATION_FIELD].get(_v, frozenset()) | _LIFE
# #1073 a hulking magma elemental seeping through a crack.
_add_traits("subkind", {v: ("solid-body",) for v in ("magma elemental", "ice elemental")})
# #935 a gilded airship with a torn gasbag over a broken hull.
_add_traits("condition", {"gilded": ("pristine-state",)})
# #919 a giant carrying a great throwing stone and a bundle of logs.
_add_traits("extras", {"bundle of logs": ("armful",)})
_add_traits("armament", {"tinker's hammer": ("held-weapon", "unbladed-weapon")})
# #1123 a troll whose "hide bears copper accents" grew copper coins: a metal
# accent is a fitting on gear, never a patch on bare hide.
_add_traits("accent_color", {v: ("metal-colour",) for v in ("gold", "silver", "bronze", "copper", "pewter")})
_add_traits("material", {v: ("bare-hide",) for key in ("troll", "ogre-kin") for v in MATERIAL_POOLS[key]})
# A monument towering over a traveller is not a small one.
_add_traits(SITUATION_FIELD, {"towering over a lone traveller who stares up at it": ("huge-deed",)})

# #899 a hand-sized cursed box set in an open dune sea was drawn the size of a
# house: an open landscape has nothing at hand's height to set it on or against.
_add_traits(ENVIRONMENT_FIELD, {
    place: ("open-landscape",)
    for band, places in ENVIRONMENT_BANDS.items() for place in places
    if {"vast", "ground"} <= PLACE_AFFORDANCES.get(place, PLACE_AFFORDANCES.get(band, frozenset()))
    and not {"structure", "room"} & PLACE_AFFORDANCES.get(place, PLACE_AFFORDANCES.get(band, frozenset()))
})

TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("aqueous", "land-spirit"),
    ("armful", "held-weapon"),
    ("bare-hide", "metal-colour"),
    ("grand-dwelling", "cottage-act"),
)
TRAIT_REASONS.update({
    "aqueous|land-spirit": "a banshee keens on the moors, not under the sea",
    "armful|held-weapon": "an armful of logs leaves no hand for a weapon",
    "bare-hide|metal-colour": "a metal accent is a fitting on gear, not a patch of hide",
    "grand-dwelling|cottage-act": "a palace in a tree has no cottage chimney or washing line",
})

#: #946 an unarmed monk "drawing a weapon", #1058 a dwarf with an axe drawing a
#: second one: an act that names the weapon needs a blade in hand to name.
_WEAPON_ACTS = (
    "raising their weapon high with a flourish", "raising their weapon into a guard",
    "rallying defenders with their weapon raised", "brandishing their weapon high", "charging with their weapon lowered",
)
_add_traits(SITUATION_FIELD, {v: ("blade-act",) for v in _WEAPON_ACTS})
_EDGED = tuple(
    v for pool in ARMAMENT_POOLS.values() for v in pool
    if "edged-weapon" in VALUE_TRAITS.get("armament", {}).get(v, ())
)
# The other half: a kit that holds no blade cannot be the blade the act names,
# so a monk with a quarterstaff never takes it (the engine skips a requirement
# it cannot fill).
_GROUP_OF = {v: g for g, members in SUBKIND_GROUPS.items() for v in members}
for _kind, _subs in SUBKIND_POOLS.items():
    for _sub in _subs:
        _key = next((k for k in (_sub, _GROUP_OF.get(_sub), _kind) if k in ARMAMENT_POOLS), None)
        if _key is not None and not set(ARMAMENT_POOLS[_key]) & set(_EDGED):
            _add_traits("subkind", {_sub: ("bladeless-kit",)})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (("bladeless-kit", "blade-act"),)
TRAIT_REASONS["bladeless-kit|blade-act"] = "a kit with no blade has no blade to raise, sharpen or charge with"
CONSTRAINTS = CONSTRAINTS + (
    ConstraintRule(
        type=RULE_REQUIRE, field=f"entity*.{SITUATION_FIELD}", values=_WEAPON_ACTS,
        requires_field="entity*.armament", requires_values=tuple(dict.fromkeys(_EDGED)),
        reason="an act that names a weapon needs a blade in hand",
    ),
)
# 0.8.0 render test: a drowned revenant "resting beneath a layer of dust" that
# "carries a single notched axe" rendered the axe floating beside it. A thing at
# rest holds nothing.
_add_traits(SITUATION_FIELD, {v: ("dormant-act",) for v in DORMANT_ACTS})
# An act that fills both hands puts the weapon down, the same as _BOTH_HANDS.
_add_traits(SITUATION_FIELD, {v: ("both-hands-act",) for v in (
    "clawing out of a stone coffin", "clawing up out of a shallow grave", "heaving a toppled statue upright",
)})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (("dormant-act", "held-weapon"),)
TRAIT_REASONS["dormant-act|held-weapon"] = "a thing at rest is not carrying a weapon"
# A form that names a posture gives way to an act that names another (horror's
# standing doll was drawn sitting).
_FORM_POSTURES = {
    "stand": ("standing robed figure with clasped hands",),
    "sit": ("seated figure with a hand over its face", "pot-bellied squatting figure"),
    "kneel": ("kneeling humanoid shape", "kneeling robed figure", "kneeling statuesque body"),
    "lie": ("reclining lion body with a human face",),
}
_add_traits("form", {v: (f"{p}-form",) for p, forms in _FORM_POSTURES.items() for v in forms})
_add_traits(SITUATION_FIELD, {
    v: (f"{p}-act",) for pool in SITUATION_POOLS.values() for v in pool
    for p, verbs in POSTURE_VERBS.items() if v.split()[0] in verbs
})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + tuple(
    (f"{a}-act", f"{f}-form") for a in POSTURE_VERBS for f in _FORM_POSTURES if a != f
)
TRAIT_REASONS.update({
    f"{a}-act|{f}-form": "the act's posture overrules a form that names another"
    for a in POSTURE_VERBS for f in _FORM_POSTURES if a != f
})

# ---------------------------------------------------------------------------
# Round XXVI -- the 925 morning batch
# ---------------------------------------------------------------------------

# #1219 a skeleton with a pair of glowing eyes and a pair of ember eye sockets:
# an eye that is a light is the eye.
_add_traits("emitters", {
    v: ("eye-light",) for pool in EMITTER_POOLS.values() for v in pool if " eye" in f" {v}"
})
_add_traits("sensors", {
    v: ("eye-part",) for pool in SENSOR_POOLS.values() for v in pool if " eye" in f" {v}"
})
# #1211 a sea serpent with a pair of raking claws.
_add_traits("armament", {v: ("claw-part",) for v in ("raking claw",)})
# #1217 a necromancer rolled like a rogue and carried a bard's lute.
_PURE_CASTERS = ("sorcerer", "hedge witch", "necromancer", "high elf mage", "orc shaman", "potion-brewer",
                 "wandering scholar", "druid")
_add_traits("subkind", {v: ("caster-role",) for v in _PURE_CASTERS})
_add_traits(SITUATION_FIELD, {v: ("acrobatic-act",) for v in (
    "diving into a forward roll", "leaping into a desperate lunge", "vaulting over a stack of crates",
    "loosing an arrow at full draw", "stringing a longbow",
)})
_add_traits(SITUATION_FIELD, {"strumming a lute": ("bard-kit",)})
_add_traits("extras", {"lute": ("bard-kit",)})
# A knight "unleashing a burst of arcane power".
_add_traits(SITUATION_FIELD, {v: ("spell-act",) for v in (
    "casting a crackling spell", "unleashing a burst of arcane power",
    "murmuring an incantation with eyes closed",
)})
# #1239 a reliquary resting on a plinth and sinking into the ground; #1251 a chalice
# resting on a standing stone while a knight lifts it. A crown turned "on its pedestal"
# while it rested on a silk-draped table.
_add_traits(SITUATION_FIELD, {v: ("placed-act",) for v in (
    "turning slowly on its pedestal toward the sound of footsteps",
    "held aloft by a young mage as its power erupts",
    "shining white as a kneeling knight lifts it high above his head",
    "being lifted from its resting place by a wide-eyed squire",
    "half-sunk into the ground and still sinking", "embedded in a stone altar",
    "emerging from a pool of still water", "levitating in a storm of whirling sparks",
    "lying wrapped in a moth-eaten cloth", "gathering dust on a forgotten shelf",
    "locked inside a rune-etched iron cage", "resisting a young squire straining to pull it free",
)})
_add_traits("extras", {v: ("resting-surface",) for v in EXTRAS_POOLS["relic"]})
# A "half-buried" dragon egg turned on its pedestal, or rested on a carved stone one.
_add_traits("form", {"half-buried scaled ovoid": ("buried-form",)})
_add_traits(SITUATION_FIELD, {v: ("off-the-ground-act",) for v in (
    "turning slowly on its pedestal toward the sound of footsteps",
    "held aloft by a young mage as its power erupts",
    "shining white as a kneeling knight lifts it high above his head",
    "levitating in a storm of whirling sparks", "embedded in a stone altar",
    "lying wrapped in a moth-eaten cloth", "gathering dust on a forgotten shelf",
    "locked inside a rune-etched iron cage",
)})
# A harp on a forgotten shelf, out on a rocky coast.
_add_traits(SITUATION_FIELD, {"gathering dust on a forgotten shelf": ("furnished-act",)})
_add_traits(ENVIRONMENT_FIELD, {
    place: ("unbuilt-ground",)
    for band, places in ENVIRONMENT_BANDS.items() for place in places
    if "ground" in PLACE_AFFORDANCES.get(place, PLACE_AFFORDANCES[band])
    and "structure" not in PLACE_AFFORDANCES.get(place, PLACE_AFFORDANCES[band])
})
# #1275 a lighthouse on a flooded street; the shared word keeps a guest one off it.
_add_traits("subkind", {"lighthouse": ("coastal-landmark",)})
# #1202 a "dust-covered" reliquary at a deep-sea vent: dust settles only in air.
VALUE_NEEDS["condition"]["dust-covered"] = _AIR
# #1308 a newly forged golem of cracked clay: a worn material is not new either.
_add_traits("material", {
    v: ("worn-material",) for pool in MATERIAL_POOLS.values() for v in pool if any(w in v for w in _WORN_WORDS)
})
# #1311 a tiny staff: a long thing is never tiny.
_add_traits("scale", {"tiny": ("tiny-scale",)})
# "a small minotaur ... bull-headed towering build", "a small hellhound ... massive
# hound body": a big word anywhere in the form, not only first, says it is big.
_add_traits("form", {
    v: ("inherently-vast",) for pool in FORM_POOLS.values() for v in pool
    if set(v.replace("-", " ").split()) & {"towering", "massive", "colossal", "enormous", "vast", "hulking", "huge"}
})
_add_traits("form", {v: ("long-form",) for pool in FORM_POOLS.values() for v in pool if v.startswith("long ")})

TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("eye-light", "eye-part"),
    ("limbless-body", "claw-part"),
    ("caster-role", "acrobatic-act"),
    ("caster-role", "bard-kit"),
    ("non-caster", "spell-act"),
    ("placed-act", "resting-surface"),
    ("unbuilt-ground", "furnished-act"),
    ("buried-form", "off-the-ground-act"),
    ("buried-form", "resting-surface"),
    ("long-form", "tiny-scale"),
)
TRAIT_REASONS.update({
    "eye-light|eye-part": "a glowing eye is the eye; a second pair was drawn",
    "limbless-body|claw-part": "a body with no limbs has no claws",
    "caster-role|acrobatic-act": "a spellcaster does not fight like a rogue or an archer",
    "caster-role|bard-kit": "a lute is a bard's",
    "non-caster|spell-act": "only a spellcaster casts",
    "unbuilt-ground|furnished-act": "open country has no shelf to gather dust on",
    "buried-form|off-the-ground-act": "a half-buried object is in the ground, not held or set on something",
    "buried-form|resting-surface": "a half-buried object rests in the ground",
    "placed-act|resting-surface": "an object held or moved does not also rest on its plinth",
    "long-form|tiny-scale": "a long staff is never tiny",
})

# #1195 a pixie with no height was drawn the size of a man: a measured kind always says it.
_MEASURED = ("troll", "ogre-kin", "giant", "goblinoid", "gnome-kin", "winged fey")
CONSTRAINTS = CONSTRAINTS + (
    ConstraintRule(
        type=RULE_REQUIRE, field="entity*.subkind",
        values=tuple(v for g in _MEASURED for v in SUBKIND_GROUPS[g]),
        requires_field="entity*.scale",
        requires_values=tuple(dict.fromkeys(v for g in _MEASURED for v in SCALE_POOLS[g])),
        reason="a giant or a fey is drawn at whatever size its height says, so it is always said",
    ),
)

# 1003 render test (sceneweaver103): "clockwork" drew a clock face on the chest; a
# battlefield "strewn with rusted blades" drew a forest of swords.
_SPOKEN_SUBKIND["clockwork guardian"] = "gear-driven brass guardian"
# Round XXIX: a bare "brass hound" is a statue or a gold-tinted dog; each says what moves it.
_SPOKEN_SUBKIND.update({
    "brass hound": "gear-driven brass hound", "brass stag": "cog-jointed brass stag",
    "brass spider": "rivet-plated brass spider", "brass falcon": "gear-driven brass falcon",
    "brass bull": "cog-jointed brass bull",
    "brass owl": "gear-driven brass owl",
    "bog sprite": "winged bog sprite",
    # The bare names drew a candle beside an imp and a metal robot in front of a church window.
    "coloured-glass knight": "knight made of coloured glass",
})
_SPOKEN_ENVIRONMENT["old battlefield of rusted banners"] = "old grassy battlefield of faded banners"

# Round XXVIII -- hands again: a priest kneeling in prayer held a hunting horn, a
# lantern or a rolled map, and a bearer shouldering a pack kept a battle axe in
# hand. An act that fills both hands leaves none for held gear or a great weapon;
# an act that names the weapon itself ("hefting a heavy weapon") keeps it.
_HANDS_FULL = tuple(v for v in _HANDS_BUSY if not any(w in v for w in ("weapon", "hammering")))
_add_traits(SITUATION_FIELD, {v: ("hands-full",) for v in _HANDS_FULL})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("hands-together", "hand-occupying"),
    ("hands-full", "two-handed-weapon"),
)
# A "hulking" troll with a "towering gaunt body": the gaunt form conflicts with the
# heavy condition the same way the gaunt condition does with a heavy form.
_add_traits("form", {
    v: ("wasted-state",) for pool in FORM_POOLS.values() for v in pool
    if any(w in v.split() for w in ("gaunt", "emaciated"))
})
_add_traits("condition", {"hulking": ("heavy-build",)})
TRAIT_REASONS.update({
    "hands-together|hand-occupying": "both hands are busy with the act, so nothing else is held",
    "hands-full|two-handed-weapon": "both hands are busy with the act, so the great weapon is put away",
})

# ---------------------------------------------------------------------------
# 0.8.0 -- what placement and place state need of the place, and what they rule out
# ---------------------------------------------------------------------------

_FLOOR = frozenset({"floor"})
#: Every placement and state declares its need, so a value authored under two keys
#: never takes the union of their defaults (the starved-context defect).
OMITTED_POOLS = OMITTED_POOLS | frozenset(
    ("variant", key) for key, values in VARIANT_POOLS.items() if not values and key in KINDS
)
CARDINALITY["armament"].update({v: "a hand weapon" for v in _VARIANT_ARMAMENT["orc"]})
# An elemental's substance is its colour: "a silver-white scouring wind" said it twice.
_add_traits("material", {
    v: ("self-coloured",) for key, values in _VARIANT_MATERIAL.items() if key != "orc" for v in values
})
# The variant word says what its looks say -- "a moss-grown earth elemental" is as
# mossy as its material -- so it carries their traits and the same rules rule it out
# (no moss in a desert, nothing weathered when newly summoned). Colour traits stay
# behind: they speak of the hull colour, which the variant does not name.
# Only the material is the variant's signature: a weapon's traits ("held-weapon")
# would rule the clan out of every act that keeps the hands busy.
_COLOUR_TRAITS = frozenset({"self-coloured", "states-a-colour"})
for _value, _variants in VALUE_VARIANTS["material"].items():
    _inherited = tuple(sorted(set(VALUE_TRAITS["material"].get(_value, ())) - _COLOUR_TRAITS))
    if _inherited:
        _add_traits("variant", {v: _inherited for v in _variants})
_add_traits("armament", {
    "heavy bearded axe": ("edged-weapon", "two-handed-weapon"),
    "barbed fishing spear": ("edged-weapon",),
    "spiked iron maul": ("unbladed-weapon", "two-handed-weapon"),
    "hooked desert blade": ("edged-weapon",),
    "jagged bone cleaver": ("edged-weapon",),
})

VALUE_NEEDS["staging"] = {
    **{v: frozenset() for v in _STG_SOME + _STG_SKY + _STG_UNDERWATER},
    **{v: frozenset({"ground"}) for v in _STG_WILDS + _STG_FOREST + _STG_MOUNTAIN + _STG_OTHERWORLD
       if v not in _STG_SOME},
    "far off across the open ground": frozenset({"open-ground"}),
    "high above the cloud tops": frozenset({"cloud-deck"}),
    **{v: frozenset({"shoreline"}) for v in _STG_SHORE if v not in _STG_SOME},
    **{v: _FLOOR for v in _STG_UNDERGROUND + _STG_SETTLEMENT + _STG_INTERIOR if v not in _STG_SOME},
}
VALUE_NEEDS["staging"].update({
    "far off across the open ground": frozenset({"open-ground", "ground"}),
    **{v: frozenset({"ground", "life"}) for v in STAGING_POOLS["forest of giant mushrooms"] if v not in _STG_SOME},
    "on a hummock of firmer ground": frozenset({"shoreline", "ground"}),
    "out on the frozen lake": frozenset({"shoreline", "cold"}),
    "at the edge of the ice": frozenset({"shoreline", "cold"}),
    "in front of a weathered stone wall": frozenset({"floor", "structure"}),
    "near the arena wall": frozenset({"floor", "structure"}),
    "at the far end of the quay": frozenset({"floor", "dock"}),
    **{v: frozenset({"floor", "structure"}) for v in _STG_INTERIOR},
    "at the edge of a lava channel": frozenset({"ground", "heat"}),
    "beside a jagged spire of ice": frozenset({"ground", "cold"}),
    "far off across the ice field": frozenset({"ground", "cold"}),
    **{v: frozenset({"sky", "ground"}) for v in (
        "at the wind-scoured edge of the spire", "on a narrow shelf of wind-worn rock",
        "partway up steps cut into the rock", "on a wet rock shelf above the drop",
        "at the foot of a mossy rock face",
    )},
    **{v: frozenset({"sky", "structure"}) for v in (
        "beside a crenellated parapet", "at the foot of a round stone turret",
        "at the top of a stair along the rampart",
    )},
    **{v: frozenset({"sky", "dock"}) for v in (
        "at the outer end of the pier", "beside a wooden loading crane", "beside a coil of thick mooring rope",
    )},
    "at the edge of the falling water": frozenset({"sky", "shoreline"}),
    **{v: frozenset({"submerged"}) for v in (
        "beside a huge sea-worn skull", "on a sunken timber landing", "among fallen roof beams",
        "at the foot of drowned stone steps", "at the edge of a smoking fissure",
        "beneath a low arch of pale stone",
    )},
    **{v: frozenset({"floor", "structure"}) for v in (
        "beside a fallen keystone block", "beside a stone bathing bench", "beneath a slanting timber rafter",
        "on a broad landing above a flight of steps", "beside a thick upright iron axle",
        "at the foot of a long flight of steps",
        "at the crown of the bridge", "at the near end of the bridge", "beside a carved silver post",
    )},
    **{v: frozenset({"ground"}) for v in (
        "far off across the gleaming flats", "on a pale crust just above the still water",
        "some way off along a glittering path", "beside a cracked glass stump", "beside a low ridge of salt",
    )},
})
for _key, _values in STAGING_POOLS.items():
    for _value in _values:
        VALUE_NEEDS["staging"].setdefault(_value, frozenset())
VALUE_NEEDS["aspect"] = {
    **{v: frozenset({"sky"}) for v in _ASP_SKY},
    **{v: frozenset({"sky", "floor"}) for v in _ASP_SNOW},
    **{v: frozenset({"sky", "cold"}) for v in _ASP_COLD},
    "strewn with fallen autumn leaves": frozenset({"life", "floor"}),
    "carpeted in spring wildflowers": frozenset({"life", "open-ground"}),
    "thick with lush summer growth": frozenset({"life"}),
    "in the bare grip of winter": frozenset({"life", "sky"}),
    "scorched by a recent wildfire": frozenset({"life", "ground"}),
    "littered with the wreckage of a battle": _FLOOR,
    "churned to mud by many hooves": frozenset({"ground"}),
    "strewn with fallen rock from a recent rockslide": frozenset({"ground"}),
    "strewn with shattered siege timbers": _FLOOR,
    "in a fierce sandstorm": frozenset({"sky", "dust"}),
    "half-buried in drifted sand": frozenset({"dust"}),
    "dusted with fresh volcanic ash": frozenset({"heat"}),
    "at a low tide that has bared the rocks": frozenset({"navigable"}),
    "battered by a heavy surf": frozenset({"navigable"}),
    "swollen with spring floodwater": frozenset({"shoreline", "life"}),
    "strewn with storm-tossed wreckage": frozenset({"shoreline"}),
    **{v: frozenset({"room"}) for v in _ASP_ROOM + _ASP_FEAST},
    **{v: _FLOOR for v in _ASP_CAVE if v not in ("littered with the wreckage of a battle",)},
    **{v: frozenset({"submerged"}) for v in _ASP_DEEP},
    **{v: frozenset({"structure", "sky"}) for v in _ASP_TOWN},
    **{v: frozenset({"room", "structure"}) for v in _ASP_ROOM + _ASP_FEAST},
    "strewn with old bones": _FLOOR,
    "torn by a fresh rift": frozenset({"ground"}),
    "ringed with fresh toadstools": frozenset({"life"}),
    **{v: frozenset({"void"}) for v in ASPECT_POOLS["astral void between worlds"]},
    **{v: frozenset({"heat"}) for v in ASPECT_POOLS["blazing elemental plane"]},
}
#: Snow and frost name the cold, but a fresh fall of snow on a village green is the
#: place's state, not a need of it; the trait rules keep it out of hot and arid places.
AFFORDANCE_ALLOWLIST = AFFORDANCE_ALLOWLIST | frozenset({
    "under a fresh fall of snow", "under a hard frost", "in swirling snow",
    "rime-crusted packed snow",
})

#: An act that leaves the ground cannot be done beside a boulder.
_OFF_GROUND = frozenset({"flies", "swims", "sails", "falls"})
_add_traits(SITUATION_FIELD, {
    value: ("off-ground",) for value, stances in _SITUATION_STANCES.items()
    if stances and stances <= _OFF_GROUND
})
_STG_COVER = (
    "beside a lone weathered boulder", "between two massive trunks", "beside a fallen trunk",
    "beside a cairn of piled stones", "beside a tangle of driftwood", "beside a towering pinnacle of rock",
    "partly screened by swaying weed", "beside a thick stone column", "in the mouth of a side passage",
    "beside a stack of barrels and crates", "in a far corner of the room", "just inside the doorway",
    "beside a heavy stone pillar", "beside a lone standing stone", "between two towering mushroom stalks",
    "beside a ring of smaller mushrooms", "at the foot of a towering mushroom",
    "beside a wind-carved rock spire", "half-hidden among the tall reeds",
    "among the tangled mangrove roots", "among the toppled columns", "in the mouth of a ruined doorway",
    "beside a waterfall spilling off an island's edge", "beside a stack of lobster pots",
    "between two market stalls", "beside the tilt barrier", "beside the courtyard well",
    "beside a moss-covered stump", "beside a drifting shard of rock", "beside a fissure spilling flame",
    "beside a jagged spire of ice",
)
_add_traits("staging", {
    value: ("ground-staging",) for value, needs in VALUE_NEEDS["staging"].items()
    if needs & {"ground", "floor", "shoreline"}
})
_add_traits("staging", {value: ("cover-staging",) for value in _STG_COVER})
_add_traits("kind", {kind: ("big-kind",) for kind in ("dragon", "giant-kin", "structure", "vessel")})
# Added one trait at a time: in one literal the later "weather-aspect" entry replaced
# "rain-aspect" and "snow-aspect", and rain fell on the dunes and the lava.
_add_traits("aspect", {v: ("rain-aspect",) for v in (*_ASP_RAIN, "at night in the rain")})
_add_traits("aspect", {v: ("snow-aspect",) for v in (
    *_ASP_SNOW, *_ASP_COLD, "in swirling snow", "in the bare grip of winter",
)})
# A plain night says nothing about the weather, so it goes with a storm in the context.
_add_traits("aspect", {v: ("weather-aspect",) for v in (*_ASP_SKY, *_ASP_COLD, "in a fierce sandstorm") if v != "at night"})
_add_traits("aspect", {
    **{v: ("season-aspect",) for v in _ASP_SEASON},
    "scorched by a recent wildfire": ("fire-scorched",),
    "scorched by a recent fire": ("fire-scorched",),
    **{v: ("wet-aspect",) for v in (
        "churned to mud by many hooves", "swollen with spring floodwater", "half-flooded", "with rainwater pooled across the floor",
        "dripping with water from above",
    )},
})
_add_traits(CONTEXT_FIELD, {
    **{v: ("weather-context",) for v in _CTX_SNOW + _CTX_SAND + (
        "waterspout twisting offshore", "bolt of lightning lancing down from a storm cloud",
    )},
    "line of wildfire creeping along a far ridge": ("fire-context",),
})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("off-ground", "ground-staging"),
    ("air-borne", "ground-staging"),
    ("large-scale", "cover-staging"),
    ("inherently-vast", "cover-staging"),
    ("big-kind", "cover-staging"),
    ("hot-place", "snow-aspect"),
    ("arid-place", "snow-aspect"),
    ("hot-place", "rain-aspect"),
    ("arid-place", "rain-aspect"),
    ("arid-place", "woodland-act"),
    ("arid-place", "season-aspect"),
    ("weather-context", "weather-aspect"),
    ("fire-context", "fire-scorched"),
    ("arid-place", "wet-aspect"),
    ("hot-place", "wet-aspect"),
    ("hands-busy", "two-handed-weapon"),
    ("always-night", "night-aspect"),
    ("sun-act", "night-aspect"),
)
TRAIT_REASONS.update({
    "off-ground|ground-staging": "a subject in the air or the water is not standing beside a landmark",
    "air-borne|ground-staging": "a subject in the air is not standing beside a landmark",
    "large-scale|cover-staging": "a huge subject is not screened by a boulder or a pillar",
    "inherently-vast|cover-staging": "a vast subject is not screened by a boulder or a pillar",
    "big-kind|cover-staging": "a dragon, giant, building or ship is not screened by a boulder",
    "hot-place|snow-aspect": "snow does not lie in a hot place",
    "arid-place|snow-aspect": "snow does not lie in a desert",
    "hot-place|rain-aspect": "rain is not falling in a place of fire",
    "arid-place|rain-aspect": "rain is not falling in a desert",
    "arid-place|woodland-act": "no tree fell and no moss grew in a desert",
    "arid-place|season-aspect": "a desert has no leaves to fall and no meadow to flower",
    "weather-context|weather-aspect": "the context already says what the weather is doing",
    "fire-context|fire-scorched": "a fire still burning has not scorched the place yet",
    "arid-place|wet-aspect": "a desert is not running with mud or floodwater",
    "hot-place|wet-aspect": "a place of fire is not standing in water",
    "hands-busy|two-handed-weapon": "one hand is busy with the act, so the great weapon is put away",
    "always-night|night-aspect": "the place already says it is night",
    "sun-act|night-aspect": "nothing basks in the sun at night",
})
_add_traits("aspect", {v: ("night-aspect",) for v in (*_ASP_NIGHT, "under a night sky streaked with falling stars")})
_add_traits(ENVIRONMENT_FIELD, {v: ("always-night",) for v in (
    "bustling night market", "realm of endless night",
)})
_add_traits("situation", {"basking flat on a sun-warmed rock": ("sun-act",)})

# A standing stone circle trailed incense "from its roof".
_add_traits("subkind", {v: ("roofless-type",) for v in ("standing stone circle",)})
_add_traits("subkind", {v: ("chimneyless-type",) for v in ("lighthouse", "windmill")})
_add_traits("situation", {v: ("roof-act",) for v in (
    "trailing incense smoke from its roof", "catching a sudden gust across its roof",
)})
_add_traits("situation", {"trailing smoke from its chimneys": ("chimney-act",)})
_WALLLESS = ("standing stone circle", "wayside shrine")
_add_traits("subkind", {v: ("windowless-type",) for v in (*_WALLLESS, "dwarven stronghold gate")})
_add_traits("subkind", {v: ("wallless-type",) for v in _WALLLESS})
_add_traits("emitters", {"luminous arched window": ("window-part",)})
_add_traits("surface_detail", {v: ("wall-part",) for v in (
    "ivy climbing the walls", "crumbling battlements", "arrow-scarred walls", "fresh whitewash",
)})
_add_traits("markings", {"painted crests above the gate": ("wall-part",)})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("windowless-type", "window-part"), ("wallless-type", "wall-part"),
) + (("roofless-type", "roof-act"), ("chimneyless-type", "chimney-act"))
TRAIT_REASONS.update({
    "windowless-type|window-part": "this place has no windows",
    "wallless-type|wall-part": "this place has no walls",
    "roofless-type|roof-act": "this place has no roof",
    "chimneyless-type|chimney-act": "this building has no chimney",
})


# ---------------------------------------------------------------------------
# Round XXXII -- the new places, types and what they rule out
# ---------------------------------------------------------------------------

VALUE_NEEDS["staging"].update({
    **{v: frozenset({"deck"}) for v in _STG_DECK if v not in _STG_SOME},
    "half-hidden among the bamboo stalks": frozenset({"ground", "life"}),
    "beside a moss-covered boulder": frozenset({"ground", "life"}),
    "at the far end of a row of stalls": frozenset({"floor", "structure"}),
    "at the foot of an arched bridge": frozenset({"floor", "structure", "shoreline"}),
    "at the edge of the canal": frozenset({"floor", "structure", "shoreline"}),
})
VALUE_NEEDS["aspect"].update({v: frozenset({"deck"}) for v in _ASP_DECK})
# Round XXXIII
VALUE_NEEDS["staging"].update({
    **{v: _GROUND for v in STAGING_POOLS["valley of colossal dragon bones"] if v not in _STG_SOME},
    "in front of a round cottage door": frozenset({"floor", "structure"}),
    "partway along a path of flat stones": frozenset({"ground"}),
})
_add_traits("subkind", {
    "flying carpet": ("cart-sized",), "bubbling cauldron": ("cart-sized",),
})
_add_traits("staging", {
    v: ("ground-staging",) for v, needs in VALUE_NEEDS["staging"].items()
    if needs & {"ground", "floor", "shoreline", "deck"}
})
_add_traits("staging", {v: ("cover-staging",) for v in (
    "half-hidden among the bamboo stalks", "beside a moss-covered boulder", "beside the main mast",
)})
# A polished scale on a scarred or cracked hide said two things about one skin.
_add_traits("surface_detail", {"gleaming polished scales": ("flawless-hide",)})
_add_traits("material", {
    v: ("scarred-hide",) for key in ("winged dragon", "serpent wyrm", "sea wyrm", "many-headed dragon")
    for v in MATERIAL_POOLS[key] if any(w in v for w in ("scar", "crack", "barnacle", "pitted", "mud"))
})
_add_traits("condition", {"battle-scarred": ("scarred-hide",), "moss-crusted": ("scarred-hide",)})
_add_traits("markings", {"old battle scars in parallel rows": ("scarred-hide",)})
_add_traits("subkind", {
    "river ferry": ("river-craft",), "hot-air balloon": ("cart-sized",),
    "dog sled": ("cart-sized",), "reindeer sleigh": ("cart-sized",),
})
_add_traits("form", {v: ("intact-gasbag",) for v in FORM_POOLS["hot-air balloon"]})
_add_traits("material", {
    v: ("self-coloured",) for key in ("djinn", "celestial guardian") for v in MATERIAL_POOLS[key]
})
_add_traits("armament", {
    "long fishing gaff": ("unbladed-weapon", "long-weapon"), "hay pitchfork": ("unbladed-weapon", "long-weapon"),
    "harvest sickle": ("edged-weapon",),
})
_add_traits("extras", {v: ("hand-occupying",) for v in (
    "painted wooden puppet", "basket of silver fish", "basket of apples", "sack of grain", "folded silk fan",
    "wax-sealed scroll",
)})
_ROLE_HANDS = (
    "carrying a squealing piglet under one arm",
    "combing out long dark hair with a bone comb", "throwing a wide rope net over a charging boar",
    "tearing a treaty in two before a shocked envoy",
    "placing a wreath of laurel on a young hero", "juggling four painted balls",
    "turning a cartwheel before a crowd of onlookers", "toppling off a pair of stilts",
    "balancing a tall stack of plates", "hauling a bulging net out of the water",
    "wrestling a thrashing fish half their own size", "mending a torn fishing net",
    "gutting a fish on an upturned crate", "heaving a giant prize pumpkin onto a cart",
    "baiting a row of iron hooks", "untangling a knotted fishing net",
    "fending off a huge snapping fish with an oar", "wrestling a writhing eel into a bucket",
    "holding a huge silver fish aloft in triumph",
    "pushing a wheelbarrow heaped with turnips", "scattering seed from a canvas sling",
    "hauling on a rope as the deck heaves",
    "pouring wine for a nervous traveller",
    "playing a small harp for a spellbound shepherd",
    "threading a string of pearls",
    "stroking a hooded cobra",
    "snapping a heavy chain stretched between their wrists",
    "wrestling a huge grey wolf",
    "dragging a broken shackle from one ankle",
    "clutching a torn silver locket",
    "gnawing on a huge bone",
    "tearing at a silver collar around their neck",
    "digging up a buried bundle of clothes",
    "bounding forward on all fours",
    "drinking from the water on all fours",
    "carrying a lost child home on their shoulders",
    "sitting hunched with their arms around their knees",
    "wrestling a huge snapping crocodile",
    "hauling a giant catfish up the bank",
    "threading teeth onto a leather cord",
    "stretching a hide across a wooden frame",
    "beating a hide drum with both palms",
    "sharpening a bone spearhead on a flat stone",
    "wringing the water out of a fishing net",
    "prying open a giant clam with a knife",
    "roasting a whole fish over a campfire",
    "daubing war paint across their snout",
    "sweeping every dish off a banquet table",
    "placing a medal around a kneeling warrior's neck",
    "whispering behind a fan to a smirking advisor",
    "accepting a jewelled box from a bowing ambassador",
    "pushing carved soldiers across a war table beside two generals",
    "feeding a strip of meat to a falcon on their wrist",
    "leading a leopard on a golden chain",
    "pouring wine for a wounded knight",
    "dropping a gold ring into a beggar's cupped hands",
    "dancing with a blushing young squire",
    "accepting a daisy from a small child",
    "waiting with both hands clasped at the waist",
    "diving through a hoop held by a laughing child",
    "snatching the wig off a startled nobleman",
    "leaping over the backs of three kneeling courtiers",
    "breathing a plume of fire before a gasping crowd",
    "dancing a wooden puppet before two giggling children",
    "pulling a string of scarves from a startled merchant's ear",
    "walking on their hands past a row of clapping servants",
    "playing a tiny fiddle for a weeping baron",
    "tossing apples to a scrambling crowd of children",
    "walking a tightrope above a gaping crowd",
    "banging a tambourine beside a dancing dog",
    "slumped on a barrel with their chin in both hands",
    "heaving a huge leaping fish out of the water with a long gaff",
    "dragging a giant catfish out of the water by its gills",
    "hauling a dripping sea chest up in a net",
    "beating back a flock of thieving gulls with an oar",
    "hanging silver fish on a drying rack",
    "weighing a huge fish on a hanging scale",
    "selling a basket of silver fish to a haggling cook",
    "casting a wide round net over the water",
    "lifting a wicker trap full of crabs out of the water",
    "reeling in an old boot on a fishing line",
    "sitting on an upturned crate with a fishing line in the water",
    "wrestling a squealing pig",
    "leaping over a wooden fence ahead of a charging bull",
    "chasing a fox with a hen in its jaws",
    "hauling on the halter of a stubborn donkey",
    "toppling off a loaded hay cart",
    "pulling a bleating calf out of a muddy ditch",
    "milking a brown cow into a wooden bucket",
    "shearing a struggling sheep",
    "carrying a lamb across their shoulders",
    "feeding a crowd of clucking hens",
    "carrying two full buckets on a wooden yoke",
    "leading a huge shaggy ox by a rope",
    "guiding a plough behind two oxen",
    "filling a basket with red apples",
    "cracking open a walnut for a tame crow",
    "polishing a prize red apple on a sleeve",
)
_add_traits(SITUATION_FIELD, {v: ("both-hands-act", "hands-busy", "hands-together") for v in _ROLE_HANDS})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (("scarred-hide", "flawless-hide"),)
TRAIT_REASONS["scarred-hide|flawless-hide"] = "a scarred or crusted hide is not polished"


# Far off, a model drops the action and its victim: only an idle act is placed there.
_far_stagings, _busy_acts = far_placement_traits(STAGING_POOLS, SITUATION_TIERS)
_add_traits("subkind", {"bone-cage colossus": ("inherently-vast",)})
_add_traits("subkind", {"moss-backed giant tortoise": ("inherently-vast",)})
_add_traits("subkind", {"antlered frost hound": ("frost-bound",)})
_add_traits("variant", {"ice-hewn": ("frost-bound",)})
_add_traits("variant", {"volcanic-plated": ("heat-bound",)})
_add_traits("environment", {"artificer's clock-tower workshop": ("interior-place",)})
_add_traits(SITUATION_FIELD, {v: ("frost-bound",) for v in _S_ARTIFACT_EV_WATER_IDEAS})
_add_traits("staging", _far_stagings)
_add_traits(SITUATION_FIELD, _busy_acts)
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (("busy-act", "far-staging"),)
TRAIT_REASONS["busy-act|far-staging"] = "an action is lost when its subject stands far off"


# What a subject is doing has to allow what it is doing to another subject: a
# sleeping dragon was "hunting" and a fleeing kobold was "hunting" too. The act is the
# trigger, so the relation is re-drawn; a locked relation re-draws the act instead.
_AWAY_ACTS: tuple[str, ...] = (
    "bolting in sudden alarm", "fleeing with a stolen trinket", "hiding behind a barrel",
    "hiding behind a giant mushroom", "hiding under a broad leaf", "peering out from a hiding place",
    "peering out from behind a rock", "pulling away from a shouting man on the bank",
    "recoiling in alarm", "scrambling away in panic", "reeling back from a sudden blinding flash",
    "bounding away with a stolen scroll in its jaws", "darting away in a zigzag",
    *_S_DRAGON_RETREAT, *_S_GIANT_RETREAT, *_S_UNDEAD_RETREAT, *_S_CONSTRUCT_RETREAT,
    *_S_DRAGON_RETREAT_SKY, *_S_GIANT_RETREAT_CAVE, *_S_RETREAT_DEEP, *_S_GUARDIAN_RETREAT,
    *_S_DJINN_RETREAT, *_S_FALCON_RETREAT, *_S_WEREWOLF_RETREAT, *_S_FOLK_RETREAT,
)
#: Acts that can also be running or hiding. Only these and the ones above go with
#: "fleeing from": a medic sketched a fossil while fleeing from an android.
_FLIGHT_ACTS = frozenset(_AWAY_ACTS) | {
    "banking hard on one wingtip", "bouncing over rough ground behind a straining team of horses",
    "dashing over the snow with its bells swinging", "diving aside from a blast of flame",
    "diving beneath the waves", "diving for cover", "diving steeply out of the clouds",
    "diving with its wings folded back", "dodging a hail of arrows with a crouching archer aboard",
    "drifting through a stone wall", "ducking back into cover", "ducking beneath a low archway",
    "fading into a curl of vapour", "galloping across a meadow", "galloping across open ground",
    "gliding into a sheltered cove", "gliding through the depths", "leaping a crack in the ice",
    "leaping clear over a fallen log", "leaping over a wooden fence ahead of a charging bull",
    "outracing a swooping dragon with a terrified rider aboard", "peering around a corner",
    "ploughing ahead at full speed", "rowing hard with every oar", "running before a storm",
    "scuttling sideways across the rocks", "seeping through a narrow crack", "shrinking to a faint flicker",
    "shrinking to a knee-high wisp of itself", "slipping silently between tree trunks",
    "sprinting forward in long strides", "turning sharply to avoid a collision", "turning to look back",
}
#: Asleep, or lying in ambush: nothing here is going anywhere.
_ASLEEP_ACTS = SLEEP_ACTS | {
    "half-buried in sand with only its stinger showing",
    "dozing with a curl of smoke above its nostrils", "dozing with eyes shut",
    "dozing with their chin on folded arms", "listening to the wind with closed eyes",
    "resting with their eyes closed", "sleeping curled in a loose heap",
    "sleeping on a mound of spilled coins", "sleeping with one eye half open",
    "snoring beneath a drift of fallen leaves",
}
#: At rest: neither rushing at another subject nor running from one.
_AT_REST: tuple[str, ...] = tuple(sorted(
    v for v, tier in SITUATION_TIERS.items()
    if tier == "idle" or v.startswith(("sitting ", "kneeling ", "resting ", "squatting "))
))
#: Out of control or coming to pieces: a ship "breaking in half" was "guarding" another.
_HELPLESS_ACTS: tuple[str, ...] = tuple(sorted(v for v in SITUATION_TIERS if v.startswith((
    "being ", "breaking apart ", "bubbling over ", "burning ", "careening ", "cracking down ",
    "collapsing ", "heeling ", "listing ", "lurching onto ", "overturning ", "shedding cargo ",
    "shedding loose ", "snapping its ropes ", "splitting along ", "sticking fast ", "stuck ",
    "swaying under ", "taking on water ", "tipping as ", "toppling off ", "trembling as hairline ",
    "tripping ", "tumbling ",
))))
#: Settled work: a pilot "running a pre-flight check" was "attacking" a beacon.
_BUSY_ACTS: tuple[str, ...] = tuple(sorted(v for v in SITUATION_TIERS if v.startswith((
    "accepting ", "admiring ", "breaking up a cart ", "planting a banner ", "arguing ", "baiting ",
    "balancing ", "bandaging ", "banging ", "braiding ", "brushing ", "carrying a farmer ",
    "carrying a laughing ", "carrying a sleeping ", "carrying a wedding ", "carrying an old ",
    "carving ", "casting a wide round ", "coaxing ", "combing ", "conjuring ", "counting ",
    "cracking open a walnut ", "cupping a small ", "dancing ", "daubing ", "drinking ", "drying ",
    "feeding ", "filling ", "fitting ", "gathering herbs ", "grazing ", "grooming ", "gutting ",
    "haggling ", "hammering a red-hot ", "handing ", "hanging lanterns ", "hanging silver ",
    "hauling a bulging ", "hauling a dripping ", "hauling a giant ", "heaving a giant prize ",
    "heaving a huge ", "helping ", "herding ", "holding a huge ", "holding out ", "honing ", "housing ",
    "hosting ", "inspecting ", "juggling ", "laughing and ", "laying ", "licking ", "lifting a cloak ",
    "lifting a wicker ", "mending ", "milking ", "mixing ", "murmuring ", "offering ", "picking a lock ",
    "picking their ", "placing ", "playing ", "polishing ", "poring ", "pouring wine ",
    "pulling a string ", "pushing a wheelbarrow ", "pushing carved ", "quenching ", "reeling in ",
    "roasting ", "rummaging ", "scattering seed ", "scratching ", "selling ", "setting a snare ",
    "sharpening ", "shearing ", "sniffing a strange ", "spearing ", "stacking ", "stirring a bubbling ",
    "stirring a huge ", "straightening ", "stretching a hide ", "stringing ", "stroking ", "strumming ",
    "studying ", "taking a coin ", "teaching ", "tending ", "threading a string ", "threading teeth ",
    "tidying ", "tinkering ", "toasting ", "tossing a fish ", "tossing apples ", "trading ",
    "turning the pages ", "tying ", "unpacking ", "unrolling ", "untangling ", "wallowing ", "weaving ",
    "weighing ", "whispering ", "wrestling a ", "wringing ",
))))
#: Everything but where one body lies against another.
_WILLED_RELATIONS: tuple[str, ...] = tuple(v for v in RELATION_POOL if v not in {
    "looming over", "towering over",
    "dwarfed by", "side by side with", "just out of reach of",
})
_RELATIONS_TO_THE_AWAKE: tuple[str, ...] = (
    "hunting", "fleeing from", "ignoring", "riding", "duelling", "stalking", "confronting",
    "parleying with", "following", "hiding from", "leading", "taming", "challenging",
    "just out of reach of",
)
_RELATIONS_AT_SPEED: tuple[str, ...] = (
    "attacking", "hunting", "riding", "creeping toward", "duelling", "stalking",
    "following", "leading", "taming", "healing", "challenging", "charging at", "approaching",
    "cornering",
)
#: The states that leave a subject nothing but a dormant act; without these a locked
#: relation re-draws the act and the state hands the same act back.
_STILL_STATES: tuple[str, ...] = tuple(sorted(
    v for v, traits in VALUE_TRAITS["condition"].items() if {"inactive", "asleep"} & set(traits)
))
_RELATIONS_NOT_IN_FLIGHT: tuple[str, ...] = tuple(v for v in _WILLED_RELATIONS if v not in {
    "fleeing from", "hiding from", "facing", "watching",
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
        excludes_field=RELATION_ANY, excludes_values=("looming over", "towering over"),
        reason="a small subject does not loom over another",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field="second.scale", values=_SMALL_SCALES,
        excludes_field=RELATION_ANY, excludes_values=("dwarfed by",),
        reason="a small subject does not dwarf another",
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
        type=RULE_EXCLUDE, field="first.condition", values=_STILL_STATES,
        excludes_field=RELATION_ANY, excludes_values=_WILLED_RELATIONS,
        reason="a subject that is asleep, ruined or shut down does nothing to another",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field="first.condition", values=("calm",),
        excludes_field=RELATION_ANY, excludes_values=("fleeing from", "hiding from"),
        reason="a calm subject is not running or hiding",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field="first.form", values=_WRECKED_FLYERS,
        excludes_field=RELATION_ANY, excludes_values=_WILLED_RELATIONS,
        reason="a wrecked hull does nothing to another subject",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field="second.condition", values=_STILL_STATES,
        excludes_field=RELATION_ANY, excludes_values=_RELATIONS_TO_THE_AWAKE,
        reason="this relation needs the other subject awake and able to act",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field=f"first.{SITUATION_FIELD}", values=tuple(sorted(DORMANT_ACTS | _ASLEEP_ACTS)),
        excludes_field=RELATION_ANY, excludes_values=_WILLED_RELATIONS,
        reason="something lifeless or asleep does nothing to another subject",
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
        type=RULE_EXCLUDE, field=f"first.{SITUATION_FIELD}",
        values=tuple(sorted(set(SITUATION_TIERS) - _FLIGHT_ACTS)),
        excludes_field=RELATION_ANY, excludes_values=("hiding from",),
        reason="a subject busy with something else is not also hiding",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field=f"second.{SITUATION_FIELD}", values=_AWAY_ACTS,
        excludes_field=RELATION_ANY, excludes_values=("fleeing from", "hiding from"),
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


# An act that names a thing needs a place that has it. Reading random scenes of two
# subjects found a roof stripped of its thatch in an observatory, a fallen log in a
# library, a priest recoiling at the bottom of the sea and a dragon asleep in mid-air.
#: ``footing``: something to lie, stand or land on (the astral void holds a body up as a
#: dream does). ``dry``: a witness who breathes air can be there.
for _band, _places in ENVIRONMENT_BANDS.items():
    for _place in _places:
        _affords = PLACE_AFFORDANCES.get(_place, PLACE_AFFORDANCES[_band])
        if {"floor", "submerged", "void"} & _affords:
            _affords = _affords | {"footing"}
        PLACE_AFFORDANCES[_place] = _affords if "submerged" in _affords else _affords | {"dry"}
for _needs, _acts in (
    ({"sky", "ground"}, (
        "vaulting over a fallen log", "leaping clear over a fallen log", "heaving a fallen log aside",
        "sweeping a band of raiders away in a spinning sandstorm", "sitting on a mossy stone lost in thought",
        "bobbing ahead along a marsh path",
    )),
    ({"ground"}, ("crashing down onto the rocks below",)),
    ({"sky", "floor"}, (
        "throwing a wide rope net over a charging boar", "keeping pace beside a mounted knight",
        "roasting a whole fish over a campfire",
        # A horse led through a treasure vault, a cart burnt in a tavern.
        "leading a horse by the reins", "tying knots in a horse's mane",
        "smashing a wooden cart to splinters", "breaking up a cart for firewood",
        "scorching a wooden cart until it blackens",
    )),
    ({"sky", "ground"}, ("hurling a bolt of lightning at a tower",)),
    # A cottage stands in the country too; asking for a town (``structure``) all but
    # retired these, because an elemental is hardly ever put in one.
    ({"sky", "farmland"}, (
        "drenching a field in a sudden downpour", "setting a dry hedge ablaze",
        "tearing the thatch from a roof", "spinning the weathervane on top of a barn", "lifting a cloak from a washing line",
    )),
    ({"sky"}, (
        "scanning the horizon with a spyglass", "tracing the stars with an outstretched finger",
    )),
    ({"navigable"}, ("singing to a passing ship", "circling over a shipwreck")),
    ({"shoreline"}, ("wrestling a huge snapping crocodile", "pouring itself over a mill wheel")),
    ({"life", "air"}, (
        "grazing quietly", "awakening a ring of mushrooms", "leading a stag through the undergrowth",
        "thrashing through tangled undergrowth", "half-swallowed by the forest",
    )),
    ({"room"}, ("patrolling a long corridor",)),
    ({"structure"}, ("sweeping every dish off a banquet table",)),
    # People on foot, met in the open sky.
    ({"dry", "footing"}, (
        "tugging playfully at a traveller's cloak", "whispering into a sultan's ear",
        "lifting a screaming merchant into the air on a column of smoke",
        "pointing the way for a lost traveller",
        "straining at its ropes above a cheering crowd",
    )),
    ({"floor"}, (
        "rising from a fountain basin", "washing over a flight of steps", "dancing over a bed of coals",
        "rising out of a puddle in a towering column", "drawing a puddle up into its body",
        "carving a small wooden totem", "weaving a garland", "lashing a nearby banner to shreds",
    )),
    ({"dry"}, (
        "pulling a thread of lightning down from above",
        "cracking open to spill golden light over a kneeling knight",
        "blinding a startled thief with a burst of golden light",
        "pulsing brighter as a wary knight edges closer",
        "splitting with a crack of white light as a robed priest recoils",
        "spilling slow ribbons of light around a dozing guard",
        "crackling with violet lightning that arcs toward a nervous apprentice",
    )),
    ({"footing"}, (
        "dozing with a curl of smoke above its nostrils", "dozing with eyes shut",
        "sleeping curled in a loose heap", "sleeping on a mound of spilled coins",
        "sleeping with one eye half open", "standing alert with its head raised", "standing locked mid-roar",
        "standing with a cracked stony flank", "streaked with lichen and weather", "stalking slowly forward",
        "pacing back and forth", "crouching to spring", "freezing mid-step", "resting with its head lowered",
        "resting with its eyes half closed", "grooming its scales with a long tongue",
        "coiling around a toppled column", "curling around a toppled statue",
        "shattering a toppled statue with a crack of force", "swirling around a fallen banner",
        "looming out of a cracked jar over a frightened potter", "playing chess with an old vizier",
        "helping a weary pilgrim stand", "lifting a wounded knight out of the rubble",
        "limping from an old wound", "guarding a heap of gnawed bones", "laying a hand on a bowed head", "stooping to hear a small child speak",
        "lowering its gaze to a kneeling knight", "holding up three fingers to a wide-eyed fisherman",
        "stepping between two duelling knights", "staying a headsman's axe with one hand",
        "unfurling its wings over a kneeling pilgrim", "bowing low to a ragged young thief",
        "conjuring a heap of gold coins for a wide-eyed merchant",
        "turning a greedy thief into a golden statue", "breaking a prisoner's chains with a touch",
    )),
):
    for _act in _acts:
        VALUE_NEEDS[SITUATION_FIELD][_act] = VALUE_NEEDS[SITUATION_FIELD][_act] | frozenset(_needs)
#: What puts a body to sleep or turns it to stone puts it down.
for _state in ("slumbering", "petrified"):
    VALUE_NEEDS["condition"][_state] = VALUE_NEEDS["condition"].get(_state, frozenset()) | {"footing"}
# A look or a kind that needs a dry place: a cobwebbed statue and a candle-flame wisp stood on the seabed.
for _field, _need, _values in (
    ("subkind", "dry", ("air elemental", "storm elemental", "will-o'-wisp")),
    ("surface_detail", "dry", ("cobwebbed joints", "dust in the carvings")),
    ("surface_detail", "ground", ("mud-caked flanks", "mud-caked legs")),
    ("form", "dry", ("vast domed-shell turtle body with a grassy wooded island on its back",)),
):
    for _v in _values:
        VALUE_NEEDS.setdefault(_field, {}).update({_v: VALUE_NEEDS.get(_field, {}).get(_v, frozenset()) | {_need}})
# A painted wagon and a royal carriage do not charge into battle; a chariot does.
_add_traits("subkind", {v: ("civil-wagon",) for v in (
    "merchant caravan wagon", "royal carriage", "painted travelling wagon",
)})
_add_traits(SITUATION_FIELD, {v: ("war-team-act",) for v in _S_CART_EV_GROUND_WAR})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (("civil-wagon", "war-team-act"),)
TRAIT_REASONS["civil-wagon|war-team-act"] = "a wagon for trade or travel does not charge into battle"

# "A windmill is dwarfed by a painted travelling wagon": the kind is massive, this type is not.
_MODEST_TYPES: tuple[str, ...] = (
    "river barge", "river ferry", "cloud skiff", "flying carpet", "war chariot", "merchant caravan wagon",
    "royal carriage", "painted travelling wagon", "dog sled", "reindeer sleigh", "shrine", "wayside shrine",
    "witch's hut",
)
CONSTRAINTS = CONSTRAINTS + (
    ConstraintRule(
        type=RULE_EXCLUDE, field="second.subkind", values=_MODEST_TYPES,
        excludes_field=RELATION_ANY, excludes_values=("dwarfed by",),
        reason="a cart, a small boat or a shrine does not dwarf another subject",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field="first.kind", values=("structure",),
        excludes_field=RELATION_ANY, excludes_values=("dwarfed by", "just out of reach of"),
        reason="a building is neither dwarfed nor stepping out of reach",
    ),
)


FANTASY_PACK = GenrePack(
    slug="fantasy",
    display="Fantasy",
    class_suffix="Fantasy",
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
    value_tiers={SITUATION_FIELD: SITUATION_TIERS},
    tier_weights=TIER_WEIGHTS,
    trait_conflicts=TRAIT_CONFLICTS,
    trait_reasons=TRAIT_REASONS,
    kind_capabilities=KIND_CAPABILITIES,
    relation_roles=RELATION_ROLES,
    omitted_pools=OMITTED_POOLS,
    shared_vocabulary=SHARED_VOCABULARY,
    distinct_within_entity=DISTINCT_COUNTS,
    pool_groups=POOL_GROUPS,
    value_cardinality=CARDINALITY,
    cardinality_counts=CARDINALITY_COUNTS,
    environment_bands=ENVIRONMENT_BANDS,
    motifs=MOTIFS,
    spoken=SPOKEN,
    foreign_nouns=FOREIGN_NOUNS,
    foreign_noun_fields=FOREIGN_NOUN_FIELDS,
    archetypes=ARCHETYPES,
    archetype_of_kind=ARCHETYPE_OF_KIND,
    archetype_override_field="subkind",
    archetype_of_override=ARCHETYPE_OF_SUBKIND,
    prose=PROSE,
)
