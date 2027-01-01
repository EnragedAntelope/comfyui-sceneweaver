"""The horror ``GenrePack``.

The third genre, built on the seam sci-fi proved and fantasy reused. Nothing
under ``nodes/`` or ``engine/`` imports it; the repo-root ``__init__.py`` does.

**Same field keys as sci-fi and fantasy, horror labels.** A ``SCENE_ENTITY``
payload is matched to its host scene by field key, so a sci-fi alien wired into a
haunted chapel keeps its whole morphology.

**What this pack carries over, by construction:**

* Coherence is declared, not listed: a place affords, a value needs, a form says
  how it holds itself up, and two facts that cannot both hold are a trait
  conflict. ``engine/`` never learns what a ghoul is.
* Liveness is a **closed list**, and for horror it inverts: a walking corpse is
  live. ``DORMANT_ACTS`` is what a thing at rest can be doing -- a corpse lying
  in its coffin, a doll on its shelf, a house standing silent.
* **Dread is staging, not spectacle.** Stillness is priced higher than in the
  other genres: a figure standing motionless at the end of a hall is the frame.
* **Gore is a filter, off by default.** Graphic values are tagged
  ``conflict_only`` and the node labels the filter "No gore" / "Any" /
  "Gore only", defaulting to "No gore".
* Never negate, never name rendering: "fog", "mist", "shadow", "dim", "at
  night" are the style's words. Darkness is a place fact (``dark``).
* Content guidelines (``docs/genre-roadmap.md``): no real people or tragedies,
  no mental illness as a monster, no living religious or cultural figure as a
  monster, no trademarks, and no child in peril.

Authoring rules are the other packs': bare article-less noun phrases, situations
open with a gerund and are legible in one still frame, and are authored in
buckets that declare tier, tag, needs, stances and liveness once.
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

#: Horror reads close: most things are person-sized, and a few are vast.
SCALE_WEIGHTS: dict[str, float] = {
    "small": 1.0, "large": 1.5, "hulking": 1.0, "towering": 0.8, "gargantuan": 0.4,
}

COUNT_WEIGHTS: dict[str, float] = {
    "a dozen": 0.35, "a cluster of": 0.6,
}

#: A thing at rest is the quiet frame horror is good at; weighted so it stays an
#: occasional one rather than a still life on every seed.
CONDITION_WEIGHTS: dict[str, float] = {
    "entombed": 0.4, "dormant": 0.3, "abandoned": 0.45, "boarded-up": 0.45,
}

KIND_WEIGHTS: dict[str, float] = {
    "undead": 1.3, "spirit": 1.1, "cryptid": 1.2, "eldritch horror": 0.9, "mortal": 1.2,
    "cursed object": 0.3, "haunted place": 0.7, "swarm": 0.8,
}


# ---------------------------------------------------------------------------
# The entity fields -- IN WIDGET ORDER. Never reorder; only ever append.
# ---------------------------------------------------------------------------

ENTITY_FIELDS: "OrderedDict[str, FieldSpec]" = OrderedDict([
    ("kind", FieldSpec(
        group=_IDENTITY, label="Kind",
        tooltip="What this entity fundamentally is. Scopes every other field on this slot -- "
                "its options and its labels. Set to None to leave the slot empty.",
        brief=True, scope=(ENVIRONMENT_FIELD,), weights=KIND_WEIGHTS,
    )),
    ("subkind", FieldSpec(
        group=_IDENTITY, label="Type",
        tooltip="The specific type within the kind -- a ghoul, a banshee, a porcelain doll.",
        kind_scoped=True, tag_scoped=True, brief=True,
    )),
    ("scale", FieldSpec(
        group=_IDENTITY, label="Scale",
        tooltip="How big it is relative to a person.",
        brief=True, scope=("subkind", KIND_FIELD), weights=SCALE_WEIGHTS, omission_weight=6.0,
    )),
    ("condition", FieldSpec(
        group=_IDENTITY, label="Condition",
        tooltip="Age, decay and state -- rotting, freshly risen, entombed, boarded-up.",
        brief=True, scope=("subkind", KIND_FIELD), omission_weight=0.8, weights=CONDITION_WEIGHTS,
        tag_scoped=True,
    )),
    ("variant", FieldSpec(
        group=_IDENTITY, label="Variant",
        tooltip="A hidden draw: what this one was before -- a funeral-dressed zombie, a "
                "battlefield skeleton. It picks which of the type's looks go together.",
        widget="hidden", scope=("subkind", KIND_FIELD), omission_weight=1.0,
    )),
    ("form", FieldSpec(
        group=_FORM, label="Form",
        tooltip="The silhouette: a gait, a build, a body plan, a building's shape.",
        scope=("subkind", "kind"),
    )),
    ("material", FieldSpec(
        group=_FORM, label="Material",
        tooltip="What it is covered in, made of, or wearing.",
        scope=("subkind", "kind"),
    )),
    ("primary_color", FieldSpec(
        group=_SURFACE, label="Primary colour",
        tooltip="The colour of the thing itself -- skin, robes, wallpaper. Never the lighting.",
        scope=("subkind", KIND_FIELD),
    )),
    ("accent_color", FieldSpec(
        group=_SURFACE, label="Accent colour",
        tooltip="A secondary colour: trim, a stain, a sash.",
    )),
    ("markings", FieldSpec(
        group=_SURFACE, label="Markings",
        tooltip="Scrawled sigils, stains, burn marks. Carries no readable lettering.",
        scope=("subkind", KIND_FIELD),
    )),
    ("surface_detail", FieldSpec(
        group=_SURFACE, label="Surface detail",
        tooltip="Finish and wear at close range -- cracked varnish, grave dirt, wet rot.",
        scope=("subkind", "kind"), tag_scoped=True,
    )),
    ("appendages", FieldSpec(
        group=_COMPONENTS, label="Appendages",
        tooltip="What sticks out: antlers, claws, tendrils, a lantern pole, a chimney.",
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
        tooltip="What shines with its own light: eyes that catch the dark, a lantern, "
                "a cold spectral flame.",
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
        tooltip="The colour of the unnatural light. Belongs to the subject, not the lighting.",
        renders_with="emitters", scope=("subkind", KIND_FIELD),
    )),
    ("armament", FieldSpec(
        group=_COMPONENTS, label="Armament",
        tooltip="Weapons and implements, carried or grown: a cleaver, a sickle, claws.",
        scope=("subkind", KIND_FIELD), tag_scoped=True, count_partner="armament_count",
    )),
    ("armament_count", FieldSpec(
        group=_COMPONENTS, label="Armament count",
        tooltip="How many.",
        scope=("armament", KIND_FIELD), weights=COUNT_WEIGHTS,
        count_partner="armament", renders_with="armament",
    )),
    ("sensors", FieldSpec(
        group=_COMPONENTS, label="Sensors",
        tooltip="How it watches: eyes, too many eyes, a blank stare.",
        scope=("subkind", KIND_FIELD), count_partner="sensor_count",
    )),
    ("sensor_count", FieldSpec(
        group=_COMPONENTS, label="Sensor count",
        tooltip="How many.",
        scope=("sensors", KIND_FIELD), weights=COUNT_WEIGHTS,
        count_partner="sensors", renders_with="sensors",
    )),
    ("aperture", FieldSpec(
        group=_COMPONENTS, label="Aperture",
        tooltip="The opening: a mouth, a mask, a door hanging open.",
        scope=("subkind", "kind"), tag_scoped=True,
    )),
    ("extras", FieldSpec(
        group=_COMPONENTS, label="Extras",
        tooltip="One more distinguishing thing -- a lantern, a satchel, a chain of keys.",
        scope=("subkind", KIND_FIELD),
    )),
])

SCENE_FIELDS: "OrderedDict[str, FieldSpec]" = OrderedDict([
    (ENVIRONMENT_FIELD, FieldSpec(
        group=_SCENE, label="Environment",
        tooltip="Where the scene is: the wilds, a graveyard, the water, a town, a room, "
                "underground, or somewhere that should not exist.",
    )),
    (SITUATION_FIELD, FieldSpec(
        group=_SCENE, label="Situation",
        tooltip="What this entity is doing -- often something very still.",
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
                "dread and story. Always a thing in the world, never a lighting instruction.",
        scope=(ENVIRONMENT_FIELD,), omission_weight=1.3,
    )),
    ("staging", FieldSpec(
        group=_SCENE, label="Placement",
        tooltip="Where the first subject is in the place -- among the leaning headstones, at "
                "the far end of the hall. Said of the place, never of the picture.",
        scope=(ENVIRONMENT_FIELD,), omission_weight=3.0,
    )),
    ("aspect", FieldSpec(
        group=_SCENE, label="Place state",
        tooltip="What is happening to the place -- driving rain, fallen leaves, a ransacked "
                "room, or night over an open-air place.",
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
# Environments -- eight bands
# ---------------------------------------------------------------------------

_ENV_WILDS = (
    "dead forest of bare black trees",
    "overgrown cornfield",
    "bayou swamp",
    "snowbound pine woods",
    "withered apple orchard",
    "windswept moor of standing stones",
    "rocky ravine",
    "hedge maze",
    "barricaded farmyard",
    "deserted forest campsite",
    "overgrown playground",
)
_ENV_GRAVES = (
    "overgrown cemetery",
    "sunken churchyard",
    "family burial plot behind a farmhouse",
    "field of crooked grave markers",
    "flooded potter's field",
    "columbarium wall of cracked niches",
    "snow-drifted hillside cemetery",
    "abandoned plague pit mound",
)
_ENV_WATERSIDE = (
    "drowned village shoreline",
    "rotting fishing pier",
    "black lake shore",
    "flooded quarry edge",
    "sunken salt-marsh causeway",
    "collapsed stone breakwater",
    "beached iron trawler hull",
    "stagnant canal lock",
)
_ENV_UNDERWATER = (
    # "flooded" reads as shallow and walkable, which fights the band's own
    # ", deep underwater" staging suffix -- a diver at knee height and a
    # diver at full submersion are two different images at once.
    "drowned church nave",
    "murky lake bottom",
    "sunken ship hold",
    "frozen lake bed",
    "flooded subway tunnel",
    "sunken carnival carousel",
    "submerged orchard of dead trees",
    "drowned mine gallery",
)
_ENV_TOWN = (
    "empty small-town main street",
    "abandoned carnival fairground",
    "derelict roadside motel",
    "boarded-up village square",
    "flooded suburban street",
    "abandoned desert mining town",
    "highway jammed with abandoned cars",
    "military roadblock on an empty highway",
    "deserted highway rest stop",
)
_ENV_INTERIOR = (
    "hospital corridor after closing",
    "flooded cellar",
    "attic crawlspace",
    "abandoned chapel",
    "basement boiler room",
    "hospital morgue",
    "taxidermy parlour",
    "dusty manor ballroom",
    "peeling hotel hallway",
    "farmhouse kitchen",
    "abandoned theatre stage",
    "overgrown greenhouse",
    "wax museum gallery",
    "lighthouse lamp room",
    "looted supermarket aisle",
    "abandoned school corridor",
    "derelict subway platform",
    "mildewed old library",
    "derelict nursery",
    "abandoned train carriage",
    "church belfry",
    "funeral parlour",
    "old operating theatre",
    "slaughterhouse cold store",
    "padded asylum cell",
    "candlelit seance parlour",
    "empty laundromat after closing",
    "shuttered movie palace auditorium",
)
_ENV_UNDERGROUND = (
    "catacomb ossuary",
    "brick sewer tunnel",
    "collapsed mine shaft",
    "crypt beneath a chapel",
    "cave strewn with bones",
    "concrete fallout shelter",
)
_ENV_OTHERWORLD = (
    "endless crimson hallway",
    "void of drifting furniture",
    "flesh-walled chamber",
    "endless staircase over a black void",
    "upside-down manor hall",
    "flooded hall of endless doors",
)

ENVIRONMENT_POOL: tuple[str, ...] = (
    _ENV_WILDS + _ENV_GRAVES + _ENV_WATERSIDE + _ENV_UNDERWATER + _ENV_TOWN + _ENV_INTERIOR
    + _ENV_UNDERGROUND + _ENV_OTHERWORLD
)

ENVIRONMENT_BANDS: dict[str, tuple[str, ...]] = {
    "wilds": _ENV_WILDS,
    "graveyard": _ENV_GRAVES,
    "waterside": _ENV_WATERSIDE,
    "underwater": _ENV_UNDERWATER,
    "town": _ENV_TOWN,
    "interior": _ENV_INTERIOR,
    "underground": _ENV_UNDERGROUND,
    "otherworld": _ENV_OTHERWORLD,
}

#: What else is in the shot, keyed by band or by place (a place key wins).
CONTEXT_POOLS: dict[str, tuple[str, ...]] = {
    # Round XXXII
    "deserted forest campsite": (
        "torn canvas tent", "ring of blackened stones around cold ashes", "overturned camping stove",
        "hammock strung between two trees", "hiking backpack spilled open on the ground",
    ),
    "overgrown playground": (
        "rusted swing set", "tilted merry-go-round", "leaning metal slide", "weed-choked seesaw",
        "sandbox choked with dead leaves",
    ),
    "abandoned school corridor": (
        "row of dented steel lockers", "overturned classroom desk", "trophy cabinet with cracked glass",
        "stack of mildewed textbooks", "dried-up drinking fountain",
    ),
    "derelict subway platform": (
        "stalled train with its doors jammed open", "row of tiled pillars", "dead escalator",
        "rusted turnstile", "wooden bench heaped with rags",
    ),
    "mildewed old library": (
        "towering bookcase of rotting volumes", "rolling ladder beside a crammed shelf",
        "reading desk heaped with open books", "drift of torn pages across the floor",
        "cracked globe on a brass stand",
    ),
    "derelict nursery": (
        "paint-chipped rocking horse", "old wooden crib", "dangling mobile of paper stars",
        "heap of threadbare teddy bears", "toy chest with its lid ajar",
    ),
    "abandoned train carriage": (
        "row of torn leather seats", "luggage rack of battered suitcases", "row of dangling strap handles",
        "sliding door jammed half open", "dining trolley on its side",
    ),
    "church belfry": (
        "great cracked bronze bell", "tangle of frayed bell ropes", "row of small tarnished bells",
        "steep wooden ladder", "louvred stone arch",
    ),
    "wilds": (
        "abandoned car rusting in the weeds", "ring of stacked stones",
        "scarecrow on a leaning post", "hunting cabin with a sagging roof",
        "single torn coat snagged on a fence post", "rusted barbed-wire fence",
    ),
    "graveyard": (
        "row of leaning headstones", "open grave with a spade beside it",
        "stone angel with a broken wing", "rusted iron cemetery gate",
        "crumbling family mausoleum",
    ),
    "waterside": (
        "overturned rowing boat on the bank", "line of rotting pilings",
        "church steeple jutting from the water", "tangle of drowned tree roots",
    ),
    "underwater": (
        "drifting pews", "sunken rowing boat", "tangle of drowned tree roots",
        "scatter of old bones in the silt",
    ),
    # A church has no boat in it (a sunken rowing boat is the band's).
    "drowned church nave": (
        "drifting pews", "cracked altar furred with silt",
        "fallen chandelier half-buried in silt", "stained-glass window clouded with weed",
        "scatter of old bones in the silt",
    ),
    "town": (
        "row of boarded-up shopfronts", "abandoned bicycle on its side",
        "flickering motel sign", "shuttered gas station", "empty playground swing set",
    ),
    "abandoned carnival fairground": (
        "rusted carousel of wooden horses", "collapsed striped tent", "stalled ferris wheel",
        "boarded-up ticket booth", "row of rusted bumper cars",
    ),
    "interior": (
        "door standing ajar at the end of the room", "overturned chair",
        "wall scrawled with sigils", "row of dusty framed pictures", "cracked mirror on the wall",
    ),
    "hospital corridor after closing": (
        "abandoned gurney", "row of swinging double doors", "wheelchair facing the wall",
        "row of empty waiting-room chairs", "overturned medicine trolley",
    ),
    "funeral parlour": (
        "row of open coffins lined with white satin", "coffin lid gouged with fingernail scratches",
        "embalming table with leather straps", "veiled mourner sitting alone in the front row",
        "stand of blackened funeral lilies",
    ),
    "old operating theatre": (
        "ring of masked surgeons watching from the tiered benches", "surgeon's stained apron hanging on a hook",
        "tray of rusted bone saws", "stained sheet drawn over a still figure",
        "row of cloudy specimen jars",
    ),
    "slaughterhouse cold store": (
        "man-sized bundle hanging from a steel hook", "row of steel hooks swinging on a ceiling rail",
        "heavy steel door standing ajar", "line of cloth-wrapped carcasses",
        "pair of bare feet showing beneath a plastic strip curtain",
    ),
    "padded asylum cell": (
        "wall scratched with hundreds of tally marks", "pair of eyes staring in through the door slot",
        "straitjacket sitting upright against the wall", "iron bed frame with cut leather straps",
        "clawed-open patch of wall spilling horsehair",
    ),
    "candlelit seance parlour": (
        "ring of sitters with their eyes rolled back white", "round table floating above the carpet",
        "tall veiled mirror", "wall of mirrors draped in black cloth",
        "empty chair pulled out at a round table",
    ),
    "hospital morgue": (
        "row of steel cold-storage doors", "sheeted body on a steel table",
        "drain set into a tiled floor", "steel trolley of surgical tools", "clipboard hanging from a hook",
    ),
    "taxidermy parlour": (
        "wall of mounted animal heads", "workbench of glass eyes and wire",
        "stuffed owl under a glass dome", "fox posed mid-leap on a plinth", "jar of cloudy preserving fluid",
    ),
    "farmhouse kitchen": (
        "table laid for a meal nobody finished", "row of jars on a crooked shelf",
        "cast-iron stove", "rocking chair by the hearth", "basket of rotting apples",
    ),
    "abandoned theatre stage": (
        "row of empty velvet seats", "tattered stage curtain", "rigging of ropes and sandbags",
        "prompter's box at the stage edge", "rack of moth-eaten costumes",
    ),
    "overgrown greenhouse": (
        "shattered glass panes", "tangle of dead vines", "stack of cracked clay pots",
        "rusted watering can", "potting bench under a broken pane",
    ),
    "wax museum gallery": (
        "velvet rope on brass posts", "glass display case", "empty plinth",
        "headless wax figure", "row of wax figures in period dress",
    ),
    "lighthouse lamp room": (
        "iron spiral staircase", "salt-streaked glass walls", "rusted iron railing",
        "brass turning gear of the beacon", "logbook open on a small desk",
    ),
    "hedge maze": (
        "overgrown stone fountain", "weathered garden statue", "gap in the tall hedge",
        "rusted wrought-iron bench", "dead-end alcove with a stone urn",
    ),
    # Content ideas round -- unsettling even when empty.
    "flooded potter's field": (
        "numbered wooden grave stake poking above black muck", "half-submerged pine coffin drifting sideways",
        "half-submerged iron burial marker", "muddy mound ringed with drowned weeds",
    ),
    "columbarium wall of cracked niches": (
        "row of shattered brass urn niches spilling pale ash", "cracked stone plaque scratched with tally marks",
        "wilted wreath hanging from a rusted nail", "niche forced open from the inside",
    ),
    "snow-drifted hillside cemetery": (
        "dark wet handprints pressed onto a snow-covered headstone", "open grave half-filled with drifted snow",
        "bare footprints circling a stone angel then stopping", "leaning wrought-iron fence choked in snow",
    ),
    "abandoned plague pit mound": (
        "collapsed trench marked by splintered quarantine stakes", "pile of blackened lime sacks splitting open",
        "tilted wooden cross ringed with dead brambles", "mounded clay sunk into a hollow depression",
    ),
    "sunken salt-marsh causeway": (
        "rotted wooden milepost standing in black tidewater", "abandoned muddy boot beside the crumbling edge",
        "collapsed wooden guardrail disappearing into weeds", "half-sunk rowing boat full of black water",
    ),
    "collapsed stone breakwater": (
        "pile of wave-battered granite blocks streaked with oil", "snapped iron bollard trailing frayed rope",
        "row of dead pale fish trapped between the stones", "waterlogged suitcase wedged in a stone crevice",
    ),
    "beached iron trawler hull": (
        "rusted anchor chain dangling into dark sand", "shattered wheelhouse glass streaked with salt",
        "snagged fishing net heaped across the leaning deck", "open cargo hatch yawning above rusted iron ribs",
    ),
    "stagnant canal lock": (
        "swollen timber lock gate crusted with pale slime", "rusted winch wheel chained with a heavy padlock",
        "floating bundle of dark rags pressed against the gate", "oil-slicked scum gathering along stone steps",
    ),
    "flooded subway tunnel": (
        "derailed subway car half-buried in dark silt", "row of shattered platform lamps vanishing into darkness",
        "floating leather briefcase pressed against the tiled wall", "rusted turnstile standing upright on the sunken track",
    ),
    "sunken carnival carousel": (
        "circle of peeling wooden horses grinning underwater", "rusted brass pole wrapped in drifting pale weed",
        "cracked mirrored centre panel reflecting warped faces", "shattered awning frame sagging over sunken benches",
    ),
    "submerged orchard of dead trees": (
        "gnarled bare apple branches swaying in the current", "drowned wooden ladder leaning against dead bark",
        "cluster of pale rotting fruit drifting among roots", "rusted barbed-wire fence snagged with dark cloth",
    ),
    "drowned mine gallery": (
        "collapsed timber shoring beam pinning an empty helmet", "rusted ore cart tipped sideways on sunken rails",
        "silt-choked doorway barred with heavy chains", "tangle of snapped hoist cables drifting in the water",
    ),
    "empty laundromat after closing": (
        "row of open washing machines dripping dark water", "trail of muddy wet child-sized footprints leading behind the dryers",
        "overturned wire basket spilling stained linen", "cracked glass front door barred with a rusted chain",
    ),
    "shuttered movie palace auditorium": (
        "slashed velvet screen sagging across the stage", "rows of tattered red seats facing a dark balcony",
        "torn film reel spilling tangled black ribbon down the aisle", "single bolted exit door gouged with fingernail marks",
    ),
    "deserted highway rest stop": (
        "shattered payphone receiver dangling against concrete", "empty car idling with both doors swung open",
        "boarded-up restroom door smeared with black handprints", "row of cracked concrete picnic tables in weeds",
    ),
    "abandoned desert mining town": (
        "rusted mine cart on a broken track", "swinging saloon doors", "dry well with a rotted cover",
        "wind-scoured wooden storefronts",
    ),
    # Round XXIX -- after the collapse. No sign and no lettering: a sign draws text.
    "highway jammed with abandoned cars": (
        "overturned ambulance", "jackknifed tanker truck", "burnt-out station wagon",
        "suitcase burst open across the asphalt",
    ),
    "military roadblock on an empty highway": (
        "row of concrete barriers", "wall of stacked sandbags", "abandoned army truck",
        "chain-link fence topped with coiled razor wire",
    ),
    "barricaded farmyard": (
        "row of sharpened wooden stakes", "pickup truck parked across the gate",
        "hay wagon tipped on its side", "rusted water tank on stilts",
    ),
    "looted supermarket aisle": (
        "overturned shopping cart", "row of stripped bare shelves", "toppled freezer cabinet",
        "drift of torn packaging across the floor",
    ),
    "concrete fallout shelter": (
        "row of steel bunk beds", "shelf stacked with canned food", "heavy steel blast door",
        "hand-cranked radio on a folding table",
    ),
    "underground": (
        "heap of stacked skulls", "rusted grate in the floor", "row of stone coffins",
        "trickle of black seepage",
    ),
    "brick sewer tunnel": (
        "rusted grate in the floor", "trickle of black seepage", "rusted access ladder",
        "arched outflow pipe", "iron sluice gate",
    ),
    "otherworld": (
        "door standing open onto nothing", "staircase ending in midair",
        "row of identical doors",
        "grandfather clock with a blank dial", "dining table laid for a single guest",
    ),
}


# ---------------------------------------------------------------------------
# Kinds and types
# ---------------------------------------------------------------------------

KINDS: tuple[str, ...] = (
    "undead",
    "spirit",
    "cryptid",
    "eldritch horror",
    "mortal",
    "cursed object",
    "haunted place",
    "swarm",
)

#: 0.14.0: a doll on a cave floor or a lake bed was a prop somebody dropped. The places in
#: ``_HOMES["playroom"]`` that have a doll in them already.
_KINDS_PLAYROOM = ("undead", "spirit", "cryptid", "eldritch horror", "mortal", "cursed object", "swarm")
_KINDS_PLAYROOM_OTHER = ("spirit", "eldritch horror", "mortal", "cursed object", "swarm")
#: A cursed object belongs in a playroom, a haunted place under open sky.
KIND_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: KINDS,
    "wilds": ("undead", "spirit", "cryptid", "eldritch horror", "mortal", "haunted place", "swarm"),
    "graveyard": ("undead", "spirit", "cryptid", "mortal", "haunted place", "swarm"),
    "waterside": ("undead", "spirit", "cryptid", "eldritch horror", "mortal", "haunted place", "swarm"),
    "underwater": ("undead", "spirit", "eldritch horror"),
    "town": ("undead", "spirit", "cryptid", "mortal", "haunted place", "swarm"),
    "interior": ("undead", "spirit", "cryptid", "eldritch horror", "mortal", "swarm"),
    "underground": ("undead", "spirit", "cryptid", "eldritch horror", "mortal", "swarm"),
    "otherworld": ("spirit", "eldritch horror", "mortal", "swarm"),
    "rotting fishing pier": ("undead", "spirit", "cryptid", "eldritch horror", "mortal", "swarm"),
    "beached iron trawler hull": ("undead", "spirit", "cryptid", "eldritch horror", "mortal", "swarm"),
    # A house beside a highway is a stranger's; the open road gives room for something huge.
    "highway jammed with abandoned cars": ("undead", "spirit", "cryptid", "eldritch horror", "mortal", "swarm"),
    "military roadblock on an empty highway": ("undead", "spirit", "cryptid", "mortal", "swarm"),
    # A haunted hospital or chapel drawn into the yard sat in a farm.
    "barricaded farmyard": ("undead", "spirit", "cryptid", "eldritch horror", "mortal", "swarm"),
    "attic crawlspace": _KINDS_PLAYROOM,
    "taxidermy parlour": _KINDS_PLAYROOM,
    "dusty manor ballroom": _KINDS_PLAYROOM,
    "peeling hotel hallway": _KINDS_PLAYROOM,
    "farmhouse kitchen": _KINDS_PLAYROOM,
    "abandoned theatre stage": _KINDS_PLAYROOM,
    "wax museum gallery": _KINDS_PLAYROOM,
    "abandoned school corridor": _KINDS_PLAYROOM,
    "mildewed old library": _KINDS_PLAYROOM,
    "derelict nursery": _KINDS_PLAYROOM,
    "shuttered movie palace auditorium": _KINDS_PLAYROOM,
    "void of drifting furniture": _KINDS_PLAYROOM_OTHER,
    "upside-down manor hall": _KINDS_PLAYROOM_OTHER,
    "endless crimson hallway": _KINDS_PLAYROOM_OTHER,
}

SUBKIND_GROUPS: dict[str, tuple[str, ...]] = {
    # undead
    "rotting dead": ("zombie", "ghoul", "plague corpse", "bog body", "mummy", "fungus-ridden corpse"),
    "bloodsucker": ("vampire", "vampire thrall"),
    "skeletal dead": ("walking skeleton", "bone revenant"),
    "drowned dead": ("drowned revenant", "waterlogged corpse", "drowned bride"),
    # spirit
    "apparition": ("ghost", "spectral bride", "weeping apparition", "blank-faced apparition",
                   "lantern-bearing drowned sailor", "ink-dripping phantom", "static-flickering apparition"),
    "wrathful spirit": ("wraith", "banshee", "poltergeist", "shade spirit"),
    # cryptid
    "cursed beast": ("werewolf", "hellish black hound", "bog lurker"),
    "watcher": ("antlered stalker", "moth-winged watcher", "hollow-eyed stag"),
    "crawler": ("pale crawler", "blind cave thing"),
    "effigy": ("living scarecrow", "stitched straw man"),
    "infernal": ("horned demon", "cackling imp"),
    # eldritch horror
    "tentacled horror": ("tentacled abomination", "thing beneath the ice", "porcelain-masked leviathan"),
    "many-eyed horror": ("many-eyed abomination", "pulsing flesh mass"),
    "amalgam": ("flesh-knit amalgam", "bone-and-sinew colossus"),
    # mortal
    "cult": ("hooded cultist", "cult high priest", "possessed villager"),
    "stalker": ("masked stalker", "hooded executioner", "grave robber", "sinister clown"),
    "occultist": ("plague doctor", "bog witch", "occult scholar"),
    "survivor": ("lone survivor", "paranormal investigator", "lantern-bearing warden",
                 "village priest"),
    # cursed object
    "keepsake": ("porcelain doll",
                 "ventriloquist dummy", "living marionette"),
    # haunted place
    "dwelling": ("abandoned farmhouse", "gothic manor", "isolated cabin", "derelict motel"),
    "sacred ruin": ("ruined chapel", "family mausoleum", "boarded-up church"),
    "attraction": ("rusted carnival ride", "derelict funhouse"),
    "landmark": ("lonely lighthouse", "rotting windmill"),
    # Round XXVI variety: the places the sick were taken, never their patients
    # as monsters (docs/genre-roadmap.md content guidelines).
    "institution": ("condemned hospital", "shuttered sanatorium"),
    # Round XXXII: a haunted place can come to you.
    "phantom vehicle": ("antique hearse", "ghost train", "ghost ferry"),
    # swarm -- vermin in their thousands, coming for the viewer or already on
    # somebody else.
    "vermin": ("swarm of cockroaches", "swarm of spiders", "swarm of rats", "writhing mass of snakes",
               "swarm of centipedes", "swarm of beetles",
               "mass of crawling porcelain hands"),
    "flying vermin": ("murder of crows", "swarm of moths", "swarm of wasps", "swarm of bats"),
    # mortal -- the sick, whose horror is their own bodies.
    "afflicted": ("plague-stricken villager", "pox-ridden wanderer"),
}

SUBKIND_POOLS: dict[str, tuple[str, ...]] = {
    "undead": SUBKIND_GROUPS["rotting dead"] + SUBKIND_GROUPS["bloodsucker"]
    + SUBKIND_GROUPS["skeletal dead"] + SUBKIND_GROUPS["drowned dead"] + ("headless horseman",),
    "spirit": SUBKIND_GROUPS["apparition"] + SUBKIND_GROUPS["wrathful spirit"],
    "cryptid": SUBKIND_GROUPS["cursed beast"] + SUBKIND_GROUPS["watcher"]
    + SUBKIND_GROUPS["crawler"] + SUBKIND_GROUPS["effigy"] + SUBKIND_GROUPS["infernal"]
    + ("gargoyle", "doppelganger"),
    "eldritch horror": SUBKIND_GROUPS["tentacled horror"] + SUBKIND_GROUPS["many-eyed horror"]
    + SUBKIND_GROUPS["amalgam"] + ("strangling thorn vine", "mirror-faced polyhedron"),
    "mortal": SUBKIND_GROUPS["cult"] + SUBKIND_GROUPS["stalker"] + SUBKIND_GROUPS["occultist"]
    + SUBKIND_GROUPS["survivor"] + SUBKIND_GROUPS["afflicted"],
    "cursed object": SUBKIND_GROUPS["keepsake"],
    "haunted place": SUBKIND_GROUPS["dwelling"] + SUBKIND_GROUPS["sacred ruin"]
    + SUBKIND_GROUPS["attraction"] + SUBKIND_GROUPS["landmark"] + SUBKIND_GROUPS["institution"]
    + SUBKIND_GROUPS["phantom vehicle"],
    "swarm": SUBKIND_GROUPS["vermin"] + SUBKIND_GROUPS["flying vermin"],
}


# ---------------------------------------------------------------------------
# Form, material and colour
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Variants -- what the thing was before (0.8.0)
# ---------------------------------------------------------------------------

#: A variant is a hidden draw that picks which of a type's own looks go together:
#: a funeral-dressed zombie wears its burial suit, a field-hand one its overalls.
#: The looks it owns are authored into the type's pools and named here;
#: ``VALUE_VARIANTS`` says who owns what.
VARIANT_POOLS: dict[str, tuple[str, ...]] = {
    # A kind with no variants of its own has an empty key of its own, declared in
    # OMITTED_POOLS. A type with a look pool of its own opts out with an empty key.
    "undead": (), "spirit": (), "cryptid": (), "mortal": (), "cursed object": (),
    "haunted place": (), "swarm": (),
    "rotting dead": ("fever-ridden", "funeral-dressed", "field-hand", "mill-town", "war-dead"),
    "bloodsucker": ("old-world", "feral", "high-society"),
    "skeletal dead": ("battlefield", "pirate", "barrow-risen"),
    "drowned dead": ("shipwrecked", "river-taken", "flood-taken"),
    "apparition": ("crinolined", "servant", "wartime", "plague-year",
                   "frost-trailing", "water-logged", "ash-scattering", "wire-tangled"),
    # "A servant spectral bride" wore a maid's apron and cap.
    "spectral bride": ("jilted", "storm-drowned", "crypt-buried"),
    "wrathful spirit": ("soot-blackened", "gallows-taken", "tomb-bound",
                        "frost-trailing", "ash-scattering", "wire-tangled"),
    "cursed beast": ("mange-ridden", "trap-scarred", "swamp-bred"),
    "watcher": ("lichen-grown", "ash-dusted", "thorn-wrapped"),
    "eldritch horror": ("abyssal", "star-fallen", "fungal", "chitin-armoured",
                        "barnacle-crusted", "wax-melted"),
    "bog body": ("noose-strangled", "sacrificed", "peat-cutter"),
    "mummy": ("royal", "museum", "plague-pit"),
    "hellish black hound": ("churchyard", "moor-running", "chain-dragging"),
    "crawler": ("sewer-dwelling", "mine-haunting", "cellar-born"),
    "effigy": ("harvest-festival", "crow-pecked", "scorch-blackened"),
    "cult": ("coastal", "woodland", "city-lodge"),
    "cult high priest": ("tide-worshipping", "antlered", "blood-rite"),
    "stalker": ("slaughterhouse", "backwoods", "boiler-room"),
    "sinister clown": ("travelling-circus", "birthday-party", "sewer-dwelling"),
    "plague doctor": ("city-hired", "quack", "pyre-tending"),
    "occultist": ("seance-holding", "fen-dwelling", "academic"),
    "survivor": ("hunting-party", "night-shift", "roadside"),
    "village priest": ("fen-parish", "exorcist", "lapsed"),
    "afflicted": ("quarantined", "fever-sweating", "leper-colony"),
    "porcelain doll": ("victorian", "heat-warped", "seaside"),
    "ventriloquist dummy": ("vaudeville", "sideshow", "attic-kept"),
    "dwelling": ("coastal", "burnt-out", "flooded"),
    "sacred ruin": ("plague-era", "gutted", "sinking"),
    "attraction": ("seaside", "travelling", "burnt-out"),
    "landmark": ("coastal", "prairie", "lightning-struck"),
    "institution": ("wartime", "victorian", "flood-damaged"),
    "swarm of cockroaches": ("sewer-bred", "kitchen-fat", "albino"),
    "swarm of spiders": ("cellar-dwelling", "wolf-pack", "web-shrouded"),
    "swarm of rats": ("plague-bearing", "sewer-soaked", "granary-fat"),
    "writhing mass of snakes": ("swamp-bred", "den-woken", "temple-kept"),
    "swarm of centipedes": ("cave-dwelling", "tropical", "rot-feeding"),
    "swarm of beetles": ("carrion", "tomb", "dung-rolling"),
    # Round XXXII
    "headless horseman": ("war-dead", "gallows-taken", "churchyard"),
    "drowned bride": ("river-taken", "shipwrecked", "jilted"),
    "fungus-ridden corpse": ("forest-claimed", "cellar-grown", "marsh-grown"),
    "infernal": ("ash-born", "furnace-bred", "crypt-bound"),
    "gargoyle": ("cathedral", "graveyard", "castle"),
    "doppelganger": ("mirror-born", "funeral-dressed", "wax-skinned"),
    "strangling thorn vine": ("swamp-bred", "grave-fed", "hothouse"),
    "living marionette": ("travelling", "attic-kept", "theatre"),
    "antique hearse": ("victorian", "roadside", "flood-damaged"),
    "ghost train": ("wartime", "prairie", "burnt-out"),
    "ghost ferry": ("shipwrecked", "river-taken", "plague-era"),
    "murder of crows": ("battlefield", "granary-fat", "storm-blown"),
    "swarm of moths": ("attic-kept", "grave-born", "tropical"),
    "swarm of wasps": ("cellar-born", "orchard-fed", "carrion"),
    "swarm of bats": ("cave-bred", "belfry-born", "blood-fed"),
    # Content ideas round.
    "mass of crawling porcelain hands": ("dollhouse", "kiln-cracked", "attic-kept"),
    "lantern-bearing drowned sailor": ("shipwrecked", "navy", "fishing-fleet"),
    "ink-dripping phantom": ("funeral-dressed", "monkish", "bridal"),
    "static-flickering apparition": ("hospital-gowned", "funeral-dressed", "wartime"),
    "mirror-faced polyhedron": ("star-fallen", "abyssal", "temple-kept"),
}
_VARIANT_MATERIAL: dict[str, tuple[str, ...]] = {
    "rotting dead": ("sweat-stained nightshirt", "mouldering funeral suit", "sun-bleached farm overalls",
                     "soot-stained factory clothes", "torn army greatcoat"),
    "bloodsucker": ("faded brocade waistcoat with lace cuffs", "filthy shredded shirt",
                    "immaculate silk evening suit"),
    "skeletal dead": ("dented helm and rusted breastplate over bone", "rotted sea-coat over bare bone",
                      "iron torc and rotted furs over bone"),
    "drowned dead": ("barnacle-crusted oilskin coat", "mud-slick cotton dress", "mud-caked nightclothes"),
    "apparition": ("wide crinoline mourning gown", "faded maid's apron and cap", "faded nurse's uniform",
                   "rotted linen nightgown", "frost-rimmed burial shroud", "sodden salt-heavy shroud",
                   "ash-caked tattered mourning veil", "tattered shroud snarled in rusted wire"),
    "spectral bride": ("torn lace wedding gown", "waterlogged wedding gown", "moth-eaten wedding gown"),
    "wrathful spirit": ("charred tattered rags", "rope-scarred grave shroud", "grave-soiled winding sheet",
                        "rime-stiff grave rags", "ash-dusted fluttering shroud", "dark winding sheet wrapped in barbed wire"),
    "cursed beast": ("patchy mange-bald hide", "scar-torn shaggy fur", "slick weed-matted fur"),
    "watcher": ("bark-like hide furred with lichen", "hide dusted with fine ash",
                "hide wound with thorny briars"),
    "eldritch horror": ("slime-slick deep-sea hide", "glassy crystalline flesh", "spongy fungus-mottled flesh",
                        "overlapping plates of chitin", "barnacle-crusted leathery flesh",
                        "melted tallow-wax skin",
                        ),
    "bog body": (
        "rope-scarred leathery skin", "ritually scored hide", "peat-caked hide in rotted wool",
    ),
    "mummy": (
        "gilded resin-stained linen", "mouldered linen with brass catalogue pins", "pitch-soaked burial wrappings",
    ),
    "hellish black hound": (
        "grave-mud caked fur", "rain-slick shaggy black coat", "collar-galled black hide",
    ),
    "crawler": ("slime-coated grey skin", "coal-dust grimed skin", "mould-spotted pallid skin"),
    "effigy": (
        "ribbon-tied corn husks", "torn and crow-pecked sacking", "half-charred straw and burlap",
    ),
    "cult": ("salt-stiff fisherman's smock", "antler-pinned hide cloak", "black silk lodge robe"),
    "cult high priest": (
        "kelp-draped ceremonial robe", "stag-hide ceremonial mantle", "blood-stiffened vestments",
    ),
    "sinister clown": ("moth-eaten satin circus coat", "cheap polka-dot party suit",
                       "sludge-soaked ruffled jumpsuit"),
    "stalker": ("blood-crusted rubber apron", "patched hunting jacket", "soot-blackened coveralls"),
    "plague doctor": (
        "black waxed greatcoat with brass buttons", "patched and herb-stained robe", "ash-streaked oilcloth coat",
    ),
    "occultist": ("beaded mourning gown", "bog-stained layered rags", "chalk-dusted academic gown"),
    "survivor": (
        "blaze-orange hunting vest", "grease-stained uniform shirt", "blood-spattered windbreaker",
    ),
    "village priest": (
        "mud-hemmed cassock", "purple stole over a black cassock", "stained and unbuttoned cassock",
    ),
    "afflicted": ("number-tagged hospital gown", "sodden linen nightshirt", "bandage-wrapped rags"),
    "porcelain doll": (
        "lace-collared porcelain", "heat-blistered porcelain", "salt-crazed porcelain",
    ),
    "ventriloquist dummy": (
        "glossy painted wood", "garish crackled paint", "dust-furred flaking wood",
    ),
    "dwelling": ("salt-scoured shingle", "charred and gutted timber", "flood-stained plaster"),
    "sacred ruin": ("lime-washed rubblestone", "soot-blackened stone", "silt-stained flint"),
    "attraction": (
        "salt-corroded iron", "flaking circus-painted canvas", "heat-blistered fibreglass",
    ),
    "landmark": (
        "salt-pitted whitewashed stone", "sun-cracked weatherboard", "scorched and split timber",
    ),
    "institution": ("bomb-chipped concrete", "glazed tile over brick", "tide-marked stucco"),
    "swarm of cockroaches": (
        "slime-wet chitin shells", "grease-slick shells", "milky moult-fresh shells",
    ),
    "swarm of spiders": ("dust-furred bodies", "banded brown bristles", "silk-clotted bodies"),
    "swarm of rats": ("flea-ridden patchy fur", "sewage-slick fur", "sleek well-fed fur"),
    "writhing mass of snakes": (
        "mud-slick scales", "dull sloughing scales", "glossy banded scales",
    ),
    "swarm of centipedes": (
        "translucent pale plates", "glossy red-banded plates", "mould-flecked plates",
    ),
    "swarm of beetles": (
        "carrion-slick wing cases", "dust-dulled wing cases", "dung-caked wing cases",
    ),
    "headless horseman": (
        "mud-spattered hussar coat with tarnished braid", "rope-burned black greatcoat", "grave-soiled short riding jacket",
    ),
    "drowned bride": (
        "mud-slick wedding dress", "salt-stiff wedding gown", "lace wedding gown torn at the hem",
    ),
    "fungus-ridden corpse": (
        "moss-furred hiking jacket", "mould-caked work overalls", "peat-soaked oilskins",
    ),
    "infernal": (
        "ash-caked leathery hide", "blistered soot-dark hide", "grave-mud caked hide",
    ),
    "gargoyle": (
        "rain-worn limestone", "lichen-crusted granite", "smoke-stained basalt",
    ),
    "doppelganger": (
        "neat suit buttoned in reverse", "borrowed funeral suit", "stiff collared shirt over waxy skin",
    ),
    "strangling thorn vine": (
        "slime-slick stems and hooked thorns", "corpse-pale stems and hooked thorns",
        "waxy leaves and hooked thorns",
    ),
    "living marionette": (
        "torn silk over carved limewood", "moth-eaten velvet over carved limewood",
        "faded lace over carved limewood",
    ),
    "antique hearse": (
        "lacquered wood with silver lamps", "dented chrome and steel", "silt-stained panelling",
    ),
    "ghost train": (
        "bullet-scarred see-through iron", "sun-cracked see-through timber",
        "fire-buckled see-through steel",
    ),
    "ghost ferry": (
        "weed-draped planking", "barnacle-crusted timber", "tar-blackened timber",
    ),
    "murder of crows": (
        "ragged soot-black feathers", "glossy black plumage", "rain-draggled black feathers",
    ),
    "swarm of moths": (
        "dusty velvet wings", "pale powdery wings", "banded tropical wings",
    ),
    "swarm of wasps": (
        "paper-dusted yellow-and-black shells", "sap-sticky yellow-and-black shells", "grease-dulled yellow-and-black shells",
    ),
    "swarm of bats": (
        "dust-grey leathery wings", "soot-dark leathery wings", "blood-flecked leathery wings",
    ),
    # Content ideas round.
    "mass of crawling porcelain hands": (
        "hand-painted china", "soot-stained crackled porcelain", "cobwebbed china",
    ),
    "lantern-bearing drowned sailor": (
        "barnacled captain's greatcoat", "torn brass-buttoned navy jacket", "net-snagged oilskin smock",
    ),
    "ink-dripping phantom": (
        "long funeral coat of running ink", "hooded monk's habit of dripping ink",
        "ruined bridal gown of dripping ink",
    ),
    "static-flickering apparition": (
        "shredded hospital gown breaking into static", "tattered funeral dress dissolving into static",
        "torn army coat breaking into static",
    ),
    "mirror-faced polyhedron": (
        "star-flecked glass", "barnacle-studded mirror glass", "gold-veined mirror glass",
    ),
}
#: ``{field: {value: variants that own it}}``, read off the table above in order.
VALUE_VARIANTS: dict[str, dict[str, frozenset[str]]] = {
    "material": {
        value: frozenset({variant})
        for key, values in _VARIANT_MATERIAL.items()
        for variant, value in zip(VARIANT_POOLS[key], values)
    },
}


FORM_POOLS: dict[str, tuple[str, ...]] = {
    #: The stranger's forms: only a foreign-genre kind reaches these.
    POOL_DEFAULT_KEY: ("hunched body", "gaunt body", "sprawling body"),
    # undead
    "rotting dead": ("shambling stiff-legged frame", "hunched emaciated frame",
                     "bloated lurching frame", "crawling broken frame"),
    "bog body": ("shrivelled leathery frame", "peat-stained crouching frame") + ("curled foetal frame", "flattened peat-pressed frame",),
    "mummy": ("gaunt linen-wrapped frame", "tall bandaged frame") + ("stiff upright frame with crossed arms", "shrunken stooped bandaged frame",),
    "bloodsucker": ("tall gaunt aristocratic frame", "lean predatory frame",
                    "hunched rat-like frame", "slender elegant frame"),
    "skeletal dead": ("rattling bare-boned frame", "tall armoured bone frame",
                      "crouching broken-boned frame", "towering bone frame"),
    "drowned dead": ("swollen dripping frame", "weed-draped stooped frame",
                     "bloated sagging frame", "tall dripping frame"),
    # spirit
    "apparition": ("translucent drifting figure", "veiled floating figure",
                   "faint translucent figure", "slender figure with long lank hair"),
    "wrathful spirit": ("tattered billowing shape", "long-limbed contorted shape",
                        "hooded drifting shape", "figure bent backwards at the waist"),
    # cryptid
    "werewolf": ("hulking wolf-headed body", "lean digitigrade wolf body",
                 "towering hunched wolf body", "wiry long-armed wolf body"),
    "hellish black hound": ("huge gaunt hound body with its ribs showing",
                            "massive broad-chested hound body") + ("low slinking hound body", "long-legged lurching hound body",),
    "bog lurker": ("long-armed hunched body", "slick crouching body",
                   "squat frog-like body", "tall weed-hung body"),
    "watcher": ("impossibly tall thin body", "long-limbed crouching body",
                "stooped antlered body", "towering stick-thin body"),
    "moth-winged watcher": ("tall body with folded moth wings", "hunched body with vast moth wings") + ("stooped body with tattered moth wings", "spindly body with dusty outspread wings",),
    "hollow-eyed stag": ("emaciated stag body", "towering skeletal stag body",
                         "gaunt stag body with branching antlers", "lean long-legged stag body"),
    "crawler": ("pale long-limbed crawling body", "spindly backwards-bent body") + ("flat-headed four-limbed crawling body", "long-necked creeping body",),
    "effigy": ("sagging stuffed body on a post", "lanky stitched body") + ("slumped body of tied straw", "tall body stuffed with rags",),
    # eldritch horror
    # "tentacle-topped" drew an octopus head on a body.
    "tentacled horror": ("writhing tentacled mass", "hunched many-limbed body trailing tentacles",
                         "vast slug-like body ringed with tentacles",
                         "towering column of coiling tentacles"),
    "many-eyed horror": ("bulging eye-studded mound", "quivering heap of eye-studded flesh",
                         "spreading carpet of eye-studded flesh", "towering pillar of eyes and flesh"),
    # A lump with one eye doing nothing readable: the abomination has a body.
    "many-eyed abomination": ("hunched spider-limbed body studded with eyes",
                              "tall stooped body covered in blinking eyes") + ("squat crab-legged body crusted with eyes", "long-necked body ringed with eyes",),
    "amalgam": ("lurching body of fused limbs", "towering knot of bone and sinew",
                "crawling heap of fused bodies", "many-legged knot of fused limbs"),
    # mortal
    "mortal": ("tall lean build", "heavy-set build", "wiry build", "stooped build"),
    "sinister clown": ("tall gangling build", "hunched long-armed build", "swollen pot-bellied build",
                       "bony stooped build"),
    "possessed villager": ("rigid contorted build", "stooped twitching build") + ("slack-armed swaying build", "rigid build bent at the spine",),
    # cursed object
    "porcelain doll": ("seated figure with a cracked face", "standing figure in a lace dress") + ("slumped figure in a christening gown", "jointed figure with a tilted head",),
    "ventriloquist dummy": ("slumped figure with a hinged jaw", "seated figure in a tiny suit") + ("standing figure on a wooden stand", "limp figure with a painted grin",),
    # Content ideas round.
    "mass of crawling porcelain hands": (
        "skittering carpet of hundreds of little palms", "clattering mound of tiny jointed fingers",
        "pouring tide of cracked palms and fingers", "heaving tangle of grasping little fingers",
    ),
    # haunted place
    "abandoned farmhouse": ("two-storey clapboard house", "sagging house with a deep porch") + ("low stone dwelling with a sagging roof", "homestead with a collapsed barn",),
    "gothic manor": ("turreted gothic mansion", "sprawling many-gabled mansion") + ("grey stone house with a crumbling tower", "ivy-choked house with tall chimneys",),
    "isolated cabin": ("log house with a stone chimney", "tin-roofed shack") + ("A-frame hut on stilts", "one-room shack with a lean-to",),
    "derelict motel": ("single-storey row of motel rooms", "two-storey block with an open walkway") + ("L-shaped motel court", "motel strip with a tall roadside sign",),
    "ruined chapel": ("roofless stone nave", "stone shell with a collapsed roof") + ("stone shell with a broken bell tower", "small nave with a gaping rose window",),
    "family mausoleum": ("squat stone tomb with iron doors", "columned marble tomb") + ("pyramid-roofed stone tomb", "half-sunk tomb with a broken angel",),
    "boarded-up church": ("steepled wooden meeting house", "brick hall with a squat tower") + ("stone nave with a slumped spire", "clapboard hall with a bell tower",),
    "rusted carnival ride": ("rusted swing carousel on a steel frame", "stalled ferris wheel on a steel frame") + ("ring of teacups on a steel turntable", "stalled roller coaster on a steel trestle",),
    "derelict funhouse": ("garish funhouse facade", "clown-faced funhouse front") + ("leaning facade with a giant grinning mouth", "two-storey frontage with crooked windows",),
    "lonely lighthouse": ("tall white tower on the rocks", "squat stone light tower") + ("striped tower with a keeper's cottage", "iron light tower on a jetty",),
    "rotting windmill": ("timber mill tower with broken sails", "stone windmill tower") + ("post mill with a sagging body", "squat smock mill",),
    "condemned hospital": ("long condemned ward wing", "brick hospital block with a clock tower") + ("hospital block with boarded windows", "hospital wing with a collapsed roof",),
    "shuttered sanatorium": ("long building with rows of shuttered balconies", "hilltop sanatorium block") + ("long wing with a domed rotunda", "terraced wards on a slope",),
    # swarm
    # "countless bodies" drew a pile of human corpses (#976), and a bare swarm
    # drew a few giant insects (#905, #910): the head names a tiny creature.
    "swarm of cockroaches": ("seething carpet of thousands of tiny roaches",
                             "glistening tide of thousands of scuttling roaches") + ("boiling mound of thousands of tiny roaches", "scuttling stream of thousands of tiny roaches",),
    # "small" drew each one a forearm long (#1288): name the size.
    "swarm of spiders": ("skittering carpet of thousands of little spiders",
                         "seething tide of thousands of little spiders") + ("silk-strung mound of thousands of little spiders", "pouring stream of thousands of little spiders",),
    "swarm of rats": ("heaving tide of hundreds of squealing rats", "seething carpet of hundreds of rats") + ("squirming heap of hundreds of rats", "pouring stream of hundreds of rats",),
    "swarm of centipedes": ("writhing carpet of thousands of finger-length centipedes",
                            "rippling tide of thousands of finger-length centipedes") + ("squirming mound of thousands of finger-length centipedes", "pouring stream of thousands of finger-length centipedes",),
    "swarm of beetles": ("glittering tide of thousands of thumb-sized beetles",
                         "clicking carpet of thousands of thumb-sized beetles") + ("crawling mound of thousands of thumb-sized beetles", "pouring stream of thousands of thumb-sized beetles",),
    "writhing mass of snakes": ("writhing knot of dozens of slender snakes",
                                "rippling tide of dozens of slender snakes") + ("coiling heap of dozens of slender snakes", "slithering stream of dozens of slender snakes",),
    "afflicted": ("stooped trembling build", "emaciated shivering build") + ("hunched coughing build", "gaunt sore-covered build",),
    # Round XXXII
    # "Headless" under a cloak was drawn as a hooded rider: say what ends where.
    "headless horseman": ("body cut off at the bare stump of its neck astride a gaunt black horse",
        "broad body with empty air above its open collar astride a towering black stallion",
        "breastplated body with an open hollow neck-hole astride a skeletal horse",
        "lean body severed at the shoulders astride a ragged grey horse"),
    "drowned bride": ("slender dripping frame with long lank hair",
        "veiled dripping frame",
        "stooped weed-tangled frame",
        "swollen pale frame"),
    "fungus-ridden corpse": ("shambling frame crusted with shelf fungus",
        "hunched frame with a mushroom-capped skull",
        "swaying frame threaded with pale roots",
        "bloated frame crusted with grey toadstools"),
    "horned demon": ("hulking ram-horned body with cloven hooves",
        "gaunt long-horned body with backward-bent legs",
        "tall goat-legged body with sweeping horns",
        "broad bull-horned body with a barbed tail"),
    "cackling imp": ("wiry knee-high body with stubby horns",
        "pot-bellied little body with a whipping tail",
        "hunched bat-eared little body",
        "spindly little body with oversized claws"),
    "gargoyle": ("squat stone body with folded bat wings",
        "lean stone body with outspread bat wings",
        "crouching lion-bodied stone figure",
        "hunched stone body with curling horns"),
    "doppelganger": ("tall build with limbs slightly too long",
        "slim build with a stiff borrowed posture",
        "slight build with a crooked neck",
        "narrow build with joints bent the wrong way"),
    "strangling thorn vine": ("surging tangle of creepers",
        "thick knot of woody creepers",
        "wall of interlaced thorn stems",
        "nest of whipping barbed tendrils"),
    "living marionette": ("jointed wooden harlequin with a painted smiling face",
        "jointed wooden clown with a wide painted grin",
        "jointed wooden ballerina with a cracked painted face",
        "jointed wooden jester with a hinged painted jaw",
        "jointed wooden soldier with staring painted eyes"),
    "antique hearse": ("glass-sided carriage with plumed lamps",
        "long low motor car with curtained glass",
        "boxy motor wagon with a coffin rack",
        "high-wheeled coffin carriage"),
    "ghost train": ("steam locomotive so faint that the land behind shows through it",
        "transparent armoured engine rolling on empty air",
        "transparent engine and coach dissolving into pale vapour",
        "long line of transparent carriages with the land behind showing through"),
    "ghost ferry": ("two-decked paddle steamer",
        "tall paddle steamer with a collapsed deck",
        "paddle steamer with a broken funnel",
        "long passenger steamer with a sagging upper deck"),
    "murder of crows": ("ragged storm of crows flapping in every direction",
        "chaotic cloud of crows wheeling and diving",
        "tangled mass of colliding wings and beaks",
        "scattering burst of crows at every height"),
    "swarm of moths": ("ragged storm of moths scattering in every direction",
        "churning flurry of small fluttering wings",
        "chaotic cloud of moths at every height",
        "tumbling blizzard of moths"),
    "swarm of wasps": ("angry storm of wasps darting in every direction",
        "churning knot of wasps boiling outward",
        "chaotic cloud of wasps at every height",
        "ragged whirl of wasps streaking past one another"),
    "swarm of bats": ("ragged storm of bats flapping in every direction",
        "screeching cloud of bats at every height",
        "tangled flurry of leathery wings and fanged faces",
        "scattering burst of bats swooping low"),
    "lantern-bearing drowned sailor": (
        "bearded translucent figure in a dripping hood", "gaunt translucent figure with streaming wet hair",
        "broad see-through figure in a wide oilskin hat",
        "hollow-cheeked figure fading away below the knees",
    ),
    "ink-dripping phantom": (
        "tall melting silhouette", "hunched dripping figure",
        "long-armed silhouette with a blank black face", "thin figure pulled out of a spreading black pool",
    ),
    "static-flickering apparition": (
        "jagged flickering figure of a long-haired woman", "tall figure torn sideways into drifting strips",
        "crouched figure jerking between three places", "faceless figure split down the middle",
    ),
    "porcelain-masked leviathan": (
        "vast coiling body behind a cracked white porcelain face",
        "towering tentacled body with a smiling porcelain mask for a face",
        "hunched black bulk behind a giant weeping porcelain mask",
        "eel-long body ending in a blank porcelain mask",
    ),
    "mirror-faced polyhedron": (
        "huge glass solid with a hundred flat faces", "cluster of interlocking mirrored cubes",
        "splintered pyramid folding in on itself", "towering prism of broken mirror planes",
    ),
}

MATERIAL_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("mottled hide", "rough cloth", "weathered wood", "cold iron"),
    # undead
    "rotting dead": ("tattered burial clothes", "grave-soiled suit", "torn hospital gown",
                     "mud-caked work clothes") + _VARIANT_MATERIAL["rotting dead"],
    "bog body": ("tanned leathery skin", "peat-blackened hide") + _VARIANT_MATERIAL["bog body"],
    "mummy": ("age-darkened linen wrappings", "resin-stiffened bandages") + _VARIANT_MATERIAL["mummy"],
    "bloodsucker": ("velvet frock coat", "high-collared cloak", "moth-eaten evening gown")
    + _VARIANT_MATERIAL["bloodsucker"],
    "skeletal dead": ("yellowed bone", "rusted chainmail over bone") + _VARIANT_MATERIAL["skeletal dead"],
    "drowned dead": ("sodden sailcloth rags", "waterlogged woollen coat") + _VARIANT_MATERIAL["drowned dead"],
    # spirit
    "apparition": ("translucent wedding veil", "pale burial shroud", "grey drifting gauze",
                   "faded mourning dress") + _VARIANT_MATERIAL["apparition"],
    "spectral bride": ("translucent wedding veil and gown", "yellowed silk wedding gown")
    + _VARIANT_MATERIAL["spectral bride"],
    "wrathful spirit": ("tattered shroud", "smoke-like drifting rags", "soot-stained wedding dress",
                        "torn mourning dress") + _VARIANT_MATERIAL["wrathful spirit"],
    # cryptid
    "cursed beast": ("matted shaggy fur", "coarse grey pelt", "slick mottled skin")
    + _VARIANT_MATERIAL["cursed beast"],
    "hellish black hound": ("matted black fur", "scorched black hide") + _VARIANT_MATERIAL["hellish black hound"],
    "watcher": ("grey bark-like hide", "dusty moth-scaled skin", "patchy rotting hide")
    + _VARIANT_MATERIAL["watcher"],
    "crawler": ("waxy pale skin", "translucent clammy skin") + _VARIANT_MATERIAL["crawler"],
    "effigy": ("rotting burlap and straw", "stitched sackcloth") + _VARIANT_MATERIAL["effigy"],
    # eldritch horror
    "eldritch horror": ("glistening grey flesh", "rubbery mottled hide", "pulsing raw sinew")
    + _VARIANT_MATERIAL["eldritch horror"],
    # mortal
    "cult": ("hooded ritual robe", "rough brown habit", "bloodstained work apron") + _VARIANT_MATERIAL["cult"],
    "cult high priest": ("hooded ritual robe", "black vestments stitched with sigils",
                         "moth-eaten velvet robe") + _VARIANT_MATERIAL["cult high priest"],
    "sinister clown": ("stained ruffled jumpsuit", "patchwork satin costume", "grimy striped suit")
    + _VARIANT_MATERIAL["sinister clown"],
    "stalker": ("long oilskin coat", "grimy overalls", "heavy leather apron") + _VARIANT_MATERIAL["stalker"],
    "occultist": ("layered shawls and skirts", "worn tweed coat", "moth-eaten velvet robe") + _VARIANT_MATERIAL["occultist"],
    "plague doctor": ("waxed leather coat", "long oilcloth robe") + _VARIANT_MATERIAL["plague doctor"],
    "survivor": ("torn flannel shirt", "rain-soaked trench coat", "muddy field jacket",
                 "quilted work jacket") + _VARIANT_MATERIAL["survivor"],
    "village priest": ("clerical collar and long coat", "rain-soaked cassock") + _VARIANT_MATERIAL["village priest"],
    # cursed object
    # One pool per object: the shared pools made a brass rocking chair, a brass
    # doll and a brass mirror (#906, #969, #970, #1046).
    "porcelain doll": ("chipped porcelain", "yellowed bone china", "cracked bisque") + _VARIANT_MATERIAL["porcelain doll"],
    "ventriloquist dummy": ("cracked lacquered wood", "chipped painted wood", "worn carved pine") + _VARIANT_MATERIAL["ventriloquist dummy"],
    "mass of crawling porcelain hands": ("chipped glazed porcelain", "cracked bisque china") + _VARIANT_MATERIAL["mass of crawling porcelain hands"],
    # haunted place
    "dwelling": ("weathered clapboard", "blackened brick", "rotting timber", "moss-streaked stone") + _VARIANT_MATERIAL["dwelling"],
    "sacred ruin": ("moss-streaked stone", "blackened brick", "weathered marble", "rotting timber") + _VARIANT_MATERIAL["sacred ruin"],
    # A tomb of "rotting timber" with a spire drew a cottage chapel.
    "family mausoleum": (
        "moss-streaked stone", "blackened brick", "weathered marble", "rain-worn granite",
    ) + _VARIANT_MATERIAL["sacred ruin"],
    "attraction": ("rust-streaked steel", "peeling painted plywood") + _VARIANT_MATERIAL["attraction"],
    "landmark": ("weathered clapboard", "rust-streaked steel", "moss-streaked stone") + _VARIANT_MATERIAL["landmark"],
    "institution": ("soot-stained brick", "cracked render over brick", "moss-streaked stone") + _VARIANT_MATERIAL["institution"],
    # swarm
    "swarm of cockroaches": ("glossy chitin shells",) + _VARIANT_MATERIAL["swarm of cockroaches"],
    "swarm of spiders": ("bristling coarse hair", "glossy chitin") + _VARIANT_MATERIAL["swarm of spiders"],
    "swarm of rats": ("greasy matted fur", "mangy wet fur") + _VARIANT_MATERIAL["swarm of rats"],
    "writhing mass of snakes": ("slick overlapping scales", "dull dry scales") + _VARIANT_MATERIAL["writhing mass of snakes"],
    "swarm of centipedes": ("segmented chitin plates",) + _VARIANT_MATERIAL["swarm of centipedes"],
    "swarm of beetles": ("glossy wing cases",) + _VARIANT_MATERIAL["swarm of beetles"],
    "afflicted": ("filthy nightshirt", "threadbare sackcloth smock", "sweat-stained linen shift") + _VARIANT_MATERIAL["afflicted"],
    "headless horseman": ("tattered black officer's coat", "rusted breastplate over a rotted coat")
    + _VARIANT_MATERIAL["headless horseman"],
    "drowned bride": ("sodden wedding dress", "weed-draped lace gown")
    + _VARIANT_MATERIAL["drowned bride"],
    "fungus-ridden corpse": ("rags with pale mushrooms bursting through", "rotted coat furred with grey spores")
    + _VARIANT_MATERIAL["fungus-ridden corpse"],
    "infernal": ("charred leathery hide", "cracked scaly hide")
    + _VARIANT_MATERIAL["infernal"],
    "gargoyle": ("weathered carved stone", "cracked marble")
    + _VARIANT_MATERIAL["gargoyle"],
    "doppelganger": ("plain dark coat", "neat old-fashioned dress")
    + _VARIANT_MATERIAL["doppelganger"],
    "strangling thorn vine": ("wet black bark and hooked thorns", "peeling grey bark and long thorns")
    + _VARIANT_MATERIAL["strangling thorn vine"],
    "living marionette": ("ragged costume cloth over chipped wood", "ruffled cotton over worn pine")
    + _VARIANT_MATERIAL["living marionette"],
    "antique hearse": ("cracked lacquer", "rust-pitted steel")
    + _VARIANT_MATERIAL["antique hearse"],
    "ghost train": ("smoke-thin see-through iron", "half-vanished see-through steel")
    + _VARIANT_MATERIAL["ghost train"],
    "ghost ferry": ("rotting planking", "rust-streaked steel")
    + _VARIANT_MATERIAL["ghost ferry"],
    "murder of crows": ("oily black feathers", "dusty black feathers")
    + _VARIANT_MATERIAL["murder of crows"],
    "swarm of moths": ("frayed dusty wings", "soft fluttering wings")
    + _VARIANT_MATERIAL["swarm of moths"],
    "swarm of wasps": ("glossy yellow-and-black shells",)
    + _VARIANT_MATERIAL["swarm of wasps"],
    "swarm of bats": ("ragged leathery wings", "thin veined wings")
    + _VARIANT_MATERIAL["swarm of bats"],
    "lantern-bearing drowned sailor": ("sodden oilskin coat", "weed-hung pea coat", "torn striped sailor's jersey") + _VARIANT_MATERIAL["lantern-bearing drowned sailor"],
    "ink-dripping phantom": ("tattered rags of running ink", "trailing cloak of wet ink", "shroud of running ink") + _VARIANT_MATERIAL["ink-dripping phantom"],
    "static-flickering apparition": ("flickering white nightgown", "frayed suit dissolving into static") + _VARIANT_MATERIAL["static-flickering apparition"],
    "mirror-faced polyhedron": ("flawless mirror glass", "cracked mirror glass", "smoked volcanic glass") + _VARIANT_MATERIAL["mirror-faced polyhedron"],
}

_COLOR_SKIN = ("grey-green", "corpse grey", "bruised purple", "jaundiced yellow", "waxen white",
               "mottled brown")
_COLOR_GARB = ("black", "funeral grey", "faded crimson", "yellowed ivory", "drab brown",
               "deep green", "oxblood")
#: "bone white" drew bones: a bone knife in a survivor's hand (#1293), a bone
#: skull-face on a wraith.
_COLOR_SPIRIT = ("pale grey", "sickly green", "stark white", "cold blue", "ash grey")
_COLOR_BUILT = ("peeling white", "soot black", "faded red", "weathered grey", "rust brown")

PRIMARY_COLOR_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: _COLOR_GARB,
    "undead": _COLOR_SKIN,
    "bog body": ("peat brown", "dark umber", "blackened brown"),
    "mummy": ("yellowed ivory", "dark umber", "drab brown"),
    "spirit": _COLOR_SPIRIT,
    "cryptid": ("pitch black", "ash grey", "drab brown", "waxen white", "mottled brown"),
    "swarm": ("pitch black", "drab brown", "mottled brown", "ash grey"),
    "crawler": ("waxen white", "corpse grey", "ash grey"),
    "eldritch horror": ("bruised purple", "slate grey", "sickly green", "raw red", "pallid pink"),
    "mortal": _COLOR_GARB,
    # "faded rose" carved roses into a music box (#1284), the dusty-rose trap again.
    # Never black: a black-painted dummy with red cheeks and lips is a minstrel doll.
    "cursed object": ("yellowed ivory", "faded crimson", "faded blue", "faded green", "faded pink"),
    "haunted place": _COLOR_BUILT,
    # Stone, never "peeling white" paint.
    "family mausoleum": ("weathered grey", "pitch black", "ash grey", "slate grey", "faded red"),
    "phantom vehicle": ("black", "weathered grey", "rust brown"),
    "ghost train": ("pale grey", "stark white", "cold blue"),
    "gargoyle": ("ash grey", "slate grey", "weathered grey"),
    "infernal": ("pitch black", "raw red", "ash grey", "dark umber"),
    "doppelganger": _COLOR_GARB,
    "strangling thorn vine": ("pitch black", "sickly green", "dark umber"),
    "drowned bride": ("stark white", "yellowed ivory", "pale grey"),
    "headless horseman": ("black", "funeral grey", "oxblood"),
    "murder of crows": ("pitch black",),
    "swarm of wasps": ("pitch black",),
    "swarm of bats": ("pitch black", "drab brown"),
    "mass of crawling porcelain hands": ("stark white", "yellowed ivory", "pale grey"),
    "lantern-bearing drowned sailor": ("pale grey", "cold blue", "sickly green"),
    "ink-dripping phantom": ("pitch black",),
    "static-flickering apparition": ("pale grey", "ash grey", "cold blue"),
    "mirror-faced polyhedron": ("pitch black", "slate grey", "cold blue"),
}
PRIMARY_COLOR_POOL: tuple[str, ...] = tuple(
    dict.fromkeys(v for pool in PRIMARY_COLOR_POOLS.values() for v in pool)
)
ACCENT_COLOR_POOL: tuple[str, ...] = (
    "dark maroon", "tarnished silver", "black", "stark white", "rust orange", "funeral purple",
    "verdigris green", "faded gold", "sickly yellow", "faded blue", "dull ochre",
    "tarnished brass", "deep teal",
)
EMITTER_COLOR_POOL: tuple[str, ...] = (
    "cold white", "sickly green", "dull red", "pale blue", "warm amber", "violet",
    "deep crimson", "deep orange", "pale teal", "dull gold",
)
EMITTER_COLOR_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: EMITTER_COLOR_POOL,
    # A colour and its emitter are drawn independently, so "lantern amber"
    # still collided even here: it landed on "guttering candle" as often as
    # on "hooded lantern", and a mortal figure grew a second, literal lantern
    # object instead of a candle glowing amber. "warm amber" is safe with
    # any of the three mortal emitters.
    "mortal": ("warm amber", "cold white"),
}


# ---------------------------------------------------------------------------
# Markings and surface detail
# ---------------------------------------------------------------------------

MARKINGS_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("scratched sigils", "water stains", "scorch marks"),
    "undead": ("grave-dirt streaks", "blackened veins", "old stitched scars"),
    # Stitched scars on a vampire were drawn on the woman it fed on too (#1307).
    "bloodsucker": ("faint blue veins under the skin", "grave-dirt streaks"),
    "skeletal dead": ("grave-dirt streaks", "scratched sigils", "rust stains"),
    "spirit": ("drifting ripples", "faint water stains"),
    "cryptid": ("pale scar patches", "mud-caked streaks", "patchy dark mottling"),
    "cursed beast": ("pale scar patches", "bristling ridges of fur", "mud-caked streaks"),
    "effigy": ("crude stitching", "faded paint smears"),
    # A pattern on a swarm is drawn on every body: striped, tabby rats (#1287).
    "swarm": (),
    "eldritch horror": ("pulsing vein patterning", "clustered warty growths"),
    "mortal": ("painted ritual sigils", "sewn-on knotted-twine charms", "mud-spattered hems"),
    "sinister clown": ("dried mould blooming on the fabric", "mud-spattered hems"),
    "afflicted": ("mud-spattered hems", "patched elbows"),
    "doppelganger": ("mud-spattered hems", "patched elbows"),
    "gargoyle": ("scratched sigils", "water stains"),
    "infernal": ("branded sigils", "pale scar patches"),
    "strangling thorn vine": ("blotchy dark veining", "clustered warty growths"),
    "phantom vehicle": ("scratched sigils", "water stains"),
    "cursed object": ("scratched sigils", "faded painted flowers", "tiny bite marks"),
    "haunted place": ("scrawled warning sigils", "water stains", "scorch marks",
                      "boarded-over windows"),
    "ink-dripping phantom": (),
    "static-flickering apparition": (),
    "mirror-faced polyhedron": (),
}

SURFACE_DETAIL_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("cracked finish", "thick dust"),
    "undead": ("grave dirt in every crease", "split grey skin", "clumps of wet earth",
               "dripping fresh blood", "exposed ribs", "torn-open gut wound",
               "glistening exposed muscle", "bursting plague boils", "black pox lesions"),
    "skeletal dead": ("cobwebbed joints", "cracked yellowed bone", "clinging grave dirt"),
    # A desiccated wrapped body weeps nothing: the undead pool's fresh blood and wounds are not its.
    "mummy": ("grave dirt in every crease", "split grey skin", "cobwebbed joints"),
    "spirit": ("frayed translucent edges", "slowly dripping water"),
    "cryptid": ("old gouged scars", "cracked peeling skin", "caked dried mud",
                "fresh claw-mark gashes"),
    "cursed beast": ("burrs matted into the fur", "old gouged scars", "blood-matted fur around the muzzle"),
    "effigy": ("straw poking through the seams", "crow-pecked burlap"),
    "fungus-ridden corpse": ("drifting grey spores", "split grey skin", "clumps of wet earth"),
    "headless horseman": ("grave dirt in every crease", "clinging grave dirt", "tattered trailing hems"),
    "gargoyle": ("hairline cracks", "clinging moss", "thick dust"),
    "infernal": ("old gouged scars", "cracked peeling skin", "smoking cracks in its hide"),
    "doppelganger": ("waxy sheen on the skin", "hairline cracks along the jaw", "mud-caked boots"),
    "strangling thorn vine": ("beads of sticky sap", "clots of wet earth"),
    "phantom vehicle": ("peeling paint", "creeping black mould", "thick dust", "shattered panes"),
    "ghost train": ("pale vapour trailing from its wheels", "flickering translucent edges"),
    "flying vermin": (),
    "swarm": ("glistening wet backs", "clinging cobwebs and grime"),
    "eldritch horror": ("glistening slime", "weeping sores", "barnacle-like growths",
                        "raw weeping flesh"),
    "mortal": ("mud-caked boots", "rain-soaked clothing", "torn sleeves", "blood-spattered sleeves"),
    "sinister clown": ("smeared black tears of greasepaint", "torn sleeves",
                       "blood-spattered sleeves"),
    "afflicted": ("fever-flushed skin", "sweat-soaked collar", "weeping boils on the neck", "pox-scarred skin",
                  "open lesions along the arms"),
    "cursed object": ("crazed varnish", "thick dust", "hairline cracks", "faded gilt edges", "clinging river silt"),
    "haunted place": ("peeling paint", "sagging gutters", "shattered windows", "creeping black mould"),
    "family mausoleum": ("deep claw marks", "muddy handprints", "creeping black mould", "dead creeping ivy"),
    "lantern-bearing drowned sailor": ("slowly dripping water", "strands of wet seaweed"),
    "ink-dripping phantom": ("beads of running ink", "wet black gloss"),
    "static-flickering apparition": ("frayed translucent edges", "crackling bands of static"),
    "mirror-faced polyhedron": ("hairline cracks", "drifting splinters of glass"),
    "mass of crawling porcelain hands": ("hairline cracks", "flaking painted fingernails"),
}


# ---------------------------------------------------------------------------
# Components
# ---------------------------------------------------------------------------

APPENDAGE_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("twisted spike", "trailing strip of cloth"),
    # undead
    "rotting dead": ("dangling jaw", "grasping hand", "dragging foot"),
    "bloodsucker": ("long clawed hand", "high cape collar", "pointed ear"),
    "skeletal dead": ("bony hand", "rusted helm"),
    "drowned dead": ("weed-tangled hand", "trailing strand of weed"),
    # spirit
    "apparition": ("long trailing veil", "outstretched hand"),
    "wrathful spirit": ("trailing tatter", "long grasping hand"),
    # cryptid
    "werewolf": ("pointed wolf ear", "hooked claw hand", "bristling tail"),
    "hellish black hound": ("ragged ear", "whip-thin tail"),
    "bog lurker": ("webbed claw hand", "dripping fin crest"),
    "watcher": ("branching antler", "long spindly finger"),
    "moth-winged watcher": ("long spindly finger", "feathery antenna"),
    "hollow-eyed stag": ("branching antler",),
    "crawler": ("long spindly finger", "backwards-bent knee"),
    "effigy": ("straw-stuffed arm", "tattered hat"),
    "headless horseman": ("ragged stump of a neck", "long leather glove"),
    "horned demon": ("curling ram horn", "cloven hoof"),
    "cackling imp": ("stubby horn", "pointed ear"),
    "gargoyle": ("curling ram horn", "barbed stone tail"),
    "doppelganger": ("knitted scarf", "long leather glove"),
    "strangling thorn vine": ("barbed tendril", "creeping root"),
    # eldritch horror
    "tentacled horror": ("sucker-lined tentacle", "barbed tentacle"),
    "many-eyed horror": ("groping tendril", "fleshy stalk"),
    "amalgam": ("fused extra arm", "jutting rib"),
    # mortal
    "mortal": ("hooded mantle", "long leather glove", "wide-brimmed hat"),
    "sinister clown": ("filthy ruffled collar", "soiled white glove", "matted orange wig"),
    "survivor": ("battered backpack", "knitted scarf", "wide-brimmed hat"),
    "cult": ("deep hood", "ritual stole"),
    # cursed object
    # A pendulum is a clock's, a crank handle a music box's, a finial not a box's.
    "porcelain doll": ("lace bonnet", "ribbon sash"),
    "ventriloquist dummy": ("tiny bow tie", "painted wooden hand"),
    "living marionette": ("painted wooden hand", "length of cut string"),
    "antique hearse": ("silver coffin rail", "row of curtained panes"),
    "ghost train": ("tall smoking smokestack", "row of pale carriage lamps"),
    "ghost ferry": ("splintered paddle wheel", "trailing length of rotten rope"),
    # haunted place
    "dwelling": ("sagging porch", "crooked chimney", "broken shutter", "weathervane"),
    "sacred ruin": ("leaning stone cross", "crumbling spire", "iron-barred gate"),
    "family mausoleum": (
        "leaning stone cross", "iron-barred gate", "carved stone skull", "hooded stone statue", "crouching stone gargoyle",
    ),
    "rusted carnival ride": ("rusted arm of gondolas", "peeling painted clown face"),
    "derelict funhouse": ("peeling painted clown face", "cracked plaster clown statue"),
    # "broken sail" is a windmill part; the bare "landmark" kind key used to
    # cover every landmark subkind, so a lighthouse grew sails too (round-xvi's kind-level-pool-is-a-trap shape).
    "lonely lighthouse": ("rusted access ladder", "cracked lamp-room glass"),
    "rotting windmill": ("rusted access ladder", "broken sail"),
    "institution": ("row of boarded windows", "rusted iron fire escape", "collapsed entrance portico"),
    "swarm": (),
    "lantern-bearing drowned sailor": ("trailing strand of weed",),
    "ink-dripping phantom": ("long grasping hand", "trailing tatter"),
    "static-flickering apparition": ("outstretched hand",),
    "mirror-faced polyhedron": ("slow ring of hanging glass shards",),
}

EMITTER_POOLS: dict[str, tuple[str, ...]] = {
    # An unlocated glow and a mouth/aperture, spoken in their own sentences
    # since round XVIII, still read as one thing when a diffusion model
    # attends across the whole prompt rather than sentence by sentence -- a
    # flesh mass's "pulsing inner light" (meant as a body glow) kept drawing
    # as light spilling from its "ring-shaped toothed maw" instead. Anchored
    # to a place on the body other than the face so the two no longer share
    # a location for the model to merge.
    POOL_DEFAULT_KEY: ("pinprick eye", "spectral flame in its chest"),
    "undead": ("reflective eye", "sunken pinprick eye", "flame behind its ribs"),
    "headless horseman": ("flame behind its ribs", "burning eye of its horse"),
    "drowned bride": (),
    "fungus-ridden corpse": ("luminous mould patch on its shoulder", "reflective eye"),
    # "luminous shimmer" drew a second, glowing ghost beside the first (#1270),
    # the luminous-outline trap of round XXIII again.
    # A ghostly lantern drew a second, solid figure to hold it (#1003); a
    # will-o'-wisp in its place drew a stray floating flame.
    "spirit": ("inner light in its chest", "light behind its eyes",
               "hollow burning eye"),
    "cryptid": ("reflective eye", "burning eye"),
    # Glowing pustules were drawn as a second row of red eyes (#1302).
    "eldritch horror": ("luminous vein along its flank", "phosphorescent streak along its flank"),
    "strangling thorn vine": (),
    "doppelganger": (),
    # Carved stone: the cryptid's "burning eye" took the eye's head noun, so its
    # "blank stone eye" was silenced on every draw.
    "gargoyle": (),
    # A hands-free light: with only hand-held ones a two-handed shotgun or
    # fire axe could never be drawn beside them.
    "mortal": ("hooded lantern", "guttering candle", "flashlight beam", "headlamp"),
    "sinister clown": ("hooded lantern",),
    "afflicted": ("guttering candle",),
    # The warden's lantern is in the name; a second light was held awkwardly.
    # Named for the lantern it carries: a headlamp as well drew three lights (#1003).
    "lantern-bearing warden": (),
    "village priest": ("hooded lantern", "guttering candle"),
    "cult": ("guttering candle", "hooded lantern"),
    "occultist": ("guttering candle", "hooded lantern"),
    "cursed object": ("faint inner light",),
    "porcelain doll": ("faint inner light", "shining painted eye"),
    "ventriloquist dummy": ("faint inner light", "shining painted eye"),
    # A doll's or a dummy's face carries painted eyes; a chair, a clock or a
    # mirror is not a face and should not grow one by falling through to the
    # kind-level pool above.
    # A porch lamp is a house's: one hung on a family mausoleum (#1285).
    "haunted place": ("lamp in an upstairs window", "flickering porch lamp"),
    "sacred ruin": ("guttering candle behind a broken pane", "rusted grave lantern at its gate"),
    "lonely lighthouse": ("faint lamp high in its lamp room",),
    "rotting windmill": ("lamp in a high broken window",),
    "institution": ("lamp in an upstairs window", "lamp in a top-floor ward window"),
    "attraction": ("string of bare bulbs", "flickering marquee light"),
    "phantom vehicle": ("flickering carriage lamp", "light behind its glass"),
    "swarm": (),
    "lantern-bearing drowned sailor": (),
    "ink-dripping phantom": ("pinprick eye",),
    "static-flickering apparition": (),
    "porcelain-masked leviathan": (),
    "mirror-faced polyhedron": ("cold light deep in its cracks",),
}

ARMAMENT_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("rusted blade", "iron hook"),
    "undead": ("rusted meat hook", "broken shovel"),
    "rotting dead": (),
    "bloodsucker": ("ornate dagger",),
    "skeletal dead": ("rusted sword", "notched axe"),
    "spirit": (),
    "cryptid": ("hooked claw", "yellowed fang"),
    "effigy": ("rusted sickle", "pitchfork"),
    "hollow-eyed stag": ("jagged antler tine",),
    "headless horseman": ("rusted sword", "notched axe"),
    "sinister clown": ("long wooden mallet", "butcher's cleaver", "rusted machete", "long carving knife"),
    "drowned bride": (),
    "horned demon": ("hooked claw", "jagged iron trident"),
    "doppelganger": (),
    "strangling thorn vine": ("hooked thorn",),
    "eldritch horror": ("barbed stinger", "hooked talon"),
    "cult": ("ritual dagger", "curved sacrificial knife", "rusted cleaver"),
    "stalker": ("butcher's cleaver", "wood axe", "rusted machete", "iron chain whip", "sickle",
               "gore-slicked axe"),
    "occultist": ("curved skinning knife", "iron cane"),
    # "fire axe" was drawn burning (#1293).
    "survivor": ("long-handled felling axe", "shotgun", "iron crowbar", "wooden stake"),
    "village priest": ("silver crucifix", "wooden stake"),
    "cursed object": (),
    "haunted place": (),
    "swarm": (),
    "afflicted": (),
    "porcelain-masked leviathan": (),
    "mirror-faced polyhedron": (),
}

SENSOR_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("staring eye",),
    # A glowing eye is an emitter, so each dead thing also has a sense that is not an
    # eye: the two spoken together gave one corpse two kinds of eyes (Round XXXII).
    "undead": ("milky dead eye", "sunken eye", "torn ragged ear", "sniffing rotted nostril"),
    "bloodsucker": ("unblinking red-rimmed eye", "cold pale eye", "flared thin nostril"),
    # A bare skull has no eyes to be milky.
    "skeletal dead": ("hollow eye socket",),
    "headless horseman": (),
    "drowned bride": ("milky dead eye", "sunken eye"),
    "spirit": ("hollow black eye", "sorrowful eye", "clouded white eye"),
    "cryptid": ("flared sniffing nostril", "twitching tall ear"),
    # An effigy's eyes are its glowing emitter; a hare's ears were drawn on a straw man.
    "effigy": (),
    "eldritch horror": ("bulging eye", "wet black eye"),
    "infernal": ("slit-pupilled eye", "twitching tall ear"),
    "gargoyle": ("blank stone eye", "chipped stone ear"),
    "doppelganger": ("unblinking glassy eye",),
    "strangling thorn vine": (),
    "mortal": ("wide staring eye", "dark-circled sleepless eye"),
    # "eye behind a mask" put a mask on an investigator.
    "sinister clown": ("wide staring eye", "sunken eye ringed in smeared greasepaint"),
    "stalker": ("wide staring eye", "eye behind a mask"),
    "cult": ("wide staring eye", "eye behind a mask"),
    # Eyes are a doll's and a dummy's; a puzzle box grew painted ones.
    "keepsake": (),
    "porcelain doll": ("painted glass eye", "watching painted eye"),
    "ventriloquist dummy": ("painted glass eye", "watching painted eye"),
    "living marionette": ("painted glass eye", "watching painted eye"),
    "haunted place": (),
    "swarm": (),
    "porcelain-masked leviathan": ("hollow black eyehole",),
    "mirror-faced polyhedron": (),
}

APERTURE_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("gaping mouth", "hinged lid"),
    "undead": ("slack gaping jaw", "lipless grin", "blood-smeared mouth", "gore-clotted maw"),
    "bloodsucker": ("fanged smile", "blood-smeared mouth"),
    "skeletal dead": ("slack gaping jaw", "lipless grin", "chattering bare-toothed jaw"),
    "mummy": ("slack gaping jaw", "lipless grin"),
    "headless horseman": (),
    # A veiled face cannot stare ("watching with an unblinking stare ... veiled face").
    "spirit": ("silently screaming mouth", "gaping black mouth", "stitched-shut mouth"),
    "cryptid": ("wide lipless mouth", "needle-toothed mouth"),
    "cursed beast": ("snarling muzzle", "wide lipless mouth"),
    "infernal": ("fanged leering grin", "needle-toothed mouth"),
    "gargoyle": ("snarling muzzle", "fanged stone grimace"),
    "doppelganger": ("smile stretched too wide", "face as smooth as wax"),
    "strangling thorn vine": (),
    "eldritch horror": ("ring-shaped toothed maw", "vertical slit mouth"),
    "mortal": ("gaunt hollow-cheeked face", "hood pulled low over the face"),
    "cult": ("hood pulled low over the face", "painted bone mask"),
    "possessed villager": ("slack twisted grin", "cracked bleeding lips"),
    "sinister clown": ("red smile painted far past the lips", "wide grin of filed yellow teeth",
                       "cracked white painted face"),
    # A stalker is masked; a bare face beside "masked stalker" contradicted it.
    "stalker": ("blank white mask", "burlap sack mask", "hood pulled low over the face"),
    "occultist": ("veiled face", "gaunt hollow-cheeked face"),
    "plague doctor": ("beaked plague mask",),
    "survivor": ("frightened face", "grim determined face"),
    "porcelain doll": ("tiny painted mouth",),
    "ventriloquist dummy": ("hinged painted jaw",),
    "living marionette": ("hinged painted jaw",),
    "haunted place": ("front door hanging open", "cellar door", "gaping broken window"),
    "family mausoleum": ("rusted iron door", "heavy stone door"),
    "attraction": ("boarded-up entrance", "gaping clown-mouth entrance"),
    "phantom vehicle": ("side hatch hanging open", "row of cracked panes"),
    "swarm": (),
    "lantern-bearing drowned sailor": ("silently screaming mouth", "gaping black mouth"),
    "ink-dripping phantom": ("silently screaming mouth", "gaping black mouth"),
    "static-flickering apparition": ("silently screaming mouth", "gaping black mouth"),
    "porcelain-masked leviathan": ("painted red smile", "jagged crack across its mask"),
    "mirror-faced polyhedron": (),
}

EXTRAS_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("iron key", "tattered ribbon"),
    # "hospital identity band" used to sit here and reach every undead -- a
    # medieval catacomb dweller, a bog body, a drowned sailor -- asserting a
    # specific modern-hospital backstory none of those places support. No
    # context/era token exists to re-scope it safely, so it is dropped and
    # replaced in kind, not merely removed.
    "undead": ("tarnished signet ring", "scrap of burial linen", "tangle of grave roots",
               "rusted shackle"),
    "spirit": ("wilted bouquet", "tarnished locket"),
    "cryptid": ("tangle of snagged cloth", "trail of muddy prints"),
    "swarm of cockroaches": ("litter of shed husks", "scatter of gnawed bones"),
    "swarm of spiders": ("litter of shed husks", "veil of torn cobwebs"),
    "swarm of rats": ("scatter of gnawed bones", "trail of shredded rags"),
    "swarm of centipedes": ("litter of shed husks", "scatter of gnawed bones"),
    "swarm of beetles": ("litter of shed husks", "scatter of gnawed bones"),
    "mass of crawling porcelain hands": ("scatter of cracked porcelain shards", "trail of torn lace ribbon"),
    "writhing mass of snakes": ("tangle of shed skins", "scatter of gnawed bones"),
    "cursed beast": ("broken chain collar", "tangle of snagged cloth"),
    "infernal": ("broken length of chain", "trail of scorched hoofprints"),
    "cackling imp": ("stolen silver spoon", "broken length of chain"),
    "gargoyle": ("litter of broken masonry", "tangle of snagged cloth"),
    "doppelganger": ("cracked hand mirror", "tarnished locket"),
    "strangling thorn vine": ("tangle of snagged cloth", "scatter of torn leaves"),
    "murder of crows": ("drift of shed feathers",),
    "swarm of moths": ("litter of shed husks", "drift of pale grey dust"),
    "swarm of wasps": ("litter of shed husks", "torn paper nest"),
    "swarm of bats": ("scatter of gnawed bones", "drift of pale grey dust"),
    "eldritch horror": ("trail of glistening slime", "cluster of clinging barnacles"),
    "mortal": ("ring of old iron keys", "coil of wire", "leather satchel", "burlap sack"),
    "sinister clown": ("bunch of black balloons", "burlap sack"),
    "survivor": ("flashlight", "bolt-action hunting rifle", "first aid kit", "crumpled map"),
    "occultist": ("leather-bound grimoire", "bundle of dried herbs", "bird skull charm"),
    "afflicted": ("stained rag", "wooden rosary", "empty tin cup"),
    # "velvet-lined case" and its furnished siblings used to reach an object
    # in a reed marsh or on the floor of a drowned church -- gated below to
    # an indoor, dry place (VALUE_NEEDS).
    "cursed object": ("velvet-lined case", "dusty shelf", "carved side table", "child-sized chair",
                      "dusty ledge"),
    "haunted place": ("overgrown garden gate", "crooked picket fence", "tangle of dead rose bushes"),
    "family mausoleum": ("tangle of dead rose bushes", "freshly dug grave", "splintered coffin"),
    "dwelling": ("rusted swing on the porch", "overgrown garden gate", "crooked picket fence"),
    "phantom vehicle": ("scatter of wilted funeral wreaths", "trail of wet footprints"),
    "lantern-bearing drowned sailor": (),
    "ink-dripping phantom": (),
    "static-flickering apparition": (),
    "mirror-faced polyhedron": (),
}

OMITTED_POOLS: frozenset[tuple[str, str]] = frozenset({
    ("armament", "rotting dead"), ("armament", "spirit"), ("armament", "cursed object"),
    ("armament", "haunted place"), ("sensors", "haunted place"),
    ("sensors", "keepsake"), ("sensors", "effigy"),
    # A swarm is its thousands of bodies: no one limb, eye, mouth or weapon.
    ("appendages", "swarm"), ("emitters", "swarm"), ("armament", "swarm"), ("sensors", "swarm"),
    ("aperture", "swarm"), ("armament", "afflicted"), ("scale", "swarm"), ("markings", "swarm"),
})


# ---------------------------------------------------------------------------
# Condition and scale
# ---------------------------------------------------------------------------

CONDITION_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("weathered", "ancient", "filthy"),
    "undead": ("freshly risen", "rotting", "desiccated", "bloated", "grave-soiled", "entombed",
               "blood-soaked"),
    "skeletal dead": ("ancient", "cobwebbed", "grave-soiled", "entombed"),
    "bog body": ("desiccated", "grave-soiled", "entombed", "ancient"),
    "mummy": ("desiccated", "entombed", "ancient"),
    "bloodsucker": ("ancient", "gaunt", "pallid", "blood-soaked", "entombed"),
    "spirit": ("sorrowful", "wrathful", "ancient", "restless"),
    "cryptid": ("starving", "wounded", "ancient", "blood-soaked", "mangy"),
    # Straw is not wounded or starving.
    "effigy": ("ancient", "weathered", "filthy"),
    "fungus-ridden corpse": ("bloated", "grave-soiled", "ancient"),
    "headless horseman": ("ancient", "weathered", "grave-soiled"),
    "gargoyle": ("ancient", "weathered", "dormant"),
    "infernal": ("ancient", "wounded", "starving"),
    "doppelganger": ("gaunt", "pallid", "restless"),
    "strangling thorn vine": ("ancient", "writhing", "newly awakened"),
    "phantom vehicle": ("abandoned", "weathered", "sagging"),
    "ghost train": ("ancient", "restless", "wrathful"),
    "eldritch horror": ("newly awakened", "ancient", "writhing", "slumbering"),
    "mortal": ("exhausted", "wild-eyed", "wounded", "grim", "blood-soaked", "rain-soaked"),
    "sinister clown": ("leering", "filthy", "wild-eyed", "blood-soaked", "rain-soaked"),
    "survivor": ("exhausted", "wild-eyed", "wounded", "grim", "rain-soaked"),
    # "water-stained" rendered as literal water dripping off a dry chair --
    # the same substance-word-collision class as "forked"/"furled".
    "cursed object": ("antique", "cracked", "damp-blotched", "scorched", "dormant"),
    # Every act of a living marionette is awake.
    "living marionette": ("antique", "cracked", "damp-blotched", "scorched"),
    "swarm": ("ravenous", "teeming", "restless"),
    "afflicted": ("feverish", "exhausted", "wild-eyed", "delirious"),
    "haunted place": ("abandoned", "boarded-up", "burnt-out", "overgrown", "sagging"),
    # "burnt-out" drew live embers on bare stone.
    "family mausoleum": ("abandoned", "desecrated", "crumbling", "overgrown", "sagging"),
    "mirror-faced polyhedron": ("ancient", "newly awakened", "restless"),
}

SCALE_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("small", "large"),
    "undead": ("small", "large"),
    "spirit": ("small", "large", "towering"),
    "cryptid": ("small", "large", "hulking", "towering"),
    "headless horseman": ("large", "towering"),
    "cackling imp": ("small",),
    "horned demon": ("large", "hulking", "towering"),
    "phantom vehicle": ("large", "towering"),
    "eldritch horror": ("hulking", "towering", "gargantuan"),
    "mortal": ("small", "large", "hulking"),
    "cursed object": ("small", "large"),
    # A large box with a lid is a coffin or a wardrobe.
    "haunted place": ("small", "large", "towering"),
    "swarm": (),
    "living marionette": (),
    "strangling thorn vine": (),
    "lantern-bearing drowned sailor": ("large", "towering"),
    "mirror-faced polyhedron": ("towering", "gargantuan"),
}


# ---------------------------------------------------------------------------
# Counts and cardinality
# ---------------------------------------------------------------------------

COUNT_POOL: tuple[str, ...] = (
    "a single", "a pair of", "three", "four", "six", "eight", "a dozen", "a cluster of",
)

CARDINALITY_COUNTS: dict[str, tuple[str, ...]] = {
    "a lone part": ("a single",),
    "a matched pair": ("a pair of",),
    "a small set": ("a single", "a pair of", "three", "four"),
    "a limb set": ("a single", "a pair of", "three", "four", "six", "eight"),
    "a body row": ("a single", "a pair of", "three", "four", "six", "a cluster of"),
    "an array": ("a pair of", "three", "four", "six", "eight", "a dozen", "a cluster of"),
    # "a crown of" read as a literal jewelled headpiece (a crowned octopus),
    # the render-trap-word class -- "a cluster of" says the same arrangement
    # without the object noun.
    "a crown": ("three", "six", "eight", "a cluster of"),
    "a hand weapon": ("a single",),
    "a paired arm": ("a single", "a pair of"),
}

APPENDAGE_COUNT_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("a single", "a pair of"), **CARDINALITY_COUNTS,
}
EMITTER_COUNT_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("a single", "a pair of"), **CARDINALITY_COUNTS,
}
ARMAMENT_COUNT_POOLS: dict[str, tuple[str, ...]] = {
    POOL_DEFAULT_KEY: ("a single",), **CARDINALITY_COUNTS,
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
            "battered backpack", "knitted scarf",
            "crumbling spire", "iron-barred gate", "carved stone skull",
            "trailing strip of cloth", "dangling jaw", "dragging foot", "high cape collar",
            "rusted helm", "trailing strand of weed", "long trailing veil", "bristling tail",
            "whip-thin tail", "dripping fin crest", "tattered hat", "hooded mantle", "filthy ruffled collar", "matted orange wig", "soiled white glove",
            "wide-brimmed hat", "deep hood", "ritual stole",
            "lace bonnet",
            "ribbon sash", "tiny bow tie", "cracked plaster clown statue",
            "sagging porch", "crooked chimney", "weathervane",
            "rusted arm of gondolas", "peeling painted clown face", "rusted access ladder",
            "jutting rib", "cracked lamp-room glass",
            "row of boarded windows", "rusted iron fire escape", "collapsed entrance portico",
            "ragged stump of a neck", "slow ring of hanging glass shards", "barbed stone tail", "length of cut string",
            "silver coffin rail", "row of curtained panes", "tall smoking smokestack",
            "row of pale carriage lamps", "splintered paddle wheel", "trailing length of rotten rope",
        )),
        ("a matched pair", (
            "long clawed hand", "pointed ear", "bony hand", "weed-tangled hand",
            "outstretched hand", "long grasping hand", "pointed wolf ear", "painted wooden hand", "hooked claw hand",
            "ragged ear", "webbed claw hand", "branching antler",
            "feathery antenna", "backwards-bent knee", "straw-stuffed arm", "long leather glove",
            "grasping hand", "curling ram horn", "cloven hoof", "stubby horn",
            "hooded stone statue", "crouching stone gargoyle",
        )),
        ("a small set", (
            "leaning stone cross", "twisted spike", "broken shutter", "broken sail",
            "trailing tatter",
                         "fused extra arm")),
        ("a limb set", ("long spindly finger", "sucker-lined tentacle", "barbed tentacle",
                        "groping tendril", "fleshy stalk", "barbed tendril", "creeping root")),
    ),
    "emitters": _cardinality(
        ("a lone part", ("spectral flame in its chest", "inner light in its chest",
                         "guttering candle behind a broken pane", "rusted grave lantern at its gate",
                         "faint lamp high in its lamp room", "lamp in a high broken window",
                         "lamp in a top-floor ward window",
                         "luminous vein along its flank", "cold light deep in its cracks",
                         "hooded lantern", "guttering candle", "flashlight beam",
                         "faint inner light", "lamp in an upstairs window", "flickering porch lamp",
                         "string of bare bulbs", "flickering marquee light", "headlamp",
                         "flame behind its ribs", "luminous mould patch on its shoulder",
                         "flickering carriage lamp", "light behind its glass")),
        ("a matched pair", ("pinprick eye", "reflective eye", "sunken pinprick eye",
                            "hollow burning eye", "burning eye", "shining painted eye",
                            "light behind its eyes", "burning eye of its horse")),
        ("a body row", ("phosphorescent streak along its flank",)),
    ),
    "armament": _cardinality(
        ("a hand weapon", (
            "rusted blade", "iron hook", "rusted meat hook", "broken shovel", "ornate dagger",
            "rusted sword", "notched axe", "rusted sickle", "pitchfork", "barbed stinger",
            "rusted cleaver", "wood axe", "sickle", "iron crowbar", "ritual dagger",
            "curved sacrificial knife", "long wooden mallet", "long carving knife", "butcher's cleaver", "rusted machete", "iron chain whip",
            "curved skinning knife", "iron cane", "long-handled felling axe", "shotgun", "wooden stake",
            "silver crucifix", "gore-slicked axe", "jagged iron trident",
        )),
        ("an array", ("hooked thorn", )),
        ("a paired arm", (
            "jagged antler tine", "hooked claw", "yellowed fang", "hooked talon")),
    ),
    "sensors": _cardinality(
        ("a matched pair", (
            "flared sniffing nostril", "twitching tall ear",
            "staring eye", "hollow black eyehole", "milky dead eye", "sunken eye", "unblinking red-rimmed eye",
            "cold pale eye", "hollow black eye", "sorrowful eye", "clouded white eye",
            "wide staring eye", "sunken eye ringed in smeared greasepaint", "dark-circled sleepless eye", "eye behind a mask",
            "painted glass eye", "watching painted eye", "torn ragged ear", "sniffing rotted nostril",
            "flared thin nostril", "hollow eye socket", "slit-pupilled eye",
            "blank stone eye", "chipped stone ear", "unblinking glassy eye",
        )),
        ("an array", ("bulging eye", "wet black eye")),
    ),
}

POOL_GROUPS: dict[str, dict[str, tuple[str, ...]]] = {
    "subkind": SUBKIND_GROUPS,
    "environment": ENVIRONMENT_BANDS,
}


# ---------------------------------------------------------------------------
# Situations -- authored in buckets
# ---------------------------------------------------------------------------

# --- the dead that walk ---
_S_DEAD_EV_WALK = ("shambling forward with arms outstretched",)
_S_DEAD_EV = (
    "lunging with grasping hands",
    "jerking its head toward a sound", "lurching suddenly forward", "snapping its jaws at the air",
    "reaching out with rigid fingers", "turning with a sudden jerk",
    "collapsing and dragging itself onward",
)
_S_DEAD_EV_GORE = (
    "feeding hunched over a fresh kill", "tearing into raw meat with its teeth",
    "dragging a bloodied body by one ankle", "tearing a strip of flesh loose with its teeth",
    "clawing open its own stitched-shut abdomen", "dragging a trail of spilled entrails behind it",
    # Was "...with both hands" -- the "dead" archetype keeps armament in the
    # fixed head, so an armed skeleton warrior needed a third arm to also be
    # gripping a rusted sword.
    "cracking open a ribcage",
)
_S_DEAD_ACT = (
    "swaying on its feet", "dragging one foot as it walks", "turning its head at an unnatural angle",
    "twitching where it stands", "sniffing the air like an animal",
    "moaning with its jaw hanging slack", "shuffling in a slow circle",
    "flexing its stiff grey fingers",
)
_S_DEAD_ACT_GORE = (
    "picking at a loose strip of its own skin", "worrying a flap of rotted skin with broken nails",
    "picking maggots from its own gaping wound",
)
_S_DEAD_IDLE = ("standing motionless with its back turned", "staring at nothing", "swaying in place")
_S_DEAD_ACT_WALLS = (
    "clawing at a boarded-up window", "scratching slowly at a door",
    "pressing its face against a window",
)
_S_DEAD_EV_GROUND = ("stumbling out of the tree line",)
_S_DEAD_EV_GRAVE = ("clawing its way up out of a grave", "pushing aside a toppled headstone")
_S_DEAD_ACT_WATER = ("wading out of the black water", "rising dripping from the shallows")
_S_DEAD_DORMANT_GROUND = ("lying half-buried in loose earth",)
_S_DEAD_DORMANT = ("resting still under a torn shroud", "sprawling face-down and motionless")
_S_DEAD_DORMANT_WALLS = (
    "lying in an open coffin", "slumped against a crypt wall", "lying still on a mortuary slab",
)
_S_VAMPIRE_ACT = (
    "watching from the top of a staircase", "moving soundlessly down a hallway",
    "standing perfectly still in a doorway",
)
_S_VAMPIRE_ACT_ANY = (
    "lowering its hood with a slow smile", "beckoning with one long finger",
    "smiling to reveal long fangs", "adjusting a ruffled cuff", "sniffing the air hungrily",
    "circling slowly and watching", "tilting its head with interest", "turning a heavy signet ring",
    "standing with its cloak spread wide",
)
_S_VAMPIRE_IDLE = ("gazing with a cold unblinking stare",)
_S_VAMPIRE_EV_GORE = (
    "wiping blood from its lips", "feeding at the throat of a swooning woman in a white nightgown",
    "tearing open a throat in a spray of blood", "draining a body dry with a wet gurgling sound",
)
_S_VAMPIRE_EV_ANY = (
    "lunging with bared fangs", "sweeping its cloak aside", "vanishing in a swirl of its cloak",
    "seizing a wrist in an iron grip", "springing forward with inhuman speed",
)
_S_VAMPIRE_EV = ("unfolding from a crouch on a rooftop", "rising slowly from an open coffin")
_S_BONES_EV = ("reassembling itself from a heap of bones", "rattling forward with a rusted blade")
_S_DROWNED_DEEP = ("drifting upright through the murky water", "reaching up from the silt")

# --- spirits ---
#: Every spirit's; ink and static do not come apart into rags and vapour.
_S_SPIRIT_EV_BODY = (
    "screaming with its mouth stretched impossibly wide", "flickering violently between two places",
    "vanishing mid-step", "lunging forward with a silent shriek", "rushing forward in a sudden gust of cold air",
)
_S_SPIRIT_EV = _S_SPIRIT_EV_BODY + ("bursting apart into drifting rags", "unravelling into strands of pale vapour")
#: The acts that leave the hands free for a lantern or a television screen.
_S_SPIRIT_ACT_ANY = (
    "turning slowly toward a sobbing survivor", "drifting slowly past", "mouthing silent words",
    "tilting its head to one side", "fading in and out of sight",
)
_S_SPIRIT_ACT = (
    # Was "weeping with its face in its hands" -- the spirit archetype's own
    # "{pronoun} clutches {extras}" sentence (a tarnished locket, a wilted
    # bouquet) already puts something in its hands, the same conflict as
    # the undead and dead archetypes had.
    "hunched over in silent grief", "reaching out with a pale hand", "beckoning with one pale finger",
    "rocking gently back and forth", "clutching a wilted bouquet",
) + _S_SPIRIT_ACT_ANY
_S_SPIRIT_HOVER = ("hovering motionless in the air",)
_S_SPIRIT_IDLE = ("staring fixedly, utterly motionless", "watching with an unblinking stare",
                  "waiting perfectly still")
_S_SPIRIT_WALLS = (
    "standing motionless at the end of the hall", "watching from a doorway",
    "passing straight through a wall", "drifting slowly down a hallway",
    "sitting perfectly still in a rocking chair",
)
_S_SPIRIT_EV_WALLS = ("slamming every door in the room",)
_S_SPIRIT_ACT_WATER = ("standing on the surface of the black water",)
_S_SPIRIT_ACT_GRAVE = ("kneeling beside a weathered headstone",)
#: A drowned place lost its candle and dust acts to the air they need.
_S_SPIRIT_ACT_DEEP = ("drifting slowly through the murky water", "trailing a slow cloud of silt behind it")
_S_POLTERGEIST_EV = ("hurling dishes across the room", "stacking chairs into a crooked tower")

# --- cryptids ---
_S_CRYPTID_EV = (
    "lunging out of hiding", "freezing as it catches a scent", "bounding forward in long strides",
    "springing sideways at a sudden noise", "rising slowly to its full height",
    "whirling around at a sudden scream",
)
_S_CRYPTID_EV_WAR = ("charging straight at a cornered man",)
_S_CRYPTID_ACT = (
    "circling slowly at a distance", "sniffing at a trail", "crouching low and still",
    "watching with its head cocked", "pacing back and forth", "tilting its head as it watches",
    "stalking forward in a low crouch", "twitching at a distant sound",
    "creeping closer one step at a time", "tilting its head at an unnatural angle",
)
_S_CRYPTID_IDLE = ("holding impossibly still", "watching from a distance", "waiting half-hidden")
_S_CRYPTID_LIFE = (
    "watching from the tree line", "stepping out from behind a tree",
    "standing half-hidden among the trunks", "lunging out of the brush",
)
_S_BEAST_EV = ("rearing up with a howl", "snarling as it springs")
_S_BEAST_EV_GORE = (
    "gnawing on a bloodied bone", "dragging a torn carcass", "shaking a limp body in its jaws",
    "disembowelling a carcass with one raking claw",
    "cracking a ribcage open to get at the organs inside", "shaking a body until a limb tears free",
)
_S_BEAST_ACT = ("baring its teeth in a silent snarl", "licking its muzzle slowly")
_S_CRAWLER_ACT = ("crawling along the ceiling", "scuttling backwards on all fours")
_S_CRAWLER_EV = ("leaping down from the ceiling onto a startled intruder",)
_S_EFFIGY_ACT = ("climbing down from its post", "turning its sackcloth head")
_S_EFFIGY_EV = ("lurching upright among the stalks",)
_S_WATCHER_ACT_SKY = ("spreading its wings against the sky",)

# --- eldritch horrors ---
#: What a horror with no eyes, teeth or tongues of its own can still do.
_S_ELDRITCH_EV_BULK = (
    "dragging itself forward on countless limbs", "surging forward in a wet heave", "bursting upward with a shriek",
)
_S_ELDRITCH_ACT_BULK = (
    "oozing slowly forward", "shuddering as something moves inside it", "sliding its bulk over itself",
)
_S_ELDRITCH_EV = (
    # "crown" reads as a literal jewelled headpiece, not "arranged in a ring" --
    # rendered as a royal crown perched on a tentacled creature.
    "unfurling a writhing mass of tentacles", "splitting open to reveal rows of teeth", "opening a dozen eyes at once",
    "lashing out with a barbed limb",
) + _S_ELDRITCH_EV_BULK
_S_ELDRITCH_EV_GORE = (
    "swallowing a struggling victim whole", "trailing strips of torn flesh",
    "dragging a limp body along the floor", "sinking its teeth into the leg of a screaming man it has dragged down",
    "leaving a trail of half-digested remains",
)
_S_ELDRITCH_ACT = (
    "pulsing slowly as its eyes open one by one", "reaching out with groping tendrils",
    "turning every eye toward a lone intruder", "weeping thick black fluid", "extending a long quivering stalk",
    "tasting the air with a dozen tongues",
) + _S_ELDRITCH_ACT_BULK
_S_ELDRITCH_IDLE = ("looming motionless", "breathing in slow heaving pulses")
_S_ELDRITCH_GROUND = ("rising out of a crack in the ground",)
_S_ELDRITCH_DEEP = ("rising from the murky depths", "coiling around a sunken wreck")
_S_ELDRITCH_DORMANT = ("lying dormant beneath a crust of ice",)
_S_ELDRITCH_SLEEP = ("lying coiled and motionless", "heaving in slow sleeping breaths")

# --- mortals ---
_S_MORTAL_EV = (
    "rearing back to strike", "bursting out of hiding", "breaking into a run",
    "spinning around at a sound", "lunging forward with a snarl", "smashing a lantern at their feet",
)
_S_MORTAL_EV_GORE = (
    "wiping a bloodied blade clean", "dragging a bloodied sack", "sharpening a stained cleaver",
    "hacking through a limb with three heavy strokes", "gutting a carcass strung up on a hook",
    "carving a symbol into bare flesh", "dragging a disembowelled body by its ankles",
)
_S_MORTAL_ACT = (
    "standing silently and watching", "tilting their head slowly", "chanting under their breath",
    "dragging a heavy sack", "sharpening a blade on a whetstone", "setting down a single candle",
    "wiping their hands on a filthy rag", "turning a key in a rusted padlock",
    "counting under their breath",
)
_S_MORTAL_IDLE = ("waiting motionless", "holding perfectly still")
_S_MORTAL_WALLS = (
    "kicking in a door", "bursting through a curtain", "peering through a gap in the boards",
    "standing silently in a doorway", "waiting motionless at the top of the stairs",
)
_S_MORTAL_GROUND = ("burying something in a shallow hole",)
_S_CULT_ACT = (
    "leading a hooded procession", "chanting over a circle of candles",
    "raising a ritual dagger overhead", "kneeling before a crude altar",
)
_S_CULT_WALLS = ("carving a sigil into a door",)
_S_OCCULT_ACT = (
    "reading aloud from a crumbling grimoire", "burning herbs in an iron bowl",
    "laying out cards by candle stub", "drawing a chalk circle", "stirring a bubbling iron pot",
)
_S_SURVIVOR_EV = (
    "running for their life", "diving for cover", "stumbling backwards away from something in the dark",
    "hiding behind an overturned table", "spinning toward a noise",
)
_S_SURVIVOR_EV_GEAR = (
    "backing away with a flashlight raised", "fumbling with a ring of keys",
    "swinging a felling axe at something off to one side",
)
#: A priest's own acts: a survivor's map and flashlight on a priest read wrong (#957, #968).
_S_PRIEST_EV = ("backing away with a crucifix raised", "flinging holy water at something off to one side",
                "shielding a cowering woman with one outstretched arm")
_S_PRIEST_ACT = (
    "raising a crucifix toward something in the dark", "sprinkling holy water from a small flask",
    "reading last rites from a worn prayer book", "clutching a rosary with white knuckles",
    "kneeling in prayer with head bowed", "holding a lantern high to search the dark",
)
_S_PRIEST_GRAVE = ("praying over an open grave",)
_S_PRIEST_WALLS = ("nailing a crucifix above a door",)
_S_SURVIVOR_ACT = (
    "checking a bolt-action rifle with shaking hands", "reading a torn diary page",
    "holding up a crucifix", "clutching a first aid kit to their chest",
    "bandaging a bleeding arm", "calling out into the dark", "creeping forward step by step",
    "loading shells into a shotgun", "shining a flashlight into the dark",
)
_S_SURVIVOR_IDLE = ("hiding very still", "catching their breath")
_S_SURVIVOR_PEACE = ("praying quietly by candle stub",)
#: The swarm seen on somebody else: the viewer watches it happen.
_S_SURVIVOR_SWARM = (
    "screaming as cockroaches swarm up their arms", "clawing at spiders crawling over their face",
    "shrieking as rats pour over their feet", "thrashing as snakes coil around their legs",
)

# --- the afflicted ---
_S_AFFLICTED_EV = (
    "collapsing to their knees", "staggering toward a fleeing woman with one arm outstretched",
    "lurching away from a torch thrust toward them","flinching from a sudden light",
    "screaming as flies swarm around them", "tearing at their collar as if suffocating",
)
_S_AFFLICTED_EV_GORE = ("coughing up black blood", "clawing at weeping boils until they bleed")
_S_AFFLICTED_ACT = (
    "shivering under a filthy blanket", "rocking back and forth and muttering",
    "ringing a small plague bell as they limp along", "limping forward on a crooked stick",
    "wheezing with every breath", "reaching out with a trembling hand",
    "shuffling forward with bowed head", "picking at a stained bandage",
    "whispering a feverish prayer", "shaking with fever in the cold",
)
_S_AFFLICTED_ACT_GORE = (
    "scratching at weeping boils on their neck", "staring in horror at their blistered hands",
    "peeling a bandage from an open sore",
)
_S_AFFLICTED_IDLE = ("slumped and wheezing", "staring blankly ahead")
_S_AFFLICTED_WALLS = ("slumped shivering against a wall",)

# --- swarms ---
_S_SWARM_EV = (
    "surging over a fallen survivor in a glistening wave", "swarming over a screaming man",
    "crawling all over a terrified woman clawing at her face",
    "pouring over the chest and shoulders of a screaming man", "streaming up the legs of a man frozen in terror",
    "fanning out to surround a lone survivor", "pouring out of a pried-open crate toward a man scrambling backwards",
    "spilling from a torn sack over a sleeping man's legs",
    "dragging a shrieking woman down under its weight", "surging over a fallen man trying to crawl away",
)
_S_SWARM_EV_GORE_SOFT = ("spilling out of a dead man's open mouth", "feeding on a slumped body")
_S_SWARM_EV_GORE = ("stripping a fallen body to the bone",) + _S_SWARM_EV_GORE_SOFT
_S_SWARM_EV_AIR = ("pouring over a fallen lantern and snuffing it out",)
#: A swarm in a heap, a crate or a sack is only vermin (#1288, #1306): each act
#: shows who it is coming for.
_S_SWARM_ACT_ANY = (
    "writhing in a seething heap over a motionless human shape",
    "piling over one another toward a cornered woman", "creeping slowly up behind a lone traveller",
    "seething around a dropped flashlight", "pouring out from under the blanket of a sleeping man",
    "flowing around a terrified man's feet", "swarming over a dinner plate as a woman backs away screaming",
    "gathering in a restless mass around a man frozen in place",
)
_S_SWARM_ACT = ("rolling forward in a frenzied, biting wave",) + _S_SWARM_ACT_ANY
_S_SWARM_ACT_AIR = ("closing in around a guttering candle stub as its flame dies",)
_S_SWARM_IDLE = ("lying in a quivering heap over a still human shape",
                 "falling utterly still around a man holding his breath")
_S_SWARM_EV_WALLS = (
    "streaming out from under a door", "boiling out of a crack in the wall",
    "pouring down the stairs toward a trapped survivor",
)
_S_SWARM_ACT_WALLS = ("blanketing an entire wall in a moving carpet",)
_S_SWARM_CLIMB = ("crawling up the walls and across the ceiling",)
_S_SWARM_EV_GROUND = ("erupting from the soil beneath a kneeling mourner",)
_S_SWARM_LIFE = ("streaming out of a hollow log across the ground",)
_S_SWARM_GRAVE = ("streaming out of an open grave",)
_S_SWARM_SHORE = ("swarming up out of the black water onto a man on the bank",)
_S_SURVIVOR_WALLS = (
    "barricading a door", "searching a dark room by flashlight", "listening at a closed door",
    "peering around a corner", "sitting slumped against a wall to catch their breath",
)

# --- cursed objects ---
# A cursed object trembling, dripping or rattling on its own was "just there"
# (925 batch, #1109, #1117, #969): an object's act shows a cause and an effect
# in the frame -- a witness it acts on, a room it changes, a binding it strains.
#: Round XXVI: a clock cracking, a pendulum racing or a box in a salt circle
#: "isn't horror at all" (#1294, #1298, #1304). Each act has a victim or a menace.
_S_OBJECT_EV = (
    "cracking straight down the middle as a terrified woman screams at it",
    "shuddering violently as a terrified man backs away from it", "toppling toward a screaming woman",
    "swivelling slowly round toward a sudden sound",
)
_S_OBJECT_ACT_AIR = ("breathing out black smoke that twists into a reaching figure",
                     "sitting among a scatter of dead crows")
_S_OBJECT_WITNESS = ("making a screaming woman recoil from it", "whispering to a pale young woman kneeling before it")
#: What a hand can do to a keepsake and not to a grandfather clock.
_S_KEEPSAKE_WITNESS = (
    "held at arm's length by a trembling priest", "being nailed into a crate by a frightened man",
    "being dropped in horror by the young woman who picked it up",
)
_S_OBJECT_ROOM = (
    "sitting untouched in a room torn apart around it",
    "drawing every candle flame in the room toward itself",
)
_S_OBJECT_WALLS_EV = (
    "throwing the silhouette of a tall horned figure across the wall",
    "watched from a doorway by a wide-eyed old woman clutching a rosary",
)
_S_OBJECT_IDLE = ("standing before long scratches gouged into the wall",
                  "turned to face the wall under a nailed-up crucifix")
_S_OBJECT_DORMANT = ("draped in a sheet that shows the outline of a figure standing behind it",)
_S_OBJECT_DORMANT_ANY = ("bound in rusted chains hung with warding charms",)
_S_OBJECT_DORMANT_FLOOR = ("sitting inside a broken circle of salt beside a fainted priest",
                           "sitting at the end of a trail of small muddy footprints")
_S_KEEPSAKE_DORMANT = ("lying in a drawer a trembling woman has just pulled open",)
#: 0.14.0: ichor, frost, tears and trembling were never drawn on a doll. What it does to a
#: person within its reach is.
_S_DOLL_TOUCH = (
    "sitting on the chest of a sleeping man", "gripping the wrist of a screaming woman with one small hand",
    "standing over the body of a man lying face down on the floor",
    "leaning in close behind a seated woman who stares straight ahead",
    "sitting among a row of dolls that have all turned to stare at a frightened man",
    "crawling across the floor toward a cowering woman",
)
_S_DOLL_WALLS = ("climbing out of a drawer toward a cowering man",)
_S_DOLL_GORE = ("standing on a table with a bloody kitchen knife as a woman backs away from it",
                "clutching a severed hand in its lap")
_S_DOLL_EV = ("sitting with a kitchen knife in its lap", "sitting in the arms of a pale sleepwalking woman")
_S_DOLL_ROOM = ("standing at the foot of a bed where a woman lies sleeping",)
_S_DUMMY_EV = ("turning its painted grin on a terrified man backing away",)
#: A cursed object doing something quiet read as boring (924 batch).
_S_OBJECT_EV2 = (
    "sliding across the floor toward a sleeping man", "rising slowly into the air",
)

# --- haunted places ---
_S_PLACE_EV = (
    "banging its shutters in a gust", "going black in every pane after a single flash",
    "spilling a cloud of moths from a broken pane", "pouring black smoke from its chimney",
    "groaning as its frame sags", "losing a chunk of its roof", "belching dust from within",
    "shuddering as something moves inside", "collapsing at one corner",
)
_S_PLACE_ACT = (
    "showing a single candle burning behind one pane", "drawing a crooked line of crows to its roof",
    "leaning under gathering storm clouds", "swallowed by creeping ivy",
    "trailing a thin curl of chimney smoke", "creaking in a steady wind",
    # Bunting read as a party's (#1285); a place sinking into weeds did nothing.
    "sagging under heavy rain", "hung with dozens of crude stick effigies", "staring out through broken panes",
    "showing a pale figure standing motionless at its threshold", "creaking as its gate swings on one hinge",
    "weeping long streaks of rust",
)
_S_PLACE_IDLE = ("waiting silent at the end of an overgrown drive", "looming over a dead lawn")
_S_PLACE_DORMANT = ("rotting quietly into the ground", "brooding dark and silent")
_S_PLACE_DORMANT_SKY = ("drawing a black flock of circling crows overhead",
                        "standing black against a bruised purple sky")
_S_PLACE_EV2 = (
    "blazing with light in every pane at once", "banging its front gate open and shut",
    "pouring black smoke from every broken pane", "showing a pale face behind every pane",
)
_S_RIDE_ACT = ("turning slowly with nobody aboard", "creaking in a gust of wind")
_S_LIGHTHOUSE_ACT = ("sweeping a beam across the black water",)
_S_INSTITUTION_EV = ("showing a pale face at every dark pane",)
_S_INSTITUTION_GROUND = ("letting an empty wheelchair roll slowly out onto its overgrown drive",)

# --- Round XXIX: a highway of abandoned cars (``wreck``) ---
_S_DEAD_EV_WRECK = ("dragging itself out through the shattered windshield of a wrecked car",
                    "clawing at the glass of a car with a terrified woman trapped inside")
_S_SPIRIT_EV_WRECK = ("sitting in the back seat of an abandoned car as a man peers in through the glass",)
_S_ELDRITCH_EV_WRECK = ("tossing abandoned cars aside as it surges forward",)
_S_BEAST_EV_WRECK = ("bounding across the roofs of abandoned cars toward a fleeing survivor",)
_S_SWARM_EV_WRECK = ("pouring out of the open windows of an abandoned car toward a fleeing man",)


_A = frozenset()
_GROUND = frozenset({"ground"})
_FLOOR = frozenset({"floor"})
_WALLS = frozenset({"structure"})
_SHORE = frozenset({"shoreline"})
_DEEP = frozenset({"submerged"})
_GRAVE = frozenset({"grave"})
_LIFE = frozenset({"life"})
_COLD = frozenset({"cold"})
_SKY = frozenset({"sky"})
_WALK = frozenset({"walks"})
_FLOAT = frozenset({"floats", "hovers"})
_CLIMB = frozenset({"climbs"})
_STILL = frozenset({"rests"})

#: ``(values, tier, tag, needs, stances, life)``: tag ``c`` gore or killing (hidden by
#: "No gore"), ``p`` only in a gore-free scene, ``n`` either; life ``d`` for what a
#: thing at rest can be doing, empty for everything that moves.
_OWN_AMALGAM_0 = (
    "absorbing a fresh corpse into its bulk",
)

_OWN_AMALGAM_1 = (
    "splitting apart and knitting back together",
    "bulging as a new face pushes through its side",
    "heaving itself upright on mismatched legs",
)

_OWN_AMALGAM_2 = (
    "dragging its stitched mass forward",
    "moaning with a dozen mouths at once",
)

_OWN_MANY_EYED_HORROR_0 = (
    "blinking all its eyes in a slow ripple",
    "swelling and shrinking like a slow breath",
)

_OWN_MANY_EYED_HORROR_1 = (
    "opening a new eye in its flank",
)

_OWN_MANY_EYED_HORROR_2 = (
    "weeping a thick ooze from every eye",
    "rolling its eyes to follow a fleeing survivor",
    "throbbing as a mass of veins swells across it",
)

_OWN_TENTACLED_HORROR_0 = (
    "coiling a tentacle around a fallen victim",
)

_OWN_TENTACLED_HORROR_1 = (
    "probing the air with a writhing tentacle",
)

_OWN_TENTACLED_HORROR_2 = (
    "tightening its coils around a struggling man",
    "lashing out with a barbed tentacle",
)

_OWN_TENTACLED_HORROR_3 = (
    "drawing its tentacles slowly back into itself",
    "tapping a tentacle in a slow rhythm",
)

_OWN_APPARITION_0 = (
    "weeping into its pale hands",
    "reaching for a hand that is gone",
)

_OWN_APPARITION_1 = (
    "beckoning a lost traveller closer",
    "pacing the same few steps over and over",
    "humming a forgotten lullaby",
)

_OWN_APPARITION_2 = (
    "fading away at a sudden scream",
)

_OWN_WRATHFUL_SPIRIT_0 = (
    "howling with its mouth stretched wide",
    "rushing at a cowering priest",
)

_OWN_WRATHFUL_SPIRIT_1 = (
    "hurling a chair across a room",
    "shattering every mirror around a screaming woman",
)

_OWN_ROTTING_DEAD_0 = (
    "shedding strips of grey skin as it walks",
    "dragging a broken leg behind it",
)

_OWN_ROTTING_DEAD_1 = (
    "gnawing on a severed hand",
)

_OWN_ROTTING_DEAD_2 = (
    "reaching blindly toward a cornered man",
)

_OWN_ROTTING_DEAD_3 = (
    "sniffing out a hiding survivor",
)

_OWN_ROTTING_DEAD_4 = (
    "moaning softly as flies swarm around it",
)

_OWN_SKELETAL_DEAD_0 = (
    "rattling its bones as it marches",
)

_OWN_SKELETAL_DEAD_1 = (
    "saluting with a rusted blade",
    "standing guard in a broken rank",
)

_OWN_SKELETAL_DEAD_2 = (
    "reassembling itself bone by bone",
)

_OWN_DROWNED_DEAD_0 = (
    "retching up a tangle of weed",
)

_OWN_DROWNED_DEAD_1 = (
    "leaving a trail of wet footprints",
)

_OWN_DROWNED_DEAD_2 = (
    "wringing weed from its sodden hair",
)

_OWN_DROWNED_DEAD_3 = (
    "pulling a struggling man beneath the surface",
)

_OWN_STALKER_0 = (
    "following a lone woman at a distance",
)

_OWN_STALKER_1 = (
    "dragging a body by the ankles",
)

_OWN_STALKER_2 = (
    "sharpening a long blade with slow strokes",
    "standing perfectly still beside a parked car",
)

_OWN_STALKER_3 = (
    "wiping their blade clean on a rag",
)

_OWN_STALKER_4 = (
    "stepping over a fallen victim",
)

# Round XXXIII: a clown juggling is a circus. Every act has him at someone.
_S_CLOWN_EV = (
    "gripping a terrified man's face in both hands",
    "clamping a gloved hand over a struggling man's mouth",
    "leaning out of the darkness over a terrified woman's shoulder",
    "looming up behind a woman frozen in terror",
    "stretching his jaw impossibly wide over a cowering man",
    "scuttling on all fours toward a fallen woman",
)
_S_CLOWN_EV_WALLS = ("bursting through a door at a screaming man",)
_S_CLOWN_EV_GORE = (
    "bringing a mallet down on a crawling man",
)
_S_CLOWN_ACT = (
    "smearing a wide red smile onto a bound man's face",
    "holding a single balloon out to a woman shaking with fear",
)
# One hand, or none: the other may hold the mallet.
_S_CLOWN_ACT_ONE = (
    "beckoning a terrified man closer with one crooked finger",
    "crouching over a hiding woman with one finger to his lips",
    "stroking the hair of a rigid, weeping woman",
)
_S_CLOWN_ACT_FREE = (
    "grinning down at a man bound to a chair",
    "pressing his face up against a screaming woman's",
    "standing over a sleeping man with his head cocked to one side",
    "laughing silently at a woman backed into a corner",
    "towering over a woman curled up in terror",
)
_S_CLOWN_ACT_GORE = (
    "arranging party hats on a row of slumped corpses", "dragging a dripping sack behind him",
)
_S_CLOWN_IDLE = (
    "standing rigid with a fixed painted grin", "staring straight ahead with his head hanging sideways",
)

_OWN_CULT_0 = (
    "chanting in a ring around a bound captive",
)

_OWN_CULT_1 = (
    "pressing a blood-marked palm to a captive's brow",
)

_OWN_OCCULTIST_0 = (
    "scrying in a bowl of black ink",
)

_OWN_OCCULTIST_1 = (
    "muttering a warding charm under their breath",
)

_OWN_CRAWLER_0 = (
    "skittering backwards on all fours",
)

_OWN_CRAWLER_1 = (
    "cocking its head at a faint sound",
)

_OWN_CRAWLER_2 = (
    "squeezing its body through a narrow gap",
)

_OWN_EFFIGY_0 = (
    "twitching on its post as crows scatter",
    "wrenching itself down off its post",
)

_OWN_EFFIGY_1 = (
    "stuffing loose straw back into its chest",
)

_OWN_WATCHER_0 = (
    "watching a lone hiker from far off",
)

_OWN_WATCHER_1 = (
    "pacing silently at the edge of sight",
)

_OWN_WATCHER_2 = (
    "mimicking a woman's voice calling for help",
    "stooping to sniff a fresh set of footprints",
)

_OWN_WATCHER_3 = (
    "vanishing between one step and the next",
)

_OWN_DWELLING_0 = (
    "slamming shut behind a fleeing guest",
    "rattling a heavy chain somewhere below",
)

_OWN_DWELLING_1 = (
    "creaking with footsteps on an empty upper floor",
    "playing a scratchy record behind its curtains",
)

_OWN_DWELLING_2 = (
    "showing a child's handprints on a dusty pane",
    "sighing as its porch boards settle",
)

_OWN_SACRED_RUIN_0 = (
    "tolling its cracked bell all by itself",
)

_OWN_SACRED_ANGEL = (
    "toppling a stone angel from its roof",
)

_OWN_SACRED_RUIN_1 = (
    "bleeding a dark stain down its altar steps",
    "echoing with a hymn sung by an empty choir loft",
)

_OWN_SACRED_RUIN_2 = (
    "sheltering a ring of guttering candles",
)

_OWN_SACRED_RUIN_3 = (
    "sinking crooked into its overgrown churchyard",
)

_OWN_LANDMARK_0 = (
    "groaning as its rusted frame twists",
    "dropping a loose iron plate with a crash",
)

_OWN_LANDMARK_1 = (
    "standing alone against a sky full of crows",
)

_OWN_LANDMARK_2 = (
    "creaking as something climbs inside it",
    "moaning a low note in the wind",
)

#: A ride and a tomb have no panes, shutters or chimney, so each has
#: acts of its own in place of the ones the shared core cannot give it.
_OWN_RIDE_EV = (
    "trapping a screaming man under a jammed safety bar",
    "throwing sparks as it spins far too fast",
    "dragging a screaming night watchman by his coat",
    "flinging a loose seat through the air",
)
_OWN_RIDE_ACT = (
    "carrying a grinning mannequin in every seat",
    "showing a hunched clown waiting in one of its seats",
    "dripping black oil onto its empty seats",
    "carrying a lone pale passenger slowly around",
)
_OWN_MAUSOLEUM_EV = (
    "splitting open as a clawed creature forces its way out",
    "pouring grave dirt over a terrified mourner",
    "spilling hundreds of human skulls from its open door",
    "releasing a cloud of bats from its cracked roof",
    "spilling a carpet of rats from its open door",
    "pinning a screaming gravedigger under a stone slab",
    "releasing a line of shrouded corpses through its open door",
    "sprouting dozens of pale grasping hands from its walls",
    "cracking apart as a giant skeletal hand reaches through its roof",
    "straining with screaming faces pressed through its walls",
)
_OWN_MAUSOLEUM_EV_GORE = (
    "rising out of the earth on a mass of tangled corpses", "hung with rows of limp shrouded bodies",
)
_OWN_MAUSOLEUM_ACT = (
    "drawing a sleepwalking woman to its open door",
    "showing deep claw marks down the inside of its open door",
    "drawing a line of hooded figures up to its door",
    "revealing a towering horned figure in its open door",
    "covered in hundreds of nailed wooden crosses",
    "wrapped in heavy iron chains",
    "holding up a veiled woman in black on its roof",
    "surrounded by open graves clawed out from below",
    "ringed by kneeling hooded figures with torches",
    "weeping thick black slime from every crack",
    "showing an open coffin where a corpse sits upright",
    "opening dozens of human eyes across its walls",
    "surrounded by faceless mourners in black",
    "showing a skeletal hound crouched at its open door",
    "wrapped in thick spider webs full of bones",
    "revealing a stone stair down into red firelight",
)

_OWN_INSTITUTION_0 = (
    "spilling a crowd of fleeing nurses out of its front entrance",
    "sealing its gates behind a lone trespasser",
)

_OWN_INSTITUTION_1 = (
    "echoing with the rattle of a gurney",
    "trailing torn bedsheets in the wind",
)

_OWN_ATTRACTION_0 = (
    "blaring a warped carnival tune",
    "rattling its rusted cars in the wind",
)

_OWN_ATTRACTION_1 = (
    "lurching into motion with nobody aboard",
    "laughing from a cracked loudspeaker",
)
# --- Round XXXII ---
_S_HORSEMAN_EV = (
    "bearing down at full gallop on a fleeing traveller",
    "rearing its horse up in front of a terrified coachman",
    "hurling a flaming carved pumpkin at a fleeing man",
    "striking down at a man throwing himself flat",
    "wheeling its horse around at a sudden cry",
    "leaping its horse clean over a fallen man",
    "seizing a fleeing man by the collar",
    "thundering out of the dark with a carved pumpkin held high",
)
_S_HORSEMAN_EV_GORE = (
    "lifting a severed head by the hair",
    "holding a severed head up high by its hair",
)
_S_HORSEMAN_ACT = (
    "riding slowly along behind a lone traveller",
    "circling a kneeling man at a walk",
    "pointing one gloved finger at a cowering villager",
    "holding a grinning carved pumpkin under one arm",
    "guiding its steaming horse forward step by step",
    "turning its empty collar toward a hiding woman",
    "tightening the reins of its restless horse",
    "blocking the way of a pale frightened messenger",
    "cantering past a man pressed flat in terror",
)
_S_HORSEMAN_IDLE = (
    "sitting in the saddle with a carved pumpkin resting on its stump",
    "holding its own pale grinning skull against its hip",
    "facing a frozen traveller with empty air above its collar",
    "cradling a candlelit carved pumpkin in its lap",
)
_S_HORSEMAN_GRAVE = (
    "riding up out of an open grave",
)
_S_BRIDE_ACT = (
    "holding out a tarnished ring to a frightened man",
    "trailing a long sodden veil behind it",
    "wringing dark water from a rotted bouquet",
)
_S_BRIDE_EV = (
    "drawing a dazed man toward it by the hand",
    "lifting its dripping veil at a horrified man",
)
_S_FUNGUS_EV = (
    "bursting into a cloud of grey spores in front of a choking man",
    "splitting open as pale mushrooms push through its chest",
)
_S_FUNGUS_ACT = (
    "sprouting fresh toadstools with every step",
    "breathing spores over a collapsed survivor",
)
_S_FUNGUS_IDLE = (
    "standing rooted to the spot by its own fungus",
)
_S_INFERNAL_EV = (
    "stepping out of a roaring blaze toward a screaming man",
    "laughing as a crucifix blackens in front of it",
    "reaching across a broken salt circle toward a terrified priest",
    "springing at a man clutching a prayer book",
    "dragging a screaming man toward a burning pit",
    "snatching the crucifix from a terrified priest",
)
#: A candle circle is drawn indoors: on a highway it was a stage prop.
_S_INFERNAL_WALLS = (
    "bursting up out of a ring of candles",
)
_S_INFERNAL_ACT = (
    "whispering into the ear of a weeping man",
    "offering a quill and a long scroll to a kneeling man",
    "dragging its claws in a slow circle around a bound man",
    "grinning as a cornered woman prays",
    "circling a kneeling priest",
    "warming its claws over a burning prayer book",
    "breathing sparks over a cowering man",
    "beckoning a white-eyed woman closer",
    "holding out a burning contract to a ragged man",
    "stalking through drifting embers toward a fallen man",
)
_S_INFERNAL_WATCH = (
    "watching a weeping man from the edge of the firelight",
    "squatting on a heap of blackened bones",
)
_S_DEMON_EV = (
    "lifting a choking man off his feet by the throat",
    "roaring at a priest holding up a crucifix",
    "looming over a screaming man who has fallen",
)
_S_DEMON_ACT = (
    "bending down to stare into the face of a frozen man",
    "carrying a limp woman in its arms",
)
_S_IMP_EV = (
    "riding on the back of a screaming man",
    "hanging from the coat of a flailing man",
    "hurling burning coals at a fleeing woman",
)
_S_INFERNAL_IDLE = (
    "sitting hunched on a throne of broken chairs",
)
_S_IMP_ACT = (
    "crouching on the chest of a terrified man",
    "cackling behind the back of a frightened woman",
    "tugging at the sleeve of a horrified man",
    "juggling burning coals in front of a horrified woman",
    "tugging the ring off the finger of a screaming woman",
)
_S_GARGOYLE_EV = (
    "tearing itself loose from its pedestal in front of a screaming man",
    "dropping onto a fleeing thief with its claws spread",
    "smashing down right beside a fleeing man",
    "bursting out of a shell of cracking stone above a terrified priest",
    "seizing a screaming man by the shoulders",
    "pinning a struggling thief under one stone claw",
    "roaring down at a man holding up a lantern",
    "leaping off a stone ledge at a screaming woman",
)
_S_GARGOYLE_ACT = (
    "turning its stone head toward a terrified man",
    "leering down at a man backing away",
    "looming over a cowering priest",
    "dragging a limp thief by the leg",
    "creeping up behind an unaware man among the statues",
    "shaking off a crust of old stone as a priest recoils",
    "spreading its stone wings over a kneeling woman",
    "reaching one stone claw down toward a hiding man",
)
_S_GARGOYLE_SKY = (
    "swooping down on a fleeing man",
    "carrying a screaming man off into the air",
)
_S_GARGOYLE_IDLE = (
    "perched on a stone ledge above a lone visitor",
    "crouching over a kneeling mourner",
)
_S_GARGOYLE_DORMANT = (
    "crouching frozen on a cracked pedestal",
    "lying toppled and lifeless among broken masonry",
)
_S_DOUBLE_EV = (
    "seizing the throat of their own double",
    "splitting their face into a huge grin at their terrified double",
    "peeling off a mask of skin in front of their horrified double",
    "snapping their head round backwards to face their horrified double",
    "clamping a hand over the mouth of their struggling double",
    "reaching out from behind their unaware double",
    "dragging their unconscious double away by the collar",
)
_S_DOUBLE_ACT = (
    "copying every move of the terrified man facing them",
    "mirroring the raised hands of their weeping double",
    "walking one step behind the man they resemble",
    "leaning over a terrified man with the same face",
    "waving slowly to their frightened double",
    "buttoning up the stolen coat of their bound double",
    "tilting their head the same way as their frightened double",
    "tracing the jaw of their frozen double with one finger",
    "sitting across a table from a man with the same face",
)
_S_DOUBLE_IDLE = (
    "standing nose to nose with their frozen double",
    "smiling from close behind their unaware double",
    "standing shoulder to shoulder with their terrified double",
    "staring unblinking into the face of their terrified double",
)
_S_DOUBLE_MIRROR = (
    "climbing out of a tall mirror behind the man they reflect",
)
_S_VINE_EV = (
    "coiled around a screaming man lying on his back",
    "tightening around the throat of a gasping man",
    "wound around the face and neck of a screaming man",
    "closing over the face of a screaming woman",
    "wrapped around a gasping man with both arms reaching out",
    "wrapped around a screaming man with one arm free",
    "coiled around a screaming priest who clutches a crucifix",
    "coiled around a screaming woman who holds up a lantern",
    "wound around a screaming farmer who grips a pitchfork",
    "coiled around a screaming soldier who holds up a knife",
    "coiled around a screaming man who grips a burning torch",
    "coiled around a screaming bride in a torn veil",
    "lashing out at a man swinging an axe",
)
_S_VINE_EV_TREE = (
    "binding a struggling man upright against a dead tree",
)
_S_VINE_EV_GORE = (
    "growing out of the eye sockets of a pale dead man",
    "driving its thorns into the bleeding face of a screaming man",
)
_S_VINE_ACT = (
    "closing a cage of thorns around a terrified woman",
    "closing over the wide eyes of a terrified man",
    "wound around the neck of a gasping nun who clutches a rosary",
    "wound around a terrified woman who clutches a candle",
    "wound around a weeping widow in a black veil",
    "wrapped tight around a weeping woman with one arm free",
    "coiled around a terrified doctor who clutches a leather bag",
    "closing in on a cowering woman from every side",
)
_S_VINE_IDLE = (
    "wound around the neck of a pale dead woman with open eyes",
    "wrapped around a pale dead man with his mouth hanging open",
)
_S_VINE_DORMANT = (
    "hanging dry and dead around a human skeleton",
    "wrapped around a cracked human skull",
    "wound around a skeleton in a rotting wedding dress",
    "wound around a grey corpse with one arm hanging free",
)
_S_PUPPET_EV = (
    "seizing the hair of a terrified woman",
    "leaping onto the back of a fleeing man",
    "wrapping its wooden arms around a struggling man",
    "lunging at a screaming woman with both hands out",
    "grabbing a screaming woman by the wrist",
    "crawling on all fours over a fallen man",
    "straddling the chest of a screaming man on the floor",
    "pinning a struggling man down with both hands",
    "choking a gasping man with both hands",
    "dropping from above onto a screaming man",
)
_S_PUPPET_ACT = (
    "bowing to a woman backing away in horror",
    "dancing with a terrified woman held in its arms",
    "leaning down into the face of a cowering man",
    "creeping up behind an unaware woman",
    "reaching for the face of a frozen woman",
    "jerking upright in front of a terrified man",
    "crawling toward a cornered woman",
    "holding a knife to the throat of a terrified man",
    "standing over a man who has fainted",
    "walking hand in hand with a weeping woman",
)
_S_PUPPET_IDLE = (
    "sitting beside a terrified man tied to a chair",
    "standing perfectly still behind an unaware woman",
)
_S_PHANTOM_EV = (
    "bearing down on a man who has fallen",
    "dragging a screaming woman inside with a dozen pale arms",
    "shuddering as pale faces press against its panes",
    "appearing out of empty air before a terrified woman",
    "reaching pale arms out through its sides at a fleeing man",
    "holding a screaming man pinned behind its windows",
)
_S_PHANTOM_ACT = (
    "carrying rows of grey-faced passengers with hollow eyes",
    "spilling dark water and pale reaching arms from its windows",
    "trailing black smoke that twists into screaming faces",
    "filling every pane with screaming pale faces",
    "looming up close behind a fleeing man",
    "beckoning a weeping woman aboard with a long pale arm",
    "letting pale figures climb down toward a kneeling man",
)
_S_PHANTOM_IDLE = (
    "looming silent over a lone traveller",
    "waiting with a pale dead face pressed against every pane",
)
_S_PHANTOM_DORMANT = (
    "sitting lifeless with a skeleton slumped at its controls",
    "rusting where it stopped with skeletons slumped inside",
)
_S_HEARSE_EV = (
    "sliding an empty coffin out toward a terrified man",
    "spilling a splintered coffin in front of a screaming mourner",
    "drawing up beside a man lying in the road",
)
_S_HEARSE_ACT = (
    "crawling along behind a lone walker",
    "carrying a coffin with a pale arm forcing up its lid",
)
_S_TRAIN_EV = (
    "thundering past as a terrified man throws himself clear",
    "screeching to a halt beside a lone traveller",
    "ploughing over the tracks toward a trapped motorist",
)
_S_TRAIN_ACT = (
    "pouring out black smoke full of grasping arms",
    "slowing to a crawl as pale passengers beckon",
)
_S_FERRY_EV = (
    "drifting out of the dark with drowned corpses standing along its rail",
    "looming over a screaming man in a small rowing boat",
    "crushing a rowing boat under its bow as the rower leaps clear",
    "letting grey corpses climb down its side toward a fleeing man",
    "lowering its gangplank as grey corpses walk toward a screaming woman",
    "rising streaming out of the black water behind a small rowing boat",
    "grinding up onto the stones beside a fleeing man",
)
_S_FERRY_ACT = (
    "bearing slowly down on a man frozen at the edge of the water",
    "carrying a deck crowded with hooded grey corpses",
    "passing close by a terrified fisherman in a small boat",
    "drifting closer with a skeleton standing at its wheel",
    "dragging pale drowned bodies on ropes behind it",
    "towering over a frightened couple at the edge of the water",
    "lowering a rope ladder toward a man clinging to a broken plank",
    "calling a weeping woman aboard with a row of reaching grey hands",
)
_S_FERRY_IDLE = (
    "waiting at the edge of the water with a robed skeleton on its gangplank",
    "lying silent with grey corpses standing at every rail",
    "waiting with a lantern held up by a drowned corpse at its bow",
)
_S_FERRY_DORMANT = (
    "lying half-sunk with skeletons tangled in its rail",
    "rusting aground with a skeleton slumped at its wheel",
)
_S_FLIER_EV = (
    "swirling around a screaming man shielding his face",
    "diving in a black cloud at a fleeing woman",
    "smothering a flailing man from head to foot",
    "bursting out of an empty coat in front of a horrified man",
    "tangling in the hair of a shrieking woman",
    "engulfing a fleeing man mid-stride",
)
_S_FLIER_EV_GORE = (
    "settling thickly over a torn body",
    "lifting off a fallen body picked down to the bone",
)
_S_FLIER_EV_LIFE = (
    "streaming out of a hollow tree at a lone hiker",
)
_S_FLIER_EV_ROOM = (
    "pouring down a cold chimney into the room",
)
_S_CROW_EV = (
    "mobbing a terrified man and tearing at his coat",
    "pecking at the raised arms of a screaming man",
    "chasing a screaming woman with their beaks wide open",
)
_S_CROW_EV_WINDOW = (
    "bursting in through a shattered window over a cowering woman",
)
_S_CROW_EV_ROAD = (
    "battering the windscreen of a car as its driver shields his face",
)
_S_CROW_ACT = (
    "blackening the air above a lone traveller",
)
_S_FLIER_ACT = (
    "whirling around a lone traveller in a tightening storm",
    "settling in ragged clumps all over a frozen man",
    "spiralling wildly around a weeping woman",
    "crawling over one another across a still human shape",
    "trailing a limping man in a ragged cloud",
    "battering against a man's raised lantern",
    "gathering in a seething cloud behind a lone figure",
    "parting to let a terrified woman stumble through",
    "folding itself into the shape of a tall man",
)
_S_FLIER_IDLE = (
    "heaped in a twitching pile over a limp man",
    "hanging in a restless cloud around a kneeling woman",
    "heaped thickly over a slumped dead man",
)
#: Something each of these visibly runs from, for a locked "fleeing from".
_S_CRUCIFIX_RETREAT = ("cringing away from a priest who holds up a crucifix",)
_S_ELDRITCH_RETREAT = ("recoiling from a flaming torch thrust at it by a terrified man",)
_S_SWARM_RETREAT = ("scattering away from a man swinging a flaming torch",)
_S_ELDRITCH_RETREAT_DEEP = ("recoiling from a diver who shines a lamp at it",)
_S_CLOWN_RETREAT = ("scuttling backwards out of the beam of a man's flashlight",)
_S_HORSEMAN_RETREAT = ("wheeling its horse away from a priest who holds up a crucifix",)
_S_DOUBLE_RETREAT = ("recoiling from a flaming torch held up by their terrified double",)
# Content ideas round -- each act shows who it threatens, or it was cut in render.
_S_PLACE_HATCH = ("slamming its cellar hatch down on the wrists of a screaming man",)
_S_PLACE_RAILINGS = ("bending its rusted iron railings inward around a terrified man",)
_S_PLACE_SLUDGE = ("swallowing a screaming woman waist-deep in black sludge at its threshold",)
_S_SAILOR_EV_SHORE = (
    "rising out of the water in front of a terrified fisherman",
    "dragging a screaming fisherman down into the water by his collar",
    "climbing dripping out of the water toward a woman scrambling backwards",
)
_S_SAILOR_EV = (
    "holding its lantern up to the face of a frozen man", "clamping a wet grey hand over the mouth of a struggling man",
    "pouring seawater out of its open mouth over a kneeling man",
)
_S_SAILOR_ACT_SHORE = (
    "swinging its lantern slowly to draw a lost man into the water", "walking straight out of the water with its lantern raised",
    "leading a line of pale drowned men up out of the water", "standing over a drowned man lying face down in the water",
    "holding its lantern over a ring of floating drowned men",
)
_S_INK_EV = (
    "reaching out of a spreading black pool to seize a screaming man's ankle",
    "flooding over a screaming woman in a wave of black ink",
    "splashing apart and pouring itself back together in front of a terrified man",
    "pressing a dripping black hand over the face of a struggling woman",
    "rising out of its own black puddle behind a frozen man",
    "wrapping long dripping arms around a weeping woman",
)
_S_INK_EV_WALLS = ("reaching out of the wall toward a terrified woman", "pouring down the wall toward a sleeping man")
_S_INK_ACT = (
    "leaving a trail of black handprints toward a cowering man", "dripping onto the upturned face of a terrified man",
    "melting slowly into a wide black pool around a kneeling woman",
)
_S_STATIC_EV_ROOM = (
    "crawling out of the screen of an old television toward a terrified man",
    "reaching out of an old television screen to seize a man by the throat",
)
_S_STATIC_EV = (
    "jerking suddenly closer to a terrified man", "flickering into place behind a startled woman",
    "tearing sideways into ragged strips as a man screams at it", "snapping its head around toward a cowering man",
    "reaching one flickering hand into the chest of a screaming man",
)
_S_STATIC_ACT = (
    "stuttering forward in broken jerks toward a cowering woman", "repeating the same broken step before a weeping man",
)
_S_MASK_EV = (
    "lowering its porcelain face down to a screaming woman", "lifting a screaming man toward its smiling porcelain mask",
    "cracking its porcelain mask open on a wet black hollow", "pushing its porcelain face out of the dark at a terrified man",
    "wrapping a tentacle around a man who beats at its porcelain mask",
)
_S_MASK_ACT = (
    "tilting its mask slowly at a cowering man", "hanging its smiling mask over a kneeling crowd",
    "weeping black oil from the eyeholes of its mask onto a terrified woman",
)
_S_MIRROR_FACE_EV = (
    "reflecting a screaming man in every one of its faces", "swallowing the arm of a screaming man through one mirrored face",
    "drawing a terrified man up into the air toward its open face", "unfolding itself around a screaming woman",
    "pulling a screaming woman into her own reflection", "freezing a man mid-scream inside one of its faces",
    "splitting a terrified man into a dozen broken reflections",
    "folding shut on a man pressing both palms to the glass from inside",
    "bursting into a storm of hanging mirror splinters around a cowering man",
    "pushing a pale grinning double of a woman out through its glass",
    "showing a terrified woman her own reflection screaming silently",
)
_S_MIRROR_FACE_EV_GORE = ("cutting through a man's outstretched arm as it folds shut",)
_S_MIRROR_FACE_ACT = (
    "hanging above a ring of kneeling cultists", "turning slowly in the air before a hypnotised man",
    "folding through itself as a terrified man shields his eyes",
    "showing a cowering man a horned figure standing behind him",
    "reflecting a burning version of the place around it", "bending the air around a woman reaching toward it",
    "lining its faces with the pale trapped faces of the dead", "reflecting a crowd of pale faces behind a lone woman",
)
_S_MIRROR_FACE_IDLE = ("hanging motionless above a crowd of sleepwalkers", "reflecting a field of black stars")
_S_DOLLHAND_EV = (
    "closing dozens of little fingers around the throat of a screaming man",
    "clamping over the mouth and eyes of a sleeping woman", "climbing up the nightgown of a screaming woman",
    "pulling a screaming man down by his hair", "dragging a terrified woman across the floor by her ankles",
)
_S_DOLLHAND_ACT = (
    "tapping its fingers in unison around a frozen man", "combing the hair of a sleeping woman",
    "pulling the blanket slowly off a sleeping man", "holding down the wrists of a struggling man",
)
_BUCKETS = (
    (_S_PLACE_HATCH, "event", "c", _WALLS, _STILL, ""),
    (_S_PLACE_RAILINGS, "event", "n", _WALLS, _STILL, ""),
    (_S_PLACE_SLUDGE, "event", "n", _WALLS, _STILL, ""),
    (_S_SAILOR_EV_SHORE, "event", "n", _SHORE, _A, ""),
    (_S_SAILOR_EV, "event", "n", _A, _A, ""),
    (_S_SAILOR_ACT_SHORE, "activity", "n", _SHORE, _A, ""),
    (_S_INK_EV, "event", "n", _A, _A, ""),
    (_S_INK_EV_WALLS, "event", "n", frozenset({"room", "structure"}), _A, ""),
    (_S_INK_ACT, "activity", "n", _A, _A, ""),
    (_S_STATIC_EV_ROOM, "event", "n", frozenset({"room", "structure"}), _A, ""),
    (_S_STATIC_EV, "event", "n", _A, _A, ""),
    (_S_STATIC_ACT, "activity", "n", _A, _A, ""),
    (_S_MASK_EV, "event", "n", _A, _A, ""),
    (_S_MASK_ACT, "activity", "n", _A, _A, ""),
    (_S_MIRROR_FACE_EV, "event", "n", _A, _A, ""),
    (_S_MIRROR_FACE_EV_GORE, "event", "c", _A, _A, ""),
    (_S_MIRROR_FACE_ACT, "activity", "n", _A, _A, ""),
    (_S_MIRROR_FACE_IDLE, "idle", "n", _A, _A, ""),
    (_S_DOLLHAND_EV, "event", "n", _A, _A, ""),
    (_S_DOLLHAND_ACT, "activity", "n", _A, _A, ""),
    (_S_CRUCIFIX_RETREAT, "event", "n", frozenset({"air", "floor"}), _A, ""),
    (_S_ELDRITCH_RETREAT, "event", "n", frozenset({"air", "floor"}), _A, ""),
    (_S_SWARM_RETREAT, "event", "n", frozenset({"air", "floor"}), _A, ""),
    (_S_ELDRITCH_RETREAT_DEEP, "event", "n", frozenset({"submerged"}), _A, ""),
    (_S_CLOWN_RETREAT, "event", "n", frozenset({"air", "floor"}), _A, ""),
    (_S_HORSEMAN_RETREAT, "event", "n", frozenset({"air", "floor"}), _A, ""),
    (_S_DOUBLE_RETREAT, "event", "n", frozenset({"air", "floor"}), _A, ""),
    (_S_DEAD_EV, "event", "n", _A, _A, ""),
    (_S_DEAD_EV_WALK, "event", "n", _A, _WALK, ""),
    (_S_DEAD_EV_GORE, "event", "c", _A, _A, ""),
    (_S_DEAD_ACT, "activity", "n", _A, _A, ""),
    (_S_DEAD_ACT_GORE, "activity", "c", _A, _A, ""),
    (_S_DEAD_IDLE, "idle", "n", _A, _A, ""),
    (_S_DEAD_ACT_WALLS, "activity", "n", _WALLS, _A, ""),
    (_S_DEAD_EV_GROUND, "event", "n", _GROUND | _LIFE, _WALK, ""),
    (_S_DEAD_EV_GRAVE, "event", "n", _GRAVE, _A, ""),
    (_S_DEAD_ACT_WATER, "activity", "n", _SHORE, _WALK, ""),
    (_S_DEAD_DORMANT_GROUND, "idle", "n", _GROUND, _STILL, "d"),
    (_S_DEAD_DORMANT, "idle", "n", _A, _STILL, "d"),
    (_S_DEAD_DORMANT_WALLS, "idle", "n", _WALLS, _STILL, "d"),
    (_S_VAMPIRE_ACT, "activity", "n", _WALLS, _A, ""),
    (_S_VAMPIRE_ACT_ANY, "activity", "n", _A, _A, ""),
    (_S_VAMPIRE_EV_GORE, "event", "c", _A, _A, ""),
    (_S_VAMPIRE_EV, "event", "n", _WALLS, _A, ""),
    (_S_VAMPIRE_EV_ANY, "event", "n", _A, _A, ""),
    (_S_VAMPIRE_IDLE, "idle", "n", _A, _A, ""),
    (_S_BONES_EV, "event", "n", _A, _A, ""),
    (_S_DROWNED_DEEP, "activity", "n", _DEEP, frozenset({"swims"}), ""),
    (_S_SPIRIT_EV, "event", "n", _A, _A, ""),
    (_S_SPIRIT_ACT, "activity", "n", _A, _A, ""),
    (_S_SPIRIT_HOVER, "activity", "n", _A, _FLOAT, ""),
    (_S_SPIRIT_IDLE, "idle", "n", _A, _A, ""),
    (_S_SPIRIT_WALLS, "activity", "n", _WALLS, _A, ""),
    (_S_SPIRIT_EV_WALLS, "event", "n", frozenset({"room", "structure"}), _A, ""),
    (_S_SPIRIT_ACT_WATER, "activity", "n", _SHORE, _FLOAT, ""),
    (_S_SPIRIT_ACT_GRAVE, "activity", "n", _GRAVE, _A, ""),
    (_S_SPIRIT_ACT_DEEP, "activity", "n", _DEEP, _A, ""),
    (_S_POLTERGEIST_EV, "event", "n", _WALLS, _A, ""),
    (_S_CRYPTID_EV, "event", "n", _A, _A, ""),
    (_S_CRYPTID_EV_WAR, "event", "c", _A, _WALK, ""),
    (_S_CRYPTID_ACT, "activity", "n", _A, _A, ""),
    (_S_CRYPTID_IDLE, "idle", "n", _A, _A, ""),
    (_S_CRYPTID_LIFE, "activity", "n", _GROUND | _LIFE, _A, ""),
    (_S_BEAST_EV, "event", "n", _A, _A, ""),
    (_S_BEAST_EV_GORE, "event", "c", _A, _A, ""),
    (_S_BEAST_ACT, "activity", "n", _A, _A, ""),
    (_S_CRAWLER_ACT, "activity", "n", _WALLS, _CLIMB, ""),
    (_S_CRAWLER_EV, "event", "n", _WALLS, _CLIMB, ""),
    (_S_EFFIGY_ACT, "activity", "n", _GROUND, _A, ""),
    # "among the stalks" drew corn growing in a cave of bones.
    (_S_EFFIGY_EV, "event", "n", _GROUND | frozenset({"life"}), _A, ""),
    (_S_WATCHER_ACT_SKY, "activity", "n", _SKY, _A, ""),
    (_S_ELDRITCH_EV, "event", "n", _A, _A, ""),
    (_S_ELDRITCH_EV_GORE, "event", "c", _A, _A, ""),
    (_S_ELDRITCH_ACT, "activity", "n", _A, _A, ""),
    (_S_ELDRITCH_IDLE, "idle", "n", _A, _A, ""),
    (_S_ELDRITCH_GROUND, "event", "n", _GROUND, _A, ""),
    (_S_ELDRITCH_DEEP, "event", "n", _DEEP, _A, ""),
    (_S_ELDRITCH_DORMANT, "idle", "n", _COLD, _STILL, "d"),
    (_S_ELDRITCH_SLEEP, "idle", "n", _A, _A, "d"),
    (_S_MORTAL_EV, "event", "n", _A, _A, ""),
    (_S_MORTAL_EV_GORE, "event", "c", _A, _A, ""),
    (_S_MORTAL_ACT, "activity", "n", _A, _A, ""),
    (_S_MORTAL_IDLE, "idle", "n", _A, _A, ""),
    (_S_MORTAL_WALLS, "event", "n", _WALLS, _A, ""),
    (_S_MORTAL_GROUND, "activity", "n", _GROUND, _A, ""),
    (_S_CULT_ACT, "activity", "n", _A, _A, ""),
    (_S_CULT_WALLS, "activity", "n", _WALLS, _A, ""),
    (_S_OCCULT_ACT, "activity", "n", _A, _A, ""),
    (_S_SURVIVOR_EV, "event", "n", _A, _WALK, ""),
    (_S_SURVIVOR_EV_GEAR, "event", "n", _A, _WALK, ""),
    (_S_PRIEST_EV, "event", "n", _A, _WALK, ""),
    (_S_PRIEST_ACT, "activity", "n", _A, _A, ""),
    (_S_PRIEST_GRAVE, "activity", "n", _GRAVE, _A, ""),
    (_S_PRIEST_WALLS, "activity", "n", _WALLS, _A, ""),
    (_S_SURVIVOR_ACT, "activity", "n", _A, _A, ""),
    (_S_SURVIVOR_IDLE, "idle", "n", _A, _A, ""),
    (_S_SURVIVOR_PEACE, "activity", "p", _A, _A, ""),
    (_S_SURVIVOR_WALLS, "activity", "n", _WALLS, _A, ""),
    (_S_OBJECT_EV, "event", "n", _A, _A, ""),
    (_S_OBJECT_ACT_AIR, "activity", "n", frozenset({"air"}), _A, ""),
    (_S_OBJECT_WITNESS, "event", "n", frozenset({"air", "floor"}), _A, ""),
    (_S_OBJECT_ROOM, "event", "n", frozenset({"room", "structure"}), _A, ""),
    (_S_OBJECT_WALLS_EV, "event", "n", _WALLS | frozenset({"air"}), _A, ""),
    (_S_OBJECT_IDLE, "idle", "n", _WALLS, _A, ""),
    (_S_OBJECT_DORMANT, "idle", "n", frozenset({"room", "structure"}), _A, "d"),
    (_S_OBJECT_DORMANT_ANY, "idle", "n", _A, _A, "d"),
    (_S_OBJECT_DORMANT_FLOOR, "idle", "n", frozenset({"air", "floor"}), _A, "d"),
    (_S_KEEPSAKE_DORMANT, "idle", "n", _WALLS, _A, "d"),
    (_S_KEEPSAKE_WITNESS, "event", "n", frozenset({"air", "floor"}), _A, ""),
    (_S_DOLL_TOUCH, "event", "n", frozenset({"air", "floor"}), _A, ""),
    (_S_DOLL_WALLS, "event", "n", frozenset({"room", "structure"}), _A, ""),
    (_S_DOLL_GORE, "event", "c", frozenset({"air", "floor"}), _A, ""),
    (_S_DOLL_EV, "event", "n", frozenset({"air", "floor"}), _A, ""),
    (_S_DOLL_ROOM, "event", "n", frozenset({"room", "structure"}), _A, ""),
    (_S_DUMMY_EV, "event", "n", frozenset({"air", "floor"}), _A, ""),
    (_S_OBJECT_EV2, "event", "n", frozenset({"floor", "air"}), _A, ""),
    (_S_INSTITUTION_EV, "event", "n", _A, _A, ""),
    (_S_INSTITUTION_GROUND, "event", "n", _GROUND, _A, ""),
    (_S_PLACE_EV2, "event", "n", _A, _A, ""),
    (_S_PLACE_DORMANT_SKY, "idle", "n", _GROUND | _SKY, _A, "d"),
    (_S_SURVIVOR_SWARM, "event", "n", _A, _A, ""),
    (_S_AFFLICTED_EV, "event", "n", _A, _A, ""),
    (_S_AFFLICTED_EV_GORE, "event", "c", _A, _A, ""),
    (_S_AFFLICTED_ACT, "activity", "n", _A, _A, ""),
    (_S_AFFLICTED_ACT_GORE, "activity", "c", _A, _A, ""),
    (_S_AFFLICTED_IDLE, "idle", "n", _A, _A, ""),
    (_S_AFFLICTED_WALLS, "idle", "n", _WALLS, _A, ""),
    (_S_SWARM_EV, "event", "n", _A, _A, ""),
    (_S_SWARM_EV_GORE, "event", "c", _A, _A, ""),
    (_S_SWARM_EV_AIR, "event", "n", frozenset({"air"}), _A, ""),
    (_S_SWARM_ACT, "activity", "n", _A, _A, ""),
    (_S_SWARM_ACT_AIR, "activity", "n", frozenset({"air", "room"}), _A, ""),
    (_S_SWARM_IDLE, "idle", "n", _A, _A, ""),
    (_S_SWARM_EV_WALLS, "event", "n", _WALLS, _A, ""),
    (_S_SWARM_ACT_WALLS, "activity", "n", _WALLS, _A, ""),
    (_S_SWARM_CLIMB, "activity", "n", _WALLS, _CLIMB, ""),
    (_S_SWARM_EV_GROUND, "event", "n", _GROUND, _A, ""),
    (_S_SWARM_LIFE, "activity", "n", _GROUND | _LIFE, _A, ""),
    (_S_SWARM_GRAVE, "event", "n", _GRAVE, _A, ""),
    (_S_SWARM_SHORE, "event", "n", _SHORE, _A, ""),
    (_S_PLACE_EV, "event", "n", _A, _A, ""),
    (_S_PLACE_ACT, "activity", "n", _A, _A, ""),
    (_S_PLACE_IDLE, "idle", "n", _GROUND, _A, ""),
    (_S_PLACE_DORMANT, "idle", "n", _GROUND, _A, "d"),
    (_S_RIDE_ACT, "activity", "n", _GROUND, _A, ""),
    (_S_LIGHTHOUSE_ACT, "activity", "n", _SHORE, _A, ""),
    (_S_DEAD_EV_WRECK, "event", "n", frozenset({"wreck"}), _A, ""),
    (_S_SPIRIT_EV_WRECK, "event", "n", frozenset({"wreck"}), _A, ""),
    (_S_ELDRITCH_EV_WRECK, "event", "n", frozenset({"wreck"}), _A, ""),
    (_S_BEAST_EV_WRECK, "event", "n", frozenset({"wreck"}), _WALK, ""),
    (_S_SWARM_EV_WRECK, "event", "n", frozenset({"wreck"}), _A, ""),
    (_OWN_AMALGAM_0, "event", "c", _A, _A, ""),
    (_OWN_AMALGAM_1, "event", "n", _A, _A, ""),
    (_OWN_AMALGAM_2, "activity", "n", _A, _A, ""),
    (_OWN_MANY_EYED_HORROR_0, "idle", "n", _A, _A, ""),
    (_OWN_MANY_EYED_HORROR_1, "event", "n", _A, _A, ""),
    (_OWN_MANY_EYED_HORROR_2, "activity", "n", _A, _A, ""),
    (_OWN_TENTACLED_HORROR_0, "event", "c", _A, _A, ""),
    (_OWN_TENTACLED_HORROR_1, "activity", "n", _A, _A, ""),
    (_OWN_TENTACLED_HORROR_2, "event", "n", _A, _A, ""),
    (_OWN_TENTACLED_HORROR_3, "idle", "n", _A, _A, ""),
    (_OWN_APPARITION_0, "idle", "n", _A, _A, ""),
    (_OWN_APPARITION_1, "activity", "n", _A, _A, ""),
    (_OWN_APPARITION_2, "event", "n", _A, _A, ""),
    (_OWN_WRATHFUL_SPIRIT_0, "event", "n", _A, _A, ""),
    (_OWN_WRATHFUL_SPIRIT_1, "event", "n", _WALLS, _A, ""),
    (_OWN_ROTTING_DEAD_0, "activity", "n", _A, _WALK, ""),
    (_OWN_ROTTING_DEAD_1, "activity", "c", _A, _A, ""),
    (_OWN_ROTTING_DEAD_2, "event", "n", _A, _A, ""),
    (_OWN_ROTTING_DEAD_3, "activity", "n", _A, _A, ""),
    (_OWN_ROTTING_DEAD_4, "idle", "n", _A, _A, ""),
    (_OWN_SKELETAL_DEAD_0, "activity", "n", _A, _WALK, ""),
    (_OWN_SKELETAL_DEAD_1, "idle", "n", _A, _A, ""),
    (_OWN_SKELETAL_DEAD_2, "event", "n", _A, _A, ""),
    (_OWN_DROWNED_DEAD_0, "event", "n", _A, _A, ""),
    (_OWN_DROWNED_DEAD_1, "activity", "n", _A, _WALK, ""),
    (_OWN_DROWNED_DEAD_2, "idle", "n", _A, _A, ""),
    (_OWN_DROWNED_DEAD_3, "event", "c", _SHORE, _A, ""),
    (_S_CLOWN_EV, "event", "n", _A, _A, ""),
    (_S_CLOWN_EV_WALLS, "event", "n", _WALLS, _A, ""),
    (_S_CLOWN_EV_GORE, "event", "c", _A, _A, ""),
    (_S_CLOWN_ACT, "activity", "n", _A, _A, ""),
    (_S_CLOWN_ACT_ONE + _S_CLOWN_ACT_FREE, "activity", "n", _A, _A, ""),
    (_S_CLOWN_ACT_GORE, "activity", "c", _A, _A, ""),
    (_S_CLOWN_IDLE, "idle", "n", _A, _A, ""),
    (_OWN_STALKER_0, "activity", "n", _A, _WALK, ""),
    (_OWN_STALKER_1, "activity", "c", _A, _A, ""),
    (_OWN_STALKER_2, "idle", "n", _A, _A, ""),
    (_OWN_STALKER_3, "idle", "c", _A, _A, ""),
    (_OWN_STALKER_4, "event", "c", _A, _WALK, ""),
    (_OWN_CULT_0, "activity", "n", _A, _A, ""),
    (_OWN_CULT_1, "event", "c", _A, _A, ""),
    (_OWN_OCCULTIST_0, "activity", "n", _A, _A, ""),
    (_OWN_OCCULTIST_1, "idle", "n", _A, _A, ""),
    (_OWN_CRAWLER_0, "event", "n", _A, _WALK, ""),
    (_OWN_CRAWLER_1, "idle", "n", _A, _A, ""),
    (_OWN_CRAWLER_2, "activity", "n", _A, _A, ""),
    (_OWN_EFFIGY_0, "event", "n", _A, _A, ""),
    (_OWN_EFFIGY_1, "idle", "n", _A, _A, ""),
    (_OWN_WATCHER_0, "idle", "n", _A, _A, ""),
    (_OWN_WATCHER_1, "activity", "n", _LIFE, _WALK, ""),
    (_OWN_WATCHER_2, "activity", "n", _A, _A, ""),
    (_OWN_WATCHER_3, "event", "n", _A, _A, ""),
    (_OWN_DWELLING_0, "event", "n", _A, _A, ""),
    (_OWN_DWELLING_1, "activity", "n", _A, _A, ""),
    (_OWN_DWELLING_2, "idle", "n", _A, _A, ""),
    (_OWN_SACRED_RUIN_0, "event", "n", _A, _A, ""),
    (_OWN_SACRED_ANGEL, "event", "n", _A, _A, ""),
    (_OWN_SACRED_RUIN_1, "activity", "n", _A, _A, ""),
    (_OWN_SACRED_RUIN_2, "idle", "n", _A, _A, ""),
    (_OWN_SACRED_RUIN_3, "idle", "n", _GROUND, _A, "d"),
    (_OWN_RIDE_EV, "event", "n", frozenset({"air", "floor"}), _A, ""),
    (_OWN_RIDE_ACT, "activity", "n", frozenset({"air", "floor"}), _A, ""),
    (_OWN_MAUSOLEUM_EV, "event", "n", _GRAVE | {"air", "floor"}, _A, ""),
    (_OWN_MAUSOLEUM_EV_GORE, "event", "c", _GRAVE | _GROUND | {"air", "floor"}, _A, ""),
    (_OWN_MAUSOLEUM_ACT, "activity", "n", _GRAVE | {"air", "floor"}, _A, ""),
    (_OWN_LANDMARK_0, "event", "n", _A, _A, ""),
    (_OWN_LANDMARK_1, "idle", "n", _SKY, _A, "d"),
    (_OWN_LANDMARK_2, "activity", "n", _A, _A, ""),
    (_OWN_INSTITUTION_0, "event", "n", _A, _A, ""),
    (_OWN_INSTITUTION_1, "activity", "n", _A, _A, ""),
    (_OWN_ATTRACTION_0, "activity", "n", _A, _A, ""),
    (_OWN_ATTRACTION_1, "event", "n", _A, _A, ""),
    (_S_HORSEMAN_EV, "event", "n", _A, _A, ""),
    (_S_HORSEMAN_EV_GORE, "event", "c", _A, _A, ""),
    (_S_HORSEMAN_ACT, "activity", "n", _A, _A, ""),
    (_S_HORSEMAN_IDLE, "idle", "n", _A, _A, ""),
    (_S_HORSEMAN_GRAVE, "event", "n", _GRAVE, _A, ""),
    (_S_BRIDE_ACT, "activity", "n", _A, _A, ""),
    (_S_BRIDE_EV, "event", "n", _A, _A, ""),
    (_S_FUNGUS_EV, "event", "n", _A, _A, ""),
    (_S_FUNGUS_ACT, "activity", "n", _A, _A, ""),
    (_S_FUNGUS_IDLE, "idle", "n", _A, _A, ""),
    (_S_INFERNAL_EV, "event", "n", frozenset({"air", "floor"}), _A, ""),
    (_S_INFERNAL_WALLS, "event", "n", frozenset({"room", "structure"}), _A, ""),
    (_S_INFERNAL_ACT, "activity", "n", _A, _A, ""),
    (_S_INFERNAL_WATCH, "idle", "n", frozenset({"air", "floor"}), _A, ""),
    (_S_DEMON_EV, "event", "n", frozenset({"air", "floor"}), _A, ""),
    (_S_DEMON_ACT, "activity", "n", _A, _A, ""),
    (_S_IMP_EV, "event", "n", frozenset({"air"}), _A, ""),
    (_S_INFERNAL_IDLE, "idle", "n", frozenset({"room", "structure"}), _A, ""),
    (_S_IMP_ACT, "activity", "n", frozenset({"air", "floor"}), _A, ""),
    (_S_GARGOYLE_EV, "event", "n", _A, _A, ""),
    (_S_GARGOYLE_ACT, "activity", "n", _A, _A, ""),
    (_S_GARGOYLE_IDLE, "idle", "n", _A, _A, ""),
    (_S_GARGOYLE_SKY, "event", "n", _SKY, frozenset({"flies"}), ""),
    (_S_GARGOYLE_DORMANT, "idle", "n", _A, _A, "d"),
    (_S_DOUBLE_EV, "event", "n", _A, _A, ""),
    (_S_DOUBLE_ACT, "activity", "n", _A, _A, ""),
    (_S_DOUBLE_IDLE, "idle", "n", _A, _A, ""),
    (_S_DOUBLE_MIRROR, "event", "n", frozenset({"room", "structure"}), _A, ""),
    (_S_VINE_EV, "event", "n", _A, _A, ""),
    (_S_VINE_EV_TREE, "event", "n", _GROUND | _LIFE, _A, ""),
    (_S_VINE_EV_GORE, "event", "c", _A, _A, ""),
    (_S_VINE_ACT, "activity", "n", _A, _A, ""),
    (_S_VINE_IDLE, "idle", "n", _A, _A, ""),
    (_S_VINE_DORMANT, "idle", "n", _A, _A, "d"),
    (_S_PUPPET_EV, "event", "n", _A, _A, ""),
    (_S_PUPPET_ACT, "activity", "n", _A, _A, ""),
    (_S_PUPPET_IDLE, "idle", "n", _A, _A, ""),
    (_S_PHANTOM_EV, "event", "n", _A, _A, ""),
    (_S_PHANTOM_ACT, "activity", "n", _A, _A, ""),
    (_S_PHANTOM_IDLE, "idle", "n", _A, _A, ""),
    (_S_PHANTOM_DORMANT, "idle", "n", _A, _A, "d"),
    (_S_HEARSE_EV, "event", "n", frozenset({"ground"}), _A, ""),
    (_S_HEARSE_ACT, "activity", "n", _A, _A, ""),
    (_S_TRAIN_EV, "event", "n", frozenset({"ground"}), _A, ""),
    (_S_TRAIN_ACT, "activity", "n", _A, _A, ""),
    (_S_FERRY_EV, "event", "n", _SHORE, _A, ""),
    (_S_FERRY_ACT, "activity", "n", _SHORE, _A, ""),
    (_S_FERRY_IDLE, "idle", "n", _SHORE, _A, ""),
    (_S_FERRY_DORMANT, "idle", "n", _SHORE, _A, "d"),
    (_S_FLIER_EV, "event", "n", _A, _A, ""),
    (_S_FLIER_EV_GORE, "event", "c", _A, _A, ""),
    (_S_FLIER_EV_LIFE, "event", "n", _GROUND | _LIFE, _A, ""),
    (_S_FLIER_EV_ROOM, "event", "n", frozenset({"room", "structure"}), _A, ""),
    (_S_FLIER_ACT, "activity", "n", _A, _A, ""),
    (_S_FLIER_IDLE, "idle", "n", _A, _A, ""),
    (_S_CROW_EV, "event", "n", _A, _A, ""),
    (_S_CROW_EV_WINDOW, "event", "n", frozenset({"room", "structure"}), _A, ""),
    (_S_CROW_EV_ROAD, "event", "n", frozenset({"road"}), _A, ""),
    (_S_CROW_ACT, "activity", "n", _A, _A, ""),
)

_S_DEAD_CORE = (
    _S_DEAD_EV + _S_DEAD_EV_WALK + _S_DEAD_EV_GORE + _S_DEAD_ACT + _S_DEAD_ACT_GORE + _S_DEAD_IDLE
    + _S_DEAD_ACT_WALLS + _S_DEAD_EV_GROUND + _S_DEAD_EV_GRAVE + _S_DEAD_ACT_WATER
    + _S_DEAD_DORMANT_GROUND + _S_DEAD_DORMANT + _S_DEAD_DORMANT_WALLS + _S_DEAD_EV_WRECK
)
_S_SPIRIT_CORE = (
    _S_SPIRIT_EV + _S_SPIRIT_ACT + _S_SPIRIT_HOVER + _S_SPIRIT_IDLE + _S_SPIRIT_WALLS + _S_SPIRIT_EV_WALLS
    + _S_SPIRIT_ACT_WATER + _S_SPIRIT_ACT_GRAVE + _S_SPIRIT_ACT_DEEP + _S_SPIRIT_EV_WRECK
)
_S_CRYPTID_CORE = _S_CRUCIFIX_RETREAT + (
    _S_CRYPTID_EV + _S_CRYPTID_EV_WAR + _S_CRYPTID_ACT + _S_CRYPTID_IDLE + _S_CRYPTID_LIFE
)
_S_ELDRITCH_CORE = _S_ELDRITCH_RETREAT + _S_ELDRITCH_RETREAT_DEEP + (
    _S_ELDRITCH_EV + _S_ELDRITCH_EV_GORE + _S_ELDRITCH_ACT + _S_ELDRITCH_IDLE + _S_ELDRITCH_GROUND
    + _S_ELDRITCH_DEEP + _S_ELDRITCH_DORMANT + _S_ELDRITCH_SLEEP + _S_ELDRITCH_EV_WRECK
)
_S_MORTAL_CORE = (
    _S_MORTAL_EV + _S_MORTAL_EV_GORE + _S_MORTAL_ACT + _S_MORTAL_IDLE + _S_MORTAL_WALLS
    + _S_MORTAL_GROUND
)
_S_OBJECT_CORE = (
    _S_OBJECT_EV + _S_OBJECT_ACT_AIR + _S_OBJECT_WITNESS + _S_OBJECT_ROOM
    + _S_OBJECT_WALLS_EV + _S_OBJECT_IDLE + _S_OBJECT_DORMANT + _S_OBJECT_DORMANT_ANY
    + _S_OBJECT_DORMANT_FLOOR
    + _S_OBJECT_EV2
)
_S_PLACE_CORE = (
    _S_PLACE_EV + _S_PLACE_ACT + _S_PLACE_IDLE + _S_PLACE_DORMANT + _S_PLACE_EV2 + _S_PLACE_DORMANT_SKY
)
_S_SWARM_CORE = _S_SWARM_RETREAT + (
    _S_SWARM_EV + _S_SWARM_EV_GORE + _S_SWARM_EV_AIR + _S_SWARM_ACT + _S_SWARM_ACT_AIR + _S_SWARM_IDLE
    + _S_SWARM_EV_WALLS + _S_SWARM_ACT_WALLS + _S_SWARM_CLIMB + _S_SWARM_EV_GROUND + _S_SWARM_LIFE
    + _S_SWARM_GRAVE + _S_SWARM_SHORE + _S_SWARM_EV_WRECK
)

SITUATION_POOLS: dict[str, tuple[str, ...]] = {
    #: The cross-genre fall-through: true of almost anything, so a foreign entity acts.
    POOL_DEFAULT_KEY: (
        "standing motionless with its back turned", "staring at nothing",
        "freezing as it catches a scent", "circling slowly at a distance",
        "tilting its head as it watches", "creeping closer one step at a time",
    ),
    "undead": _S_DEAD_CORE,
    "bloodsucker": (
        _S_VAMPIRE_ACT + _S_VAMPIRE_ACT_ANY + _S_VAMPIRE_IDLE + _S_VAMPIRE_EV_GORE + _S_VAMPIRE_EV
        + _S_VAMPIRE_EV_ANY + _S_DEAD_IDLE + _S_DEAD_EV_GRAVE + _S_DEAD_DORMANT
        + _S_DEAD_DORMANT_WALLS
    ),
    "skeletal dead": _S_DEAD_CORE + _S_BONES_EV + _OWN_SKELETAL_DEAD_0 + _OWN_SKELETAL_DEAD_1 + _OWN_SKELETAL_DEAD_2,
    "drowned dead": _S_DEAD_CORE + _S_DROWNED_DEEP + _OWN_DROWNED_DEAD_0 + _OWN_DROWNED_DEAD_1 + _OWN_DROWNED_DEAD_2 + _OWN_DROWNED_DEAD_3,
    "spirit": _S_SPIRIT_CORE,
    "poltergeist": _S_SPIRIT_CORE + _S_POLTERGEIST_EV + _OWN_WRATHFUL_SPIRIT_0 + _OWN_WRATHFUL_SPIRIT_1,
    "cryptid": _S_CRYPTID_CORE + _S_BEAST_EV + _S_BEAST_EV_GORE + _S_BEAST_ACT + _S_BEAST_EV_WRECK,
    "watcher": _S_CRYPTID_CORE + _OWN_WATCHER_0 + _OWN_WATCHER_1 + _OWN_WATCHER_2 + _OWN_WATCHER_3,
    "moth-winged watcher": _S_CRYPTID_CORE + _S_WATCHER_ACT_SKY + _OWN_WATCHER_0 + _OWN_WATCHER_1 + _OWN_WATCHER_2 + _OWN_WATCHER_3,
    "crawler": _S_CRYPTID_CORE + _S_CRAWLER_ACT + _S_CRAWLER_EV + _OWN_CRAWLER_0 + _OWN_CRAWLER_1 + _OWN_CRAWLER_2,
    "effigy": _S_CRYPTID_CORE + _S_EFFIGY_ACT + _S_EFFIGY_EV + _OWN_EFFIGY_0 + _OWN_EFFIGY_1,
    "eldritch horror": _S_ELDRITCH_CORE,
    "mortal": _S_MORTAL_CORE,
    "cult": _S_MORTAL_CORE + _S_PRIEST_GRAVE + _S_CULT_ACT + _S_CULT_WALLS + _OWN_CULT_0 + _OWN_CULT_1,
    "occultist": _S_MORTAL_CORE + _S_OCCULT_ACT + _OWN_OCCULTIST_0 + _OWN_OCCULTIST_1,
    "survivor": (
        _S_SURVIVOR_EV + _S_SURVIVOR_EV_GEAR + _S_SURVIVOR_ACT + _S_SURVIVOR_IDLE + _S_SURVIVOR_PEACE
        + _S_SURVIVOR_WALLS + _S_SURVIVOR_SWARM
    ),
    "village priest": (
        _S_SURVIVOR_EV + _S_PRIEST_EV + _S_PRIEST_ACT + _S_PRIEST_GRAVE + _S_PRIEST_WALLS
        + _S_SURVIVOR_IDLE + _S_SURVIVOR_PEACE + _S_SURVIVOR_WALLS + _S_SURVIVOR_SWARM
    ),
    "afflicted": (
        _S_AFFLICTED_EV + _S_AFFLICTED_EV_GORE + _S_AFFLICTED_ACT + _S_AFFLICTED_ACT_GORE
        + _S_AFFLICTED_IDLE + _S_AFFLICTED_WALLS
    ),
    "swarm": _S_SWARM_CORE,
    "cursed object": _S_OBJECT_CORE,
    "porcelain doll": (
        _S_OBJECT_CORE + _S_KEEPSAKE_DORMANT + _S_KEEPSAKE_WITNESS + _S_DOLL_TOUCH + _S_DOLL_WALLS + _S_DOLL_GORE
        + _S_DOLL_EV + _S_DOLL_ROOM
    ),
    "ventriloquist dummy": (
        _S_OBJECT_CORE + _S_KEEPSAKE_DORMANT + _S_KEEPSAKE_WITNESS + _S_DOLL_TOUCH + _S_DOLL_WALLS + _S_DOLL_GORE
        + _S_DUMMY_EV
    ),
    "mass of crawling porcelain hands": (
        _S_SWARM_RETREAT + _S_SWARM_EV + _S_SWARM_ACT_ANY + _S_SWARM_IDLE + _S_SWARM_EV_WALLS + _S_SWARM_ACT_WALLS
        + _S_SWARM_CLIMB + _S_DOLLHAND_EV + _S_DOLLHAND_ACT
    ),
    "haunted place": _S_PLACE_CORE,
    "attraction": _S_PLACE_CORE + _OWN_ATTRACTION_0 + _OWN_ATTRACTION_1,
    "rusted carnival ride": (
        _S_PLACE_CORE + _S_RIDE_ACT + _OWN_ATTRACTION_0 + _OWN_ATTRACTION_1 + _OWN_RIDE_EV + _OWN_RIDE_ACT
    ),
    # The bell, the altar steps and the choir loft are a church's.
    "family mausoleum": (
        _OWN_SACRED_RUIN_2 + _OWN_MAUSOLEUM_EV + _OWN_MAUSOLEUM_EV_GORE + _OWN_MAUSOLEUM_ACT
        # A house's acts (its frame, lawn, drive, gutters) are left out: a tomb has none of them.
        + ("hung with dozens of crude stick effigies", "drawing a black flock of circling crows overhead",
           "showing a pale figure standing motionless at its threshold", "drawing a crooked line of crows to its roof")
    ),
    "lonely lighthouse": _S_PLACE_CORE + _S_LIGHTHOUSE_ACT + _OWN_LANDMARK_0 + _OWN_LANDMARK_1 + _OWN_LANDMARK_2,
    "institution": (
        _S_PLACE_CORE + _S_INSTITUTION_EV + _S_INSTITUTION_GROUND + _OWN_INSTITUTION_0 + _OWN_INSTITUTION_1
        + _S_PLACE_RAILINGS + _S_PLACE_SLUDGE
    ),
    "amalgam": _S_ELDRITCH_CORE + _OWN_AMALGAM_0 + _OWN_AMALGAM_1 + _OWN_AMALGAM_2,
    "many-eyed horror": _S_ELDRITCH_CORE + _OWN_MANY_EYED_HORROR_0 + _OWN_MANY_EYED_HORROR_1 + _OWN_MANY_EYED_HORROR_2,
    "tentacled horror": _S_ELDRITCH_CORE + _OWN_TENTACLED_HORROR_0 + _OWN_TENTACLED_HORROR_1 + _OWN_TENTACLED_HORROR_2 + _OWN_TENTACLED_HORROR_3,
    "apparition": _S_SPIRIT_CORE + _OWN_APPARITION_0 + _OWN_APPARITION_1 + _OWN_APPARITION_2,
    "wrathful spirit": _S_SPIRIT_CORE + _OWN_WRATHFUL_SPIRIT_0 + _OWN_WRATHFUL_SPIRIT_1,
    "rotting dead": _S_DEAD_CORE + _OWN_ROTTING_DEAD_0 + _OWN_ROTTING_DEAD_1 + _OWN_ROTTING_DEAD_2 + _OWN_ROTTING_DEAD_3 + _OWN_ROTTING_DEAD_4,
    "sinister clown": (
        _S_CLOWN_RETREAT + _S_CLOWN_EV + _S_CLOWN_EV_WALLS + _S_CLOWN_EV_GORE + _S_CLOWN_ACT + _S_CLOWN_ACT_ONE
        + _S_CLOWN_ACT_FREE + _S_CLOWN_ACT_GORE + _S_CLOWN_IDLE + _S_MORTAL_IDLE + _OWN_STALKER_1 + _OWN_STALKER_4
    ),
    "stalker": _S_MORTAL_CORE + _OWN_STALKER_0 + _OWN_STALKER_1 + _OWN_STALKER_2 + _OWN_STALKER_3 + _OWN_STALKER_4,
    "dwelling": (
        _S_PLACE_CORE + _OWN_DWELLING_0 + _OWN_DWELLING_1 + _OWN_DWELLING_2
        + _S_PLACE_HATCH + _S_PLACE_SLUDGE
    ),
    "sacred ruin": (
        _S_PLACE_CORE + _OWN_SACRED_RUIN_0 + _OWN_SACRED_ANGEL + _OWN_SACRED_RUIN_1 + _OWN_SACRED_RUIN_2
        + _OWN_SACRED_RUIN_3 + _S_PLACE_RAILINGS + _S_PLACE_SLUDGE
    ),
    "landmark": _S_PLACE_CORE + _OWN_LANDMARK_0 + _OWN_LANDMARK_1 + _OWN_LANDMARK_2,
    "headless horseman": (
        _S_HORSEMAN_RETREAT
        + _S_HORSEMAN_EV
        + _S_HORSEMAN_EV_GORE
        + _S_HORSEMAN_ACT
        + _S_HORSEMAN_IDLE
        + _S_HORSEMAN_GRAVE
    ),
    "drowned bride": (
        _S_DEAD_CORE
        + _S_DROWNED_DEEP
        + _OWN_DROWNED_DEAD_0
        + _OWN_DROWNED_DEAD_1
        + _OWN_DROWNED_DEAD_2
        + _OWN_DROWNED_DEAD_3
        + _S_BRIDE_ACT
        + _S_BRIDE_EV
    ),
    "fungus-ridden corpse": (
        _S_DEAD_CORE
        + _OWN_ROTTING_DEAD_2
        + _OWN_ROTTING_DEAD_3
        + _S_FUNGUS_EV
        + _S_FUNGUS_ACT
        + _S_FUNGUS_IDLE
    ),
    "horned demon": (
        _S_DEMON_EV
        + _S_CRUCIFIX_RETREAT
        + _S_DEMON_ACT
        + _S_INFERNAL_WATCH
        + _S_INFERNAL_EV
        + _S_INFERNAL_WALLS
        + _S_INFERNAL_ACT
        + _S_INFERNAL_IDLE
    ),
    "cackling imp": (
        _S_IMP_EV
        + _S_CRUCIFIX_RETREAT
        + _S_INFERNAL_WATCH
        + _S_INFERNAL_EV
        + _S_INFERNAL_WALLS
        + _S_INFERNAL_ACT
        + _S_IMP_ACT
    ),
    "gargoyle": (
        _S_CRUCIFIX_RETREAT
        + _S_GARGOYLE_EV
        + _S_GARGOYLE_ACT
        + _S_GARGOYLE_IDLE
        + _S_GARGOYLE_SKY
        + _S_GARGOYLE_DORMANT
    ),
    "doppelganger": (
        _S_DOUBLE_RETREAT
        + _S_DOUBLE_EV
        + _S_DOUBLE_ACT
        + _S_DOUBLE_IDLE
        + _S_DOUBLE_MIRROR
    ),
    "strangling thorn vine": (
        _S_VINE_EV
        + _S_VINE_EV_TREE
        + _S_VINE_EV_GORE
        + _S_VINE_ACT
        + _S_VINE_IDLE
        + _S_VINE_DORMANT
    ),
    "living marionette": (
        _S_PUPPET_EV
        + _S_PUPPET_ACT
        + _S_PUPPET_IDLE
    ),
    "antique hearse": (
        _S_PHANTOM_EV
        + _S_PHANTOM_ACT
        + _S_PHANTOM_IDLE
        + _S_PHANTOM_DORMANT
        + _S_HEARSE_EV
        + _S_HEARSE_ACT
    ),
    "ghost train": (
        _S_PHANTOM_EV
        + _S_PHANTOM_ACT
        + _S_PHANTOM_IDLE
        + _S_TRAIN_EV
        + _S_TRAIN_ACT
    ),
    "ghost ferry": (
        _S_FERRY_EV
        + _S_FERRY_ACT
        + _S_FERRY_IDLE
        + _S_FERRY_DORMANT
    ),
    "murder of crows": (
        _S_FLIER_EV
        + _S_SWARM_RETREAT
        + _S_FLIER_EV_GORE
        + _S_FLIER_EV_LIFE
        + _S_FLIER_EV_ROOM
        + _S_FLIER_ACT
        + _S_FLIER_IDLE
        + _S_CROW_EV
        + _S_CROW_EV_WINDOW
        + _S_CROW_EV_ROAD
        + _S_CROW_ACT
    ),
    "flying vermin": (
        _S_FLIER_EV
        + _S_SWARM_RETREAT
        + _S_FLIER_EV_GORE
        + _S_FLIER_EV_LIFE
        + _S_FLIER_EV_ROOM
        + _S_FLIER_ACT
        + _S_FLIER_IDLE
    ),
    "lantern-bearing drowned sailor": (
        _S_SPIRIT_EV_BODY + _S_SPIRIT_ACT_ANY + _S_SPIRIT_HOVER + _S_SPIRIT_IDLE + _S_SPIRIT_WALLS
        + _S_SPIRIT_ACT_WATER + _S_SAILOR_EV_SHORE + _S_SAILOR_EV + _S_SAILOR_ACT_SHORE
    ),
    "ink-dripping phantom": (
        _S_SPIRIT_EV_BODY + _S_SPIRIT_ACT_ANY + _S_SPIRIT_IDLE + _S_SPIRIT_WALLS + _S_INK_EV
        + _S_INK_EV_WALLS + _S_INK_ACT
    ),
    "static-flickering apparition": (
        _S_SPIRIT_EV_BODY + _S_SPIRIT_ACT_ANY + _S_SPIRIT_HOVER + _S_SPIRIT_IDLE + _S_SPIRIT_WALLS
        + _S_SPIRIT_EV_WALLS + _S_STATIC_EV_ROOM + _S_STATIC_EV + _S_STATIC_ACT
    ),
    "porcelain-masked leviathan": (
        _S_ELDRITCH_RETREAT + _S_ELDRITCH_EV_BULK + _S_ELDRITCH_ACT_BULK + _S_ELDRITCH_IDLE + _S_ELDRITCH_GROUND
        + _S_ELDRITCH_SLEEP + _S_ELDRITCH_EV_WRECK + _OWN_TENTACLED_HORROR_0 + _OWN_TENTACLED_HORROR_1
        + _OWN_TENTACLED_HORROR_2 + _OWN_TENTACLED_HORROR_3 + _S_MASK_EV + _S_MASK_ACT
        + ("reaching out with groping tendrils", "dragging a limp body along the floor")
    ),
    "mirror-faced polyhedron": _S_MIRROR_FACE_EV + _S_MIRROR_FACE_EV_GORE + _S_MIRROR_FACE_ACT + _S_MIRROR_FACE_IDLE,
}

#: Stillness is worth more here than in the other genres.
TIER_WEIGHTS: dict[str, float] = {"event": 2.0, "activity": 1.2, "idle": 0.9}


# ---------------------------------------------------------------------------
# Relations
# ---------------------------------------------------------------------------

RELATION_POOL: tuple[str, ...] = (
    "stalking", "hunting", "fleeing from", "watching", "creeping toward", "looming over",
    "hiding from", "confronting", "following", "attacking", "protecting", "reaching for",
    "standing behind", "cornering", "dragging", "feeding on", "luring", "worshipping",
    "carrying off", "mimicking", "summoning", "warding off",
    "dwarfed by", "side by side with", "just out of reach of",
)
RELATION_POSITION_POOL: tuple[str, ...] = (
    "from behind", "from above", "from below", "in the background", "in the foreground",
    "at a distance",
    "directly ahead", "to one side", "close alongside", "in the middle distance",
)

# ---------------------------------------------------------------------------
# Labels
# ---------------------------------------------------------------------------

_LIVING = ("undead", "cryptid", "eldritch horror", "swarm")


def _labels(**by_kind: str) -> dict[str, str]:
    """Expand ``living=`` into per-kind labels."""
    out: dict[str, str] = {}
    for key, label in by_kind.items():
        if key == "living":
            out.update({kind: label for kind in _LIVING})
        else:
            out[key.replace("_", " ")] = label
    return out


LABELS: dict[str, dict[str, str]] = {
    "subkind": _labels(undead="Undead type", spirit="Spirit type", cryptid="Cryptid type",
                       eldritch_horror="Horror type", mortal="Person type", swarm="Swarm type",
                       cursed_object="Object type", haunted_place="Place type"),
    "scale": _labels(living="Size", mortal="Size", spirit="Size"),
    "condition": _labels(undead="Decay and state", living="State", mortal="State",
                         cursed_object="State", haunted_place="State"),
    "form": _labels(living="Body", spirit="Shape", mortal="Build", cursed_object="Object shape",
                    haunted_place="Silhouette"),
    "material": _labels(undead="Remains and garb", cryptid="Hide", eldritch_horror="Flesh",
                        spirit="Substance", mortal="Garb", cursed_object="Material",
                        haunted_place="Walls"),
    "primary_color": _labels(living="Colour", spirit="Colour", mortal="Garb colour",
                             haunted_place="Paint colour"),
    "surface_detail": _labels(living="Decay and wear", mortal="Wear", cursed_object="Wear",
                              haunted_place="Decay"),
    "appendages": _labels(living="Limbs and growths", spirit="Trailing parts",
                          mortal="Worn features", haunted_place="Features"),
    "emitters": _labels(living="Unnatural light", spirit="Cold light", mortal="Light carried",
                        haunted_place="Lights"),
    "armament": _labels(living="Claws and weapons", mortal="Weapons and implements"),
    "sensors": _labels(living="Senses", spirit="Eyes", mortal="Eyes", cursed_object="Eyes"),
    "aperture": _labels(living="Mouth", spirit="Mouth", mortal="Face or mask",
                        cursed_object="Opening", haunted_place="Doorway"),
    "extras": _labels(living="Remnants", spirit="Keepsake", mortal="Carried gear",
                      cursed_object="Resting place", haunted_place="Grounds"),
}

# ---------------------------------------------------------------------------
# Placement and place state (0.8.0)
# ---------------------------------------------------------------------------

#: Placement says where the first subject is *in the place* -- how far off, beside
#: what -- and never where it sits in the picture. Pose and heading stay the act's.
_STG_SOME = ("some distance away", "further off")
_STG_WILDS = _STG_SOME + (
    "at the edge of the tree line", "beside a lone dead tree", "beside a fallen trunk",
    "beside a moss-covered boulder",
)
_STG_OPEN = _STG_WILDS + ("far off across the open ground", "on a low rise in the distance")
_STG_GRAVES = _STG_SOME + (
    "among the leaning headstones", "beside a crumbling tomb", "at the far end of a row of graves",
    "beneath a gnarled yew tree",
)
_STG_SHORE = _STG_SOME + (
    "at the water's edge", "far along the shore", "beside an overturned boat", "out in the shallows",
)
_STG_DEEP = _STG_SOME + (
    "half-buried in the silt", "far off in the murky water", "beside a sunken beam",
    "at the edge of a deep drop",
)
_STG_TOWN = _STG_SOME + (
    "at the far end of the street", "in a shop doorway", "beside a rusted car",
    "on the far side of the road",
)
_STG_ROOM = (
    "at the far end of the room", "in a far corner of the room", "just inside the doorway",
    "at the foot of the stairs", "against the far wall",
)
_STG_TUNNEL = _STG_SOME + (
    "at the far end of the tunnel", "beside a heap of fallen rubble", "in a niche in the wall",
    "at the foot of a crumbling stair",
)
_STG_HALL = (
    "beside a closed door", "at the far end of the corridor", "halfway down the corridor", "in an open doorway along the corridor",
)
_STG_PLATFORM = (
    "at the far end of the platform", "beside a tiled pillar", "down on the tracks", "beside a broken ticket machine",
)
_STG_CARRIAGE = (
    "at the far end of the carriage", "halfway down the aisle", "in the last row of seats", "just inside the doorway",
)
_STG_OTHER = _STG_SOME + ("against the far wall", "in a far corner of the room", "at the far end of the space")
STAGING_POOLS: dict[str, tuple[str, ...]] = {
    "wilds": _STG_WILDS,
    "windswept moor of standing stones": _STG_OPEN + ("beside a lone standing stone",),
    "dead forest of bare black trees": _STG_OPEN,
    "overgrown cornfield": _STG_SOME + (
        "deep among the cornstalks", "at the far edge of the field", "beside a leaning scarecrow post",
        "half-hidden among the tall stalks",
    ),
    "graveyard": _STG_GRAVES,
    "waterside": _STG_SHORE,
    "rotting fishing pier": _STG_SOME + (
        "at the far end of the pier", "beside a coil of rotten rope", "at the edge of the boards",
        "beside a broken railing",
    ),
    "underwater": _STG_DEEP,
    "town": _STG_TOWN,
    "abandoned carnival fairground": _STG_SOME + (
        "beside a shuttered ticket booth", "at the far end of the midway", "beneath a stalled ride",
        "beside a toppled game stall",
    ),
    "interior": _STG_ROOM,
    "hospital corridor after closing": _STG_HALL,
    "peeling hotel hallway": _STG_HALL,
    "abandoned school corridor": _STG_HALL,
    "derelict subway platform": _STG_PLATFORM,
    "abandoned train carriage": _STG_CARRIAGE,
    "underground": _STG_TUNNEL,
    "otherworld": _STG_OTHER,
}

#: Night over an open-air place. A model draws a graveyard in plain daylight unless told.
_ASP_NIGHT = ("at night", "at night in the rain", "under a full moon")
#: Place state: weather, season, night and what has happened to the place. Never any
#: other hour and never the light -- those belong to Stylebook.
_ASP_SKY = (
    "in driving rain", "in a cold drizzle", "under a fresh fall of snow", "in a howling wind",
    "beneath a gathering storm",
) + _ASP_NIGHT
_ASP_SEASON = ("carpeted in fallen leaves", "scattered with broken branches after a storm")
_ASP_WILDS = _ASP_SKY + _ASP_SEASON + (
    "scorched by a recent wildfire", "rimed with fresh frost",
    "blanketed in thick drifting ash", "slick with black frost", "under a swarm of circling crows",
)
_ASP_GRAVES = _ASP_SKY + _ASP_SEASON + (
    "with freshly dug earth between the graves", "overgrown with brambles",
    "scattered with wilted funeral flowers",
    "blanketed in thick drifting ash", "slick with black frost", "under a swarm of circling crows",
)
_ASP_SHORE = _ASP_SKY + (
    "strewn with washed-up debris", "littered with dead fish", "rimed with fresh frost",
    "half-swallowed by a rising tide", "slick with black frost",
)
_ASP_TOWN = _ASP_SKY + (
    "strewn with abandoned belongings", "littered with broken glass", "barricaded with overturned cars",
    "deserted after an evacuation", "carpeted in fallen leaves",
    "blanketed in thick drifting ash", "slick with black frost", "under a swarm of circling crows",
)
_ASP_ROOM = (
    "with rainwater pooled across the floor", "thick with cobwebs", "freshly ransacked", "barricaded with stacked furniture",
    "strewn with broken glass", "draped in dust sheets",
    "with long gouges clawed across the floor", "with black handprints smeared down the walls",
    "with wet footprints trailing across the floor", "strewn with overturned folding chairs",
)
_ASP_TUNNEL = (
    "partly flooded", "hung with old cobwebs", "partly collapsed", "strewn with fallen rubble",
    "running with seepage",
    "scattered with old bones", "slick with fresh slime",
)
_ASP_DEEP = (
    "churned by a slow current", "strewn with drifting debris", "littered with sunken belongings",
    "stirred by a passing shoal of fish",
    "half-buried in settling silt", "tangled with drifting weed",
)
_ASP_OTHER = (
    "strewn with scattered playing cards", "littered with broken toys", "hung with old cobwebs",
    "scattered with broken glass",
    "scattered with torn letters", "strewn with loose feathers",
)
ASPECT_POOLS: dict[str, tuple[str, ...]] = {
    "wilds": _ASP_WILDS,
    "graveyard": _ASP_GRAVES,
    "waterside": _ASP_SHORE,
    "underwater": _ASP_DEEP,
    "town": _ASP_TOWN,
    "interior": _ASP_ROOM,
    "underground": _ASP_TUNNEL,
    "otherworld": _ASP_OTHER,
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

#: ``solid`` has flesh to grip: nothing drags a ghost or carries off a swarm.
KIND_CAPABILITIES: dict[str, frozenset[str]] = {
    "undead": frozenset({"agent", "mobile", "target", "solid"}),
    "spirit": frozenset({"agent", "mobile", "target"}),
    "cryptid": frozenset({"agent", "mobile", "target", "solid"}),
    "eldritch horror": frozenset({"agent", "mobile", "massive", "target"}),
    "mortal": frozenset({"agent", "mobile", "sapient", "target", "solid"}),
    "cursed object": frozenset({"target"}),
    "haunted place": frozenset({"massive"}),
    "swarm": frozenset({"agent", "mobile", "target"}),
}

RELATION_ROLES: dict[str, tuple[frozenset[str], frozenset[str]]] = {
    "stalking": (frozenset({"mobile"}), frozenset({"mobile"})),
    "hunting": (frozenset({"mobile", "agent"}), frozenset({"mobile"})),
    "fleeing from": (frozenset({"mobile"}), frozenset({"agent"})),
    "watching": (frozenset({"agent"}), frozenset()),
    "creeping toward": (frozenset({"mobile"}), frozenset()),
    "looming over": (frozenset({"massive"}), frozenset()),
    "hiding from": (frozenset({"mobile"}), frozenset({"agent"})),
    "confronting": (frozenset({"agent"}), frozenset({"agent"})),
    "following": (frozenset({"mobile"}), frozenset({"mobile"})),
    "attacking": (frozenset({"agent"}), frozenset({"target"})),
    "protecting": (frozenset({"sapient"}), frozenset()),
    "reaching for": (frozenset({"agent"}), frozenset({"target"})),
    "standing behind": (frozenset({"agent"}), frozenset({"agent"})),
    "cornering": (frozenset({"mobile", "agent"}), frozenset({"mobile"})),
    "dragging": (frozenset({"mobile", "agent"}), frozenset({"solid"})),
    "feeding on": (frozenset({"mobile", "agent"}), frozenset({"solid"})),
    "luring": (frozenset({"agent"}), frozenset({"sapient"})),
    "worshipping": (frozenset({"sapient"}), frozenset({"massive"})),
    "carrying off": (frozenset({"mobile", "agent"}), frozenset({"solid"})),
    "mimicking": (frozenset({"agent"}), frozenset({"sapient"})),
    "summoning": (frozenset({"sapient"}), frozenset({"agent"})),
    "warding off": (frozenset({"sapient"}), frozenset({"agent"})),
    # What a dead or sleeping thing can still be to another.
    "dwarfed by": (frozenset(), frozenset({"massive"})),
    "side by side with": (frozenset(), frozenset()),
    "just out of reach of": (frozenset(), frozenset({"agent"})),
}

CONSTRAINTS: tuple[ConstraintRule, ...] = (
    ConstraintRule(
        type=RULE_EXCLUDE, field=RELATION_ANY, value="looming over",
        excludes_field=RELATION_ANY_POSITION, excludes_values=("from below",),
        reason="a thing that looms over another is not below it",
    ),
)


# ---------------------------------------------------------------------------
# Places: what each one affords, and how a body can stand in it
# ---------------------------------------------------------------------------
#
# ``ground`` natural footing; ``floor`` anything to stand on; ``structure`` built
# walls around or beside; ``grave`` graves in the ground; ``shoreline`` water with
# air above it; ``submerged`` under water; ``sky`` open air above; ``dark`` a place
# with no daylight in it; ``cold``; ``life`` living growth; ``vast`` room for
# something huge. ``air`` and ``water`` are derived below.

PLACE_AFFORDANCES: dict[str, frozenset[str]] = {
    # --- bands ---
    "wilds": frozenset({"ground", "floor", "sky", "vast", "life"}),
    "graveyard": frozenset({"ground", "floor", "sky", "grave", "structure", "life"}),
    "waterside": frozenset({"ground", "floor", "sky", "shoreline", "vast"}),
    "underwater": frozenset({"submerged", "floor", "dark"}),
    "town": frozenset({"ground", "floor", "sky", "structure", "road"}),
    "interior": frozenset({"floor", "structure", "dark", "room"}),
    "underground": frozenset({"floor", "structure", "dark"}),
    "otherworld": frozenset({"floor", "structure", "dark", "vast", "room"}),
    # --- places that differ from their band ---
    "snowbound pine woods": frozenset({"ground", "floor", "sky", "vast", "life", "cold"}),
    "windswept moor of standing stones": frozenset({"ground", "floor", "sky", "vast", "life",
                                                    "structure"}),
    "rocky ravine": frozenset({"ground", "floor", "sky", "vast"}),
    "overgrown cemetery": frozenset({"ground", "floor", "sky", "grave", "structure", "life",
                                     "vast"}),
    "drowned village shoreline": frozenset({"ground", "floor", "sky", "shoreline", "structure",
                                            "vast"}),
    "rotting fishing pier": frozenset({"floor", "sky", "shoreline", "structure"}),
    "abandoned carnival fairground": frozenset({"ground", "floor", "sky", "structure", "vast",
                                                "fairground"}),
    "flooded suburban street": frozenset({"ground", "floor", "sky", "structure", "shoreline",
                                          "road"}),
    # A travelling fair sets up in the square.
    "boarded-up village square": frozenset({"ground", "floor", "sky", "structure", "road",
                                            "fairground"}),
    "flooded cellar": frozenset({"floor", "structure", "dark", "shoreline"}),
    "abandoned chapel": frozenset({"floor", "structure", "dark", "vast"}),
    "dusty manor ballroom": frozenset({"floor", "structure", "dark", "vast"}),
    "brick sewer tunnel": frozenset({"floor", "structure", "dark", "shoreline"}),
    "collapsed mine shaft": frozenset({"ground", "floor", "structure", "dark"}),
    "cave strewn with bones": frozenset({"ground", "floor", "dark"}),
    "crypt beneath a chapel": frozenset({"floor", "structure", "dark", "grave"}),
    "catacomb ossuary": frozenset({"floor", "structure", "dark", "grave"}),
    "frozen lake bed": frozenset({"submerged", "floor", "dark", "cold"}),
    # A hedge maze has no room for something huge; a greenhouse and a lamp room are
    # glass, so they have daylight in them; a stage is a room, not a hall.
    "hedge maze": frozenset({"ground", "floor", "sky", "life"}),
    "abandoned theatre stage": frozenset({"floor", "structure", "dark", "room"}),
    "slaughterhouse cold store": frozenset({"floor", "structure", "dark", "room", "cold"}),
    "overgrown greenhouse": frozenset({"floor", "structure", "room", "life"}),
    "lighthouse lamp room": frozenset({"floor", "structure", "room"}),
    # Round XXIX. A jammed highway has no walls but is full of ``wreck``s -- cars to
    # climb over and crawl out of; a farmyard is fenced, not wild; a shelter is a room.
    "highway jammed with abandoned cars": frozenset({"ground", "floor", "sky", "road", "vast", "wreck"}),
    "barricaded farmyard": frozenset({"ground", "floor", "sky", "life", "structure"}),
    "concrete fallout shelter": frozenset({"floor", "structure", "dark", "room"}),
    # Round XXXII. A playground is a small green, a belfry a small room high up.
    "overgrown playground": frozenset({"ground", "floor", "sky", "life"}),
    "derelict subway platform": frozenset({"floor", "structure", "dark", "room", "tracks"}),
    "abandoned train carriage": frozenset({"floor", "structure", "dark", "room", "carriage"}),
    "flooded hall of endless doors": frozenset({"floor", "structure", "dark", "vast", "room", "shoreline"}),
    # Content ideas round
    "flooded potter's field": frozenset({"ground", "floor", "sky", "grave", "shoreline", "life"}),
    "columbarium wall of cracked niches": frozenset({"ground", "floor", "sky", "grave", "structure"}),
    "snow-drifted hillside cemetery": frozenset({"ground", "floor", "sky", "grave", "structure", "cold", "vast"}),
    "abandoned plague pit mound": frozenset({"ground", "floor", "sky", "grave", "life", "vast"}),
    "sunken salt-marsh causeway": frozenset({"ground", "floor", "sky", "shoreline", "life", "vast"}),
    "collapsed stone breakwater": frozenset({"ground", "floor", "sky", "shoreline", "structure", "vast"}),
    "beached iron trawler hull": frozenset({"floor", "sky", "shoreline", "structure", "wreck"}),
    "stagnant canal lock": frozenset({"ground", "floor", "sky", "shoreline", "structure"}),
    "flooded subway tunnel": frozenset({"submerged", "floor", "dark", "structure", "tracks"}),
    "sunken carnival carousel": frozenset({"submerged", "floor", "dark", "structure", "fairground"}),
    "submerged orchard of dead trees": frozenset({"submerged", "floor", "dark"}),
    "drowned mine gallery": frozenset({"submerged", "floor", "dark", "structure"}),
    "deserted highway rest stop": frozenset({"ground", "floor", "sky", "structure", "road"}),
    "empty laundromat after closing": frozenset({"floor", "structure", "dark", "room", "door", "window"}),
    "shuttered movie palace auditorium": frozenset({"floor", "structure", "dark", "room", "vast", "door"}),
}
_AIR_EXCLUDED = frozenset({"submerged"})
_WATER_SOURCES = frozenset({"shoreline", "submerged"})
PLACE_AFFORDANCES = {
    place: (
        affordances
        | ({"air"} if not affordances & _AIR_EXCLUDED else set())
        | ({"water"} if affordances & _WATER_SOURCES else set())
    )
    for place, affordances in PLACE_AFFORDANCES.items()
}

PLACE_STANCES: dict[str, frozenset[str]] = {
    "ground": frozenset({"rests", "walks"}),
    "floor": frozenset({"rests", "walks", "hovers", "floats"}),
    "structure": frozenset({"rests", "walks", "hovers", "floats", "climbs"}),
    "sky": frozenset({"flies", "hovers", "floats"}),
    "submerged": frozenset({"swims", "floats", "rests", "walks"}),
    "shoreline": frozenset({"rests", "walks", "swims", "hovers", "floats"}),
}

_FLY_WALK = frozenset({"walks", "flies"})
_SPIRIT = frozenset({"floats", "hovers", "walks"})
_CRAWL = frozenset({"walks", "climbs"})

#: How each form holds itself up, by the pool key that authors it.
_FORM_KEY_STANCES: dict[str, frozenset[str]] = {
    POOL_DEFAULT_KEY: frozenset(),
    "rotting dead": _WALK | _STILL, "bog body": _WALK | _STILL, "mummy": _WALK | _STILL,
    "bloodsucker": _CRAWL | _STILL, "skeletal dead": _WALK | _STILL,
    "drowned dead": frozenset({"walks", "swims", "rests"}),
    "apparition": _SPIRIT, "wrathful spirit": _SPIRIT,
    "werewolf": _WALK, "hellish black hound": _WALK, "bog lurker": frozenset({"walks", "swims"}),
    "watcher": _WALK, "moth-winged watcher": _FLY_WALK, "hollow-eyed stag": _WALK,
    "crawler": _CRAWL, "effigy": _WALK,
    "tentacled horror": frozenset({"walks", "swims", "rests"}), "many-eyed horror": _WALK,
    "many-eyed abomination": _CRAWL,
    "amalgam": _WALK,
    "mortal": _WALK, "sinister clown": _WALK, "possessed villager": _CRAWL,
    "swarm of cockroaches": _CRAWL, "swarm of spiders": _CRAWL, "swarm of rats": _CRAWL,
    "swarm of centipedes": _CRAWL, "swarm of beetles": _CRAWL, "writhing mass of snakes": _WALK,
    "afflicted": _WALK,
    "headless horseman": _WALK, "drowned bride": frozenset({"walks", "swims", "rests"}),
    "fungus-ridden corpse": _WALK | _STILL, "horned demon": _WALK, "cackling imp": _CRAWL,
    "gargoyle": frozenset({"walks", "flies", "climbs", "rests"}), "doppelganger": _WALK,
    "strangling thorn vine": _CRAWL | _STILL,
    "murder of crows": frozenset({"flies", "hovers", "walks"}),
    "swarm of moths": frozenset({"flies", "hovers", "walks"}),
    "swarm of wasps": frozenset({"flies", "hovers", "walks"}),
    "swarm of bats": frozenset({"flies", "hovers", "walks"}),
    "lantern-bearing drowned sailor": _SPIRIT, "ink-dripping phantom": _SPIRIT, "static-flickering apparition": _SPIRIT,
    "porcelain-masked leviathan": frozenset({"walks", "swims", "rests"}),
    "mirror-faced polyhedron": _FLOAT | _STILL, "mass of crawling porcelain hands": _CRAWL,
}


def _form_stances() -> dict[str, frozenset[str]]:
    out: dict[str, frozenset[str]] = {}
    still_keys = set(SUBKIND_POOLS["cursed object"]) | set(SUBKIND_POOLS["haunted place"]) | {
        "sacred ruin", "attraction",
    }
    for key, forms in FORM_POOLS.items():
        if key in _FORM_KEY_STANCES:
            stances = _FORM_KEY_STANCES[key]
        elif key in still_keys:
            stances = _STILL
        else:
            raise ValueError(f"form pool {key!r} declares no stance")
        for form in forms:
            out[form] = out.get(form, frozenset()) | stances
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

_ALL_SITUATIONS: frozenset[str] = frozenset(
    value for pool in SITUATION_POOLS.values() for value in pool
)
_unbucketed = sorted(_ALL_SITUATIONS - set(SITUATION_TIERS))
if _unbucketed:
    raise ValueError(f"situations with no bucket: {_unbucketed}")

#: What a thing at rest can be doing. Closed: every other situation is live.
DORMANT_ACTS: frozenset[str] = frozenset(v for v, life in _SITUATION_LIFE.items() if life == "d")

_SUBKIND_NEEDS: dict[str, frozenset[str]] = {
    **{value: frozenset() for pool in SUBKIND_POOLS.values() for value in pool},
    "bog body": frozenset({"ground"}),
    # Dry, wrapped linen: a mummy is not drawn on a lake bed.
    "mummy": frozenset({"air"}),
    "drowned revenant": frozenset({"water"}),
    "waterlogged corpse": frozenset({"water"}),
    "bog lurker": frozenset({"water"}),
    # Needs an actual frozen surface to be beneath, not just a cold place --
    # "cold" alone let it draw in a snowy forest with no ice in sight.
    "thing beneath the ice": frozenset({"cold", "water"}),
    "living scarecrow": frozenset({"ground"}),
    "stitched straw man": frozenset({"ground"}),
    "hollow-eyed stag": frozenset({"ground", "life"}),
    "antlered stalker": frozenset({"ground"}),
    "bone-and-sinew colossus": frozenset({"vast"}),
    "lonely lighthouse": frozenset({"shoreline"}),
    "rotting windmill": frozenset({"ground"}),
    # A ride or a funhouse outside a fairground was drawn on a moor and in a
    # flooded street; a motel in snowbound pine woods. Each needs its own place.
    "rusted carnival ride": frozenset({"ground", "fairground"}),
    "derelict funhouse": frozenset({"ground", "fairground"}),
    **{value: frozenset({"ground"}) for value in SUBKIND_GROUPS["dwelling"]},
    "ruined chapel": frozenset({"ground"}),
    "boarded-up church": frozenset({"ground"}),
    "family mausoleum": frozenset({"grave"}),
    "derelict motel": frozenset({"ground", "road"}),
    **{value: frozenset({"ground"}) for value in SUBKIND_GROUPS["institution"]},
    # Round XXXII
    "drowned bride": frozenset({"water"}),
    "fungus-ridden corpse": frozenset({"air"}),
    "headless horseman": frozenset({"ground", "air"}),
    **{value: frozenset({"air"}) for value in SUBKIND_GROUPS["infernal"]},
    "gargoyle": frozenset({"structure", "air"}), "doppelganger": frozenset({"air"}),
    "strangling thorn vine": _LIFE,
    **{value: frozenset({"air"}) for value in SUBKIND_GROUPS["keepsake"]},
    "antique hearse": _GROUND, "ghost train": frozenset({"ground", "vast"}),
    "ghost ferry": _SHORE,
}

VALUE_NEEDS: dict[str, dict[str, frozenset[str]]] = {
    # Condensation beads on a thing in a room (dew had formed in a morgue).
    SITUATION_FIELD: dict(_SITUATION_NEEDS),
    "subkind": _SUBKIND_NEEDS,
    # "Dripping" asserts the subject is out of the water it dripped from; a
    # spirit or a corpse already ``submerged`` should not also be dripping.
    # ``air`` is horror's own derived "not submerged" token (see
    # ``PLACE_AFFORDANCES`` below).
    "surface_detail": {
        "slowly dripping water": frozenset({"air"}),
        "dripping fresh blood": frozenset({"air"}),
    },
    # Round XIV's deposit-condition rule (scifi.py) never reached horror:
    # vegetation overtaking a place needs a place that can grow it. Horror
    # has no frost/ice *condition* value to gate (unlike scifi/fantasy) --
    # its cold-only content is already gated at the situation level
    # (``_S_ELDRITCH_DORMANT`` needs ``_COLD``).
    "condition": {
        "overgrown": _LIFE,
    },
    # A cursed object's resting surfaces are indoor furniture; dust does not settle underwater.
    "extras": {
        "velvet-lined case": _WALLS | frozenset({"air"}),
        "dusty shelf": _WALLS | frozenset({"air"}),
        "carved side table": _WALLS | frozenset({"air"}),
        "child-sized chair": _WALLS | frozenset({"air"}),
        "dusty ledge": frozenset({"air"}),
    },
}

DEFAULT_NEEDS: dict[str, dict[str, frozenset[str]]] = {
    CONTEXT_FIELD: {
        "wilds": _GROUND, "graveyard": _GRAVE, "waterside": _SHORE, "underwater": _DEEP,
        "drowned church nave": _DEEP | _WALLS, "town": _WALLS, "abandoned carnival fairground": _WALLS, "interior": _WALLS,
        "hospital corridor after closing": _WALLS, "hospital morgue": _WALLS,
        "taxidermy parlour": _WALLS, "farmhouse kitchen": _WALLS,
        "abandoned theatre stage": _WALLS, "overgrown greenhouse": _WALLS,
        "wax museum gallery": _WALLS, "lighthouse lamp room": _WALLS,
        "hedge maze": _GROUND, "abandoned desert mining town": _WALLS,
        "underground": _FLOOR, "brick sewer tunnel": _WALLS, "otherworld": _WALLS,
        "highway jammed with abandoned cars": _FLOOR, "military roadblock on an empty highway": _WALLS,
        "barricaded farmyard": _WALLS, "looted supermarket aisle": _WALLS,
        "concrete fallout shelter": _WALLS,
        "deserted forest campsite": _GROUND, "overgrown playground": _GROUND,
        "abandoned school corridor": _WALLS, "derelict subway platform": _WALLS, "mildewed old library": _WALLS,
        "derelict nursery": _WALLS, "abandoned train carriage": _WALLS, "church belfry": _WALLS,
        "funeral parlour": _WALLS, "old operating theatre": _WALLS, "slaughterhouse cold store": _WALLS,
        "padded asylum cell": _WALLS, "candlelit seance parlour": _WALLS,
        "flooded potter's field": _GRAVE, "columbarium wall of cracked niches": _GRAVE,
        "snow-drifted hillside cemetery": _GRAVE, "abandoned plague pit mound": _GRAVE,
        "sunken salt-marsh causeway": _SHORE, "collapsed stone breakwater": _SHORE,
        "beached iron trawler hull": _SHORE, "stagnant canal lock": _SHORE,
        "flooded subway tunnel": _DEEP | _WALLS, "sunken carnival carousel": _DEEP | _WALLS,
        "submerged orchard of dead trees": _DEEP, "drowned mine gallery": _DEEP | _WALLS,
        "deserted highway rest stop": _WALLS, "empty laundromat after closing": _WALLS,
        "shuttered movie palace auditorium": _WALLS,
    },
}

VALUE_STANCES: dict[str, dict[str, frozenset[str]]] = {
    "form": _form_stances(),
    SITUATION_FIELD: {v: s for v, s in _SITUATION_STANCES.items() if s},
}


# ---------------------------------------------------------------------------
# Traits and conflicts
# ---------------------------------------------------------------------------

_BARE_BONE = ("walking skeleton", "bone revenant")
_FLESH_CONDITIONS = ("rotting", "bloated", "freshly risen", "blood-soaked")


def _add_traits(field: str, additions: dict[str, tuple[str, ...]]) -> None:
    table = VALUE_TRAITS.setdefault(field, {})
    for value, added in additions.items():
        table[value] = tuple(dict.fromkeys(tuple(table.get(value, ())) + added))


VALUE_TRAITS: dict[str, dict[str, tuple[str, ...]]] = {
    "condition": {
        "entombed": ("inactive",), "dormant": ("inactive",), "abandoned": ("inactive",),
        "boarded-up": ("inactive",), "slumbering": ("inactive",),
    },
    "scale": {
        "small": ("small-scale",), "towering": ("large-scale",), "gargantuan": ("large-scale",),
    },
    "subkind": {},
    ENVIRONMENT_FIELD: {v: ("interior-place",) for v in _ENV_INTERIOR},
    SITUATION_FIELD: {},
    "emitters": {value: ("emissive",) for pool in EMITTER_POOLS.values() for value in pool},
}

#: 0.8.0: contexts small enough to sit near, so a foreground framing never puts
#: a mountain or a moon in front of the subject.
_NEAR_PROPS = (
    "abandoned bicycle on its side",
    "basket of rotting apples",
    "fox posed mid-leap on a plinth",
    "glass display case",
    "hand-cranked radio on a folding table",
    "headless wax figure",
    "heap of stacked skulls",
    "jar of cloudy preserving fluid",
    "logbook open on a small desk",
    "overturned chair",
    "overturned medicine trolley",
    "overturned shopping cart",
    "abandoned gurney",
    "rocking chair by the hearth",
    "rusted watering can",
    "rusted wrought-iron bench",
    "scarecrow on a leaning post",
    "single torn coat snagged on a fence post",
    "stack of cracked clay pots",
    "steel trolley of surgical tools",
    "stuffed owl under a glass dome",
    "suitcase burst open across the asphalt",
    "toppled freezer cabinet",
    "open grave with a spade beside it",
    "row of sharpened wooden stakes",
    "ring of stacked stones",
    "empty plinth",
    "potting bench under a broken pane",
    "scatter of old bones in the silt",
    "dining table laid for a single guest",
    "overturned camping stove",
    "ring of blackened stones around cold ashes",
    "hiking backpack spilled open on the ground",
    "overturned classroom desk",
    "stack of mildewed textbooks",
    "cracked globe on a brass stand",
    "paint-chipped rocking horse",
    "heap of threadbare teddy bears",
    "dining trolley on its side",
)
VALUE_TRAITS.setdefault(CONTEXT_FIELD, {})
for _value in _NEAR_PROPS:
    VALUE_TRAITS[CONTEXT_FIELD][_value] = (*VALUE_TRAITS[CONTEXT_FIELD].get(_value, ()), "near-prop")
_add_traits("subkind", {v: ("bare-bone",) for v in _BARE_BONE})
_add_traits("condition", {v: ("flesh-intact",) for v in _FLESH_CONDITIONS})
_add_traits(SITUATION_FIELD, {v: ("powered-act",) for v in _ALL_SITUATIONS - DORMANT_ACTS})
_add_traits(SITUATION_FIELD, {
    v: ("violent-act",) for v, code in _SITUATION_TAG_CODES.items() if code == "c"
})
_add_traits("subkind", {"village priest": ("pacifist-role",)})
# A windmill belongs to a farm, not a graveyard -- "rotting windmill" appeared
# in a sunken churchyard and among grave markers. Scope it out of the four
# explicitly funerary environments only; it stays free everywhere else
# (a lake shore, the wilds).
_add_traits(ENVIRONMENT_FIELD, {v: ("funerary-place",) for v in _ENV_GRAVES})
_add_traits("subkind", {"rotting windmill": ("rural-landmark",)})
# A figure already carrying a two-handed weapon has no hand left for a
# lantern, a candle or a flashlight -- "backing away with a flashlight raised"
# while also carrying a shotgun rendered a lantern strapped to a wrist.
_add_traits("emitters", {v: ("hand-occupying",)
                         for v in ("hooded lantern", "guttering candle", "flashlight beam")})
_add_traits("armament", {v: ("two-handed-weapon",) for v in ("shotgun", "long-handled felling axe")})
# A situation that already occupies both hands (working a rifle bolt,
# loading a gun, holding something two-armed to the chest) conflicts with a
# separately-drawn hand-occupying emitter the same way a two-handed weapon
# does -- "loading shells into a shotgun" rendered with a flashlight
# beam also somehow in the same two hands.
_add_traits(SITUATION_FIELD, {v: ("two-handed-weapon",) for v in (
    "checking a bolt-action rifle with shaking hands", "loading shells into a shotgun",
    "clutching a first aid kit to their chest", "bandaging a bleeding arm",
    "barricading a door",
)})

# Round XXI -- a material that names a colour fixes it: "waxen-white yellowed
# bone", "jaundiced-yellow peat-blackened hide".
_COLOUR_WORDS = ("grey", "black", "brown", "white", "yellowed", "pale", "red", "crimson", "peat",
                 "soot", "ivory", "gold", "silver", "brass", "bone")
_add_traits("material", {
    v: ("self-coloured",) for pool in MATERIAL_POOLS.values() for v in pool
    if any(w in v.replace("-", " ").split() for w in _COLOUR_WORDS)
})
_add_traits("primary_color", {v: ("states-a-colour",) for pool in PRIMARY_COLOR_POOLS.values() for v in pool})

# Round XXII -- a face that is hidden has no mouth or eyes to show: a
# "blank-faced apparition" or "veiled floating figure" given a screaming mouth
# and lights behind its eyes was drawn as two ghosts, one for each face.
_add_traits("subkind", {"blank-faced apparition": ("face-hidden",)})
_add_traits("form", {"veiled floating figure": ("face-hidden",)})
_add_traits("aperture", {v: ("face-feature",) for v in APERTURE_POOLS["spirit"]})
_add_traits("sensors", {v: ("face-feature",) for v in SENSOR_POOLS["spirit"]})
_add_traits("emitters", {v: ("face-feature",) for v in ("light behind its eyes", "hollow burning eye")})
# #388 the warden's own lantern takes one hand, so the other stays free.
_add_traits("subkind", {v: ("lantern-hand",) for v in ("lantern-bearing warden", "lantern-bearing drowned sailor")})
# #391 a crowbar in hand while both hands work a rifle.
# "loading shells into a shotgun" is left out: its weapon is the one it names.
_add_traits(SITUATION_FIELD, {v: ("both-hands-act",) for v in (
    "checking a bolt-action rifle with shaking hands",
    "clutching a first aid kit to their chest", "bandaging a bleeding arm", "barricading a door",
)})

# Round XXI -- what the hands hold. A priest carried a wooden stake and a
# hunting rifle; a survivor a stake, a first aid kit and a lit candle.
_add_traits("armament", {v: ("carried-weapon",) for v in (
    ARMAMENT_POOLS["occultist"] + ARMAMENT_POOLS["survivor"] + ARMAMENT_POOLS["village priest"]
)})
_add_traits("extras", {"bolt-action hunting rifle": ("firearm",)})
_add_traits("extras", {v: ("held-item",) for v in (
    "first aid kit", "flashlight", "crumpled map", "leather-bound grimoire", "coil of wire",
)})
# A locket clutched to the chest and a flame in the chest are one place.
_add_traits("emitters", {v: ("chest-located",) for pool in EMITTER_POOLS.values() for v in pool
                         if v.endswith("in its chest")})
_add_traits("extras", {"tarnished locket": ("chest-located",)})
# A room, however strange, cannot hold a gargantuan thing.
_add_traits(ENVIRONMENT_FIELD, {v: ("interior-place",) for v in (
    "flesh-walled chamber", "endless crimson hallway",
)})
# A slumbering mass does not stare.
_add_traits("sensors", {v: ("open-eyed",) for v in ("bulging eye", "wet black eye")})

# Round XXVI -- a stitched-shut mouth screamed wide open (#1270).
_add_traits("aperture", {"stitched-shut mouth": ("mouth-sealed",)})
_add_traits(SITUATION_FIELD, {v: ("open-mouth-act",) for v in (
    "screaming with its mouth stretched impossibly wide", "lunging forward with a silent shriek",
    "mouthing silent words", "moaning with its jaw hanging slack", "snapping its jaws at the air",
)})
# A bare skull has no flesh to clot or smear (#1261).
_add_traits("aperture", {v: ("flesh-intact",) for v in ("gore-clotted maw", "blood-smeared mouth")})
# A form that says it is huge is never "small": "a small ... huge gaunt hound" (#1281),
# "a small grandfather clock" (#1298).
_add_traits("form", {v: ("big-form",) for v in (
    "huge gaunt hound body with its ribs showing", "massive broad-chested hound body",
    "hulking wolf-headed body", "impossibly tall thin body", "hunched body with vast moth wings",
    "towering skeletal stag body", "vast slug-like body ringed with tentacles",
    "towering knot of bone and sinew",
    "sprawling many-gabled mansion", "turreted gothic mansion",
)})
_add_traits("condition", {"cracked": ("cracked-state",)})
# An accent colour on a swarm is painted on every roach (#1306); the colour
# field is not kind-scoped, so the swarm refuses it.
_add_traits("subkind", {v: ("vermin-body",) for v in SUBKIND_GROUPS["vermin"]})
_add_traits("accent_color", {v: ("accent-trim",) for v in ACCENT_COLOR_POOL})
_add_traits(SITUATION_FIELD, {v: ("cracking-act",) for v in _ALL_SITUATIONS if v.startswith("cracking")})
# An object held, dropped, lifted or lying somewhere else does not also rest on
# its shelf: "rests on a velvet-lined case" beside a priest holding it.
_add_traits(SITUATION_FIELD, {v: ("placed-act",) for v in (
    "held at arm's length by a trembling priest", "being nailed into a crate by a frightened man",
    "being dropped in horror by the young woman who picked it up",
    "sitting in the arms of a pale sleepwalking woman", "rising slowly into the air",
    "sliding across the floor toward a sleeping man", "sitting inside a broken circle of salt beside a fainted priest",
    "sitting at the end of a trail of small muddy footprints",
    "sitting among a scatter of dead crows",
    "lying in a drawer a trembling woman has just pulled open",
    "standing at the foot of a bed where a woman lies sleeping",
    *_S_DOLL_TOUCH, *_S_DOLL_WALLS, *_S_DOLL_GORE,
)})
_add_traits("extras", {v: ("resting-surface",) for v in EXTRAS_POOLS["cursed object"]})
# A lighthouse on a flooded suburban street: the flood is a shoreline, not a coast (#1275).
_add_traits(ENVIRONMENT_FIELD, {"flooded suburban street": ("street-place",)})
_add_traits("subkind", {"lonely lighthouse": ("coastal-landmark",)})

TRAIT_CONFLICTS: tuple[tuple[str, str], ...] = (
    ("inactive", "powered-act"),
    ("inactive", "emissive"),
    ("bare-bone", "flesh-intact"),
    ("interior-place", "large-scale"),
    # A daylit room (a greenhouse, a lamp room) is not "dark", which was all that kept
    # a wired vehicle out of the rooms; a vehicle does not drive through any room.
    ("interior-place", "atmosphere-craft"),
    ("pacifist-role", "violent-act"),
    ("funerary-place", "rural-landmark"),
    ("two-handed-weapon", "hand-occupying"),
    ("self-coloured", "states-a-colour"),
    ("pacifist-role", "firearm"),
    ("held-item", "hand-occupying"),
    ("held-item", "two-handed-weapon"),
    ("chest-located", "chest-located"),
    ("inactive", "open-eyed"),
    ("face-hidden", "face-feature"),
    ("both-hands-act", "carried-weapon"),
    ("lantern-hand", "carried-weapon"),
    ("lantern-hand", "held-item"),
    ("open-mouth-act", "mouth-sealed"),
    ("big-form", "small-scale"),
    ("placed-act", "resting-surface"),
    # A mirror rising into the air was still "set against a wall of stained plaster".
    ("placed-act", "wall-backdrop"),
    ("street-place", "coastal-landmark"),
    ("cracking-act", "cracked-state"),
    ("vermin-body", "accent-trim"),
)
TRAIT_REASONS: dict[str, str] = {
    "inactive|powered-act": "a thing at rest does not act",
    "inactive|emissive": "a thing at rest shows no light of its own",
    "bare-bone|flesh-intact": "a skeleton has no flesh to rot",
    "interior-place|large-scale": "a room cannot hold something huge",
    "interior-place|atmosphere-craft": "a vehicle does not drive through a room",
    "pacifist-role|violent-act": "a priest does not kill",
    "funerary-place|rural-landmark": "a windmill belongs to a farm, not a graveyard",
    "two-handed-weapon|hand-occupying": "both hands are already full",
    "self-coloured|states-a-colour": "a material that names its own colour fixes it",
    "pacifist-role|firearm": "a priest does not carry a gun",
    "held-item|hand-occupying": "both hands are already full",
    "held-item|two-handed-weapon": "both hands are already full",
    "chest-located|chest-located": "a clutched locket and a light in the chest share one place",
    "inactive|open-eyed": "a slumbering thing does not stare",
    "face-hidden|face-feature": "a hidden face shows no mouth or eyes",
    "both-hands-act|carried-weapon": "both hands are busy, so the weapon is put away",
    "lantern-hand|carried-weapon": "one hand holds the lantern the warden is named for",
    "lantern-hand|held-item": "one hand holds the lantern the warden is named for",
    "open-mouth-act|mouth-sealed": "a stitched-shut mouth does not open",
    "big-form|small-scale": "a body that is huge is never small",
    "placed-act|resting-surface": "an object held or moved does not also rest on its shelf",
    "placed-act|wall-backdrop": "an object held or moved does not also stand against its wall",
    "street-place|coastal-landmark": "a lighthouse stands on a coast, not a flooded street",
    "cracking-act|cracked-state": "a thing cracking now is not already said to be cracked",
    "vermin-body|accent-trim": "a swarm's accent colour is painted on every one of its bodies",
}


def _tag_code(code: str) -> str:
    return {"c": TAG_CONFLICT_ONLY, "p": TAG_PEACEFUL_ONLY}.get(code, TAG_NEUTRAL)


#: Graphic values outside the situations. "No gore" hides every one of them.
#: Round XVI: stepped up substantially -- "Gore only" read as barely
#: different from "Any" with 9 situations and ~11 values behind it. Both are
#: now roughly tripled.
_GORE = {
    "condition": ("blood-soaked",),
    "surface_detail": ("bursting plague boils", "black pox lesions", "pox-scarred skin",
                       "weeping boils on the neck", "open lesions along the arms", "dripping fresh blood", "exposed ribs", "blood-matted fur around the muzzle",
                       "weeping sores", "blood-spattered sleeves", "torn-open gut wound",
                       "glistening exposed muscle", "fresh claw-mark gashes", "raw weeping flesh"),
    "aperture": ("blood-smeared mouth", "cracked bleeding lips", "gore-clotted maw"),
    "armament": ("butcher's cleaver", "curved sacrificial knife", "gore-slicked axe"),
}
_RELATION_CONFLICT = frozenset({
    "stalking", "hunting", "attacking", "cornering", "dragging", "feeding on", "carrying off",
})


def _tags_for(field: str, pools: dict[str, tuple[str, ...]]) -> dict[str, str]:
    gore = set(_GORE.get(field, ()))
    return {
        value: (TAG_CONFLICT_ONLY if value in gore else TAG_NEUTRAL)
        for pool in pools.values() for value in pool
    }


TAGS: dict[str, dict[str, str]] = {
    "subkind": _tags_for("subkind", SUBKIND_POOLS),
    "condition": _tags_for("condition", CONDITION_POOLS),
    "surface_detail": _tags_for("surface_detail", SURFACE_DETAIL_POOLS),
    "armament": _tags_for("armament", ARMAMENT_POOLS),
    "aperture": _tags_for("aperture", APERTURE_POOLS),
    SITUATION_FIELD: {v: _tag_code(code) for v, code in _SITUATION_TAG_CODES.items()},
    RELATION_FIELD: {
        v: (TAG_CONFLICT_ONLY if v in _RELATION_CONFLICT else TAG_NEUTRAL)
        for v in RELATION_POOL
    },
}


# ---------------------------------------------------------------------------
# Lint tables
# ---------------------------------------------------------------------------

AFFORDANCE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "ground": ("ground", "earth", "brush", "tree line", "trees", "trunks", "undergrowth",
               "lawn", "drive"),
    "structure": ("wall", "walls", "door", "doors", "doorway", "window", "hallway", "corridor",
                  "staircase", "stairs", "ceiling", "room", "rooftop", "shelf", "crypt"),
    "grave": ("grave", "headstone"),
    "shoreline": ("shallows", "surface of the", "black water"),
    "submerged": ("silt", "depths", "sunken", "murky water"),
    "sky": ("sky", "telephone pole"),
    "cold": ("ice",),
}
AFFORDANCE_LINT_FIELDS: tuple[str, ...] = ("situation", "context", "subkind", "staging", "aspect")
AFFORDANCE_ALLOWLIST: frozenset[str] = frozenset({
    # A role, not a place: a grave robber is still one in a town street.
    "grave robber",
    # Named for what it is, not where it stands; its needs are declared.
    "thing beneath the ice", "boarded-up church", "boarded-up village square",
    "hospital corridor after closing", "peeling hotel hallway",
    # The tomb's own walls and door.
    "drawing a sleepwalking woman to its open door", "showing deep claw marks down the inside of its open door",
    "spilling a carpet of rats from its open door", "spilling hundreds of human skulls from its open door",
    "drawing a line of hooded figures up to its door",
    "releasing a line of shrouded corpses through its open door",
    "sprouting dozens of pale grasping hands from its walls",
    "revealing a towering horned figure in its open door",
    "straining with screaming faces pressed through its walls", "opening dozens of human eyes across its walls",
    "showing a skeletal hound crouched at its open door",
})

STANCE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "walks": ("shambling", "wading", "stumbling", "charging", "running"),
    "swims": ("drifting upright",),
    "climbs": ("crawling along the ceiling",),
    "floats": ("hovering", "gliding"),
}

BODY_FEATURES: dict[str, frozenset[str]] = {
    "undead": frozenset({"hands", "jaws"}),
    "spirit": frozenset({"hands"}),
    "cryptid": frozenset({"jaws"}),
    "werewolf": frozenset({"jaws", "hands"}),
    "watcher": frozenset({"hands", "antlers"}),
    "moth-winged watcher": frozenset({"hands", "wings"}),
    "hollow-eyed stag": frozenset({"jaws", "antlers"}),
    "crawler": frozenset({"hands", "jaws"}),
    "effigy": frozenset({"hands"}),
    "headless horseman": frozenset({"hands"}),
    "infernal": frozenset({"hands", "jaws"}),
    "gargoyle": frozenset({"jaws", "wings"}),
    "doppelganger": frozenset({"hands", "jaws"}),
    "strangling thorn vine": frozenset(),
    # The hands come out of the screen and over the rail.
    **dict.fromkeys(("living marionette", "porcelain doll", "ventriloquist dummy", "ghost ferry"), frozenset({"hands"})),
    "eldritch horror": frozenset({"jaws", "tentacles"}),
    "mortal": frozenset({"hands", "jaws"}),
    "cursed object": frozenset(),
    "haunted place": frozenset(),
    # The hands that come out of it.
    "family mausoleum": frozenset({"hands"}),
    "swarm": frozenset(),
    "mass of crawling porcelain hands": frozenset({"hands"}),
    "mirror-faced polyhedron": frozenset(),
}
BODY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "hands": ("hand", "hands", "finger", "fingers", "fist"),
    "jaws": ("jaw", "teeth", "lips"),
    "tentacles": ("tentacles",),
    "wings": ("wings",),
    "antlers": ("antler", "antlers"),
}
BODY_LINT_FIELDS: tuple[str, ...] = ("situation",)
PART_KEYWORDS: dict[str, tuple[str, ...]] = {
    "wings": ("wing",),
    "antlers": ("antler",),
    "tentacles": ("tentacle",),
}
PART_LINT_FIELDS: tuple[str, ...] = (
    "appendages", "armament", "extras", "emitters", "sensors", "aperture", "surface_detail",
)

#: Words from another genre: a model draws each as the sci-fi thing.
FOREIGN_NOUNS: tuple[str, ...] = (
    "laser", "robot", "spaceship", "starship", "cyber", "hologram", "drone", "alien",
    "plasma", "android", "mech",
)
FOREIGN_NOUN_FIELDS: tuple[str, ...] = (
    "kind", "subkind", "scale", "condition", "form", "material", "primary_color",
    "accent_color", "markings", "surface_detail", "appendages", "emitters",
    "armament", "sensors", "aperture", "extras", "situation", "relation",
    "relation_position", "context", "environment",
)


# ---------------------------------------------------------------------------
# Archetypes
# ---------------------------------------------------------------------------

_SELF_NAMING_HEAD = HeadPhrase(noun=("subkind", "kind"), modifiers=("scale", "condition", "variant"))
_MADE_HEAD = HeadPhrase(noun=("subkind", "kind"), modifiers=("scale", "condition", "variant"), apposition="kind")

_THEY = dict(
    pronoun="they", pronoun_plural="they", possessive="their", possessive_plural="their",
    pronoun_copula="are", pronoun_object="them", pronoun_object_plural="them",
)

ARCHETYPES: dict[str, Archetype] = {
    # A walking corpse, a vampire: a body in what it was buried in.
    "dead": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        detail_cap=11,
        detail_priority=("form", "subkind", "material", "primary_color", "sensors", "aperture"),
        detail_rotation_slots=2,
        detail_rotation={"surface_detail": 1.0, "appendages": 0.9, "extras": 0.7, "armament": 0.7,
                         "emitters": 0.6, "markings": 0.5, "accent_color": 0.3},
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} has {form}[, clad in {material}]."),
            Sentence(text="{pronoun} {pronoun_copula} clad in {material}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{pronoun} shows {surface_detail}."),
            Sentence(text="{pronoun} features {appendages, sensors, extras}."),
            Sentence(text="{pronoun} carries {armament}."),
            # Split for the same reason as the spirit and creature archetypes
            # below: joined, an emitter read as glowing out of the aperture
            # beside it (a jaw with light spilling from it, not a lit eye).
            Sentence(text="{pronoun} glimmers with {emitters}."),
            Sentence(text="{pronoun} bears {aperture}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
        ),
    ),
    # A ghost: a shape made of a substance; nothing carried.
    "spirit": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        omits=frozenset({"armament", "sensors"}),
        detail_cap=9,
        templates={"material": "{a_value}"},
        detail_priority=("form", "subkind", "material", "primary_color", "emitters", "aperture"),
        detail_rotation_slots=1,
        detail_rotation={"appendages": 1.0, "surface_detail": 0.8, "extras": 0.6, "markings": 0.5,
                         "accent_color": 0.3},
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            # Every spirit material is a garment: "made of soot-stained wedding dress" was
            # neither English nor a picture (Round XXXII).
            Sentence(text="{pronoun} appears as {form}[, draped in {material}]."),
            Sentence(text="{pronoun} {pronoun_copula} draped in {material}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{pronoun} shows {surface_detail}."),
            Sentence(text="{pronoun} features {appendages}."),
            Sentence(text="{pronoun} clutches {extras}."),
            # emitters and aperture used to share one clause ("bears a flame
            # and a mouth"), which read as the light coming from the mouth --
            # a glowing maw where none was drawn. Split so a light source is
            # never grammatically anchored to an opening.
            Sentence(text="{pronoun} glimmers with {emitters}."),
            Sentence(text="{pronoun} bears {aperture}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
        ),
    ),
    # A cryptid or an eldritch horror: a body built from parts.
    "creature": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        detail_cap=12,
        detail_priority=("form", "subkind", "material", "primary_color", "appendages", "sensors",
                         "aperture", "scale"),
        detail_rotation_slots=1,
        detail_rotation={"armament": 1.0, "markings": 0.8, "emitters": 1.0, "extras": 0.5,
                         "surface_detail": 0.8, "accent_color": 0.3},
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} has {form}[, covered in {material}]."),
            Sentence(text="{pronoun} {pronoun_copula} covered in {material}."),
            Sentence(text="{pronoun} {pronoun_copula} {primary_color}."),
            Sentence(text="{pronoun} shows {surface_detail}."),
            Sentence(text="{pronoun} features {appendages, armament, sensors, extras}."),
            # Split for the same reason as the spirit archetype above: joined,
            # an inner light read as glowing out of the maw beside it.
            Sentence(text="{pronoun} glimmers with {emitters}."),
            Sentence(text="{pronoun} bears {aperture}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
        ),
    ),
    # A person: a cultist, a stalker, a survivor.
    "figure": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        omits=frozenset({"scale"}),
        detail_cap=10,
        templates={"material": "{a_value}"},
        detail_priority=("form", "subkind", "material", "primary_color", "aperture", "armament"),
        # Round XVI: ``extras`` moved out of the fixed head and into rotation,
        # alongside ``emitters`` -- both used to be near-guaranteed on every
        # figure, so a survivor drew a weapon, a lantern and a first-aid kit in
        # the same clause. They now compete for the same rotation slots as
        # fantasy and sci-fi already do, and ``emitters`` gets its own
        # sentence instead of piling into "carry" -- fantasy's exact pattern.
        detail_rotation_slots=2,
        detail_rotation={"emitters": 1.0, "extras": 1.0, "appendages": 0.8, "surface_detail": 0.8,
                         "markings": 0.6, "sensors": 0.5, "accent_color": 0.4},
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} have {form} and wear {material}."),
            Sentence(text="{pronoun} wear {material}."),
            Sentence(text="{pronoun} have {form}."),
            Sentence(text="{possessive} clothing is {primary_color}."),
            Sentence(text="{pronoun} show {surface_detail}."),
            # Joined, "mud-spattered hems and funeral-purple accents" drew
            # purple splashed on the coat; apart, the accent is a trim.
            Sentence(text="{possessive} clothing bears {markings}."),
            Sentence(text="{possessive} clothing has {accent_color}."),
            Sentence(text="{pronoun} carry {armament, extras}."),
            Sentence(text="{pronoun} wear {appendages}."),
            Sentence(text="{possessive} features include {sensors}."),
            # Split, the same reason as the other archetypes below: joined,
            # a held light (a candle, a lantern) read as glowing out of the
            # mouth beside it instead of held in the hand.
            # "They glimmer with a headlamp" put the lamp on top of a stake (#1267).
            Sentence(text="{pronoun} light their way with {emitters}."),
            Sentence(text="{pronoun} show {aperture}."),
        ),
        **_THEY,
    ),
    # A cursed keepsake: it rests on something.
    "object": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        omits=frozenset({"armament"}),
        detail_cap=8,
        detail_priority=("form", "subkind", "material", "extras", "primary_color", "sensors"),
        detail_rotation_slots=1,
        detail_rotation={"surface_detail": 1.0, "markings": 1.0, "aperture": 0.8,
                         "appendages": 0.6, "emitters": 0.6, "accent_color": 0.3},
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
            Sentence(text="{pronoun} has {sensors, appendages}."),
            Sentence(text="{pronoun} glimmers with {emitters}."),
            Sentence(text="{pronoun} bears {aperture}."),
        ),
    ),
    # A house, a chapel, a ride: a silhouette.
    "place": Archetype(
        head_phrase=_SELF_NAMING_HEAD,
        omits=frozenset({"sensors", "armament"}),
        detail_cap=8,
        detail_priority=("form", "subkind", "material", "primary_color", "scale", "condition",
                         "appendages"),
        detail_rotation_slots=1,
        detail_rotation={"surface_detail": 1.0, "aperture": 1.0, "emitters": 0.8, "markings": 0.6,
                         "extras": 0.6, "accent_color": 0.3},
        sentences=(
            Sentence(text="{subject} {copula} {situation}."),
            Sentence(text="{subject}."),
            Sentence(text="{pronoun} is built as {form}[, made of {material}]."),
            Sentence(text="{pronoun} is built of {material}."),
            Sentence(text="{possessive} walls are {primary_color}."),
            Sentence(text="{pronoun} shows {surface_detail}."),
            Sentence(text="{pronoun} features {appendages, extras}."),
            Sentence(text="{pronoun} glimmers with {emitters}."),
            Sentence(text="{pronoun} bears {aperture}."),
            Sentence(text="{pronoun} {pronoun_copula} marked with {markings, accent_color}."),
        ),
    ),
    # The stranger's grammar, for a foreign-genre entity wired into a horror scene.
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
            Sentence(text="{pronoun} glimmers with {emitters}."),
            Sentence(text="{pronoun} bears {aperture}."),
        ),
    ),
}

#: The dead in clothes: "clad in a torn hospital gown". The mummy and the bog body are
#: clad in a substance, which takes no article.
ARCHETYPES["garbed dead"] = replace(ARCHETYPES["dead"], templates={"material": "{a_value}"})
#: A hearse, a train, a ferry: a haunted place with bodywork for walls.
ARCHETYPES["vehicle"] = replace(ARCHETYPES["place"], sentences=tuple(
    Sentence(text="{possessive} bodywork is {primary_color}.") if "walls are" in s.text else s
    for s in ARCHETYPES["place"].sentences
))

#: An object that attacks: "It rests on a dusty shelf" and four more sentences of detail turned the
#: victim the act names back into a photograph of a television, so it says its form and one thing more.
ARCHETYPES["menace"] = replace(
    ARCHETYPES["object"], omits=frozenset({"armament", "extras"}), detail_cap=6,
    detail_priority=("form", "subkind", "material", "primary_color"),
    sentences=tuple(s for s in ARCHETYPES["object"].sentences if "rests on" not in s.text),
)
ARCHETYPES["plant"] = replace(ARCHETYPES["creature"], detail_cap=8)
ARCHETYPES["she figure"] = feminine(ARCHETYPES["figure"])
ARCHETYPES["he figure"] = masculine(ARCHETYPES["figure"])

ARCHETYPE_OF_KIND: dict[str, str] = {
    "undead": "dead", "spirit": "spirit", "cryptid": "creature", "eldritch horror": "creature",
    "mortal": "figure", "cursed object": "object", "haunted place": "place", "swarm": "creature",
}
ARCHETYPE_OF_SUBKIND: dict[str, str] = {
    **{v: "garbed dead" for v in SUBKIND_POOLS["undead"] if v not in ("mummy", "bog body")},
    **{v: "vehicle" for v in SUBKIND_GROUPS["phantom vehicle"]},
    "doppelganger": "figure", "strangling thorn vine": "plant", "bog witch": "she figure",
    "living marionette": "menace", "sinister clown": "he figure", "mirror-faced polyhedron": "menace",
}


# ---------------------------------------------------------------------------
# Spoken forms, motifs, prose
# ---------------------------------------------------------------------------

def _hyphenated(tokens) -> dict[str, str]:
    return {token: token.replace(" ", "-") for token in tokens if " " in token}


_SPOKEN_ENVIRONMENT: dict[str, str] = {
    "funeral parlour": "funeral parlour lined with open coffins",
    "old operating theatre": "decaying surgical theatre with an iron operating table at its centre and steep tiers of wooden benches around it",
    "slaughterhouse cold store": "slaughterhouse cold store hung with rows of steel hooks",
    "padded asylum cell": "padded cell with torn and clawed walls",
    "candlelit seance parlour": "candlelit parlour set for a seance around a table",
    # Said plainly it rendered as a furnished room with a picture hanging in mid-air.
    "void of drifting furniture": "endless black void with old furniture drifting in it",
    # Said plainly it drew a snowy lake surface with the thing breaking through (#1302).
    "frozen lake bed": "flooded lake bed beneath a sheet of ice",
    # "turned upside down" also hung the people in it from the ceiling.
    "upside-down manor hall": "manor hall with its chairs and tables hanging upside down from the ceiling",
    "endless staircase over a black void": "endless stone staircase winding over a black void",
}

_SPOKEN_SUBKIND: dict[str, str] = {
    **{value: value for pool in SUBKIND_POOLS.values() for value in pool},
    # A bare word a model draws as something else.
    "ghoul": "grey-skinned ghoul",
    "bog body": "risen bog body",
    # A bare "mummy" is a mother in half the English a model has read.
    "mummy": "bandage-wrapped mummy",
    "ghost": "ghost apparition",
    "poltergeist": "poltergeist spirit",
    "werewolf": "snarling werewolf",
    # "puzzle" drew a jigsaw (#899), and a bare "box" a cabinet; a hound read as a pet dog (#907).
    "hellish black hound": "black hellhound",
    # A "murder" is a killing and a "set" a stage; a double needs its menace.
    "murder of crows": "great flock of crows",
    "doppelganger": "uncanny doppelganger",
    "strangling thorn vine": "strangling mass of thorned vines",
    "gargoyle": "living stone gargoyle",
    "headless horseman": "headless horseman",
    # Bare "marionette" was drawn as a wooden skeleton or a toy on a table.
    "living marionette": "life-sized wooden puppet",
    # Nothing said ghost: a burnt-out locomotive in the rain is only a wreck.
    "ghost train": "transparent ghostly steam train",
    "ghost ferry": "rotting ghost ferry",
    "lantern-bearing drowned sailor": "drowned sailor ghost holding up a lantern",
    "ink-dripping phantom": "ghost of dripping black ink",
    "static-flickering apparition": "ghost broken into bands of grey television static",
    "porcelain-masked leviathan": "masked leviathan",
    "mass of crawling porcelain hands": "swarm of crawling porcelain doll hands",
}

SPOKEN: dict[str, dict[str, str]] = {
    "subkind": _SPOKEN_SUBKIND,
    "environment": _SPOKEN_ENVIRONMENT,
    "situation": {
        "praying quietly by candle stub": "praying on their knees beside a candle stub",
        "laying out cards by candle stub": "laying out cards beside a candle stub",
        # "a carcass" drew a hanging rag.
        "gutting a carcass strung up on a hook": "gutting a dead deer strung up by its hind legs",
        # The imp was drawn holding the crucifix it laughs at; a wall is not in every place.
        "laughing as a crucifix blackens in front of it":
            "laughing as the crucifix a trembling priest holds up blackens",
    },
    # "sheet" drew a bedsheet ghost with two eyeholes.
    "material": {"grave-soiled winding sheet": "grave-soiled burial gown"},
    "extras": {"bolt-action hunting rifle": "bolt-action hunting rifle slung across the back"},
    "primary_color": _hyphenated(PRIMARY_COLOR_POOL),
    "accent_color": _hyphenated(ACCENT_COLOR_POOL),
    "emitter_color": _hyphenated(EMITTER_COLOR_POOL),
}

MOTIFS: dict[str, tuple[str, ...]] = {
    "blood": ("blood", "bloodied", "bloodstained"),
    "rot": ("rot", "rotting", "mould", "decay"),
    "bone": ("bone", "skull", "skeleton"),
    "water": ("water", "drowned", "sodden", "flooded"),
}

PROSE = ProseSpec(
    scene_order=("environment", "entities", "relations"),
    narrative_mode=True,
    environment_sentence="A horror scene set in {a_value}",
    # A surface is stood on: "set in a glacier plain" is wrong English.
    environment_sentences={
        **dict.fromkeys((
            "windswept moor of standing stones",
            "drowned village shoreline",
            "rotting fishing pier",
            "black lake shore",
            "empty small-town main street",
            "flooded suburban street",
            "highway jammed with abandoned cars",
            "derelict subway platform",
            "abandoned theatre stage",
            "endless staircase over a black void",
            "sunken salt-marsh causeway",
            "collapsed stone breakwater",
            "snow-drifted hillside cemetery",
            "abandoned plague pit mound",
        ), "A horror scene set on {a_value}"),
        **dict.fromkeys((
            "flooded quarry edge",
            "military roadblock on an empty highway",
            "derelict roadside motel",
            "stagnant canal lock",
            "deserted highway rest stop",
            "columbarium wall of cracked niches",
        ), "A horror scene set at {a_value}"),
    },
    scene_field_moves={"staging": "lead", "aspect": "environment"},
    environment_staging=(
        ("submerged", ", deep underwater"),
    ),
    context_sentences=(
        Sentence(text="Behind {pronoun_object} is {a_context}."),
        Sentence(text="{a_context} is visible behind {pronoun_object}."),
        Sentence(text="The background shows {a_context}."),
        Sentence(text="Beyond {pronoun_object}, {a_context} is visible."),
        Sentence(text="In the distance, {a_context} is visible.", needs=frozenset({"vast"})),
        Sentence(text="Further back, {a_context} is visible.", needs=frozenset({"vast"})),
        Sentence(text="In the foreground is {a_context}.", traits=frozenset({"near-prop"})),
        Sentence(text="Close at hand in the foreground is {a_context}.",
                 traits=frozenset({"near-prop"})),
    ),
    scene_frame="A horror scene",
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
        POOL_DEFAULT_KEY: HeadPhrase(noun=("subkind", "kind"), modifiers=("scale", "condition", "variant")),
    },
    detail_priority=(
        "form", "subkind", "material", "primary_color", "condition", "variant", "scale", "aperture",
        "sensors", "armament", "appendages", "emitters", "markings", "surface_detail",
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

# Rain came indoors with a "rain-soaked" coat (#579, #629).
_RAIN = frozenset({"sky"})
VALUE_NEEDS.setdefault("material", {}).update({
    "rain-soaked trench coat": _RAIN, "rain-soaked cassock": _RAIN,
})
VALUE_NEEDS.setdefault("condition", {})["rain-soaked"] = _RAIN
VALUE_NEEDS.setdefault("surface_detail", {})["rain-soaked clothing"] = _RAIN
# Candles, dust, ivy and wind on the floor of a drowned church: acts that take
# place in air, and said so only in their words.
for _v in (
    "sniffing the air like an animal",
    "sniffing the air hungrily",
    "rushing forward in a sudden gust of cold air",
    "hovering motionless in the air",
    "tasting the air with a dozen tongues",
    "smashing a lantern at their feet",
    "setting down a single candle",
    "burning herbs in an iron bowl",
    "laying out cards by candle stub",
    "praying quietly by candle stub",
    "belching dust from within",
    "showing a single candle burning behind one pane",
    "swallowed by creeping ivy",
    "trailing a thin curl of chimney smoke",
    "creaking in a steady wind",
    "sagging under heavy rain",
):
    VALUE_NEEDS[SITUATION_FIELD][_v] = VALUE_NEEDS[SITUATION_FIELD].get(_v, frozenset()) | frozenset({"air"})
# #636 a poltergeist hurled dishes "across the room" on a fishing pier.
VALUE_NEEDS[SITUATION_FIELD].update({
    "hurling dishes across the room": frozenset({"room", "structure"}),
    "stacking chairs into a crooked tower": frozenset({"room", "structure"}),
})
# #644 floral wallpaper in a flesh-walled chamber: its walls are flesh, and
# furniture belongs in the rooms of the otherworld that have any.
PLACE_AFFORDANCES["flesh-walled chamber"] = PLACE_AFFORDANCES["otherworld"] - {"room"}
# A drowned place is ``aqueous``, the shared trait word another genre's fire
# creature refuses: a fire elemental burned in a drowned church nave (#597).
_add_traits(ENVIRONMENT_FIELD, {v: ("aqueous",) for v in _ENV_UNDERWATER})
# #637 a stuffed body on a post stays on its post.
VALUE_STANCES["form"]["sagging stuffed body on a post"] = frozenset({"rests"})

# #579 a lantern-bearing warden with a rifle as well.
# #641 a stalker "smashing a lantern at their feet" with a lit lantern in hand.
_add_traits(SITUATION_FIELD, {"smashing a lantern at their feet": ("lantern-act",)})
_add_traits(SITUATION_FIELD, {v: ("firearm",) for v in (
    "checking a bolt-action rifle with shaking hands", "loading shells into a shotgun",
)})
_add_traits("emitters", {v: ("lantern-light",) for v in ("hooded lantern", "guttering candle")})
# #640 a slumbering amalgam screaming with its maw open.
_add_traits("aperture", {v: ("gaping",) for v in ("ring-shaped toothed maw", "gaping mouth")})

TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("lantern-hand", "firearm"),
    ("lantern-act", "lantern-light"),
    ("lantern-hand", "lantern-act"),
    ("inactive", "gaping"),
)
TRAIT_REASONS.update({
    "lantern-hand|firearm": "one hand holds the lantern, and a rifle needs two",
    "lantern-act|lantern-light": "the lantern being smashed is the only one",
    "lantern-hand|lantern-act": "the warden does not smash the lantern they are named for",
    "inactive|gaping": "a slumbering thing keeps its maw shut",
})


# ---------------------------------------------------------------------------
# Round XXIV -- the 924 morning batch
# ---------------------------------------------------------------------------

# A swarm needs air to crawl in; a guest swarm is never placed underwater.
_SUBKIND_NEEDS.update({v: frozenset({"air"}) for v in SUBKIND_GROUPS["vermin"]})
_SUBKIND_NEEDS.update({
    "lantern-bearing drowned sailor": frozenset({"water", "air"}),
    **dict.fromkeys(("ink-dripping phantom", "static-flickering apparition",
                     "mirror-faced polyhedron"), frozenset({"air"})),
    "porcelain-masked leviathan": frozenset({"vast"}),
})
# A vampire's velvet and cloak drew dry underwater (a known gap since round XIX).
_SUBKIND_NEEDS.update({v: frozenset({"air"}) for v in SUBKIND_GROUPS["bloodsucker"]})
# #762 a vampire on a mortuary slab in a carnival fairground.
VALUE_NEEDS[SITUATION_FIELD]["lying still on a mortuary slab"] = frozenset({"structure", "room"})
VALUE_NEEDS[SITUATION_FIELD].update({
    "closing in around a guttering candle stub as its flame dies": frozenset({"air"}),
    "pouring over a fallen lantern and snuffing it out": frozenset({"air"}),
    "pouring black smoke from every broken pane": frozenset({"air"}),
})
_add_traits(ENVIRONMENT_FIELD, {"void of drifting furniture": ("open-void",)})
_add_traits("extras", {v: ("wall-backdrop",) for v in (
    "dusty shelf", "dusty ledge",
)})
# A "scorched" spirit board at the bottom of a lake.
_add_traits("condition", {v: ("combustion",) for v in ("scorched", "burnt-out")})
_add_traits("markings", {"scorch marks": ("combustion",)})
_add_traits("scale", {v: ("big-scale",) for v in ("large", "hulking", "towering", "gargantuan")})
# #778 an occult scholar gutting a carcass with an iron cane.
_add_traits(SITUATION_FIELD, {v: ("blade-work",) for v in (
    "gutting a carcass strung up on a hook", "hacking through a limb with three heavy strokes",
    "wiping a bloodied blade clean", "sharpening a blade on a whetstone", "sharpening a stained cleaver",
    "carving a symbol into bare flesh", "carving a sigil into a door", "raising a ritual dagger overhead",
)})
_add_traits("armament", {v: ("blunt-held",) for v in (
    "iron cane", "iron crowbar", "wooden stake", "silver crucifix", "shotgun", "iron chain whip",
    "broken shovel", "pitchfork", "iron hook", "rusted meat hook",
)})
# #780 a hooded cultist with a headlamp, dragging a sack with a dagger and keys in hand;
# #839 a hooded executioner in a hooded mantle and a burlap sack mask.
_add_traits("subkind", {v: ("head-covering",) for v in ("hooded cultist", "hooded executioner")})
_add_traits("aperture", {v: ("head-covering",) for v in ("hood pulled low over the face", "burlap sack mask")})
_add_traits("appendages", {v: ("head-covering",) for v in ("hooded mantle", "deep hood", "wide-brimmed hat")})
_add_traits("material", {"hooded ritual robe": ("head-covering",)})
_add_traits("emitters", {"headlamp": ("head-covering",)})
_add_traits(SITUATION_FIELD, {v: ("both-hands-act",) for v in (
    "dragging a heavy sack", "dragging a bloodied sack", "dragging a disembowelled body by its ankles",
    "praying quietly by candle stub", "kneeling in prayer with head bowed", "laying out cards by candle stub",
    "bandaging a bleeding arm", "barricading a door",
)})
_add_traits("armament", {v: ("carried-weapon",) for v in ARMAMENT_POOLS["cult"] + ARMAMENT_POOLS["stalker"]})
_add_traits("extras", {v: ("held-item",) for v in ("ring of old iron keys", "burlap sack", "stained rag",
                                                    "empty tin cup")})
# #824 a timber mill tower built of moss-streaked stone.
_add_traits("form", {v: ("timber-built",) for v in (
    "timber mill tower with broken sails", "two-storey clapboard house", "log house with a stone chimney",
    "steepled wooden meeting house",
)})
_add_traits("form", {v: ("stone-built",) for v in (
    "stone windmill tower", "squat stone light tower", "roofless stone nave", "stone shell with a collapsed roof",
    "squat stone tomb with iron doors", "columned marble tomb",
)})
_add_traits("form", {v: ("metal-built",) for v in (
    "rusted swing carousel on a steel frame", "stalled ferris wheel on a steel frame",
)})
_add_traits("material", {v: ("timber-material",) for v in ("weathered clapboard", "rotting timber")})
_add_traits("material", {v: ("masonry-material",) for v in (
    "moss-streaked stone", "blackened brick", "weathered marble",
)})
_add_traits("material", {v: ("metal-material",) for v in ("rust-streaked steel",)})

TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("open-void", "wall-backdrop"),
    ("aqueous", "combustion"),
    ("inherently-small", "big-scale"),
    ("inherently-large", "small-scale"),
    ("blade-work", "blunt-held"),
    ("head-covering", "head-covering"),
    ("both-hands-act", "held-item"),
    ("both-hands-act", "hand-occupying"),
    ("timber-built", "masonry-material"),
    ("timber-built", "metal-material"),
    ("stone-built", "timber-material"),
    ("stone-built", "metal-material"),
    ("metal-built", "masonry-material"),
)
TRAIT_REASONS.update({
    "open-void|wall-backdrop": "nothing stands behind a thing drifting in the void",
    "aqueous|combustion": "nothing is freshly scorched under water",
    "inherently-small|big-scale": "a small likeness is never large",
    "inherently-large|small-scale": "a life-sized likeness is never small",
    "both-hands-act|hand-occupying": "both hands are busy, so neither holds a light",
    "blade-work|blunt-held": "cutting is done with a blade, not a cane or a crowbar",
    "head-covering|head-covering": "one hood, hat, mask or lamp on one head",
    "both-hands-act|held-item": "both hands are busy with the act",
    "timber-built|masonry-material": "a timber building is not built of stone",
    "timber-built|metal-material": "a timber building is not built of steel",
    "stone-built|timber-material": "a stone building is not built of clapboard",
    "stone-built|metal-material": "a stone building is not built of steel",
    "metal-built|masonry-material": "a steel frame is not built of stone",
})
# 0.8.0 render test (fantasy): a resting revenant "carries" an axe that renders
# floating beside it. The dead and the bloodsucker at rest hold nothing; an
# effigy's sickle is part of the figure and stays.
_add_traits("armament", {v: ("held-weapon",) for key in (
    "_default", "undead", "bloodsucker", "skeletal dead",
) for v in ARMAMENT_POOLS[key]})
# The same weapons are carried, so an act that fills both hands puts them away: a
# bone revenant "clawing at a boarded-up window" with a rusted sword grew a third arm.
_add_traits("armament", {v: ("carried-weapon",) for key in (
    "_default", "undead", "bloodsucker", "skeletal dead",
) for v in ARMAMENT_POOLS[key]})
_add_traits(SITUATION_FIELD, {v: ("both-hands-act",) for v in (
    "clawing at a boarded-up window", "clawing at the glass of a car with a terrified woman trapped inside",
    "clawing its way up out of a grave", "clawing open its own stitched-shut abdomen", "cracking open a ribcage",
    "dragging a bloodied body by one ankle", "lunging with grasping hands", "pushing aside a toppled headstone",
    "scratching slowly at a door", "dragging itself out through the shattered windshield of a wrecked car",
    "clawing at spiders crawling over their face",
)})
_add_traits(SITUATION_FIELD, {v: ("dormant-act",) for v in DORMANT_ACTS})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (("dormant-act", "held-weapon"),)
TRAIT_REASONS["dormant-act|held-weapon"] = "a thing at rest is not carrying a weapon"
# 0.8.0 render test: a doll's "standing figure in a lace dress" was drawn with
# "sitting with a kitchen knife in its lap". A form that names a posture gives
# way to an act that names another.
_FORM_POSTURES = {
    "stand": ("standing figure in a lace dress", "standing figure on a wooden stand",
              "stiff upright frame with crossed arms"),
    "sit": ("seated figure in a tiny suit", "seated figure with a cracked face", "slumped figure in a christening gown",
            "slumped figure with a hinged jaw", "slumped body of tied straw"),
    "lie": ("curled foetal frame",),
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
# Round XXV -- the 924 noon batch
# ---------------------------------------------------------------------------

# #968 a priest backing away with a flashlight raised under a lit headlamp.
_add_traits(SITUATION_FIELD, {v: ("hand-light-act",) for v in (
    "backing away with a flashlight raised", "shining a flashlight into the dark",
    "searching a dark room by flashlight",
)})
_add_traits("emitters", {"headlamp": ("worn-light",)})
# #971 a brick hall with a squat tower, built of weathered marble.
_add_traits("form", {"brick hall with a squat tower": ("brick-built",)})
_add_traits("material", {v: ("dressed-stone",) for v in ("weathered marble", "moss-streaked stone")})
# #1098 a clown-faced funhouse front with a painted clown face as well.
_add_traits("form", {"clown-faced funhouse front": ("clown-face",)})
_add_traits("appendages", {"peeling painted clown face": ("clown-face",)})
# #1104 a trail of slime pooled under an amalgam at the bottom of a lake.
VALUE_NEEDS.setdefault("extras", {})["trail of glistening slime"] = frozenset({"air"})

# #899 a hand-sized cursed box set in an open dune sea was drawn the size of a
# house: an open landscape has nothing at hand's height to set it on or against.
_add_traits(ENVIRONMENT_FIELD, {
    place: ("open-landscape",)
    for band, places in ENVIRONMENT_BANDS.items() for place in places
    if {"vast", "ground"} <= PLACE_AFFORDANCES.get(place, PLACE_AFFORDANCES.get(band, frozenset()))
    and not {"structure", "room"} & PLACE_AFFORDANCES.get(place, PLACE_AFFORDANCES.get(band, frozenset()))
})
_add_traits("subkind", {v: ("keepsake-object",) for v in SUBKIND_GROUPS["keepsake"]})

TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("hand-light-act", "worn-light"),
    ("hand-light-act", "hand-occupying"),
    ("clown-face", "clown-face"),
    ("brick-built", "dressed-stone"),
    ("open-landscape", "keepsake-object"),
)
TRAIT_REASONS.update({
    "hand-light-act|worn-light": "one light: a flashlight in hand or a lamp on the head",
    "hand-light-act|hand-occupying": "the flashlight is the light in hand",
    "clown-face|clown-face": "one painted clown face on one front",
    "brick-built|dressed-stone": "a brick hall is built of brick",
    "open-landscape|keepsake-object": "a hand-sized keepsake in an open landscape is drawn house-sized",
})

# 1003 render test (sceneweaver103): a skeleton dragging entrails drew a chain; a
# plague victim with charms drew a mummy hung with bones.
_add_traits(SITUATION_FIELD, {v: ("flesh-intact",) for v in (
    "dragging a trail of spilled entrails behind it", "clawing open its own stitched-shut abdomen",
    # 0.8.0: a walking skeleton "tearing into raw meat with its teeth" -- nothing to swallow with.
    "tearing into raw meat with its teeth", "tearing a strip of flesh loose with its teeth",
    "feeding hunched over a fresh kill",
)})

# Round XXVIII (sceneweaver103): a survivor held a crucifix up with a crowbar in
# one hand and a rifle in both; a plague doctor set down a candle with a lantern
# in one hand and a cane in the other. A person has two hands: an act that holds
# one thing up takes one, so it leaves no room for a two-handed weapon, a lantern
# or a held item, and a carried weapon leaves no room for a second, firearm.
_add_traits(SITUATION_FIELD, {v: ("one-hand-act",) for v in (
    "holding up a crucifix", "backing away with a crucifix raised",
    "raising a crucifix toward something in the dark", "setting down a single candle",
    "sprinkling holy water from a small flask", "clutching a rosary with white knuckles",
    "holding a lantern high to search the dark", "dragging a heavy sack", "dragging a bloodied sack",
)})
_add_traits(SITUATION_FIELD, {"dragging a disembowelled body by its ankles": ("two-handed-weapon",)})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("one-hand-act", "two-handed-weapon"),
    ("one-hand-act", "hand-occupying"),
    ("one-hand-act", "held-item"),
)
TRAIT_REASONS.update({
    "one-hand-act|two-handed-weapon": "one hand is busy with the act, a two-handed weapon needs both",
    "one-hand-act|hand-occupying": "one hand is busy with the act, the other holds the light",
    "one-hand-act|held-item": "one hand is busy with the act, the other holds a weapon or an item",
})

# #48 moss-streaked stone and black mould in an abandoned desert mining town.
_add_traits(ENVIRONMENT_FIELD, {"abandoned desert mining town": ("arid-place",)})
_add_traits("material", {"moss-streaked stone": ("damp-surface",)})
_add_traits("surface_detail", {"creeping black mould": ("damp-surface",)})
_add_traits("condition", {"damp-blotched": ("damp-surface",)})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (("arid-place", "damp-surface"),)
TRAIT_REASONS.update({"arid-place|damp-surface": "moss and mould do not grow in a desert"})

# Round XXIX -- a fallout shelter is a room under the ground, too small for something huge.
_add_traits(ENVIRONMENT_FIELD, {"concrete fallout shelter": ("interior-place",)})

# ---------------------------------------------------------------------------
# 0.8.0 -- what placement and place state need of the place, and what they rule out
# ---------------------------------------------------------------------------

OMITTED_POOLS = OMITTED_POOLS | frozenset(
    ("variant", key) for key, values in VARIANT_POOLS.items() if not values and key in KINDS
)


def _needing(values: "tuple[str, ...]", needs: "set[str]") -> "dict[str, frozenset[str]]":
    return {value: frozenset(needs) for value in values}


#: Every placement and state declares its need, so a value authored under two keys
#: never takes the union of their defaults.
VALUE_NEEDS["staging"] = {
    **_needing(_STG_SOME, set()),
    **_needing(_STG_WILDS[len(_STG_SOME):], {"ground", "life"}),
    "far off across the open ground": frozenset({"ground", "vast"}),
    "on a low rise in the distance": frozenset({"ground", "vast"}),
    "beside a lone standing stone": frozenset({"ground", "structure"}),
    "deep among the cornstalks": frozenset({"ground", "life"}),
    "at the far edge of the field": frozenset({"ground", "life"}),
    "beside a leaning scarecrow post": frozenset({"ground", "life"}),
    "half-hidden among the tall stalks": frozenset({"ground", "life"}),
    **_needing(_STG_GRAVES[len(_STG_SOME):], {"grave", "ground"}),
    "beneath a gnarled yew tree": frozenset({"grave", "ground", "life"}),
    **_needing(_STG_SHORE[len(_STG_SOME):], {"shoreline"}),
    "at the far end of the pier": frozenset({"shoreline", "structure"}),
    "beside a coil of rotten rope": frozenset({"shoreline", "structure"}),
    "at the edge of the boards": frozenset({"shoreline", "structure"}),
    "beside a broken railing": frozenset({"shoreline", "structure"}),
    **_needing(_STG_DEEP[len(_STG_SOME):], {"submerged"}),
    **_needing(_STG_TOWN[len(_STG_SOME):], {"road", "structure"}),
    "beside a shuttered ticket booth": frozenset({"fairground"}),
    "at the far end of the midway": frozenset({"fairground"}),
    "beneath a stalled ride": frozenset({"fairground"}),
    "beside a toppled game stall": frozenset({"fairground"}),
    **_needing(_STG_ROOM, {"room", "structure"}),
    "at the foot of the stairs": frozenset({"room", "structure", "stairs"}),
    **_needing(_STG_HALL, {"structure", "hall"}),
    **_needing(_STG_PLATFORM, {"structure", "tracks"}),
    **_needing(_STG_CARRIAGE[:-1], {"structure", "carriage"}),
    **_needing(_STG_TUNNEL[len(_STG_SOME):], {"structure", "dark"}),
    "at the far end of the space": frozenset({"vast"}),
}
VALUE_NEEDS["aspect"] = {
    **_needing(_ASP_SKY, {"sky"}),
    "under a fresh fall of snow": frozenset({"sky", "ground"}),
    **_needing(_ASP_SEASON, {"ground", "life"}),
    "scorched by a recent wildfire": frozenset({"ground", "life"}),
    "rimed with fresh frost": frozenset({"sky", "ground"}),
    "with freshly dug earth between the graves": frozenset({"grave", "ground"}),
    "overgrown with brambles": frozenset({"grave", "life"}),
    "scattered with wilted funeral flowers": frozenset({"grave"}),
    "strewn with washed-up debris": frozenset({"shoreline"}),
    "littered with dead fish": frozenset({"shoreline"}),
    "half-swallowed by a rising tide": frozenset({"shoreline"}),
    "strewn with abandoned belongings": frozenset({"road"}),
    "littered with broken glass": frozenset({"road", "structure"}),
    "barricaded with overturned cars": frozenset({"road"}),
    "deserted after an evacuation": frozenset({"road", "structure"}),
    **_needing(_ASP_ROOM, {"room", "structure"}),
    **_needing(_ASP_TUNNEL, {"structure", "dark"}),
    **_needing(_ASP_DEEP, {"submerged"}),
    **_needing(_ASP_OTHER, {"room", "structure"}),
    "blanketed in thick drifting ash": frozenset({"sky", "ground"}),
    "slick with black frost": frozenset({"sky", "ground"}),
    "under a swarm of circling crows": frozenset({"sky"}),
    "strewn with overturned folding chairs": frozenset({"room", "structure"}),
}
# A town's fallen leaves come from street trees, not the wilds' undergrowth.
VALUE_NEEDS["aspect"]["carpeted in fallen leaves"] = frozenset({"ground"})
#: Named for what fell on the place, not for a feature it needs; the needs are declared.
AFFORDANCE_ALLOWLIST = AFFORDANCE_ALLOWLIST | frozenset({
    "under a fresh fall of snow", "rimed with fresh frost", "with freshly dug earth between the graves",
    "slick with black frost",
})

#: An act that leaves the ground cannot be done beside a boulder. A spirit drifting
#: among the headstones is a staple, so floating is not off the ground here.
_OFF_GROUND = frozenset({"flies", "swims"})
_add_traits(SITUATION_FIELD, {
    value: ("off-ground",) for value, stances in VALUE_STANCES[SITUATION_FIELD].items()
    if stances and stances <= _OFF_GROUND
})
_add_traits("staging", {
    value: ("ground-staging",) for value, needs in VALUE_NEEDS["staging"].items()
    if needs & {"ground", "grave", "road", "room"}
})
_STG_COVER = (
    "beside a lone dead tree", "beside a fallen trunk", "beside a moss-covered boulder",
    "beside a crumbling tomb", "beneath a gnarled yew tree", "beside an overturned boat",
    "beside a sunken beam", "in a shop doorway", "beside a rusted car", "just inside the doorway",
    "in a far corner of the room", "in a niche in the wall", "beside a lone standing stone",
    "beside a leaning scarecrow post", "half-hidden among the tall stalks", "beside a coil of rotten rope",
    "beside a broken railing", "beside a shuttered ticket booth", "beneath a stalled ride",
    "beside a toppled game stall",
)
_add_traits("staging", {value: ("cover-staging",) for value in _STG_COVER})
_add_traits("kind", {"haunted place": ("big-kind",)})
_add_traits("subkind", {"bone-and-sinew colossus": ("big-kind",)})
_add_traits("aspect", {v: ("weather-aspect",) for v in _ASP_SKY})
_add_traits("aspect", {v: ("wet-aspect",) for v in (
    "at night in the rain", "in driving rain", "in a cold drizzle", "under a fresh fall of snow", "rimed with fresh frost",
)})
_add_traits("aspect", {"blanketed in thick drifting ash": ("ash-aspect",)})
_add_traits("environment", {v: ("snow-place",) for v in ("snowbound pine woods", "snow-drifted hillside cemetery")})
_add_traits("aspect", {v: ("season-aspect",) for v in _ASP_SEASON + ("overgrown with brambles",)})
_add_traits("aspect", {"scorched by a recent wildfire": ("scorch-blackened",)})
_add_traits("aspect", {v: ("snowless-aspect",) for v in (
    "at night in the rain", "in driving rain", "in a cold drizzle", "carpeted in fallen leaves",
    "scorched by a recent wildfire",
)})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("off-ground", "ground-staging"),
    ("large-scale", "cover-staging"),
    ("big-kind", "cover-staging"),
    ("arid-place", "wet-aspect"),
    ("snow-place", "ash-aspect"),
    ("snow-place", "snowless-aspect"),
    ("arid-place", "season-aspect"),
)
TRAIT_REASONS.update({
    "off-ground|ground-staging": "a subject in flight or swimming is not standing beside a landmark",
    "large-scale|cover-staging": "a huge subject is not screened by a boulder or a doorway",
    "big-kind|cover-staging": "a building is not screened by a boulder or a doorway",
    "arid-place|wet-aspect": "a desert town is not under rain, snow or frost",
    "snow-place|ash-aspect": "deep snow hides the ash",
    "snow-place|snowless-aspect": "deep snow is neither rained on, leaf-strewn nor burnt",
    "arid-place|season-aspect": "a desert town has no trees to drop leaves or branches",
})

# A carnival ride "banging its shutters", a mausoleum with a smoking chimney: the acts every
# haunted place shares name parts that not every place has.
_WINDOWLESS = ("rusted carnival ride", "family mausoleum")
_add_traits("subkind", {v: ("windowless-type",) for v in _WINDOWLESS})
_add_traits("subkind", {v: ("chimneyless-type",) for v in (
    *_WINDOWLESS, "ruined chapel", "boarded-up church", "derelict funhouse", "lonely lighthouse", "rotting windmill",
)})
_add_traits("subkind", {"rusted carnival ride": ("roofless-type",)})
_add_traits("situation", {v: ("window-act",) for v in (
    "banging its shutters in a gust", "going black in every pane after a single flash",
    "spilling a cloud of moths from a broken pane", "showing a single candle burning behind one pane",
    "staring out through broken panes", "blazing with light in every pane at once",
    "pouring black smoke from every broken pane", "showing a pale face behind every pane",
)})
_add_traits("emitters", {"hollow burning eye": ("heat-look",)})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (("cold-look", "heat-look"), ("heat-look", "cold-look-variant"))
TRAIT_REASONS.update({
    "cold-look|heat-look": "a frost-rimed spirit does not carry burning eyes",
    "heat-look|cold-look-variant": "a frost-trailing spirit does not carry burning eyes",
})
_add_traits("situation", {v: ("chimney-act",) for v in (
    "pouring black smoke from its chimney", "trailing a thin curl of chimney smoke",
)})
_add_traits("situation", {v: ("roof-act",) for v in (
    "losing a chunk of its roof", "drawing a crooked line of crows to its roof",
)})
# The same for the shared details: a carnival ride bore "shattered windows".
_add_traits("surface_detail", {"shattered windows": ("window-part",), "sagging gutters": ("roof-part",)})
_add_traits("markings", {"boarded-over windows": ("window-part",)})
_add_traits("aperture", {"gaping broken window": ("window-part",)})
_add_traits("emitters", {"guttering candle behind a broken pane": ("window-part",)})
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (
    ("windowless-type", "window-part"), ("roofless-type", "roof-part"),
    ("windowless-type", "window-act"), ("chimneyless-type", "chimney-act"), ("roofless-type", "roof-act"),
)
TRAIT_REASONS.update({
    "windowless-type|window-act": "this place has no windows",
    "windowless-type|window-part": "this place has no windows",
    "roofless-type|roof-part": "this place has no roof",
    "chimneyless-type|chimney-act": "this place has no chimney",
    "roofless-type|roof-act": "this place has no roof",
})
# The variant word says what its looks say, so it carries their traits and the
# same rules rule it out. Colour traits stay behind.
_COLOUR_TRAITS = frozenset({"self-coloured", "states-a-colour"})
_add_traits("material", {"bark-like hide furred with lichen": ("damp-surface",)})
for _field, _owners in VALUE_VARIANTS.items():
    for _value, _variants in _owners.items():
        _inherited = tuple(sorted(set(VALUE_TRAITS.get(_field, {}).get(_value, ())) - _COLOUR_TRAITS))
        if _inherited:
            _add_traits("variant", {v: _inherited for v in _variants})
_add_traits("material", {"frost-rimmed burial shroud": ("cold-look",)})
_add_traits("material", {"rime-stiff grave rags": ("cold-look",)})
_add_traits("variant", {"frost-trailing": ("cold-look-variant",)})


# ---------------------------------------------------------------------------
# Round XXXII -- acts that name a feature of the place
# ---------------------------------------------------------------------------
#
# ``structure`` only says something is built here, so a vampire moved "down a hallway"
# at a military roadblock and a ghost watched "from a doorway" on a moor. Each feature
# an act can name is a token of its own, granted to the places that have one.
_FEATURES: dict[str, frozenset[str]] = {
    "hall": frozenset({
        "hospital corridor after closing", "peeling hotel hallway", "endless crimson hallway", "dusty manor ballroom",
        "abandoned school corridor", "flooded hall of endless doors", "upside-down manor hall",
    }),
    "stairs": frozenset({
        "dusty manor ballroom", "peeling hotel hallway", "flooded cellar", "basement boiler room", "lighthouse lamp room",
        "abandoned theatre stage", "crypt beneath a chapel", "abandoned school corridor", "derelict subway platform",
        "mildewed old library", "church belfry", "endless staircase over a black void", "upside-down manor hall",
    }),
    "tomb": frozenset({
        *_ENV_GRAVES, "catacomb ossuary", "crypt beneath a chapel", "abandoned chapel",
    }),
    "door": frozenset({
        *_ENV_INTERIOR, *_ENV_OTHERWORLD, *_ENV_TOWN, "drowned village shoreline", "barricaded farmyard",
        "crypt beneath a chapel", "concrete fallout shelter",
    }) - {"flesh-walled chamber", "void of drifting furniture", "military roadblock on an empty highway",
          "highway jammed with abandoned cars", "endless staircase over a black void"},
    "window": frozenset({
        *_ENV_INTERIOR, *_ENV_TOWN, "drowned village shoreline", "barricaded farmyard", "upside-down manor hall",
    }) - {"flooded cellar", "basement boiler room", "hospital morgue", "derelict subway platform",
          "slaughterhouse cold store", "padded asylum cell", "shuttered movie palace auditorium",
          "military roadblock on an empty highway", "highway jammed with abandoned cars"},
    "ceiling": frozenset({*_ENV_INTERIOR, *_ENV_UNDERGROUND, *_ENV_OTHERWORLD}) - {
        "void of drifting furniture", "endless staircase over a black void",
    },
}
for _token, _places in _FEATURES.items():
    for _place in _places:
        _band = next(b for b, places in ENVIRONMENT_BANDS.items() if _place in places)
        PLACE_AFFORDANCES[_place] = PLACE_AFFORDANCES.get(_place, PLACE_AFFORDANCES[_band]) | {_token}
# Where a subject belongs. ``structure`` and ``air`` put a gargoyle in a desert mining
# town and a television in a pine wood: legal, and senseless to look at.
_HOMES: dict[str, tuple[tuple[str, ...], frozenset[str]]] = {
    "gothic": (("gargoyle",), frozenset({
        "overgrown cemetery", "sunken churchyard", "field of crooked grave markers",
        "windswept moor of standing stones", "hedge maze", "boarded-up village square",
        "abandoned chapel", "dusty manor ballroom", "mildewed old library", "church belfry",
        "catacomb ossuary", "crypt beneath a chapel", "upside-down manor hall",
        "endless staircase over a black void",
    })),
    "lane": (("antique hearse", "headless horseman"), frozenset({
        *_ENV_GRAVES, "dead forest of bare black trees", "overgrown cornfield", "snowbound pine woods",
        "withered apple orchard", "windswept moor of standing stones", "barricaded farmyard",
        "drowned village shoreline", "empty small-town main street", "derelict roadside motel",
        "boarded-up village square", "abandoned desert mining town",
    })),
    "playroom": ((*SUBKIND_GROUPS["keepsake"], "mass of crawling porcelain hands"), frozenset({
        "abandoned carnival fairground", "attic crawlspace", "taxidermy parlour", "dusty manor ballroom",
        "peeling hotel hallway", "farmhouse kitchen", "abandoned theatre stage", "wax museum gallery",
        "abandoned school corridor", "mildewed old library", "derelict nursery", "void of drifting furniture",
        "upside-down manor hall", "endless crimson hallway", "shuttered movie palace auditorium",
    })),
    # A ghost of the television age, where there is something wired to come out of.
    "wired": (("static-flickering apparition",), frozenset({
        "hospital corridor after closing", "hospital morgue", "peeling hotel hallway", "farmhouse kitchen",
        "abandoned school corridor", "shuttered movie palace auditorium", "empty laundromat after closing",
        "derelict subway platform", "abandoned train carriage", "wax museum gallery", "padded asylum cell",
        "derelict nursery", "basement boiler room", "concrete fallout shelter", "derelict roadside motel",
        "empty small-town main street", "flooded suburban street", "deserted highway rest stop",
        "looted supermarket aisle", "endless crimson hallway", "funeral parlour", "attic crawlspace",
    })),
    # Where people should be: a clown on a moor is lost, one in a school corridor is waiting.
    "midway": (("sinister clown",), frozenset({
        "abandoned carnival fairground", "empty small-town main street", "derelict roadside motel",
        "boarded-up village square", "flooded suburban street", "overgrown playground", "overgrown cornfield",
        "hedge maze", "hospital corridor after closing", "flooded cellar", "attic crawlspace",
        "basement boiler room", "dusty manor ballroom", "peeling hotel hallway", "farmhouse kitchen",
        "abandoned theatre stage", "wax museum gallery", "looted supermarket aisle", "abandoned school corridor",
        "derelict subway platform", "derelict nursery", "abandoned train carriage", "funeral parlour",
        "old operating theatre", "slaughterhouse cold store", "padded asylum cell", "brick sewer tunnel",
        "endless crimson hallway", "flooded hall of endless doors", "upside-down manor hall",
        "deserted highway rest stop", "empty laundromat after closing", "shuttered movie palace auditorium",
    })),
    "moorage": (("ghost ferry",), frozenset({
        "drowned village shoreline", "rotting fishing pier", "black lake shore", "flooded quarry edge",
        "collapsed stone breakwater",
    })),
    "roost": (("murder of crows",), frozenset({
        *_ENV_WILDS, *_ENV_GRAVES, *_ENV_TOWN, "drowned village shoreline", "rotting fishing pier",
        "black lake shore", "flooded quarry edge", "attic crawlspace", "abandoned chapel",
        "overgrown greenhouse", "church belfry", "farmhouse kitchen", "abandoned train carriage",
    })),
}
for _token, (_types, _places) in _HOMES.items():
    for _place in _places:
        _band = next(b for b, places in ENVIRONMENT_BANDS.items() if _place in places)
        PLACE_AFFORDANCES[_place] = PLACE_AFFORDANCES.get(_place, PLACE_AFFORDANCES[_band]) | {_token}
    for _type in _types:
        VALUE_NEEDS["subkind"][_type] = VALUE_NEEDS["subkind"][_type] | {_token}
for _token, _acts in {
    "hall": ("moving soundlessly down a hallway", "drifting slowly down a hallway",
             "standing motionless at the end of the hall"),
    "stairs": ("watching from the top of a staircase", "waiting motionless at the top of the stairs",
               "pouring down the stairs toward a trapped survivor"),
    "tomb": ("slumped against a crypt wall", "lying in an open coffin", "rising slowly from an open coffin"),
    "door": ("bursting through a door at a screaming man", "scratching slowly at a door", "standing perfectly still in a doorway", "watching from a doorway",
             "kicking in a door", "standing silently in a doorway", "carving a sigil into a door",
             "nailing a crucifix above a door", "barricading a door", "listening at a closed door",
             "streaming out from under a door", "watched from a doorway by a wide-eyed old woman clutching a rosary",
             "slamming every door in the room"),
    "window": ("clawing at a boarded-up window", "pressing its face against a window",
               "peering through a gap in the boards"),
    "ceiling": ("crawling along the ceiling", "leaping down from the ceiling onto a startled intruder",
                "crawling up the walls and across the ceiling"),
    "room": ("hurling a chair across a room", "shattering every mirror around a screaming woman",
             "sitting perfectly still in a rocking chair", "bursting through a curtain",
             "searching a dark room by flashlight", "hiding behind an overturned table"),
    "sky": ("unfolding from a crouch on a rooftop",),
    "road": ("standing perfectly still beside a parked car",),
}.items():
    for _act in _acts:
        VALUE_NEEDS[SITUATION_FIELD][_act] = (
            VALUE_NEEDS[SITUATION_FIELD].get(_act, frozenset()) | _WALLS | {_token}
            if _token != "road" else frozenset({"road"})
        )
VALUE_NEEDS["staging"]["in a shop doorway"] = frozenset({"road", "structure", "door"})  # not at a roadblock
for _v in SUBKIND_GROUPS["flying vermin"]:
    VALUE_NEEDS["subkind"][_v] = VALUE_NEEDS["subkind"].get(_v, frozenset()) | {"air"}
_add_traits("subkind", {v: ("vermin-body",) for v in SUBKIND_GROUPS["flying vermin"]})
# The horseman's own hands hold the reins and whatever the act names.
_add_traits(SITUATION_FIELD, {v: ("both-hands-act",) for v in (
    "holding a grinning carved pumpkin under one arm", "hurling a flaming carved pumpkin at a fleeing man",
    "lifting a severed head by the hair", "seizing a fleeing man by the collar",
    "pointing one gloved finger at a cowering villager",
    "thundering out of the dark with a carved pumpkin held high",
    "holding its own pale grinning skull against its hip", "cradling a candlelit carved pumpkin in its lap",
)})
_add_traits("emitters", {"burning eye of its horse": ("combustion",)})
_add_traits("extras", {"cracked hand mirror": ("held-item",)})
# A form that says it is little is never "large".
_add_traits("form", {v: ("inherently-small",) for v in FORM_POOLS["cackling imp"]})


# Round XXXIII -- the clown's hands: the act that names a mallet, a balloon or a captive fills them.
_add_traits("armament", {v: ("carried-weapon",) for v in ARMAMENT_POOLS["sinister clown"]})
_add_traits(SITUATION_FIELD, {v: ("both-hands-act",) for v in (
    _S_CLOWN_EV + _S_CLOWN_EV_WALLS + _S_CLOWN_EV_GORE + _S_CLOWN_ACT + _S_CLOWN_ACT_GORE
)})
_add_traits(SITUATION_FIELD, {v: ("one-hand-act",) for v in _S_CLOWN_ACT_ONE})
_add_traits("extras", {"bunch of black balloons": ("held-item",)})


# Far off, a model drops the action and its victim: only an idle act is placed there.
_far_stagings, _busy_acts = far_placement_traits(STAGING_POOLS, SITUATION_TIERS)
_add_traits("staging", _far_stagings)
_add_traits(SITUATION_FIELD, _busy_acts)
TRAIT_CONFLICTS = TRAIT_CONFLICTS + (("busy-act", "far-staging"),)
TRAIT_REASONS["busy-act|far-staging"] = "an action is lost when its subject stands far off"


# What a subject is doing has to allow what it is doing to another subject: a
# sleeping dragon was "hunting" and a fleeing kobold was "hunting" too. The act is the
# trigger, so the relation is re-drawn; a locked relation re-draws the act instead.
_AWAY_ACTS: tuple[str, ...] = (
    "backing away with a crucifix raised", "backing away with a flashlight raised",
    "hiding behind an overturned table", "hiding very still",
    "lurching away from a torch thrust toward them", "running for their life",
    "stumbling backwards away from something in the dark",
    "scuttling backwards on all fours", "skittering backwards on all fours",
    *_S_CRUCIFIX_RETREAT, *_S_ELDRITCH_RETREAT, *_S_SWARM_RETREAT, *_S_ELDRITCH_RETREAT_DEEP,
    *_S_CLOWN_RETREAT, *_S_HORSEMAN_RETREAT, *_S_DOUBLE_RETREAT,
)
#: Acts that can also be running or hiding. Only these and the ones above go with
#: "fleeing from": a medic sketched a fossil while fleeing from an android.
_FLIGHT_ACTS = frozenset(_AWAY_ACTS) | {
    "bounding forward in long strides", "breaking into a run", "collapsing and dragging itself onward",
    "crouching low and still", "diving for cover", "dragging a broken leg behind it",
    "drawing its tentacles slowly back into itself", "fading away at a sudden scream",
    "passing straight through a wall", "peering around a corner", "peering through a gap in the boards",
    "springing sideways at a sudden noise", "squeezing its body through a narrow gap",
    "standing half-hidden among the trunks", "streaming out from under a door",
    "streaming out of a hollow log across the ground", "stumbling out of the tree line",
    "vanishing between one step and the next", "vanishing in a swirl of its cloak", "vanishing mid-step",
    "waiting half-hidden",
}
#: At rest: neither rushing at another subject nor running from one.
_AT_REST: tuple[str, ...] = tuple(sorted(
    v for v, tier in SITUATION_TIERS.items()
    if tier == "idle" or v.startswith(("sitting ", "kneeling ", "resting ", "squatting "))
))
#: Out of control or coming to pieces: a ship "breaking in half" was "guarding" another.
_HELPLESS_ACTS: tuple[str, ...] = tuple(sorted(v for v in SITUATION_TIERS if v.startswith((
    "being ", "bursting apart ", "collapsing at ", "collapsing to ", "fading away ", "groaning as ", "losing a chunk ",
    "sagging ", "unravelling ", "vanishing ",
)) and v not in _FLIGHT_ACTS))
#: Settled work: a pilot "running a pre-flight check" was "attacking" a beacon.
_BUSY_ACTS: tuple[str, ...] = tuple(sorted(v for v in SITUATION_TIERS if v.startswith((
    "adjusting ", "arranging ", "counting ", "juggling ", "bandaging ", "burning herbs ", "burying ",
    "carving a sigil ", "chanting ", "drawing a chalk ", "laying out ", "nailing ", "offering ",
    "peeling a bandage ", "picking ", "praying ", "reading ", "scratching at ", "scrying ",
    "setting down ", "sprinkling ", "stacking ", "stirring ", "turning a key ", "wiping their ",
    "wringing ",
))))
#: Everything but where one body lies against another.
_WILLED_RELATIONS: tuple[str, ...] = tuple(v for v in RELATION_POOL if v not in {
    "looming over",
    "dwarfed by", "side by side with", "just out of reach of",
})
_RELATIONS_TO_THE_AWAKE: tuple[str, ...] = (
    "stalking", "hunting", "fleeing from", "hiding from", "confronting", "following",
    "cornering", "luring", "mimicking", "just out of reach of",
)
_RELATIONS_AT_SPEED: tuple[str, ...] = (
    "stalking", "hunting", "creeping toward", "following", "attacking",
    "cornering", "dragging", "feeding on", "carrying off",
)
#: The states that leave a subject nothing but a dormant act; without these a locked
#: relation re-draws the act and the state hands the same act back.
_STILL_STATES: tuple[str, ...] = tuple(sorted(
    v for v, traits in VALUE_TRAITS["condition"].items() if {"inactive", "asleep"} & set(traits)
))
_RELATIONS_NOT_IN_FLIGHT: tuple[str, ...] = tuple(v for v in _WILLED_RELATIONS if v not in {
    "fleeing from", "hiding from", "watching", "warding off",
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
        excludes_field=RELATION_ANY, excludes_values=("looming over",),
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
        type=RULE_EXCLUDE, field="second.condition", values=_STILL_STATES,
        excludes_field=RELATION_ANY, excludes_values=_RELATIONS_TO_THE_AWAKE,
        reason="this relation needs the other subject awake and able to act",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field=f"first.{SITUATION_FIELD}", values=tuple(sorted(DORMANT_ACTS)),
        excludes_field=RELATION_ANY, excludes_values=_WILLED_RELATIONS,
        reason="something lifeless or asleep does nothing to another subject",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field=f"second.{SITUATION_FIELD}", values=tuple(sorted(DORMANT_ACTS)),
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


# An act that names a thing needs a place that has it, and a witness on dry land needs
# dry land: a priest cowered and a survivor sobbed at the bottom of a lake.
for _needs, _acts in (
    ({"sky"}, ("watching a lone hiker from far off",)),
    ({"room"}, ("sitting across a table from a man with the same face",)),
    ({"air"}, (
        "leaving a trail of wet footprints", "moaning softly as flies swarm around it",
        "cracking straight down the middle as a terrified woman screams at it",
        "crawling across the floor toward a cowering woman", "toppling toward a screaming woman",
        "shuddering violently as a terrified man backs away from it", "rushing at a cowering priest",
        "sniffing out a hiding survivor", "turning slowly toward a sobbing survivor",
    )),
):
    for _act in _acts:
        VALUE_NEEDS[SITUATION_FIELD][_act] = VALUE_NEEDS[SITUATION_FIELD].get(_act, frozenset()) | frozenset(_needs)

# Dust, cobwebs and an open flame do not last at the bottom of a lake.
for _field, _values in (
    ("condition", ("cobwebbed",)),
    ("surface_detail", ("cobwebbed joints", "thick dust")),
    ("material", ("dust-furred flaking wood", "sweat-stained nightshirt")),
    ("emitters", ("flame behind its ribs",)),
):
    for _v in _values:
        VALUE_NEEDS.setdefault(_field, {}).update({_v: VALUE_NEEDS.get(_field, {}).get(_v, frozenset()) | {"air"}})

#: What only a thing that can leave its roots does, or has done to it.
_ON_THE_MOVE = ("stalking", "hunting", "following", "cornering")
CONSTRAINTS = CONSTRAINTS + (
    ConstraintRule(
        type=RULE_EXCLUDE, field="first.subkind", values=("strangling thorn vine",),
        excludes_field=RELATION_ANY, excludes_values=(*_ON_THE_MOVE, "fleeing from", "hiding from", "carrying off"),
        reason="a rooted vine does not go after another subject or away from it",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field="second.subkind", values=("strangling thorn vine",),
        excludes_field=RELATION_ANY, excludes_values=_ON_THE_MOVE,
        reason="a rooted vine goes nowhere to be followed",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field="second.subkind", values=("antique hearse",),
        excludes_field=RELATION_ANY, excludes_values=("dwarfed by",),
        reason="a hearse does not dwarf another subject",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field="first.kind", values=("haunted place",),
        excludes_field=RELATION_ANY, excludes_values=("dwarfed by", "just out of reach of"),
        reason="a building is neither dwarfed nor stepping out of reach",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field="second.kind", values=("swarm",),
        excludes_field=RELATION_ANY, excludes_values=("just out of reach of",),
        reason="a swarm has no reach to stay out of",
    ),
    ConstraintRule(
        type=RULE_EXCLUDE, field=f"second.{SITUATION_FIELD}",
        values=tuple(sorted(v for v, tier in SITUATION_TIERS.items() if tier == "event")),
        excludes_field=RELATION_ANY, excludes_values=("dragging", "carrying off", "feeding on"),
        reason="a victim being dragged, carried or eaten is not in the middle of its own attack",
    ),
)


HORROR_PACK = GenrePack(
    slug="horror",
    display="Horror",
    class_suffix="Horror",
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
    scene_filter_labels=OrderedDict((
        ("No gore", "Peaceful"), ("Any", "Any"), ("Gore only", "Conflict"),
    )),
    scene_filter_default="No gore",
    scene_filter_tooltip=(
        "What random draws may pick. 'No gore' (the default) leaves graphic wounds, blood and "
        "killing out of the description entirely; 'Gore only' favours them. A value you lock "
        "yourself is always kept."
    ),
)
