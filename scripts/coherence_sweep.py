"""Coherence sweep -- measure the defect classes a viewer actually reports.

    python scripts/coherence_sweep.py                    # 3000 scenes, wired path
    python scripts/coherence_sweep.py --path unwired
    python scripts/coherence_sweep.py --gate             # exit 1 over a ceiling
    python scripts/coherence_sweep.py --examples 3       # print real prompts
    python scripts/coherence_sweep.py --pack fantasy     # or horror

**Why this exists, and why it is not another concern_flags file.**

``scripts/concern_flags*.py`` are frozen per-round lists: a defect gets reported,
it becomes a named flag, data changes until the flag reads zero, and the round
ends. They are regression instruments and they are good ones. What they cannot
do is find the *next* class, because every one of them was written by reading a
batch that had already been generated.

That is not a hypothetical. On the 2026-09-15 batch ``concern_audit.py`` reported
**0.0% of scenes flagged** while 44 of 101 rendered images -- 43.6% -- were bad
enough that the user pulled them out by hand. Twelve rounds had each driven their
own flag set to zero and generalised nothing.

So this sweep is written the other way round: each class is a *shape* of
incoherence rather than a list of known-bad strings, and wherever the pack
already declares the fact, the class reads the pack's declaration instead of
re-stating it. ``count-vs-noun`` asks ``value_cardinality`` how many of a thing
there can be; it does not keep a word list of singular nouns. When the data
grows, the class keeps working.

**Reading the numbers.** A class here is a *suspicion*, not a proven defect --
some are deliberately a little wide, and the docstring on each says where. The
ceilings in ``CEILINGS`` are what the round left them at, so a change that puts
one back up is visible. Raise a ceiling only with a measured reason written next
to it.

**Fantasy and horror.** The sci-fi classes below are sci-fi word lists and kind
names, so ``--pack fantasy|horror`` runs two other sets instead: the pack's own
classes from ``tests/test_<pack>_pack.py`` (gated at zero there, over a few
hundred seeds; a ceiling of 0 here, over thousands), and ``shape_classes``,
which read only the pack's own declarations (bands, affordances, traits). At
4000 seeds the first set found dead subjects with no act and a forge holding a
huge golem that the 500-seed test sweep had never drawn.

An instrument, not a test: ``tests/`` owns the gates. Imports ``data.<pack>``
directly, never the entrypoint, so ``user_options.json`` can never reach a number.
"""
from __future__ import annotations

import argparse
import logging
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

_ROOT = Path(__file__).resolve().parent.parent
for _entry in (str(_ROOT), str(_ROOT / "scripts")):
    if _entry not in sys.path:
        sys.path.insert(0, _entry)

from data.genre import (  # noqa: E402
    CONTEXT_FIELD, ENVIRONMENT_FIELD, RANDOM, SITUATION_FIELD, affordances_of, relation_key,
)
from data.scifi import SCIFI_PACK as PACK  # noqa: E402
from engine.scene import generate_entity, generate_scene  # noqa: E402
from sample_distribution import PACK_SLUGS, load_pack  # noqa: E402


def _words(*terms: str) -> "re.Pattern[str]":
    return re.compile(r"\b(" + "|".join(terms) + r")\b", re.I)


#: More than two of something.
MANY = {"a dozen", "rows of", "banks of", "a constellation of", "a ring of",
        "a cluster of", "a fan of", "eight", "six", "four", "three"}
#: Cardinality classes whose noun cannot honestly appear more than twice. Read
#: from the pack rather than from a word list -- see the module docstring.
AT_MOST_TWO = frozenset({
    "a lone part", "a matched pair", "a worn fitting", "a satellite",
    "a long arm", "a hand weapon", "a spinal mount",
})

#: Fields describing substance and state. Colour fields are deliberately absent:
#: scanning the rendered text instead made "ice-blue" read as ice.
SUBSTANCE_FIELDS = ("condition", "material", "surface_detail", "form", "aperture",
                    "extras", "appendages", "emitters", "markings", "subkind")

HOT = _words("scorched", "molten", "lava", "ember", "ember-hot", "burning", "ablaze",
             "soot-blackened", "incandescent", "sunburnt", "volcanic", "magma",
             "smouldering", "cinder", "furnace")
COLD = _words("frost", "frost-rimed", "ice-encrusted", "icy", "cryovolcanic", "frozen",
              "glacial", "rime", "sublimating", "snow", "hoar", "methane ice", "water ice")
FIRE = _words("fire", "burning", "ablaze", "igniting", "aflame", "flames?",
              "catching fire", "trailing fire", "smouldering")
#: No "storm": a gas giant's own storm bands are real and wanted.
WEATHER = _words("wind", "gust", "windswept", "wind-scour", "rain", "downpour",
                 "squall", "breeze")
#: An actor the model has to invent at scale. A second person or a probe is
#: drawable and dramatic and is deliberately not here.
OFFFRAME = _words("closing formation", "escorts?", "a barrage", "moon-sized impactor",
                  "a moon", "a smaller companion", "a boarding party", "boarding assault")
#: Framings that claim depth. "Beyond them, a rack of tools stands" is fine in a
#: bay; "In the distance" inside a cockpit is not.
DISTANCE = _words("in the distance", "further back", "further off", "far edge",
                  "on the horizon")
#: A person's anatomy, or kit worn on the body. None of it is *carried*.
ANATOMY_OR_WORN = ("gauntleted hand", "magnetic boot", "prosthetic arm",
                   "articulated exo-limb", "backpack thruster pod",
                   "magnetic safety clamp", "shoulder optic boom")
#: Words a model draws as a present-day firearm.
EARTH_GUN = _words("holstered sidearm", "wrist blaster", "mag-rifle", "energy carbine",
                   "shoulder launcher", "stun prod", "grenade bandolier", "sidearm",
                   "rifle", "carbine", "pistol", "shotgun")
#: Round XIV. A stance verb a context sentence imposes on whatever context it
#: is given: "a ladder crowds in close", "a trail of vapour stands".
STANCE_VERB = _words("stands", "lies", "crowds in", "sits", "rests", "hangs", "floats")
#: A made body coming apart. Read against machines and stations only: a
#: starship's battle damage is one legible event, a droid's elbow is not.
BREAKAGE = _words("losing", "collapsing", "breaking", "buckling", "shattering", "bursting",
                  "shorting", "sparks?", "sparking", "torn", "severed", "shower of parts")
#: The object of a creature's act, when it is a craft.
CRAFT = _words("drones?", "pods?", "hulls?", "shuttlecraft", "shuttles?", "landers?",
               "probes?", "starships?", "ships?", "interceptors?", "spacecraft")
#: A creature that reads as an Earth animal. The subkind and form carry it.
EARTH_ANALOG = _words("arachnoid", "insectoid", "cephalopod", "serpent", "serpentine",
                      "worm-form", "hexapodal")
#: The integuments an Earth arthropod, snake or bird already wears.
EARTH_INTEGUMENT = _words("chitinous carapace", "keratinous plate", "leathery hide",
                          "scaled hide", "feathered pelt")
#: Exhaust on the hull, and an act that describes its own plume.
EXHAUST = _words("thrusters?", "nozzles?", "torch", "exhaust", "nacelles?", "drive pods?", "plume")
PLUME_ACT = _words("plume", "sheath", "long burn", "thrusters?", "stuck open")
#: A calm working crew in the scenery.
CREW = _words("crew", "pressure suits", "technicians", "workers")
#: Wider than the pack's own traits on purpose: a live act nobody tagged.
LIVE_ACT = _words("sparks?", "sparking", "fire", "firing", "burning", "burn", "thrusters?",
                  "plume", "plasma", "holding station", "holding position", "riding",
                  "retracting", "deploying", "launching", "crouching", "catching", "sweeping",
                  "flaring", "pulsing", "strobing")

#: The highest share each class is allowed. Measured at the end of rounds XIII and XIV;
#: anything above is a regression worth a look, not necessarily a bug.
CEILINGS: dict[str, float] = {
    "count-vs-noun": 0.5,
    "offframe-actor": 3.0,
    # Round XIV, measured on both paths (start of round -> end): context stance
    # verb 26.7 -> 0, dead-but-live 19.0 -> 0.1 ("catching the light" on a wreck),
    # uncaused breakage 6.2 -> 1.2 (a vehicle's named mechanical failure and a
    # station's disaster are kept), open fire 2.6 -> 0.1 (a star's "streamer of
    # fire"), craft prey 2.9 -> 0, earth-analog creature 1.8 -> 0, thrust twice
    # 1.1 -> 0, crew beside a creature 0.7 -> 0. Whole sweep 50.0% -> 5.4%.
    "dead-but-live": 0.5,
    "no-situation": 0.2,
    "context-stance-verb": 0.2,
    "uncaused-breakage": 1.5,
    "open-fire": 0.5,
    "craft-prey-misfit": 0.2,
    "earth-analog-creature": 0.2,
    "thrust-twice": 0.3,
    "crew-beside-creature": 0.2,
    "pristine-but-destroyed": 1.5,
    "interior-wrong-subject": 1.5,
    "interior-distance-context": 1.0,
    "thermal-conflict": 1.5,
    "fire-in-wrong-medium": 0.5,
    "weather-in-wrong-medium": 1.0,
    "carries-worn-kit": 0.5,
    "earth-gun-word": 0.5,
    "noncombat-role-armed": 1.0,
    "body-bears-moonlets": 0.5,
}


def _trait_values(field: str, trait: str) -> "frozenset[str]":
    """Every value of ``field`` the pack says carries ``trait``."""
    return frozenset(
        value for value, traits in (PACK.value_traits.get(field) or {}).items()
        if trait in traits
    )


INACTIVE = _trait_values("condition", "inactive")
PRISTINE = _trait_values("condition", "pristine-state")
POWERED = _trait_values(SITUATION_FIELD, "powered-act")
DESTRUCTION = _trait_values(SITUATION_FIELD, "destruction-act")
COMBUSTION = _trait_values(SITUATION_FIELD, "combustion")
#: Deliberately wider than the pack's ``powered-act``: an independent check has
#: to be able to find an act the pack has NOT tagged yet. That is the whole
#: difference between this and a frozen flag file.
ACTIVE_GERUND = _words("firing", "launching", "catching", "raising", "unfolding",
                       "advancing", "chasing", "hauling", "lifting", "drilling",
                       "welding", "sweeping", "dragging", "engulfing", "settling",
                       "landing", "matching", "punching", "decelerating",
                       "patrolling", "slamming", "folding", "unloading",
                       "crash-landing", "dropping", "snapping")
BREAKING_GERUND = _words("breaking", "shattering", "bursting", "collapsing",
                         "venting", "tearing", "coming apart", "splitting",
                         "buckling", "crumbling", "disintegrating", "shearing",
                         "overloading")
#: Roles a viewer expects to see armed. Wider than "soldier" on purpose: the
#: reported defect was a scientist and a cartographer holding a gun.
COMBAT_ROLES = frozenset({
    "marine", "mercenary", "raider", "reptilian bounty hunter", "tusked mercenary",
    "horned warlord", "smuggler", "pilot", "captain", "salvager", "crested pilot",
    "amphibian admiral",
})


def classes(text: str, document: dict) -> "list[str]":
    """Every class this scene falls into."""
    out: list[str] = []
    if not document["entities"]:
        return out
    entity = document["entities"][0]
    place = document.get(ENVIRONMENT_FIELD) or ""
    affords = affordances_of(PACK, place)
    kind = entity.get("kind") or ""
    subkind = entity.get("subkind") or ""
    low = text.lower()
    context = (document.get(CONTEXT_FIELD) or "").lower()
    situation = (entity.get(SITUATION_FIELD) or "").lower()
    condition = entity.get("condition") or ""
    indoors = place in (PACK.environment_bands.get("interior") or ())
    substance = " ".join((entity.get(f) or "") for f in SUBSTANCE_FIELDS).lower()

    # A count the noun cannot support. Asks the pack's own cardinality table.
    for noun_field, count_field in PACK.counts.items():
        noun = entity.get(noun_field) or ""
        declared = (PACK.value_cardinality.get(noun_field) or {}).get(noun)
        if noun and (entity.get(count_field) or "") in MANY and declared in AT_MOST_TWO:
            out.append("count-vs-noun")
            break

    # A state and an act that cannot both be true. Round XIV: a wreck is dead
    # whatever its condition says, and a lit emitter is as live as an act.
    # ``ACTIVE_GERUND`` is read against a state only: "settling deeper into the
    # sand" is gravity on a wreck. A wreck falling through a cloud deck may burn.
    falling = "as it falls" in situation or "drops through" in situation
    if (condition in INACTIVE and ACTIVE_GERUND.search(situation)) or (
        (condition in INACTIVE or kind == "wreck")
        and ((LIVE_ACT.search(situation) and not falling) or entity.get("emitters"))
    ):
        out.append("dead-but-live")
    if not situation:
        out.append("no-situation")
    if condition in PRISTINE and BREAKING_GERUND.search(situation):
        out.append("pristine-but-destroyed")

    # Two substances that cannot both be on one body.
    if HOT.search(substance) and COLD.search(substance):
        out.append("thermal-conflict")

    # An element the medium cannot carry.
    if FIRE.search(situation) and "submerged" in affords:
        out.append("fire-in-wrong-medium")
    if WEATHER.search(situation + " " + context) and (
            "submerged" in affords or "open-space" in affords):
        out.append("weather-in-wrong-medium")

    # An actor or a framing the scene cannot show.
    if OFFFRAME.search(situation):
        out.append("offframe-actor")
    if indoors and context and DISTANCE.search(low):
        out.append("interior-distance-context")
    if indoors and (
        kind in {"celestial body", "starship"}
        or (kind in {"alien creature", "wreck"}
            and entity.get("scale") in {"large", "massive", "colossal", "planetary"})
    ):
        out.append("interior-wrong-subject")

    # A world wearing its own satellites, in the COUNTED slot only.
    if kind == "celestial body" and re.search(r"\bmoonlets?\b", entity.get("appendages") or ""):
        out.append("body-bears-moonlets")

    # Worn kit behind a carrying verb, inside the carrying clause only.
    carried = re.search(r"\bcarr(?:y|ies)\b([^.]*)", low)
    if carried and any(word in carried.group(1) for word in ANATOMY_OR_WORN):
        out.append("carries-worn-kit")

    # A weapon that draws as a present-day firearm, and a role that should
    # not be holding one at all.
    # Read from this subject's own spoken values, or a pair counts one gun twice.
    if any(EARTH_GUN.search(v.lower()) for v in entity.values()
           if isinstance(v, str) and v.lower() in low):
        out.append("earth-gun-word")
    if kind == "spacefarer" and subkind not in COMBAT_ROLES and entity.get("armament"):
        out.append("noncombat-role-armed")

    # Round XIV -- the 0916 batch.
    context_sentence = next((s for s in low.split(". ") if context and context in s), "")
    if STANCE_VERB.search(context_sentence.replace(context, "")):
        out.append("context-stance-verb")
    if kind in {"robot or mech", "surface vehicle", "space station"} and BREAKAGE.search(situation):
        out.append("uncaused-breakage")
    # A star's "streamer of fire" is plasma, as in concern_flags_0916.
    if kind != "celestial body" and FIRE.search(situation) and "sky" not in affords:
        out.append("open-fire")
    if kind == "alien creature" and CRAFT.search(situation) and (
            indoors or entity.get("scale") in {"tiny", "small"}):
        out.append("craft-prey-misfit")
    if kind == "alien creature" and EARTH_ANALOG.search(subkind + " " + (entity.get("form") or "")) \
            and EARTH_INTEGUMENT.search(entity.get("material") or ""):
        out.append("earth-analog-creature")
    if kind in {"starship", "surface vehicle", "robot or mech", "space station"} and \
            EXHAUST.search(entity.get("emitters") or "") and PLUME_ACT.search(situation) and \
            "ash plume" not in situation:
        out.append("thrust-twice")
    if kind == "alien creature" and CREW.search(context):
        out.append("crew-beside-creature")

    return out


#: The two-subject classes. Word lists, not the packs' own act tables: a check that
#: reads the table a rule was built from can only agree with it.
#: Matched from the start of the act, where its own verb is: "stealing a ring from a
#: sleeping traveller" has a sleeper in it who is not the subject.
ASLEEP = re.compile(
    r"(sleeping|dozing|snoring|half-buried|rotting|crusted|wreathed|wrapped in)\b"
    r"|\w+ (asleep|lifeless|dormant|powered down|in its sleep|motionless under|locked mid-roar"
    r"|in an open (coffin|sarcophagus)|toppled|with its engines cold|end over end)\b", re.I)
RUNNING_AWAY = re.compile(
    r"(fleeing (with|in|through)|running for their life|cowering in|scrambling away"
    r"|backing away|stumbling backwards|bolting in|ducking low|hiding (in|under|behind|very)"
    r"|(recoiling|shrinking back|staggering back|reeling back|pulling back) from"
    r"|(cringing|flailing|flapping|wheeling|veering|banking hard|scattering|kicking hard) away)\b",
    re.I)
RESTING = re.compile(
    r"(sitting|resting|dozing|sleeping|snoring|yawning|basking|idling|parking|slumped"
    r"|squatting|kneeling|\w+ asleep)\b", re.I)
#: Settled work, a meal, a greeting or an attack: nobody does these while running away.
BUSY = re.compile(
    r"(sketching|studying|plotting|tracing|carving|counting|polishing|sharpening|tidying|mixing|brushing"
    r"|juggling|chanting|scrying|humming|saluting|adjusting|grazing|sniffing|gnawing|roasting|stirring"
    r"|attacking|lunging|hurling|slashing|biting|pouncing|stalking|swallowing|tearing|smothering"
    r"|dragging a (limp|bloodied|torn|screaming|shrieking)|cutting|severing|bagging|weaving a|laughing|roaring|coiling to strike)\b", re.I)
#: Coming to pieces or out of control: it is not guarding or hunting anything.
HELPLESS = re.compile(
    r"(being|breaking (apart|in half|up (?!a cart))|cracking (apart|open along)|spinning out|tumbling|locking up"
    r"|losing|slewing|stalling nose-up|shearing in half|going down under|listing|overturning|careening"
    r"|taking on water|stuck|bursting apart into|unravelling)\b", re.I)
#: Settled work, which nobody does while rushing at another subject.
SETTLED = re.compile(
    r"(sketching|studying|plotting|polishing|juggling|haggling|welding|stacking|stirring a (bubbling|huge)"
    r"|counting|mending|playing|weaving (a|leaves)|milking|feeding a (crowd|strip)|sealing|planting|tallying"
    r"|running a (pre-flight|diagnostic)|praying|reading|scrying|arranging|chanting)\b", re.I)
#: Relations that take the first subject's will, and the ones that take it at speed.
WILLED = frozenset({
    "attacking", "pursuing", "hunting", "stalking", "fleeing from", "hiding from", "watching",
    "observing", "facing", "ignoring", "escorting", "guarding", "protecting", "creeping toward",
    "shadowing", "following", "trailing", "flanking", "closing on", "hailing", "signalling",
    "towing", "repairing", "rescuing", "riding", "duelling", "confronting", "challenging",
    "charging at", "approaching", "leading", "taming", "healing", "bowing before",
    "parleying with", "reaching for", "cornering", "dragging", "feeding on", "luring",
    "worshipping", "carrying off", "mimicking", "summoning", "warding off",
    "salvaging",
})
AT_SPEED = frozenset({
    "attacking", "pursuing", "hunting", "stalking", "fleeing from", "closing on", "charging at",
    "duelling", "cornering", "dragging", "carrying off", "creeping toward", "rescuing",
    "approaching", "following", "leading",
})
#: What someone running away is not also doing to the other subject.
NOT_WHILE_FLEEING = WILLED - {"fleeing from", "hiding from", "watching", "observing", "facing",
                              "hailing", "signalling", "warding off", "creeping toward"}


PAIR_CLASSES = ("relation-against-act", "twin-act")


def pair_classes(document: dict) -> "list[str]":
    """Classes only a scene of two or more subjects can fall into."""
    out: set[str] = set()
    acts = {e["index"]: (e.get(SITUATION_FIELD) or "").lower() for e in document["entities"]}
    spoken = [act for act in acts.values() if act]
    if len(spoken) != len(set(spoken)):
        out.add("twin-act")
    for relation in document.get("relations") or ():
        first, second = (acts.get(index, "") for index in relation["endpoints"])
        value = relation["value"]
        if (
            (value in WILLED and (ASLEEP.match(first) or HELPLESS.match(first)))
            or (value in AT_SPEED and SETTLED.match(first))
            or (value in AT_SPEED and RESTING.match(first))
            or (value in NOT_WHILE_FLEEING and RUNNING_AWAY.match(first))
            or (value in {"fleeing from", "hiding from"}
                and (BUSY.match(first) or ASLEEP.match(second) or RUNNING_AWAY.match(second)))
        ):
            out.add("relation-against-act")
    return sorted(out)


def shape_classes(pack, text: str, document: dict) -> "list[str]":
    """The classes above that need no sci-fi word: each reads ``pack``'s own bands,
    affordances and traits, over every entity."""
    out: set[str] = set()
    place = document.get(ENVIRONMENT_FIELD) or ""
    affords = affordances_of(pack, place)
    context = (document.get(CONTEXT_FIELD) or "").lower()
    low = text.lower()
    pristine = {v for v, t in (pack.value_traits.get("condition") or {}).items() if "pristine-state" in t}
    for entity in document["entities"]:
        situation = (entity.get(SITUATION_FIELD) or "").lower()
        substance = " ".join((entity.get(f) or "") for f in SUBSTANCE_FIELDS).lower()
        if HOT.search(substance) and COLD.search(substance):
            out.add("thermal-conflict")
        if entity.get("condition") in pristine and BREAKING_GERUND.search(situation):
            out.add("pristine-but-destroyed")
        if "submerged" in affords and FIRE.search(situation):
            out.add("fire-in-wrong-medium")
        if "submerged" in affords and WEATHER.search(situation + " " + context):
            out.add("weather-in-wrong-medium")
    if place in (pack.environment_bands.get("interior") or ()) and context and DISTANCE.search(low):
        out.add("interior-distance-context")
    context_sentence = next((s for s in low.split(". ") if context and context in s), "")
    if STANCE_VERB.search(context_sentence.replace(context, "")):
        out.add("context-stance-verb")
    return sorted(out)


#: Fantasy and horror. A class not listed is a test file's class, zero-gated there,
#: so any hit here is a rare draw the test sweep never reached. Shape ceilings were
#: measured at 3000 seeds on both paths when added (2026-10-17), after fixing merfolk
#: bracing against "a gust of grit" on the seabed (weather 0.13% -> 0).
PACK_CEILINGS: dict[str, dict[str, float]] = {
    "fantasy": {
        # 0.67 / 0.57: wide on purpose. A gleaming golem "splitting along a fresh crack",
        # a pristine crown "bursting into a halo of cold blue flame", and plain misses
        # ("crumbling a stone block in its grip", "breaking the surface").
        "pristine-but-destroyed": 1.0,
        # 0.07 / 0.17: a frost-grown crystal golem or a frost giant with a hot word.
        "thermal-conflict": 0.3,
        "fire-in-wrong-medium": 0.0,
        "weather-in-wrong-medium": 0.0,
        "interior-distance-context": 0.0,
        "context-stance-verb": 0.0,
    },
    "horror": {
        "pristine-but-destroyed": 0.0,
        "thermal-conflict": 0.0,
        "fire-in-wrong-medium": 0.0,
        "weather-in-wrong-medium": 0.0,
        # 0.90 / 0.83: the chapel and the ballroom afford ``vast``, so "In the distance"
        # is the pack's own choice there.
        "interior-distance-context": 1.0,
        "context-stance-verb": 0.0,
    },
}


def _classifier(slug: str):
    """``(pack, classify, ceilings)`` for one pack."""
    if slug == "scifi":
        return PACK, classes, CEILINGS
    pack = load_pack(slug)
    module = __import__(f"tests.test_{slug}_pack", fromlist=["_classes"])

    def classify(text: str, document: dict) -> "list[str]":
        return sorted(set(module._classes(text, document)) | set(shape_classes(pack, text, document)))

    return pack, classify, PACK_CEILINGS[slug]


def sweep(seeds: int, path: str, examples: int, slug: str = "scifi", entities: int = 1):
    """``(counts, scenes with any class, examples)`` over ``seeds`` scenes.

    With more than one subject every subject is classified on its own, so a rate
    stays a rate per subject, and neighbouring subjects are given a random relation
    (it defaults to None on the node, which would leave the pair unread).
    """
    pack, classify, _ceilings = _classifier(slug)
    rng = random.Random(777)
    tally: Counter = Counter()
    shown: dict[str, list[str]] = defaultdict(list)
    flagged = 0
    relations = {relation_key(n, n + 1): RANDOM for n in range(1, entities)}
    for _ in range(seeds):
        entity_seed, scene_seed = rng.randrange(2**48), rng.randrange(2**48)
        wired = {}
        if path == "wired":
            _text, payload = generate_entity(entity_seed, pack)
            wired = {1: payload}
        text, document = generate_scene(
            scene_seed, pack, widgets=relations, wired_entities=wired, entity_count=entities
        )
        found = [
            name for entity in document["entities"] or [None]
            for name in classify(text, {**document, "entities": [entity] if entity else []})
        ] + pair_classes(document)
        tally.update(found)
        flagged += bool(found)
        for name in found:
            if len(shown[name]) < examples:
                shown[name].append(text)
    return tally, flagged, shown


def main(argv: "list[str] | None" = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seeds", type=int, default=3000)
    parser.add_argument("--path", choices=("wired", "unwired"), default="wired")
    parser.add_argument("--examples", type=int, default=0)
    parser.add_argument("--gate", action="store_true")
    parser.add_argument("--pack", choices=PACK_SLUGS, default="scifi")
    parser.add_argument("--entities", type=int, choices=(1, 2, 3, 4), default=1)
    args = parser.parse_args(argv)
    logging.getLogger("sceneweaver").setLevel(logging.ERROR)

    ceilings = _classifier(args.pack)[2]
    tally, flagged, shown = sweep(args.seeds, args.path, args.examples, args.pack, args.entities)
    share = 100.0 * flagged / args.seeds
    print(f"coherence_sweep -- {args.pack}, {args.path} path, {args.seeds} scenes "
          f"of {args.entities}, "
          f"{share:.1f}% carry at least one class")
    over: list[str] = []
    # A class with no ceiling is a test file's zero-gated class: any hit is over.
    for name in sorted(set(ceilings) | set(tally)):
        count = tally.get(name, 0)
        pct = 100.0 * count / (args.seeds * (1 if name in PAIR_CLASSES else args.entities))
        ceiling = ceilings.get(name, 0.0)
        mark = ""
        if pct > ceiling:
            mark = f"  <-- over ceiling {ceiling:.1f}%"
            over.append(f"{name} {pct:.1f}% > {ceiling:.1f}%")
        print(f"  {name:<28} {count:>5}  ({pct:>5.2f}%){mark}")

    if args.examples:
        for name, rows in shown.items():
            print(f"\n### {name}")
            for row in rows:
                print(f"  - {row[:300]}")

    if args.gate:
        if over:
            print("\nFAILED -- over ceiling: " + "; ".join(over))
            return 1
        print("\nOK -- every class within its ceiling.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
