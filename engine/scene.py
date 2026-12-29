"""``generate_scene`` -- the seven-step pipeline that turns a seed into a scene.

Pure and genre-blind. Everything it knows about a genre it was handed in a
``GenrePack``; everything it knows about the user it was handed in a widget
mapping. Given the same arguments it returns the same two values, which is the
whole of the "same seed reproduces the same scene" guarantee.

The pipeline, in order, and why the order is the order:

1. ``rng = random.Random(seed)`` -- one generator, consumed in a fixed
   traversal, so the scene is a pure function of the seed.
2. **``set_all_fields``** -- the bulk edit. It rewrites widgets that say
   "Random" or "None"; it never touches one holding a literal value, because
   that is a lock and a bulk control must not silently undo a deliberate choice.
3. **Merge wired entities.** A Scene Entity plugged into a slot replaces that
   slot's *descriptive* fields. The slot's ``situation`` and its relations stay
   the scene's, because the scene node owns what happens and the entity node
   only owns what a thing is.
4. **The ``scene_filter`` pre-pass** masks tagged pools *before* any draw, so
   "Peaceful" yields a ship with no weapons described rather than one described
   as unarmed. Masking after the draw would mean choosing a weapon and then
   talking around it.
5. **Resolve** every field from its kind-scoped, filter-masked pool. ``kind``
   resolves first on each slot because it scopes every other pool on it.
6. **Constraints** to a fixed point, capped at ``MAX_CONSTRAINT_PASSES``. The
   pre-pass does not count toward the cap -- it is not iteration, it is a pool
   mask.
7. **The detail budget**, last, because it can only cut what has been drawn.

**Three precedence rules, written down here because each is surprising if you
meet it by accident.**

*A wired entity beats a locked slot widget.* Wiring a whole node into a slot is
a more explicit statement than choosing a value from that slot's dropdown, and
the alternative -- a widget quietly overriding the node the user visibly
connected -- is worse. Every field it overrides is named in
``_meta.overridden_fields`` and logged at WARNING, so it is reported rather than
discovered.

*A wired value the user chose beats a constraint rule; a wired value the node
drew does not.* A field locked on the Scene Entity is an explicit choice, so it
wins and the rule's ``reason`` is reported. A field the Entity node drew at
random is not a choice -- it is a draw -- so it stays an ordinary resolved
value and the scene re-draws it when the place cannot hold it. Treating every
wired field as a lock is what let a walker be drawn in vacuum and a torus rest
on its ring.

*A reason is warning text, never description.* ``prompt_text`` never negates: a
rule's ``reason`` is the pack's one deliberate exemption from that rule, and it
is spoken only to ``_meta.warnings``.
"""
from __future__ import annotations

import dataclasses
import json
import logging
import random
from functools import partial
from operator import itemgetter
from typing import Any, Callable, Iterable, Mapping

try:
    from ..data.genre import (
        CONTEXT_FIELD,
        DEFAULT_SCENE_FILTER,
        ENTITY_NODE_SLOTS,
        ENVIRONMENT_FIELD,
        GUEST_ANY,
        GUEST_OFF,
        GUEST_SOMETIMES,
        KIND_FIELD,
        LONE_ENTITY_SLOT,
        NONE,
        RANDOM,
        RELATION_FIELD,
        RELATION_ANY,
        RULE_EXCLUDE,
        RULE_REQUIRE,
        SCENE_NODE_SLOTS,
        SET_ALL_CLEAR,
        SET_ALL_OFF,
        SET_ALL_OPTIONS,
        SITUATION_FIELD,
        STANCE_FIELD,
        VARIANT_FIELD,
        MOVE_LEAD,
        Archetype,
        FieldDef,
        GenrePack,
        bind_address,
        canonical_scene_filter,
        build_field_definitions,
        archetype_for,
        affordances_of,
        spoken_value,
        archetype_name_for,
        build_resolution_definitions,
        filtered_pool,
        form_can_stand,
        is_slot_wildcard,
        parse_guest_genre,
        pool_for,
        pool_options,
        relation_key,
        relation_position_key,
        relation_pairs,
        RELATION_ANY_POSITION,
        SECOND_ENDPOINT,
        FIRST_ENDPOINT,
        slot_key,
        slot_path,
        subject_scope,
        subjects,
        resolved_needs,
        type_feasible,
        type_field,
        scene_globals,
        variant_mask,
    )
except ImportError:  # pragma: no cover -- standalone/test context
    from data.genre import (
        CONTEXT_FIELD,
        DEFAULT_SCENE_FILTER,
        ENTITY_NODE_SLOTS,
        ENVIRONMENT_FIELD,
        GUEST_ANY,
        GUEST_OFF,
        GUEST_SOMETIMES,
        KIND_FIELD,
        LONE_ENTITY_SLOT,
        NONE,
        RANDOM,
        RELATION_FIELD,
        RELATION_ANY,
        RULE_EXCLUDE,
        RULE_REQUIRE,
        SCENE_NODE_SLOTS,
        SET_ALL_CLEAR,
        SET_ALL_OFF,
        SET_ALL_OPTIONS,
        SITUATION_FIELD,
        STANCE_FIELD,
        VARIANT_FIELD,
        MOVE_LEAD,
        Archetype,
        FieldDef,
        GenrePack,
        bind_address,
        canonical_scene_filter,
        build_field_definitions,
        archetype_for,
        affordances_of,
        spoken_value,
        archetype_name_for,
        build_resolution_definitions,
        filtered_pool,
        form_can_stand,
        is_slot_wildcard,
        parse_guest_genre,
        pool_for,
        pool_options,
        relation_key,
        relation_position_key,
        relation_pairs,
        FIRST_ENDPOINT,
        SECOND_ENDPOINT,
        RELATION_ANY_POSITION,
        slot_key,
        slot_path,
        subject_scope,
        subjects,
        resolved_needs,
        type_feasible,
        type_field,
        scene_globals,
        variant_mask,
    )

from .budget import allowance_for, apply_budget
from .foreign import (
    best_habitat,
    guest_fits_place,
    guest_pack,
    guest_situation,
    mask_for_filter,
    mask_for_place,
    voice_of,
)
from .prose import head_phrase_spec, render_prose
from .registry import register_pack
from .grammar import head_noun
from .resolution import ResolvedEntity, ResolvedRelation, ResolvedScene

__all__ = [
    "ENTITY_PAYLOAD_VERSION",
    "JSON_SCHEMA_VERSION",
    "DEFAULT_ENTITY_COUNT",
    "MAX_CONSTRAINT_PASSES",
    "SOURCE_WIDGETS",
    "SOURCE_WIRED",
    "entity_payload",
    "generate_entity",
    "generate_scene",
    "scene_json_text",
]

LOGGER = logging.getLogger("sceneweaver")

#: Fixed-point cap for the constraint pass. A rule set can be written so that A
#: excludes B's value and B excludes A's, which oscillates forever; the cap
#: turns that into a deterministic stop plus a warning instead of a hung queue.
#: Identity Forge's precedent, same number.
MAX_CONSTRAINT_PASSES = 12

#: How many subjects an untouched node builds. One, because a scene with one
#: subject is the one a text-to-image model draws best, and because a node that
#: quietly produced four would bury the control that says so.
DEFAULT_ENTITY_COUNT = 1

#: ``prompt_json._meta.schema_version``. Bump when the shape changes, so a
#: downstream consumer can tell. 3 added ``_meta.redrawn_fields``; 4 added
#: ``_meta.guest``.
JSON_SCHEMA_VERSION = 4

#: ``SCENE_ENTITY`` payload version, independent of the JSON schema: the socket
#: is shared by every genre and outlives any one pack's field list. Bumped to 2
#: when the payload gained ``locked`` -- the base names the user chose, so a
#: receiver can tell a choice from a draw.
ENTITY_PAYLOAD_VERSION = 2

SOURCE_WIDGETS = "widgets"
SOURCE_WIRED = "wired"
#: A slot the ``guest_genre`` control filled from another genre's pack.
SOURCE_GUEST = "guest"

#: How often "sometimes" adds a guest.
GUEST_SOMETIMES_CHANCE = 1 / 3
#: Candidate guests drawn before giving up; each is a whole Scene Entity draw.
GUEST_TRIES = 12
#: Host places a guest must fit in its first tries when the place is Random. A
#: world or a starship fits only the void, and a guest that can be nowhere else
#: pulled a third of fantasy scenes into the astral void; after half the tries
#: one home is enough.
GUEST_MIN_HOMES = 3


# ---------------------------------------------------------------------------
# The SCENE_ENTITY payload
# ---------------------------------------------------------------------------


def entity_payload(
    genre: str,
    fields: Mapping[str, str | None],
    locked: "Iterable[str]" = (),
) -> dict[str, Any]:
    """Build the payload a Scene Entity node hands to a Scene Weaver slot.

    Deliberately a genre tag, a flat field mapping, and the base names the user
    **chose** (``locked``). The socket is shared across genres -- a starship in
    an enchanted forest is a supported feature -- so the payload cannot assume
    the receiving pack knows any particular field.

    ``locked`` is the difference between a value the user picked and one the node
    drew at random: a receiver honours the first as a statement and is free to
    re-draw the second to fit its own place. A payload without the key -- an
    older saved graph, a foreign-genre node -- locks nothing, which is the safe
    direction.
    """
    return {
        "schema_version": ENTITY_PAYLOAD_VERSION,
        "genre": genre,
        "fields": {name: value for name, value in fields.items()},
        "locked": sorted(name for name in locked if fields.get(name) is not None),
    }


def _payload_fields(pack: GenrePack, payload: Mapping[str, Any]) -> dict[str, str | None]:
    """Read a payload through the receiving pack's schema.

    A field the payload does not carry is ``None``; a field the receiving pack
    does not define is dropped. That is what makes the cross-genre path work
    without either pack knowing about the other -- and what makes a
    genre-specific constraint rule simply never fire on a foreign entity rather
    than fight it.
    """
    supplied = payload.get("fields") or {}
    return {name: supplied.get(name) for name in pack.entity_fields}

def _payload_locked(payload: Mapping[str, Any]) -> "frozenset[str]":
    """The base field names a payload reports the user locked.

    A payload with no ``locked`` key -- an older saved graph, or a foreign-genre
    node that does not supply one -- locks nothing. Rules then apply to every
    value, which is the safe direction: re-drawing a draw is never wrong, and
    keeping a value the place forbids always is.
    """
    locked = payload.get("locked")
    if not isinstance(locked, (list, tuple, set, frozenset)):
        return frozenset()
    return frozenset(name for name in locked if isinstance(name, str))


# ---------------------------------------------------------------------------
# Widget reading
# ---------------------------------------------------------------------------


def _apply_set_all(
    definitions: Mapping[str, FieldDef],
    widgets: Mapping[str, Any],
    set_all_fields: str,
) -> dict[str, Any]:
    """Apply the bulk edit, leaving every locked widget exactly as it was.

    Mirrors what the frontend does to the widget values directly, so the engine
    behaves identically when driven headless -- from a test, or from a graph
    saved before the JS shipped.
    """
    if set_all_fields not in SET_ALL_OPTIONS:
        raise ValueError(
            f"unknown set_all_fields {set_all_fields!r}; expected one of {list(SET_ALL_OPTIONS)}"
        )
    resolved = dict(widgets)
    if set_all_fields == SET_ALL_OFF:
        return resolved
    swap_from, swap_to = (
        (RANDOM, NONE) if set_all_fields == SET_ALL_CLEAR else (NONE, RANDOM)
    )
    for key, definition in definitions.items():
        if definition.control:
            continue
        if resolved.get(key, definition.default) == swap_from:
            resolved[key] = swap_to
    return resolved


def _widget_value(definition: FieldDef, widgets: Mapping[str, Any]) -> Any:
    return widgets.get(definition.key, definition.default)


def _is_locked(value: Any) -> bool:
    """A widget holding a literal is a lock; "Random" and "None" are not."""
    return value not in (RANDOM, NONE, None)


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------


def _draw(
    rng: random.Random,
    pack: GenrePack,
    definition: FieldDef,
    scope: "Mapping[str, str | None]",
    scene_filter: str,
    banned: "frozenset[str] | set[str]" = frozenset(),
) -> str | None:
    """One seed-stable draw from a field's scope-keyed, filter-masked pool.

    ``scope`` maps each control field in the field's chain to its current value.
    An empty pool resolves to ``None`` and the prose simply says nothing. That
    is a legitimate outcome, not an error: it is exactly what happens to
    ``armament`` under "Peaceful", and what a constraint that excludes a whole
    pool is asking for.
    """
    pool = [
        value
        for value in filtered_pool(pack, definition.base, scope, scene_filter)
        if value not in banned
    ]
    if not pool:
        return None
    # After the bans, so a mask that would leave nothing falls back to what the
    # rules allow rather than to a value they forbid.
    pool = variant_mask(pack, definition.base, pool, scope)
    weights = pack.weights_for(definition.base)
    # ``omission_weight`` lets a head-phrase modifier -- a word spoken on every
    # entity -- say nothing at all, because a describing word on every entity is
    # a describing word that stops meaning anything. Offered only to a random
    # draw: a locked value never reaches here.
    if definition.omission_weight > 0:
        return rng.choices(
            [*pool, None],
            weights=[
                *(weights.get(value, 1.0) if weights else 1.0 for value in pool),
                definition.omission_weight,
            ],
            k=1,
        )[0]
    if weights:
        return rng.choices(pool, weights=[weights.get(v, 1.0) for v in pool], k=1)[0]
    return rng.choice(pool)


# ---------------------------------------------------------------------------
# One entity, resolved from its own widgets
# ---------------------------------------------------------------------------


def _resolve_entity_fields(
    rng: random.Random,
    pack: GenrePack,
    definitions: Mapping[str, FieldDef],
    widgets: Mapping[str, Any],
    *,
    keyer: "Callable[[str], str]",
    scene_filter: str,
    locked_paths: "set[str]",
    scene_scope: "Mapping[str, str | None]",
) -> tuple[dict[str, str | None], set[str]]:
    """Resolve one entity's whole morphology from its widgets.

    Shared by both node classes, because the *only* difference between them here
    is how a base field name reaches its widget: bare (``kind``) on the Scene
    Entity node, slot-prefixed (``entity2_kind``) on the Scene Weaver. ``keyer``
    is that difference and nothing else is.

    Fields resolve in ``entity_fields`` order -- which is also widget order --
    so every control a field's scope names is already resolved when the field
    is drawn. ``scene_scope`` carries the scene-wide controls (``environment``)
    a field may also scope on. A ``kind`` of ``None`` means the slot is
    *omitted* -- so every other field goes to ``None`` without being drawn at
    all, rather than being drawn and discarded.

    Returns ``(values keyed by base field name, locked base field names)``.
    Locked *paths* are recorded into the caller's set as usual, because the
    constraint pass addresses fields by path.
    """
    values: dict[str, str | None] = {}
    locked: set[str] = set()
    controls = _control_fields(pack)
    locks = _widget_locks(pack, definitions, widgets, keyer)

    kind_def = definitions[keyer(KIND_FIELD)]
    kind_widget = _widget_value(kind_def, widgets)
    kind_value = _resolve_one(
        rng, pack, kind_def, kind_widget, dict(scene_scope), scene_filter, locked_paths,
        banned=_control_values_ruled_out_by_locks(
            pack, KIND_FIELD, locks, scene_scope, scene_filter
        ),
    )
    values[KIND_FIELD] = kind_value
    if _is_locked(kind_widget):
        locked.add(KIND_FIELD)

    for name in pack.entity_fields:
        if name == KIND_FIELD:
            continue
        if kind_value is None:
            # An omitted slot carries nothing: a slot whose kind is None is left
            # out of the scene, not described as empty.
            values[name] = None
            continue
        # **A supporting slot has fewer widgets, not fewer fields.** The
        # definitions handed in are the *resolution* set, which covers the whole
        # address space; a field with no widget on this slot carries a default
        # of "Random", which is what no instruction means everywhere else here.
        # See ``build_resolution_definitions``.
        definition = definitions[keyer(name)]
        widget = _widget_value(definition, widgets)
        scope = {**scene_scope, **values}
        banned = (
            _control_values_ruled_out_by_locks(pack, name, locks, scope, scene_filter)
            if name in controls and name != VARIANT_FIELD
            else frozenset()
        )
        if name == VARIANT_FIELD:
            banned = _variants_ruled_out_by_locks(pack, definitions, widgets, keyer, scope)
            if banned:
                # A locked look its variant owns: the variant must be drawn.
                definition = dataclasses.replace(definition, omission_weight=0.0)
        values[name] = _resolve_one(
            rng, pack, definition, widget, scope, scene_filter, locked_paths, banned
        )
        if _is_locked(widget):
            locked.add(name)
    _silence_repeats(
        pack, values, locked,
        rng=rng, definitions=definitions, keyer=keyer,
        scene_filter=scene_filter, scene_scope=scene_scope,
    )
    return values, locked


def _guest_slot(
    slots: int,
    entity_count: int | None,
    wired: Mapping[int, Any],
    definitions: Mapping[str, FieldDef],
    widgets: Mapping[str, Any],
) -> "int | None":
    """The slot a guest takes: the last occupied one the user left wholly Random.

    Last, so a scene of several keeps its first subject native; wholly Random,
    because a value the user locked was written for this genre's subject and a
    guest would silently overrule it. When every counted slot is wired or
    locked, the guest is added in the first free slot after them: "always"
    means a guest in every scene, and a wired Scene Entity in the only slot
    left none (0.11.0 dropped it with a warning).
    """
    wanted = slots if entity_count is None else min(max(int(entity_count), 1), slots)

    def free(slot: int) -> bool:
        mine = [d for d in definitions.values() if d.slot == slot and not d.control]
        return slot not in wired and bool(mine) and all(
            widgets.get(d.key, d.default) == RANDOM for d in mine
        )

    order = (*range(wanted, 0, -1), *range(wanted + 1, slots + 1))
    return next((slot for slot in order if free(slot)), None)


def _draw_guest(
    seed: int,
    pack: GenrePack,
    choice: str,
    guest_packs: "Iterable[GenrePack]",
    slot: int,
    widgets: Mapping[str, Any],
    scene_filter: str,
) -> "tuple[GenrePack, dict[str, Any]] | str":
    """A guest subject that has a home in this scene, or the reason there is none.

    Drawn from its own stream, so a scene with no guest keeps every draw it had.
    The candidate is a whole Scene Entity of the guest's genre, under the host's
    content filter, and is kept only when a host place can hold it: the locked
    place, or (while the place is Random) at least ``GUEST_MIN_HOMES`` places
    for the first half of the tries.
    """
    name, _how = parse_guest_genre(choice)
    candidates = sorted(
        (g for g in guest_packs if g.slug != pack.slug and name in (GUEST_ANY, g.display)),
        key=lambda g: g.slug,
    )
    if not candidates:
        return f"guest genre {choice!r}: no such genre is installed"
    rng = random.Random(f"{seed}:guest:{pack.slug}:{slot}")
    environment = widgets.get(ENVIRONMENT_FIELD, RANDOM)
    places = (
        (environment,) if _is_locked(environment) else tuple(pool_options(pack, ENVIRONMENT_FIELD))
    )
    for attempt in range(GUEST_TRIES):
        guest = rng.choice(candidates)
        _text, payload = generate_entity(
            rng.randrange(2**32), guest, scene_filter=scene_filter
        )
        needed = 1 if len(places) == 1 or attempt >= GUEST_TRIES // 2 else GUEST_MIN_HOMES
        homes = 0
        for place in places:
            if guest_fits_place(guest, pack, payload["fields"], place):
                homes += 1
                if homes >= needed:
                    return guest, payload
    return "no guest fits this place; try another seed or set Environment to Random"


def _occupied_slots(
    slots: int,
    entity_count: int | None,
    promoted: Mapping[int, Any],
    definitions: Mapping[str, FieldDef],
    widgets: Mapping[str, Any],
) -> "set[int]":
    """The slots this scene fills.

    Three ways a slot is occupied, and they are the pack's precedence order:

    1. it is one of the first ``entity_count`` -- the control's own job;
    2. a Scene Entity is wired into it, which is a more explicit statement than
       any widget and already outranks a locked one;
    3. its ``kind`` widget holds a literal, which is a lock.

    Rule 3 is why the count clamps rather than commands. A user who named a
    subject in a slot has said what they want more precisely than the count
    does, and silently dropping it would be the same defect as a widget quietly
    overriding a wire -- the thing this engine already refuses to do.

    ``entity_count`` of ``None`` means "no opinion": every slot is left to its
    own widget. That is the pre-control behaviour, and what the Scene Entity
    node and every caller without such a control passes.
    """
    if entity_count is None:
        return set(range(1, slots + 1))

    wanted = min(max(int(entity_count), 1), slots)
    occupied = set(range(1, wanted + 1))
    occupied.update(slot for slot in promoted if 1 <= slot <= slots)
    for slot in range(1, slots + 1):
        key = key_for(slot, KIND_FIELD)
        definition = definitions.get(key)
        if definition is None:
            continue
        if _is_locked(widgets.get(key, definition.default)):
            occupied.add(slot)
    return occupied


def _archetype_for(
    pack: GenrePack, values: Mapping[str, str | None]
) -> "Archetype | None":
    """The archetype governing this entity, or ``None``.

    One lookup, so the omit set and the detail cap can never come from two
    different archetypes.
    """
    return archetype_for(pack, values)


def _visible_fields(
    pack: GenrePack, widget_defs: Mapping[str, FieldDef], slot: int
) -> "frozenset[str]":
    """Entity fields this slot draws a widget for.

    Read from the *widget* definitions, deliberately -- the resolution set
    covers every field on every slot, and the whole point of this set is the
    difference between the two.
    """
    return frozenset(
        name for name in pack.entity_fields if slot_key(slot, name) in widget_defs
    )


def _control_fields(pack: GenrePack) -> "frozenset[str]":
    """Every entity control field -- a field that appears in some field's scope.

    The variant counts too: it keys no pool, but a re-drawn variant leaves the
    looks it owned standing, so they must be re-drawn with it.
    """
    controls = {control for spec in pack.entity_fields.values() for control in spec.scope}
    if pack.value_variants:
        controls.add(VARIANT_FIELD)
    return frozenset(controls)


def _draw_scope(pack: GenrePack, name: str) -> "tuple[str, ...]":
    """The controls a field's draw reads: its scope, plus the variant that masks it."""
    spec = pack.entity_fields.get(name) or pack.scene_fields.get(name)
    scope = tuple(spec.scope) if spec is not None else ()
    if name in pack.value_variants:
        variant_spec = pack.entity_fields[VARIANT_FIELD]
        scope += (VARIANT_FIELD, *variant_spec.scope)
    return scope


def _variants_ruled_out_by_locks(
    pack: GenrePack,
    definitions: Mapping[str, FieldDef],
    widgets: Mapping[str, Any],
    keyer: "Callable[[str], str]",
    scope: "Mapping[str, str | None]",
) -> "frozenset[str]":
    """Variants that cannot be drawn because a look one of them owns is locked.

    Lock "war-painted hide" and the entity has to be the war-band that owns it,
    or the mask would hand every other look to a design line that never wears
    it. Only narrows, like ``_control_values_ruled_out_by_locks``: a lock no
    offered variant owns, and contradictory locks, ban nothing.
    """
    offered = set(pool_for(pack, VARIANT_FIELD, scope))
    allowed: "set[str] | None" = None
    for name, owners in pack.value_variants.items():
        definition = definitions.get(keyer(name))
        if definition is None:
            continue
        value = _widget_value(definition, widgets)
        if not _is_locked(value):
            continue
        holders = set(owners.get(value, ())) & offered
        if not holders:
            continue
        allowed = holders if allowed is None else (allowed & holders)
    if not allowed:
        return frozenset()
    return frozenset(offered - allowed)


def _widget_locks(
    pack: GenrePack,
    definitions: Mapping[str, FieldDef],
    widgets: Mapping[str, Any],
    keyer: "Callable[[str], str]",
) -> "dict[str, str]":
    """``{field: value}`` for everything one slot's widgets lock, its situation included."""
    locks: dict[str, str] = {}
    for name in (*pack.entity_fields, SITUATION_FIELD):
        definition = definitions.get(keyer(name))
        if definition is not None and _is_locked(value := _widget_value(definition, widgets)):
            locks[name] = value
    return locks


def _state_locks(
    pack: GenrePack, state: Mapping[str, "str | None"], locked_paths: "set[str]", slot: int
) -> "dict[str, str]":
    """``_widget_locks``, read from a resolved slot: the constraint pass has no widgets."""
    paths = {name: slot_path(slot, name) for name in (*pack.entity_fields, SITUATION_FIELD)}
    return {
        name: value for name, path in paths.items()
        if path in locked_paths and (value := state.get(path)) is not None
    }


#: ``(id(pack), field, value, locked noun) -> (pack, subjects)``. Holds the pack so
#: its id cannot be reused, as ``_BOUND_RULES`` does.
_HOLDERS: "dict[tuple, tuple[GenrePack, frozenset[tuple[str, str | None]]]]" = {}
_HOLDERS_LIMIT = 4096


def _subjects_that_draw(
    pack: GenrePack, name: str, value: str, locks: Mapping[str, str]
) -> "frozenset[tuple[str, str | None]]":
    """Every ``(kind, type)`` whose own pool for ``name`` offers ``value``.

    A count is offered under a noun, so it asks the nouns the subject can draw,
    or the locked one. A field the archetype omits, or that rides an omitted or
    empty noun, is never drawn.
    """
    spec = pack.entity_fields.get(name) or pack.scene_fields[name]
    noun = next(
        (c for c in spec.scope if c in pack.entity_fields and c not in (KIND_FIELD, type_field(pack))),
        None,
    )
    key = (id(pack), name, value, locks.get(noun) if noun else None)
    cached = _HOLDERS.get(key)
    if cached is not None and cached[0] is pack:
        return cached[1]
    found = set()
    for kind, subject in subjects(pack):
        scope = subject_scope(pack, kind, subject)
        archetype = _archetype_for(pack, scope)
        omits = archetype.omits if archetype is not None else ()
        if name in omits or spec.renders_with in omits:
            continue
        host = spec.renders_with
        if host is not None and not pool_for(pack, host, scope):
            continue
        nouns = ((locks[noun],) if noun in locks else pool_for(pack, noun, scope)) if noun else (None,)
        if any(value in pool_for(pack, name, {**scope, noun: n} if noun else scope) for n in nouns):
            found.add((kind, subject))
    if len(_HOLDERS) >= _HOLDERS_LIMIT:
        _HOLDERS.clear()
    _HOLDERS[key] = (pack, frozenset(found))
    return _HOLDERS[key][1]


def _subjects_holding(
    pack: GenrePack, locks: Mapping[str, str]
) -> "set[tuple[str, str | None]]":
    """The ``(kind, type)`` subjects that offer everything the user locked on a slot.

    Kind and type are asked together: a form authored for one group of types
    matches no kind on its own, so asking one control at a time let "castle
    keep" land on a dragon. Kind and type locks come first, then the rest in
    field order; a lock nothing left can hold (a user-options value, a
    contradiction) narrows nothing, since an empty slot is worse than two
    explicit choices that disagree.
    """
    name = type_field(pack)
    allowed = set(subjects(pack))
    for index, control in enumerate((KIND_FIELD, name)):
        if control in locks:
            allowed = {pair for pair in allowed if pair[index] == locks[control]} or allowed
    for field_name, value in locks.items():
        if field_name not in (KIND_FIELD, name):
            allowed = allowed & _subjects_that_draw(pack, field_name, value, locks) or allowed
    return allowed


def _control_values_ruled_out_by_locks(
    pack: GenrePack,
    control_field: str,
    locks: Mapping[str, str],
    scope: Mapping[str, "str | None"],
    scene_filter: str,
) -> "frozenset[str]":
    """Values of ``control_field`` that cannot be drawn because a scoped field is locked.

    ``control_field`` scopes some fields, so it is drawn first -- which means a
    value the user locked on one of those fields has not been consulted yet.
    Lock "Form: gas giant shape" while leaving "Subkind" on Random and the
    subkind could come back "gate ring", giving a gate ring shaped like a gas
    giant: the lock is honoured, the draw is legal, and the pair is nonsense.

    So a locked scoped value narrows the control to the values whose pool for
    that field actually contains it. Genre-blind -- it reads the pools rather
    than knowing what any of them mean -- and it only ever *narrows*: when
    nothing can hold the locks, nothing is banned and the previous behaviour
    stands rather than the pool going empty.
    """
    legal = set(pool_options(pack, control_field))
    name = type_field(pack)
    if control_field in (KIND_FIELD, name):
        pairs = _subjects_holding(pack, locks)
        kind = scope.get(KIND_FIELD)
        if control_field == name and kind is not None:
            pairs = {pair for pair in pairs if pair[0] == kind}
        if set(locks) - {KIND_FIELD, name}:
            # Prefer a subject this place and filter allow; the draw below masks
            # by both, and a ban that leaves it nothing would empty the slot.
            place = scope.get(ENVIRONMENT_FIELD)
            kinds = set(filtered_pool(pack, KIND_FIELD, scope, scene_filter))
            pairs = {
                (kind, value) for kind, value in pairs
                if kind in kinds
                and (value is None or value in filtered_pool(pack, name, {KIND_FIELD: kind}, scene_filter))
                and (place is None or _place_holds(pack, place, kind, value, locks.get(STANCE_FIELD)))
            } or {
                (kind, value) for kind, value in pairs
                if place is None or _place_holds(pack, place, kind, value, None)
            }
        allowed = {pair[control_field == name] for pair in pairs}
        return frozenset(legal - allowed) if allowed else frozenset()
    allowed = legal
    for field_name, value in locks.items():
        spec = pack.entity_fields.get(field_name)
        if spec is None or control_field not in spec.scope:
            continue
        allowed = {
            v for v in allowed if value in pool_for(pack, field_name, {**scope, control_field: v})
        } or allowed
    return frozenset(legal - allowed)


def _environments_ruled_out_by_relations(
    pack: GenrePack,
    definitions: Mapping[str, FieldDef],
    widgets: Mapping[str, Any],
    slots: int,
    occupies: "Iterable[int]",
    promoted: Mapping[int, Any],
    scene_filter: str,
) -> "set[str]":
    """Places with no kind that can do its part in a relation the user locked.

    The place is drawn first, so a locked "docked at" landed where nothing can dock.
    A slot whose subject is already chosen asks nothing.
    """
    wanted: list[frozenset[str]] = []
    for pair in relation_pairs(slots):
        value = _widget_value(definitions[relation_key(*pair)], widgets)
        if not _is_locked(value) or not set(pair) <= set(occupies):
            continue
        for slot, needs in zip(pair, pack.relation_roles.get(value, ())):
            kind = definitions.get(key_for(slot, KIND_FIELD))
            if needs and slot not in promoted and not (kind and _is_locked(_widget_value(kind, widgets))):
                wanted.append(needs)
    if not wanted:
        return set()
    able = pack.kind_capabilities
    return {
        place for place in pool_options(pack, ENVIRONMENT_FIELD)
        if not all(
            any(needs <= able.get(kind, frozenset())
                for kind in filtered_pool(pack, KIND_FIELD, {ENVIRONMENT_FIELD: place}, scene_filter))
            for needs in wanted
        )
    }


#: ``(primary_only, strict, any_stance, by_type_only)``, tightest first. The
#: last two keep a guest's needs when no host place supports its stances,
#: rather than letting it go anywhere; past them the places most like one of
#: its homes, among those its type's own needs allow (``best_habitat``).
_GUEST_RUNGS: tuple[tuple[bool, bool, bool, bool], ...] = (
    (True, True, False, False), (False, True, False, False), (False, False, False, False),
    (False, True, True, False), (False, False, True, False),
)


def _environments_ruled_out_by_fixed_subjects(
    pack: GenrePack,
    definitions: Mapping[str, FieldDef],
    widgets: Mapping[str, Any],
    promoted: Mapping[int, Mapping[str, Any]],
) -> "frozenset[str]":
    """Environments that cannot hold a subject the scene has already been handed.

    A subject is fixed two ways: a locked kind widget (with that slot's locked type and
    form, when set) and a wired payload, whose drawn values are what the Scene Entity
    node showed. **The place adapts to the subject before the subject adapts to the
    place:** each subject narrows the environments to those that hold its whole
    description, else its kind and type, else its kind. A subject no remaining place
    can hold narrows nothing, and the constraint pass re-draws whatever is not a
    choice. Genre-blind: it reads pools, needs and stances, never what a value means.
    """
    legal = tuple(pool_options(pack, ENVIRONMENT_FIELD))
    known_kinds = set(pool_options(pack, KIND_FIELD))
    name = type_field(pack)
    fixed: list[tuple[Any, Any, Any]] = []
    detailed: list[dict[str, str]] = []
    for definition in definitions.values():
        if definition.base != KIND_FIELD or definition.slot is None or definition.slot in promoted:
            # A wire replaces its slot's widgets, so a kind left locked behind it
            # says nothing about the scene.
            continue
        kind = widgets.get(definition.key, definition.default)
        value = _locked_widget(definitions, widgets, definition.slot, name)
        locks = _widget_locks(pack, definitions, widgets, partial(key_for, definition.slot))
        details = set(locks) - {KIND_FIELD, name}
        if (kind == RANDOM and details) or (_is_locked(kind) and details - {STANCE_FIELD}):
            detailed.append(locks)
            continue
        if kind == RANDOM and name is not None and value is not None:
            # A locked type names its subject as surely as a locked kind: with Kind on
            # Random, "antique hearse" was put in an attic and its slot came out empty.
            owners = [k for k in known_kinds if value in pool_for(pack, name, {KIND_FIELD: k})]
            kind = owners[0] if len(owners) == 1 else kind
        if not _is_locked(kind):
            continue
        fixed.append((
            kind,
            value,
            _locked_widget(definitions, widgets, definition.slot, STANCE_FIELD),
        ))
    guests: list[tuple[GenrePack, dict[str, str | None]]] = []
    for slot in sorted(promoted):
        guest = guest_pack(pack, promoted[slot])
        if guest is not None:
            guests.append((guest, _payload_fields(guest, promoted[slot])))
            continue
        fields = _payload_fields(pack, promoted[slot])
        fixed.append((
            fields.get(KIND_FIELD),
            fields.get(name) if name is not None else None,
            fields.get(STANCE_FIELD),
        ))
    allowed = set(legal)
    # A foreign guest narrows by what the two genres share -- its body's stances
    # and its type's needs, read through the host's words -- since the host's
    # own kind pools have never heard of it.
    for guest, fields in guests:
        for primary_only, strict, any_stance, by_type_only in _GUEST_RUNGS:
            holders = {
                environment for environment in allowed
                if guest_fits_place(
                    guest, pack, fields, environment, primary_only=primary_only,
                    strict=strict, any_stance=any_stance, by_type_only=by_type_only,
                )
            }
            if holders:
                allowed = holders
                break
        else:
            # A sunken submersible's seabed floor is a word fantasy's water never
            # grants; its type still needs water, so it is not put in a workshop.
            typed = {
                environment for environment in allowed
                if guest_fits_place(
                    guest, pack, fields, environment,
                    strict=True, any_stance=True, by_type_only=True,
                )
            }
            allowed = best_habitat(guest, pack, fields, typed or allowed) or allowed
    for locks in detailed:
        pairs = _subjects_holding(pack, locks)
        form = locks.get(STANCE_FIELD)
        for rung_locks, rung_form in ((locks, form), ({}, form), ({}, None)):
            holders = {
                environment for environment in allowed
                if _place_suits_locks(pack, environment, rung_locks)
                and any(_place_holds(pack, environment, *pair, rung_form) for pair in pairs)
            }
            if holders:
                allowed = holders
                break
    for kind, value, form in fixed:
        if not kind or kind not in known_kinds:
            continue
        for rung_value, rung_form in dict.fromkeys(((value, form), (value, None), (None, None))):
            holders = {
                environment for environment in allowed
                if _place_holds(pack, environment, kind, rung_value, rung_form)
            }
            if holders:
                allowed = holders
                break
    if not allowed or len(allowed) == len(legal):
        return frozenset()
    return frozenset(set(legal) - allowed)


def _place_suits_locks(pack: GenrePack, environment: str, locks: Mapping[str, str]) -> bool:
    """Whether a place affords what every locked value needs and contradicts none of them."""
    affords = affordances_of(pack, environment)
    place = set(pack.value_traits.get(ENVIRONMENT_FIELD, {}).get(environment, ()))
    held: set[str] = set()
    for name, value in locks.items():
        if not resolved_needs(pack, name, value) <= affords:
            return False
        held |= set(pack.value_traits.get(name, {}).get(value, ()))
    return not any(
        (a in place and b in held) or (b in place and a in held) for a, b in pack.trait_conflicts
    )


def _locked_widget(
    definitions: Mapping[str, FieldDef], widgets: Mapping[str, Any], slot: int, name: "str | None"
) -> Any:
    """A slot's widget value when it holds a lock, else None."""
    if name is None:
        return None
    definition = definitions.get(key_for(slot, name))
    if definition is None:
        return None
    value = widgets.get(definition.key, definition.default)
    return value if _is_locked(value) else None


def _environments_ruled_out_by_scene_locks(
    pack: GenrePack, definitions: Mapping[str, FieldDef], widgets: Mapping[str, Any]
) -> "frozenset[str]":
    """Places a locked scene global cannot be true of.

    Read from the pools and needs alone: a place holds a locked value when its
    scoped pool offers it and it affords everything the value needs.
    """
    legal = pool_options(pack, ENVIRONMENT_FIELD)
    allowed = set(legal)
    for name in scene_globals(pack):
        definition = definitions.get(name)
        if definition is None:
            continue
        value = _widget_value(definition, widgets)
        if not _is_locked(value):
            continue
        holders = {
            environment for environment in allowed
            if value in pool_for(pack, name, {ENVIRONMENT_FIELD: environment})
            and resolved_needs(pack, name, value) <= affordances_of(pack, environment)
        }
        if holders:
            allowed = holders
    return frozenset(set(legal) - allowed)


def _environments_ruled_out_by_state(
    pack: GenrePack, state: Mapping[str, "str | None"], slots: int
) -> "frozenset[str]":
    """Places that cannot hold a subject the scene already has, by its kind and type.

    A guest kind the host has never heard of narrows nothing here; its placement
    was settled before the first draw.
    """
    name = type_field(pack)
    known_kinds = set(pool_options(pack, KIND_FIELD))
    subjects = [
        (state.get(slot_path(slot, KIND_FIELD)),
         state.get(slot_path(slot, name)) if name is not None else None)
        for slot in range(1, slots + 1)
    ]
    subjects = [(kind, value) for kind, value in subjects if kind in known_kinds]
    if not subjects:
        return frozenset()
    return frozenset(
        environment for environment in pool_options(pack, ENVIRONMENT_FIELD)
        if not all(_place_holds(pack, environment, kind, value, None) for kind, value in subjects)
    )


#: ``(id(pack), place, kind, type, form) -> (pack, answer)``, held as ``_BOUND_RULES`` is. A
#: locked detail asks it of every subject in every place.
_PLACE_HOLDS: "dict[tuple, tuple[GenrePack, bool]]" = {}
_PLACE_HOLDS_LIMIT = 65536


def _place_holds(pack: GenrePack, environment: str, kind: str, value: Any, form: Any) -> bool:
    """``_place_can_hold``, asked once per pack and combination."""
    key = (id(pack), environment, kind, value, form)
    entry = _PLACE_HOLDS.get(key)
    if entry is not None and entry[0] is pack:
        return entry[1]
    answer = _place_can_hold(pack, environment, kind, value, form)
    if len(_PLACE_HOLDS) >= _PLACE_HOLDS_LIMIT:
        _PLACE_HOLDS.clear()
    _PLACE_HOLDS[key] = (pack, answer)
    return answer


def _place_can_hold(pack: GenrePack, environment: str, kind: str, value: Any, form: Any) -> bool:
    """Whether ``environment`` can hold this kind, type and form together.

    The form's own needs and the pack's trait conflicts count too: a locked
    "half-buried" hull was placed at a deep-sea vent, and a lighthouse on a
    flooded street, where a rule could only warn about it (#1316, #1275).
    """
    if kind not in pool_for(pack, KIND_FIELD, {ENVIRONMENT_FIELD: environment}):
        return False
    if value is not None and not type_feasible(pack, environment, kind, value):
        return False
    if form is not None and not (
        form_can_stand(pack, environment, form)
        and resolved_needs(pack, STANCE_FIELD, form) <= affordances_of(pack, environment)
    ):
        return False
    place = set(pack.value_traits.get(ENVIRONMENT_FIELD, {}).get(environment, ()))
    if not place:
        return True
    body: set[str] = set()
    for name, held in ((KIND_FIELD, kind), (type_field(pack), value), (STANCE_FIELD, form)):
        if name is not None and held:
            body |= set(pack.value_traits.get(name, {}).get(held, ()))
    return not any(
        (a in place and b in body) or (b in place and a in body) for a, b in pack.trait_conflicts
    )


def _normalized_head(value: str) -> str:
    """The singular, lowercased head noun of a clause value, for repeat detection."""
    return head_noun(value).lower().rstrip("s")


def _named_parts(name: str, value: str) -> "set[str]":
    """The nouns a clause puts in the picture: its head, and for a silhouette the parts
    after "with" -- "a tall body with folded moth wings" already has its wings."""
    parts = {_normalized_head(value)}
    if name == STANCE_FIELD and " with " in value:
        tail = value.split(" with ", 1)[1]
        parts |= {_normalized_head(part) for part in tail.replace(", ", " and ").split(" and ")}
    return parts


def _share_vocabulary(pack: GenrePack, a: str, b: str) -> bool:
    """Whether two fields draw from one declared vocabulary (the colour trio)."""
    return any(a in group and b in group for group in pack.shared_vocabulary)


def _silence_repeats(
    pack: GenrePack,
    values: "dict[str, str | None]",
    locked: "set[str]",
    *,
    rng: random.Random,
    definitions: Mapping[str, FieldDef],
    keyer: "Callable[[str], str]",
    scene_filter: str,
    scene_scope: "Mapping[str, str | None]",
) -> None:
    """Silence a clause that would repeat an earlier clause's value or head noun.

    Pools overlap by design -- ``primary_color`` and ``accent_color`` draw from
    one colour vocabulary, and ``markings`` and ``surface_detail`` both describe
    a surface -- so a draw can legitimately land the same string in two fields
    of one entity and produce "an oxide red hull, oxide red accents". Measured
    at roughly one scene in a hundred over a 2000-seed sweep before this;
    ``tests/test_coherence.py`` holds it at zero.

    Genre-free, and deliberately narrow:

    * **Exact matches only.** A word-level rule was measured and rejected: 290
      distinct words repeat inside an entity sentence over the same sweep and
      almost all of them are ordinary English ("a ring of vents ... a ring
      system"). Exact repetition is the only form with no false positives.
    * **Clause heads only.** A composed companion -- a count -- never stands
      alone, and "six thrusters ... six eyes" is how English counts two things.
    * **A locked value is never dropped.** Locking is an explicit statement of
      intent and beats every other rule in this engine; a user who locks both
      colours to "oxide red" is asking for it and gets it. Where only one of the
      pair is locked, the *unlocked* one is the one that goes, whichever came
      first.

    Mutates ``values`` in place, walking ``entity_fields`` order, so which of an
    unlocked pair survives is the pack's declaration order rather than a dict
    accident.
    """
    owner: dict[str, str] = {}
    for name in pack.entity_fields:
        if pack.entity_fields[name].renders_with is not None:
            continue
        value = values.get(name)
        if value is None:
            continue
        held_by = owner.get(value)
        if held_by is None:
            owner[value] = name
            continue
        if name not in locked:
            values[name] = None
        elif held_by not in locked:
            values[held_by] = None
            owner[value] = name

    # Two distinct strings can still inflect one noun ("mooring boom" /
    # "interferometer boom"), which the exact pass cannot see. Measured at 92
    # collisions in 1000 entities. The later field is *re-drawn* rather than
    # dropped, so the detail is kept; a shared_vocabulary pair and a locked
    # field are exempt.
    head_owner: dict[str, str] = {}
    for name in pack.entity_fields:
        if name == KIND_FIELD:
            continue
        if pack.entity_fields[name].renders_with is not None:
            continue
        value = values.get(name)
        if value is None:
            continue
        held_by = head_owner.get(_normalized_head(value))
        if held_by is None:
            head_owner.update(dict.fromkeys(_named_parts(name, value), name))
            continue
        if _share_vocabulary(pack, name, held_by):
            continue
        if name in locked:
            continue
        scope = {**scene_scope, **values}
        taken = set(head_owner)
        replacement = _draw(
            rng, pack, definitions[keyer(name)], scope, scene_filter,
            {
                v
                for v in filtered_pool(pack, name, scope, scene_filter)
                if _normalized_head(v) in taken
            },
        )
        # **Re-drawn, never nulled** -- the same rule the declared-group pass
        # below already keeps. Every value of this field can share a head with
        # something earlier (a courier drone has exactly two silhouettes, a
        # "spherical drone body" and a "hovering disc chassis"), and then the
        # re-draw has an empty pool and returns None. Assigning that turned an
        # inflection clash into a subject with **no silhouette at all** -- a
        # strictly worse sentence than the repeat, arrived at silently: no
        # warning, nothing in ``redrawn_fields``, and the field simply gone.
        # A repeated head noun is ordinary English; an absent body plan is a
        # defect, so when nothing else is available the original stands.
        if replacement is None:
            continue
        values[name] = replacement
        head_owner.update(dict.fromkeys(_named_parts(name, replacement), name))
        # A count scopes on its noun, so re-drawing the noun invalidates the
        # count drawn under the old one. Re-draw it under the new noun.
        partner = pack.entity_fields[name].count_partner
        if partner is not None and partner not in locked and values.get(partner) is not None:
            values[partner] = _draw(
                rng, pack, definitions[keyer(partner)],
                {**scene_scope, **values}, scene_filter,
            )

    # Declared groups, which *do* include composed companions. A repeated count
    # is **re-drawn**, never nulled: a bare plural asserts *several*, so a nulled
    # count on a person reads as a rifle on each hip -- which is how "sidearm
    # holsters" drew guns on both hips. Re-draw from the field's own pool, minus
    # every value already taken in the group; only when nothing remains does the
    # original stand, because a repeated "a single" is ordinary English and a
    # nulled one is a false count. A count is None only when the user set its
    # widget to None or its host is absent.
    for group in pack.distinct_within_entity:
        taken: set[str] = set()
        for name in pack.entity_fields:
            if name not in group:
                continue
            value = values.get(name)
            if value is None:
                continue
            if value in taken and name not in locked:
                scope = {**scene_scope, **values}
                replacement = _draw(
                    rng, pack, definitions[keyer(name)], scope, scene_filter,
                    {
                        v
                        for v in filtered_pool(pack, name, scope, scene_filter)
                        if v in taken
                    },
                )
                if replacement is not None:
                    value = replacement
                    values[name] = replacement
            taken.add(value)


def _mask_drawn_wired_values(
    rng: random.Random,
    pack: GenrePack,
    state: dict[str, str | None],
    address_of: Mapping[str, FieldDef],
    slot: int,
    chosen: "frozenset[str]",
    scene_filter: str,
) -> None:
    """Apply the scene's content filter to a wired entity's *drawn* values.

    The Scene Entity node has no filter of its own, so a value it drew at random
    reached a "No gore" scene intact -- a blood-soaked corpse passed straight
    through. A drawn value is a draw, not a choice (the same reasoning that lets
    a rule re-draw it), so a tag-scoped field whose value the filter masks is
    re-drawn from the filtered pool, and a count partner is re-drawn with its
    noun. A value the user locked on the Entity node is kept, and the kind and
    the type are left to the constraint pass, because re-drawing either here
    would strand every field it scopes.
    """
    identity = {KIND_FIELD, type_field(pack)}
    for name in pack.entity_fields:
        path = slot_path(slot, name)
        value = state.get(path)
        definition = address_of.get(path)
        if value is None or name in chosen or definition is None:
            continue
        if not definition.tag_scoped or name in identity:
            continue
        scope = _scope_for(pack, state, path)
        if value not in pool_for(pack, name, scope):
            # A foreign or user-supplied value: the filter is not what excludes it.
            continue
        if value in filtered_pool(pack, name, scope, scene_filter):
            continue
        state[path] = _draw(rng, pack, definition, scope, scene_filter)
        partner = pack.counts.get(name)
        partner_path = slot_path(slot, partner) if partner else None
        partner_def = address_of.get(partner_path) if partner_path else None
        if partner_def is not None and partner not in chosen:
            state[partner_path] = (
                _draw(rng, pack, partner_def, _scope_for(pack, state, partner_path), scene_filter)
                if state[path] is not None else None
            )


def _warn_masked_locks(
    pack: GenrePack,
    state: Mapping[str, str | None],
    address_of: Mapping[str, FieldDef],
    locked_paths: "set[str]",
    scene_filter: str,
    warnings: list[str],
) -> None:
    """Report every locked value the content filter would otherwise have masked.

    The lock survives -- a filter masks pools, it never overrules a value the
    user named -- but silently keeping a conflict-tagged weapon under "Peaceful"
    would look like the filter had failed. Saying so is the difference.

    The value has to be in the field's *unfiltered* pool for the filter to be
    what removed it. A locked value that is in no pool at all -- a widget saved
    before a value was renamed, or one a ``user_options.json`` supplies -- is a
    different situation entirely, and blaming the filter for it would send a
    reader looking in the wrong place.
    """
    for path, value in state.items():
        definition = address_of.get(path)
        if definition is None or value is None or path not in locked_paths:
            continue
        if not definition.tag_scoped:
            continue
        scope = _scope_for(pack, state, path)
        if value in pool_for(pack, definition.base, scope) and value not in filtered_pool(
            pack, definition.base, scope, scene_filter
        ):
            message = (
                f"{path}: kept the locked value {value!r}, which the {scene_filter!r} "
                "filter would otherwise have masked"
            )
            warnings.append(message)
            LOGGER.warning("sceneweaver: %s", message)


# ---------------------------------------------------------------------------
# Constraints
# ---------------------------------------------------------------------------


def _rule_bindings(pack: GenrePack, slots: int):
    """Every ``(rule, slot, pair)`` a rule set expands to.

    A slot-wildcarded rule is evaluated once per slot, and a wildcard on the
    *other* side of that rule binds to the **same** slot -- "a celestial body
    carries no armament" is about that body's own armament, never slot 3's.
    A relation-pair rule (``relation_*``, ``first.*`` or ``second.*``) is
    evaluated once per pair (todo 8). ``bind_address`` states this rule once;
    this is where it is spent.
    """
    for rule in pack.all_constraints:
        addresses = (rule.field, rule.excludes_field or "", rule.requires_field or "")
        pair_scoped = (
            RELATION_ANY in addresses
            or RELATION_ANY_POSITION in addresses
            or any(a.startswith((FIRST_ENDPOINT + ".", SECOND_ENDPOINT + ".")) for a in addresses)
        )
        if pair_scoped:
            for first, second in relation_pairs(slots):
                yield rule, None, (first, second)
        elif any(is_slot_wildcard(a) for a in addresses):
            for slot in range(1, slots + 1):
                yield rule, slot, None
        else:
            yield rule, None, None


#: ``(id(pack), slots) -> (pack, bound)``. A pack is frozen and shared, so what its
#: rules bind to cannot change under a render; the fixed point asks for it dozens
#: of times a scene and re-binding every rule each time was most of a scene's cost.
#: The pack is held beside its entry so an ``id`` can never be mistaken for a
#: different pack, and the table is emptied rather than grown without limit.
_BOUND_RULES: "dict[tuple[int, int], tuple[GenrePack, tuple]]" = {}
_BOUND_RULES_LIMIT = 32


def _bound_rules(pack: GenrePack, slots: int) -> tuple:
    """``(rule, trigger, target, triggers)`` for every binding, in rule order.

    ``target`` is the address the rule acts on (what an exclusion forbids, what a
    requirement names), already bound to the slot or pair. Order is the order of
    ``_rule_bindings``, because the reasons a rule reports are listed in it.
    """
    entry = _BOUND_RULES.get((id(pack), slots))
    if entry is not None and entry[0] is pack:
        return entry[1]
    bound = []
    for rule, slot, pair in _rule_bindings(pack, slots):
        acted_on = rule.excludes_field if rule.type == RULE_EXCLUDE else rule.requires_field
        if not acted_on:
            continue
        bound.append((
            rule,
            bind_address(rule.field, slot, pair),
            bind_address(acted_on, slot, pair),
            frozenset(rule.triggers),
        ))
    bound = tuple(bound)
    if len(_BOUND_RULES) >= _BOUND_RULES_LIMIT:
        _BOUND_RULES.clear()
    _BOUND_RULES[(id(pack), slots)] = (pack, bound)
    return bound


class _RuleIndex:
    """``_bound_rules`` arranged by what a scene asks of it.

    A scene fires a small share of its pack's rules, and the fixed point asks which
    dozens of times, so each question goes straight to the rules it concerns.
    """

    def __init__(self, bound: tuple) -> None:
        #: ``target -> [(position, rule, trigger, triggers), ...]``.
        self.by_target: "dict[str, list[tuple[int, Any, str, frozenset]]]" = {}
        #: ``(trigger, target, triggers)`` of every requirement.
        self.requirements: "list[tuple[str, str, frozenset]]" = []
        self._by_trigger: "dict[str, list[tuple[int, Any, str, frozenset]]]" = {}
        for position, (rule, trigger, target, triggers) in enumerate(bound):
            self.by_target.setdefault(target, []).append((position, rule, trigger, triggers))
            self._by_trigger.setdefault(trigger, []).append((position, rule, target, triggers))
            if rule.type == RULE_REQUIRE:
                self.requirements.append((trigger, target, triggers))
        self._fired: "dict[str, dict[Any, tuple]]" = {trigger: {} for trigger in self._by_trigger}
        #: Slots repeat each other's forbidden sets; one copy of each is kept.
        self._shared: "dict[frozenset[str], frozenset[str]]" = {}

    def fired(self, state: "Mapping[str, str | None]") -> "list[tuple]":
        """``(position, target, forbidden, rule)`` for what ``state`` fires, in rule order.

        A value's exclusions of one target are merged at the position of the first.
        ``forbidden`` is None for a requirement, whose complement depends on the state.
        """
        entries: "list[tuple]" = []
        for trigger, by_value in self._fired.items():
            value = state.get(trigger)
            found = by_value.get(value)
            if found is None:
                # Filled as values are met: a whole table up front would cost the first
                # scene more than it saves.
                found = by_value[value] = self._fired_by(trigger, value)
            entries.extend(found)
        entries.sort(key=itemgetter(0))
        return entries

    def _fired_by(self, trigger: str, value: "str | None") -> tuple:
        excluded: "dict[str, tuple[int, set[str]]]" = {}
        entries: "list[tuple]" = []
        for position, rule, target, triggers in self._by_trigger[trigger]:
            if value not in triggers:
                continue
            if rule.type == RULE_EXCLUDE:
                excluded.setdefault(target, (position, set()))[1].update(rule.excludes_values)
            else:
                entries.append((position, target, None, rule))
        for target, (position, values) in excluded.items():
            forbidden = frozenset(values)
            entries.append((position, target, self._shared.setdefault(forbidden, forbidden), None))
        return tuple(entries)


_RULE_INDEX: "dict[tuple[int, int], tuple[GenrePack, _RuleIndex]]" = {}


def _rule_index(pack: GenrePack, slots: int) -> _RuleIndex:
    """The index of ``_bound_rules(pack, slots)``, cached and held the same way."""
    entry = _RULE_INDEX.get((id(pack), slots))
    if entry is not None and entry[0] is pack:
        return entry[1]
    index = _RuleIndex(_bound_rules(pack, slots))
    if len(_RULE_INDEX) >= _BOUND_RULES_LIMIT:
        _RULE_INDEX.clear()
    _RULE_INDEX[(id(pack), slots)] = (pack, index)
    return index


def _rescope_slot(
    rng: random.Random,
    pack: GenrePack,
    state: dict[str, str | None],
    address_of: Mapping[str, FieldDef],
    locked_paths: "set[str]",
    scene_filter: str,
    slot: int,
    changed: "frozenset[str] | set[str]",
    revive: "set[str]",
) -> None:
    """Re-draw the fields a changed control scopes, in declaration order.

    ``changed`` is the set of control fields whose values just changed. Any
    unlocked field whose scope intersects ``changed`` is re-drawn under the new
    values; a re-drawn field that is itself a control of a later field is added
    to ``changed`` so the walk continues. One re-draw therefore cannot leave a
    downstream field scoped by a stale value.

    Locked fields are left alone -- a value the user named outranks a rule,
    which is the same precedence the rest of this pass obeys, and the warning
    for it has already been raised where the lock was seen.

    A field that is ``None`` is also left alone, because a field with an empty
    pool is legitimately silent -- except for a path in ``revive``, which a rule
    nulled and which the new control value may make drawable again. A revived
    path is removed from ``revive`` in place, which is why it is a required,
    mutable set: a frozenset default raised on the first re-draw.
    """
    changed = set(changed)
    controls = _control_fields(pack)
    locks = _state_locks(pack, state, locked_paths, slot)
    for name in pack.entity_fields:
        if name in changed or not (set(_draw_scope(pack, name)) & changed):
            continue
        path = slot_path(slot, name)
        if path in locked_paths or (
            state.get(path) is None and path not in revive and name != VARIANT_FIELD
        ):
            continue
        definition = address_of.get(path)
        if definition is None:
            continue
        banned = (
            _control_values_ruled_out_by_locks(
                pack, name, locks, _slot_scope(pack, state, slot), scene_filter
            )
            if locks and name in controls and name != VARIANT_FIELD
            else frozenset()
        )
        state[path] = _draw(
            rng, pack, definition, _scope_for(pack, state, path), scene_filter, banned
        )
        if name in controls:
            changed.add(name)
        revive.discard(path)

    # The situation is a scene field, not an entity one, and is scoped on the
    # slot's kind too: a station cannot flee and a planet cannot board anything.
    situation_path = slot_path(slot, SITUATION_FIELD)
    definition = address_of.get(situation_path)
    if (
        definition is not None
        and situation_path not in locked_paths
        and (state.get(situation_path) is not None or situation_path in revive)
        and set(_draw_scope(pack, SITUATION_FIELD)) & changed
    ):
        state[situation_path] = _draw(
            rng, pack, definition, _scope_for(pack, state, situation_path), scene_filter
        )


def _banned_by_state(
    pack: GenrePack,
    state: Mapping[str, str | None],
    address_of: Mapping[str, FieldDef],
    scene_filter: str,
    slots: int,
) -> "dict[str, set[str]]":
    """``target -> forbidden values`` for the current state.

    Shared by the constraint fixed point and the head-noun guard, so a field
    the guard re-draws cannot be re-drawn back into a state a rule forbids.
    """
    banned: dict[str, set[str]] = {}
    # Rule order, so the targets come out in the order the fixed point re-draws them.
    for _position, target, forbidden, rule in _rule_index(pack, slots).fired(state):
        if forbidden is None:
            definition = address_of.get(target)
            if definition is None:
                continue
            # A requirement is the same machinery as an exclusion with the
            # complement of the allowed set, so there is one code path to get
            # right rather than two that can disagree.
            allowed = set(rule.requires_values) if rule.requires_values else {rule.requires_value}
            forbidden = {
                value
                for value in filtered_pool(
                    pack, definition.base, _scope_for(pack, state, target), scene_filter
                )
                if value not in allowed
            }
        if not forbidden:
            continue
        banned.setdefault(target, set()).update(forbidden)
    return banned


def _rule_breaks(rule: Any, current: "str | None") -> bool:
    """Whether a fired rule forbids ``current`` on its target."""
    if rule.type == RULE_EXCLUDE:
        return current in rule.excludes_values
    return current not in (rule.requires_values or (rule.requires_value,))


def _values_that_would_break(
    pack: GenrePack, state: Mapping[str, str | None], path: str, slots: int
) -> "set[str]":
    """The values of ``path`` that would fire a rule the settled scene breaks.

    ``_banned_by_state`` reads a rule from trigger to target. A guard that re-draws
    the *trigger* after the fixed point needs the other direction: a "carved
    shoulder plate" became a "boulder fist" on a golem already holding a sword.
    """
    return {
        value
        for rule, trigger, target, triggers in _bound_rules(pack, slots)
        if trigger == path and state.get(target) is not None and _rule_breaks(rule, state[target])
        for value in triggers
    }


def _warn_broken_locks(
    pack: GenrePack, state: Mapping[str, "str | None"], locked_paths: "set[str]",
    slots: int, warnings: "list[str]",
) -> None:
    """Report each rule a locked value breaks in the settled scene, never in the prompt.

    Asked once, at the end: mid-pass the state is still moving, and a scene with
    one conflict reported every rule that had fired on the way.
    """
    by_target = _rule_index(pack, slots).by_target
    broken = []
    for target in locked_paths:
        current = state.get(target)
        if current is None:
            continue
        for position, rule, trigger, triggers in by_target.get(target, ()):
            if rule.reason and state.get(trigger) in triggers and _rule_breaks(rule, current):
                broken.append(
                    (position, f"{target}: kept the locked value {current!r} ({rule.reason})")
                )
    for _position, message in sorted(broken):
        if message not in warnings:
            warnings.append(message)
            LOGGER.warning("sceneweaver: %s", message)


def _required_targets(
    pack: GenrePack, state: Mapping[str, str | None], slots: int
) -> "set[str]":
    """Every address a triggered ``require`` rule names as its target.

    ``_banned_by_state`` turns a requirement into the exclusion of its
    complement, which is exactly right for a field that holds a value and says
    nothing about a field that holds none. This is the other half: the targets
    that must hold one of the required values, empty or not.
    """
    return {
        target
        for trigger, target, triggers in _rule_index(pack, slots).requirements
        if state.get(trigger) in triggers
    }


def _redraw_triggers(
    rng: random.Random,
    pack: GenrePack,
    state: dict[str, str | None],
    address_of: Mapping[str, FieldDef],
    locked_paths: "set[str]",
    scene_filter: str,
    slots: int,
    target: str,
    banned: "Mapping[str, set[str]]",
    sticky_bans: "Mapping[str, frozenset[str]]",
    nulled: "set[str]",
    guest_entity_paths: "frozenset[str]" = frozenset(),
) -> bool:
    """Re-draw each unlocked field whose value makes a rule forbid locked ``target``.

    The trigger is drawn away from every value that fires the rule. A trigger
    with nothing else to draw keeps its value, so a lock never empties another
    field; the caller then reports the conflict. True when anything moved.

    Two triggers can hold each other in place (a petrified beast allows only stone
    acts, a stone act only a petrified beast). When nothing moves, the first is
    drawn as if the second were free and the second then follows it; if the pair
    still fires a rule, the scene is put back as it was.
    """
    current = state.get(target)

    def firing() -> "list[tuple[str, Any]]":
        return [
            (trigger, triggers)
            for _position, rule, trigger, triggers in _rule_index(pack, slots).by_target.get(target, ())
            if trigger not in locked_paths
            and trigger not in guest_entity_paths
            and state.get(trigger) in triggers and _rule_breaks(rule, current)
            and trigger in address_of
        ]

    def redraw(trigger: str, triggers: Any, bans: "set[str]") -> bool:
        definition = address_of[trigger]
        forbidden = set(triggers) | bans
        is_control = definition.base in _control_fields(pack) and definition.slot is not None
        if is_control:
            forbidden |= _control_values_ruled_out_by_locks(
                pack, definition.base, _state_locks(pack, state, locked_paths, definition.slot),
                _slot_scope(pack, state, definition.slot), scene_filter,
            )
        sticky = set(sticky_bans.get(trigger, ()))
        if trigger == ENVIRONMENT_FIELD:
            sticky |= _environments_ruled_out_by_state(pack, state, slots)
        scope = _scope_for(pack, state, trigger)
        replacement = _draw(rng, pack, definition, scope, scene_filter, forbidden | sticky)
        if replacement is None and sticky:
            replacement = _draw(rng, pack, definition, scope, scene_filter, forbidden)
        if replacement is None:
            return False
        state[trigger] = replacement
        if is_control:
            _rescope_slot(
                rng, pack, state, address_of, locked_paths,
                scene_filter, definition.slot, {definition.base}, nulled,
            )
        return True

    def settle(bans: "Mapping[str, set[str]]") -> bool:
        moved = False
        for trigger, triggers in firing():
            if state.get(trigger) in triggers and redraw(trigger, triggers, bans.get(trigger, set())):
                moved = True
                bans = _banned_by_state(pack, state, address_of, scene_filter, slots)
        return moved

    if settle(banned):
        return True
    held = firing()
    if len({trigger for trigger, _ in held}) < 2:
        return False
    before, nulled_before = dict(state), set(nulled)
    if redraw(*held[0], set()):
        settle(_banned_by_state(pack, state, address_of, scene_filter, slots))
        if not firing():
            return True
    state.clear()
    state.update(before)
    nulled.clear()
    nulled.update(nulled_before)
    return False


def _apply_constraints(
    rng: random.Random,
    pack: GenrePack,
    state: dict[str, str | None],
    address_of: Mapping[str, FieldDef],
    locked_paths: "set[str]",
    scene_filter: str,
    slots: int,
    warnings: list[str],
    sticky_bans: "Mapping[str, frozenset[str]] | None" = None,
    guest_slots: "frozenset[int]" = frozenset(),
    auto_locked: "frozenset[str]" = frozenset(),
) -> None:
    """Drive ``state`` to a constraint fixed point, in place.

    Terminates in at most ``MAX_CONSTRAINT_PASSES`` passes whatever the rule set
    says. A rule set that has not settled by then is a *data* defect, so it is
    reported as a warning rather than silently accepted or endlessly retried.

    ``sticky_bans`` are values a re-draw avoids on top of what the rules ban --
    the places the scene's fixed subjects cannot stand in -- unless avoiding
    them would leave nothing to draw.
    """
    sticky_bans = sticky_bans or {}
    guest_entity_paths = frozenset(
        slot_path(slot, name)
        for slot in guest_slots
        for name in pack.entity_fields
    )
    # A locked count or light colour needs the noun it rides: a rule that would
    # silence the noun ("petrified" shows no light) re-draws its trigger instead.
    locked_paths = locked_paths | {
        slot_path(slot, spec.renders_with)
        for slot in range(1, slots + 1)
        for name, spec in pack.entity_fields.items()
        if spec.renders_with is not None and slot_path(slot, name) in locked_paths
        and state.get(slot_path(slot, spec.renders_with)) is not None
    }
    # Round XVI: the re-offer step below fills a field the main loop nulled,
    # but a freshly re-offered value can conflict with a field that settled
    # earlier in the same pass while the target was still empty -- an
    # "at rest" condition re-offered onto a place whose situation had already
    # settled to a powered act, because nothing was banned while the
    # condition read None. The outer loop below gives the main fixed point a
    # second look whenever a re-offer actually changed something, so it can
    # catch and redraw whatever the re-offered value now conflicts with,
    # using the exact same banned-value logic rather than new machinery.
    for _outer_pass in range(3):
        refilled = False
        nulled: set[str] = set()
        for _ in range(MAX_CONSTRAINT_PASSES):
            banned = _banned_by_state(pack, state, address_of, scene_filter, slots)
            required = _required_targets(pack, state, slots)

            changed = False
            # A requirement whose allowed set is the whole pool bans nothing, and
            # still has an empty target to fill. Banned targets keep their order,
            # so a scene no requirement touches draws exactly as it did.
            for target in [*banned, *sorted(required - set(banned))]:
                if target in guest_entity_paths:
                    # A foreign guest belongs to its own pack; host rules never
                    # overwrite or clear its entity fields (mask_for_place already
                    # checked place and trait compatibility).
                    continue
                forbidden = banned.get(target, set())
                current = state.get(target)
                if current is None:
                    # An exclusion has nothing to remove from an empty field, but
                    # a requirement is unmet by one: a creature "wreathed in
                    # creeping ivy" with no condition drawn is a live creature
                    # standing in ivy. Fill it from the allowed values -- unless
                    # the user chose the emptiness, which a locked path records.
                    if target not in required or target in locked_paths:
                        continue
                elif current not in forbidden:
                    continue
                if target in locked_paths:
                    # The user named this value, so it wins. The unlocked field
                    # whose value fired the rule is re-drawn instead: a ship
                    # locked "wrecked" in the sky gets a torn gasbag, not an
                    # intact one that leaves no act it may do.
                    if _redraw_triggers(
                        rng, pack, state, address_of, locked_paths, scene_filter,
                        slots, target, banned, sticky_bans, nulled,
                        guest_entity_paths=guest_entity_paths,
                    ):
                        changed = True
                        # The rest of this pass judges the scene as it now is: against
                        # the old one, a state and an act that depend on each other
                        # both moved and swapped places until the passes ran out.
                        banned = _banned_by_state(pack, state, address_of, scene_filter, slots)
                        continue
                    # Nothing else could move; ``_warn_broken_locks`` reports it
                    # if the settled scene still breaks the rule.
                    continue
                definition = address_of.get(target)
                if definition is None:
                    continue
                is_control = (
                    definition.base in _control_fields(pack) and definition.slot is not None
                )
                if is_control:
                    # Same reasoning as the first draw: a value the user locked
                    # on a field this control scopes has to survive a rule
                    # re-drawing the control out from under it, or the rule
                    # fixes one incoherence by making another.
                    forbidden = forbidden | _control_values_ruled_out_by_locks(
                        pack, definition.base,
                        _state_locks(pack, state, locked_paths, definition.slot),
                        _slot_scope(pack, state, definition.slot), scene_filter,
                    )
                if current is None:
                    # Filling a requirement: the field may not go unsaid again.
                    definition = dataclasses.replace(definition, omission_weight=0.0)
                scope = _scope_for(pack, state, target)
                sticky = sticky_bans.get(target)
                if target == ENVIRONMENT_FIELD:
                    # A rule re-drawing the place drew from every place: a skimmer
                    # refused the sea and was put in open space.
                    sticky = frozenset(sticky or ()) | _environments_ruled_out_by_state(
                        pack, state, slots
                    )
                replacement = _draw(
                    rng, pack, definition, scope, scene_filter,
                    forbidden | sticky if sticky else forbidden,
                )
                if replacement is None and sticky:
                    replacement = _draw(rng, pack, definition, scope, scene_filter, forbidden)
                if replacement is None and current is None:
                    # No allowed value in this scope: the requirement cannot be
                    # met, and re-drawing an empty field every pass would never
                    # settle.
                    continue
                if replacement is None and is_control and current not in pool_for(
                    pack, definition.base, scope
                ):
                    # Re-drawn, never nulled: a guest werewolf met the host's own
                    # werewolf rule, and its kind has no host pool to re-draw from.
                    continue
                state[target] = replacement
                if replacement is None:
                    nulled.add(target)
                changed = True
                if is_control:
                    _rescope_slot(
                        rng, pack, state, address_of, locked_paths,
                        scene_filter, definition.slot, {definition.base}, nulled,
                    )
            if not changed:
                break
        else:
            message = (
                f"constraint rules did not settle within {MAX_CONSTRAINT_PASSES} passes; "
                "the scene is the state after the last pass"
            )
            warnings.append(message)
            LOGGER.warning("sceneweaver: %s", message)

        # **Re-offer what a rule emptied, once the scope is final.**
        #
        # A rule nulls a field against the state *at that moment*, and that
        # state is not the state the scene ends in: a form is excluded while
        # its slot still holds the subkind that scopes it, and the subkind is
        # then re-drawn by the same fixed point. Seed 68 walked exactly that
        # path -- a walker chassis excluded from a cramped room, then the
        # subkind re-drawn to "courier drone", whose own pool holds two
        # silhouettes that both stand there. The field stayed None because
        # nothing went back to ask again.
        #
        # ``_rescope_slot``'s ``revive`` set covers the case where a control
        # changes *after* the null in the same pass; it cannot cover a null
        # that happens after the control has already settled. This does, and
        # it is the same rule the repeat guard keeps: a field is re-drawn,
        # never left empty, when the pool has something to give. A field
        # whose pool is genuinely empty -- every weapon under "Peaceful" --
        # draws None again here and stays silent, which is the outcome that
        # was always correct.
        if nulled:
            banned = _banned_by_state(pack, state, address_of, scene_filter, slots)
            for target in sorted(nulled):
                if state.get(target) is not None or target in locked_paths:
                    continue
                definition = address_of.get(target)
                if definition is None:
                    continue
                refill_banned = banned.get(target, frozenset())
                if definition.base in _control_fields(pack) and definition.slot is not None:
                    refill_banned = refill_banned | _control_values_ruled_out_by_locks(
                        pack, definition.base,
                        _state_locks(pack, state, locked_paths, definition.slot),
                        _slot_scope(pack, state, definition.slot), scene_filter,
                    )
                state[target] = _draw(
                    rng, pack, definition, _scope_for(pack, state, target), scene_filter,
                    refill_banned,
                )
                if state[target] is not None:
                    refilled = True

        # A field re-offered here holds a fresh value the fixed point above
        # never saw, so a field that settled earlier -- while this one still
        # read None and excluded nothing -- can now be in conflict with it.
        # Give the fixed point another look; it stops as soon as a pass
        # changes nothing, so this costs a whole extra round only on the rare
        # scene that actually needs it.
        if not refilled:
            break

    _silence_head_noun_repeats(
        pack, state, address_of, locked_paths, rng, scene_filter, slots,
        guest_slots=guest_slots,
    )
    _redraw_twin_acts(pack, state, address_of, locked_paths, rng, scene_filter, slots)
    _redraw_stale_counts(
        pack, state, address_of, locked_paths, rng, scene_filter, slots,
        guest_slots=guest_slots,
    )
    _silence_word_echoes(pack, state, locked_paths, slots, guest_slots=guest_slots)
    _warn_broken_locks(
        pack, state, locked_paths - auto_locked - guest_entity_paths, slots, warnings
    )


def _redraw_twin_acts(
    pack: GenrePack,
    state: dict[str, str | None],
    address_of: Mapping[str, FieldDef],
    locked_paths: "set[str]",
    rng: random.Random,
    scene_filter: str,
    slots: int,
) -> None:
    """Give a subject its own act when another subject already does the same one.

    Two subjects described with one act read as a single subject copied. The later
    slot moves first; a locked act stays, and so does the only act a slot has.
    """
    paths = [slot_path(slot, SITUATION_FIELD) for slot in range(slots, 0, -1)]
    for path in paths:
        taken = {state.get(other) for other in paths if other != path} - {None}
        if state.get(path) not in taken or path in locked_paths:
            continue
        banned = _banned_by_state(pack, state, address_of, scene_filter, slots)
        replacement = _draw(
            rng, pack, address_of[path], _scope_for(pack, state, path), scene_filter,
            taken | banned.get(path, set()) | _values_that_would_break(pack, state, path, slots),
        )
        if replacement is not None:
            state[path] = replacement


def _redraw_stale_counts(
    pack: GenrePack,
    state: dict[str, str | None],
    address_of: Mapping[str, FieldDef],
    locked_paths: "set[str]",
    rng: random.Random,
    scene_filter: str,
    slots: int,
    guest_slots: "frozenset[int]" = frozenset(),
) -> None:
    """Re-draw a count its noun's pool no longer offers.

    A count scopes on its noun, and a rule that re-draws the noun leaves the
    count drawn under the old one: the warden's lantern was swapped for a
    headlamp ("a lone part") and kept "a pair of". One guard here, after every
    re-draw, rather than one at each place a noun can change. Draws only when
    the count is stale, so every other scene is unchanged.
    """
    for slot in range(1, slots + 1):
        if slot in guest_slots:
            continue
        # Noun to count only: ``count_partner`` names both ends, and read from the
        # count's side it re-drew a wired guest's noun ("finned tail") from the
        # host's stranger pool, which never holds it.
        for name, partner in pack.counts.items():
            partner_path = slot_path(slot, partner)
            count = state.get(partner_path)
            noun = state.get(slot_path(slot, name))
            if count is None or partner_path in locked_paths or noun is None:
                continue
            if noun not in pool_options(pack, name):
                # A guest's own noun: the host cannot say how many of it there are.
                continue
            definition = address_of.get(partner_path)
            if definition is None:
                continue
            scope = _scope_for(pack, state, partner_path)
            if count in filtered_pool(pack, partner, scope, scene_filter):
                continue
            banned = _banned_by_state(pack, state, address_of, scene_filter, slots)
            state[partner_path] = _draw(
                rng, pack, definition, scope, scene_filter, banned.get(partner_path, frozenset())
            ) or count


_FUNCTION_WORDS = frozenset({"a", "an", "the", "of", "and", "in", "on", "with", "its", "their"})


def _shares_word(a: str, b: str) -> bool:
    """Whether two phrases share a content word, hyphenated parts counted apart."""
    shared = set(a.replace("-", " ").split()) & set(b.replace("-", " ").split())
    return bool(shared - _FUNCTION_WORDS)


def _silence_word_echoes(
    pack: GenrePack,
    state: dict[str, str | None],
    locked_paths: "set[str]",
    slots: int,
    guest_slots: "frozenset[int]" = frozenset(),
) -> None:
    """Silence a word the phrase it joins already says, in the state so the JSON agrees.

    "an antique antique rocking chair" was an ``antique`` condition modifying
    that subkind; "a pale-blue pale inner light" a colour on its own emitter.
    A head modifier that shares a word with the head noun, and a colour
    companion that shares one with its host, go unsaid.
    """
    for slot in range(1, slots + 1):
        if slot in guest_slots:
            continue
        fields = {name: state.get(slot_path(slot, name)) for name in pack.entity_fields}
        if fields.get(KIND_FIELD) is None:
            continue

        def said(name: str) -> str:
            return spoken_value(pack, name, fields[name]) if fields.get(name) else ""

        def silence(name: str) -> None:
            path = slot_path(slot, name)
            if path not in locked_paths:
                state[path] = None
                fields[name] = None

        head = head_phrase_spec(pack, fields.get(KIND_FIELD), archetype_for(pack, fields))
        if head is not None:
            nouns = ((head.subject,) if head.subject else ()) + tuple(head.noun)
            noun = next((n for n in nouns if fields.get(n)), None)
            if noun is not None:
                for name in head.modifiers:
                    if name in fields and fields.get(name) and _shares_word(said(name), said(noun)):
                        silence(name)
        for name, spec in pack.entity_fields.items():
            host = spec.renders_with
            if host is None or name == pack.entity_fields[host].count_partner:
                continue
            if fields.get(name) and fields.get(host) and _shares_word(said(name), said(host)):
                silence(name)


def _silence_head_noun_repeats(
    pack: GenrePack,
    state: dict[str, str | None],
    address_of: Mapping[str, FieldDef],
    locked_paths: "set[str]",
    rng: random.Random,
    scene_filter: str,
    slots: int,
    guest_slots: "frozenset[int]" = frozenset(),
) -> None:
    """Re-run the head-noun guard after the constraint pass, over each occupied slot.

    The constraint pass can re-draw a field -- ``_rescope_slot`` and the target
    re-draw -- without consulting the head-noun guard, so a collision the resolve
    pass removed can come back. This is the same guard, asked of the resolved
    state rather than the widget values, and it runs last so the final document
    carries no repeat.
    """
    constraint_banned = _banned_by_state(pack, state, address_of, scene_filter, slots)
    for slot in range(1, slots + 1):
        if slot in guest_slots:
            continue
        if state.get(slot_path(slot, KIND_FIELD)) is None:
            continue
        head_owner: dict[str, str] = {}
        for name in pack.entity_fields:
            if name == KIND_FIELD:
                continue
            if pack.entity_fields[name].renders_with is not None:
                continue
            path = slot_path(slot, name)
            value = state.get(path)
            if value is None:
                continue
            held_by = head_owner.get(_normalized_head(value))
            if held_by is None:
                head_owner.update(dict.fromkeys(_named_parts(name, value), name))
                continue
            if _share_vocabulary(pack, name, held_by):
                continue
            if path in locked_paths:
                continue
            definition = address_of.get(path)
            if definition is None:
                continue
            scope = _scope_for(pack, state, path)
            if value not in pool_for(pack, name, scope):
                # A guest's own value, already guarded by the pack that drew it;
                # the host could only replace it with its stranger vocabulary.
                continue
            taken = set(head_owner)
            forbidden = {
                v
                for v in filtered_pool(pack, name, scope, scene_filter)
                if _normalized_head(v) in taken
            } | constraint_banned.get(path, set()) | _values_that_would_break(pack, state, path, slots)
            replacement = _draw(
                rng, pack, definition, scope, scene_filter, forbidden
            )
            # Re-drawn, never nulled, as in the resolve pass.
            if replacement is None:
                continue
            state[path] = replacement
            head_owner.update(dict.fromkeys(_named_parts(name, replacement), name))
            # A count scopes on its noun; re-draw it under the new noun.
            partner = pack.entity_fields[name].count_partner
            if partner is not None:
                partner_path = slot_path(slot, partner)
                if partner_path not in locked_paths and state.get(partner_path) is not None:
                    pdef = address_of.get(partner_path)
                    if pdef is not None:
                        state[partner_path] = _draw(
                            rng, pack, pdef,
                            _scope_for(pack, state, partner_path), scene_filter,
                            constraint_banned.get(partner_path, set()),
                        )

def _slot_scope(
    pack: GenrePack, state: Mapping[str, "str | None"], slot: int
) -> "dict[str, str | None]":
    """The place and everything one slot has resolved, keyed by bare field name."""
    return {
        ENVIRONMENT_FIELD: state.get(ENVIRONMENT_FIELD),
        **{name: state.get(slot_path(slot, name)) for name in pack.entity_fields},
    }


def _scope_for(
    pack: GenrePack, state: Mapping[str, str | None], address: str
) -> "dict[str, str | None]":
    """The control-field values that scope ``address``'s pool.

    An entity control is read at this address's own slot prefix
    (``entity2.subkind`` for ``entity2.form``); a scene control (``environment``)
    is read at its bare scene address. Both, because a field's scope may name
    either.
    """
    entity, dot, name = address.partition(".")
    if not dot:
        name, entity = address, ""
    controls = _draw_scope(pack, name)
    if not controls:
        return {}
    scope: dict[str, str | None] = {}
    for control in controls:
        if control in pack.scene_fields or not entity:
            scope[control] = state.get(control)
        else:
            scope[control] = state.get(f"{entity}.{control}")
    return scope


# ---------------------------------------------------------------------------
# The pipeline
# ---------------------------------------------------------------------------


def generate_scene(
    seed: int,
    pack: GenrePack,
    *,
    widgets: Mapping[str, Any] | None = None,
    wired_entities: Mapping[int, Mapping[str, Any]] | None = None,
    scene_filter: str = DEFAULT_SCENE_FILTER,
    set_all_fields: str = SET_ALL_OFF,
    entity_count: int | None = DEFAULT_ENTITY_COUNT,
    slots: int = SCENE_NODE_SLOTS,
    guest_genre: str = GUEST_OFF,
    guest_packs: "Iterable[GenrePack]" = (),
) -> tuple[str, dict[str, Any]]:
    """Generate one scene. Returns ``(prompt_text, prompt_json)``.

    ``guest_genre`` ("Fantasy, sometimes") fills one slot with a subject drawn by
    one of ``guest_packs`` and hands it to the wired-entity path, which places,
    masks and gives it an act; see ``_draw_guest``.

    ``widgets`` is the node's whole widget mapping keyed by widget key
    (``entity2_kind``), each value "Random", "None" or a literal. It is named
    for what it holds rather than for the locked subset of it, because most of
    it is "Random" on a default node and calling that "locked" would mislead
    every future reader.

    ``wired_entities`` maps a 1-based slot to a ``SCENE_ENTITY`` payload.

    ``entity_count`` is how many slots the scene occupies: slots past it are
    emptied, and a slot within it is whatever its own kind widget says -- the
    kind widgets default to "Random", so the count is what the user gets, and a
    slot deliberately set to "None" stays empty. Two things outrank the count,
    as ``_occupied_slots`` records: a wired slot, because connecting a node is
    the more explicit statement, and a slot whose kind widget holds a literal,
    because naming a subject is a lock. Either raises the count, and the widened
    count is what the budget divides the scene's detail between.

    It defaults to ``DEFAULT_ENTITY_COUNT`` rather than to ``None`` so that a
    bare call behaves like a freshly-dropped node: one subject. Pass ``None``
    explicitly for "no opinion", where every slot is left to its own widget.
    """
    register_pack(pack)
    rng = random.Random(seed)
    widgets = dict(widgets or {})
    wired_entities = dict(wired_entities or {})
    warnings: list[str] = []
    overridden: list[str] = []
    # The node hands over the label it shows ("No gore"); every draw below reads
    # the filter it applies. ``_meta`` keeps the label, which is what was chosen.
    filter_label = scene_filter
    scene_filter = canonical_scene_filter(pack, scene_filter)

    # The *resolution* set, not the widget list: a supporting slot has fewer
    # widgets but the same fields, and a constraint rule must reach a field no
    # widget backs. See ``build_resolution_definitions``.
    definitions = build_resolution_definitions(pack, slots)
    widget_defs = build_field_definitions(pack, slots)
    address_of = {d.path: d for d in definitions.values() if not d.control}

    # 2. The bulk edit.
    widgets = _apply_set_all(definitions, widgets, set_all_fields)

    # 2b. A guest from another genre, handed to the wired path as if a Scene
    # Entity of that genre were connected to its slot. Its draws use their own
    # stream, so a scene with no guest is unchanged.
    guest_slot: "int | None" = None
    guest_meta: "dict[str, Any] | None" = None
    if guest_genre != GUEST_OFF:
        name, how = parse_guest_genre(guest_genre)
        roll = random.Random(f"{seed}:guest:{pack.slug}").random()
        drawn: "tuple[GenrePack, dict[str, Any]] | str | None" = None
        if name is None:
            drawn = f"guest genre {guest_genre!r} is not a choice; no guest"
        elif how != GUEST_SOMETIMES or roll < GUEST_SOMETIMES_CHANCE:
            slot = _guest_slot(slots, entity_count, wired_entities, definitions, widgets)
            drawn = (
                f"no guest: all {slots} subject slots are wired or locked; set one to Random"
                if slot is None
                else _draw_guest(
                    seed, pack, guest_genre, guest_packs, slot, widgets, scene_filter
                )
            )
            if slot is not None and not isinstance(drawn, str):
                guest, payload = drawn
                wired_entities[slot] = payload
                guest_slot = slot
                guest_meta = {
                    "slot": slot, "genre": guest.slug, "display": guest.display,
                    # Added beyond Entities: every counted slot was wired or locked.
                    "added": entity_count is not None and slot > entity_count,
                }
        if isinstance(drawn, str):
            warnings.append(drawn)
            LOGGER.warning("sceneweaver: %s", drawn)

    # 3. Which slots a wire has promoted to full depth.
    # A wire with no kind states nothing about the subject, so the slot draws its
    # own -- see D11. Without this the scene is environment-only and the slot is
    # described as nothing at all.
    promoted = {
        slot: payload for slot, payload in wired_entities.items() if 1 <= slot <= slots
        and _payload_fields(pack, payload).get(KIND_FIELD) is not None
    }

    # 3b. How many slots the scene occupies. The count only ever *empties* slots
    # past it: within the count a slot is whatever its own widget says, so a
    # slot the user deliberately set to None stays empty and a pure-setting
    # scene is still expressible. A wire past the count raises it -- the wire is
    # the more explicit statement -- so the widened count is what the budget
    # divides the scene's detail between.
    occupies = _occupied_slots(slots, entity_count, promoted, definitions, widgets)
    for slot in range(1, slots + 1) if entity_count is not None else ():
        key = key_for(slot, KIND_FIELD)
        if key not in definitions:
            continue
        if slot not in occupies:
            widgets[key] = NONE
    for slot in sorted(wired_entities):
        if slot not in promoted:
            if 1 <= slot <= slots:
                message = (
                    f"slot {slot}'s wired entity has no kind, so slot {slot} "
                    "draws its own subject"
                )
            else:
                message = (
                    f"ignored a wired entity for slot {slot}: this scene has {slots} slots"
                )
            warnings.append(message)
            LOGGER.warning("sceneweaver: %s", message)

    # 4-5. Resolve, with the filter already masking every pool.
    state: dict[str, str | None] = {}
    locked_paths: set[str] = set()
    auto_locked: set[str] = set()
    sources: dict[int, str] = {}
    genres: dict[int, str] = {}
    per_slot_locked: dict[int, set[str]] = {}
    wired_supplied: dict[int, dict[str, str | None]] = {}
    wired_chosen: dict[int, "frozenset[str]"] = {}
    #: A foreign guest's own view of its fields, in its own pack's schema. The
    #: host state still carries the values (the field keys are shared), but the
    #: guest is budgeted, masked and spoken by the pack that built it.
    guests: dict[int, tuple[GenrePack, dict[str, str | None]]] = {}

    environment_def = definitions[ENVIRONMENT_FIELD]
    environment_widget = _widget_value(environment_def, widgets)
    # Kept for the constraint pass too: a rule that re-draws the place (a river
    # barge does not put out into a stormy sea) drew from every place and put
    # the barge in a blacksmith's forge (#1236).
    subject_bans = _environments_ruled_out_by_fixed_subjects(
        pack, definitions, widgets, promoted,
    )
    # A locked placement or place state narrows the place the same way: snow
    # on the ground is not a promise a sealed vault can keep.
    for lock_bans in (
        _environments_ruled_out_by_scene_locks(pack, definitions, widgets),
        _environments_ruled_out_by_relations(
            pack, definitions, widgets, slots, occupies, promoted, scene_filter
        ),
    ):
        if len(subject_bans | lock_bans) < len(pool_options(pack, ENVIRONMENT_FIELD)):
            subject_bans = subject_bans | lock_bans
    state[ENVIRONMENT_FIELD] = _resolve_one(
        rng, pack, environment_def, environment_widget, {}, scene_filter, locked_paths,
        banned=subject_bans,
    )
    scene_scope: dict[str, str | None] = {ENVIRONMENT_FIELD: state[ENVIRONMENT_FIELD]}
    for name in scene_globals(pack):
        definition = definitions[name]
        state[name] = _resolve_one(
            rng, pack, definition, _widget_value(definition, widgets),
            {ENVIRONMENT_FIELD: state[ENVIRONMENT_FIELD]}, scene_filter, locked_paths,
        )

    for slot in range(1, slots + 1):
        payload = promoted.get(slot)
        sources[slot] = (
            SOURCE_GUEST if slot == guest_slot
            else SOURCE_WIRED if payload is not None else SOURCE_WIDGETS
        )
        genres[slot] = (payload or {}).get("genre", pack.slug) if payload else pack.slug
        locked_here: set[str] = set()
        per_slot_locked[slot] = locked_here

        guest = guest_pack(pack, payload)
        if payload is not None and guest is not None:
            guest_fields = _payload_fields(guest, payload)
            mask_for_filter(guest, guest_fields, _payload_locked(payload), scene_filter)
            mask_for_place(
                guest, pack, guest_fields, _payload_locked(payload), state.get(ENVIRONMENT_FIELD)
            )
            guests[slot] = (guest, guest_fields)
        if payload is not None:
            supplied = _payload_fields(pack, payload)
            if guest is not None:
                supplied = {name: guests[slot][1].get(name) for name in pack.entity_fields}
            chosen = _payload_locked(payload)
            wired_supplied[slot] = {name: supplied.get(name) for name in pack.entity_fields}
            wired_chosen[slot] = chosen
            lost: list[str] = []
            for name in pack.entity_fields:
                path = slot_path(slot, name)
                key = key_for(slot, name)
                if key in definitions and _is_locked(widgets.get(key, RANDOM)):
                    lost.append(key)
                state[path] = supplied.get(name)
                if supplied.get(name) is None:
                    continue
                # A wired value the user **chose** is the more explicit statement
                # and beats a rule, with the rule's reason reported. A value the
                # Entity node drew at random is not a choice -- it is a draw --
                # so it stays an ordinary resolved value and the constraint pass
                # re-draws it when this place cannot hold it. Locking every
                # supplied field instead is what let a walker be drawn in vacuum.
                #
                # ``locked_here`` is the budget's lock set, and only a genuine
                # choice belongs in it: rule 2 of the budget gives a wired slot
                # the hero allowance untapered, not an exemption from the cap, so
                # a *drawn* wired field stays cuttable. A field the user locked
                # on the Entity node is a choice and is budget-locked too.
                if name in chosen:
                    locked_paths.add(path)
                    locked_here.add(name)
            if guest is None:
                _mask_drawn_wired_values(rng, pack, state, address_of, slot, chosen, scene_filter)
            if lost:
                overridden.extend(lost)
                message = (
                    f"slot {slot}: a wired Scene Entity replaced {len(lost)} locked "
                    f"widget value(s) ({', '.join(sorted(lost))}); the wire is the more "
                    "explicit statement"
                )
                warnings.append(message)
                LOGGER.warning("sceneweaver: %s", message)
        else:
            values, resolved_locks = _resolve_entity_fields(
                rng, pack, definitions, widgets,
                keyer=lambda name, slot=slot: key_for(slot, name),
                scene_filter=scene_filter,
                locked_paths=locked_paths,
                scene_scope=scene_scope,
            )
            for name, value in values.items():
                state[slot_path(slot, name)] = value
            locked_here.update(resolved_locks)

        situation_def = definitions[key_for(slot, SITUATION_FIELD)]
        situation_widget = _widget_value(situation_def, widgets)
        situation_path = slot_path(slot, SITUATION_FIELD)
        # A foreign guest acts from its own repertoire when the host place can
        # stage one of its acts; the host's default acts were written for things
        # the host knows, which is how a drop pod came to be "charging headlong".
        # A user's locked situation still wins.
        guest_act = None
        if slot in guests and situation_widget == RANDOM:
            guest, guest_fields = guests[slot]
            guest_act = guest_situation(
                rng, guest, pack, guest_fields, state.get(ENVIRONMENT_FIELD), scene_filter,
            )
        if guest_act is not None:
            state[situation_path] = guest_act
            locked_paths.add(situation_path)
            auto_locked.add(situation_path)
        else:
            state[situation_path] = (
                _resolve_one(
                    rng, pack, situation_def, situation_widget,
                    _scope_for(pack, state, situation_path), scene_filter, locked_paths,
                )
                if state.get(slot_path(slot, KIND_FIELD)) is not None
                else None
            )

    for first, second in relation_pairs(slots):
        key = relation_key(first, second)
        definition = definitions[key]
        state[key] = _resolve_one(
            rng, pack, definition, _widget_value(definition, widgets), {},
            scene_filter, locked_paths,
        )

    for first, second in relation_pairs(slots):
        key = relation_position_key(first, second)
        definition = definitions[key]
        state[key] = _resolve_one(
            rng, pack, definition, _widget_value(definition, widgets), {},
            scene_filter, locked_paths,
        )

    # A locked value that the filter would have masked survives, and says so.
    _warn_masked_locks(pack, state, address_of, locked_paths - auto_locked, scene_filter, warnings)

    # 6. Constraints.
    if guest_slot is not None and state[ENVIRONMENT_FIELD] not in subject_bans:
        # The place was chosen to hold the guest, so a native subject's rule
        # re-draws that subject, not the place: a generation ship's rule put a
        # pale crawler in high polar orbit.
        if ENVIRONMENT_FIELD not in locked_paths:
            auto_locked.add(ENVIRONMENT_FIELD)
        locked_paths.add(ENVIRONMENT_FIELD)
    guest_slots = frozenset(guests)
    _apply_constraints(
        rng, pack, state, address_of, locked_paths,
        scene_filter, slots, warnings,
        sticky_bans={ENVIRONMENT_FIELD: subject_bans},
        guest_slots=guest_slots,
        auto_locked=frozenset(auto_locked),
    )

    # A wired field the user did NOT choose can be re-drawn by a rule; when the
    # re-draw empties it, the Entity node showed a value the scene no longer
    # has, so it is reported once per slot rather than silently dropped. Budget
    # cuts happen later and are not rule decisions, so they are not counted.
    for slot, supplied_values in wired_supplied.items():
        if slot == guest_slot:
            continue  # nobody saw a guest before it was placed
        dropped = [
            name
            for name, value in supplied_values.items()
            if value is not None
            and name not in wired_chosen[slot]
            and state.get(slot_path(slot, name)) is None
        ]
        if dropped:
            message = (
                f"slot {slot}: a rule dropped {len(dropped)} wired field(s) this "
                f"place cannot hold ({', '.join(sorted(dropped))})"
            )
            warnings.append(message)
            LOGGER.warning("sceneweaver: %s", message)

    # A drawn wired value the constraint pass replaced. Not a warning -- the place
    # could not hold it and nobody chose it -- but the Entity node showed it, so the
    # node face says what changed.
    redrawn: dict[str, list[str]] = {}
    for slot, supplied_values in wired_supplied.items():
        if slot == guest_slot:
            continue  # nobody saw a guest before it was placed
        changed = sorted(
            name
            for name, value in supplied_values.items()
            if value is not None
            and name not in wired_chosen[slot]
            and state.get(slot_path(slot, name)) not in (None, value)
        )
        if changed:
            redrawn[str(slot)] = changed

    # 7. The detail budget, then assemble.
    #
    # The allowance depends on how many slots the scene actually *occupies*,
    # not on how many it has, so a two-entity scene budgeted for two rather
    # than for four. Counted first, before anything is cut, because cutting
    # slot 1 cannot be allowed to depend on whether slot 3 has been reached yet.
    occupied = [
        slot for slot in range(1, slots + 1)
        if state.get(slot_path(slot, KIND_FIELD)) is not None
    ]
    entities: list[ResolvedEntity] = []
    for position, slot in enumerate(occupied, start=1):
        voice = guests[slot][0] if slot in guests else pack
        values = (
            dict(guests[slot][1]) if slot in guests
            else {name: state.get(slot_path(slot, name)) for name in voice.entity_fields}
        )
        wired = sources[slot] == SOURCE_WIRED
        archetype = _archetype_for(voice, values)
        values = apply_budget(
            voice, values,
            # A wired slot takes the top allowance for this scene -- what slot 1
            # gets -- rather than its own position's. Wiring a whole node in is
            # the request for depth; it is a promotion, never an exemption.
            budget=allowance_for(len(occupied), 1 if wired else position),
            archetype=archetype,
            locked=per_slot_locked[slot],
            # The fields this slot actually shows a dropdown for. A wired or
            # guest slot is not described by host widgets, so it passes none
            # and spends the whole allowance on its own pack's priority.
            visible=(
                frozenset() if wired or slot in guests
                else _visible_fields(pack, widget_defs, slot)
            ),
            omits=archetype.omits if archetype is not None else frozenset(),
            wired=wired,
            rng=rng,
        )
        for name, value in values.items():
            state[slot_path(slot, name)] = value
        entities.append(
            ResolvedEntity(
                index=slot,
                source=sources[slot],
                genre=genres[slot],
                fields=values,
                situation=state.get(slot_path(slot, SITUATION_FIELD)),
            )
        )

    occupied = {entity.index for entity in entities}
    relations: list[ResolvedRelation] = []
    for first, second in relation_pairs(slots):
        value = state.get(relation_key(first, second))
        if value is None or first not in occupied or second not in occupied:
            # A relation needs both ends. Dropping it is the never-negate rule
            # again: say nothing rather than invent the missing partner.
            continue
        relations.append(
            ResolvedRelation(
                endpoints=(first, second),
                value=value,
                position=state.get(relation_position_key(first, second)),
            )
        )

    # The context sentence pattern is chosen here, not in the renderer: the
    # renderer is pure and owns no RNG, and this is the last draw in the
    # function, so it shifts no earlier one.
    # A framing that needs depth is only offered where the place has it: "In the
    # distance, a stack of sealed cargo pods is visible" is a fine sentence in
    # orbit and nonsense in a cockpit. The index recorded is into the WHOLE
    # tuple, not into the eligible subset, so the renderer keeps indexing the
    # pack's own list and the document still round-trips.
    context_patterns = pack.prose.context_sentences
    here = affordances_of(pack, state.get(ENVIRONMENT_FIELD) or "")
    # A foreground framing also needs a context that can sit near: "In the
    # foreground is a ringed moon" puts the sky in front of the subject.
    context_traits = pack.value_traits.get(CONTEXT_FIELD, {}).get(
        state.get(CONTEXT_FIELD) or "", frozenset()
    )
    eligible = [
        index
        for index, pattern in enumerate(context_patterns)
        if pattern.needs <= here and pattern.traits <= context_traits
    ]
    context_index = (
        rng.choice(eligible) if eligible and state.get(CONTEXT_FIELD) else None
    )

    meta = {
        "seed": seed,
        "genre": pack.slug,
        "schema_version": JSON_SCHEMA_VERSION,
        "redrawn_fields": redrawn,
        "filter_applied": filter_label,
        "overridden_fields": overridden,
        "warnings": warnings,
        # Which context sentence pattern the scene drew. Recorded so the
        # document round-trips: the renderer is pure and needs the index, not
        # a fresh draw.
        "context_sentence_index": context_index,
        # The slot and genre a guest_genre draw filled, or None.
        "guest": guest_meta,
    }
    scene = ResolvedScene(
        environment=state.get(ENVIRONMENT_FIELD),
        context=state.get(CONTEXT_FIELD),
        context_sentence_index=context_index,
        entities=tuple(entities),
        relations=tuple(relations),
        meta=meta,
        # A placement places the hero; with slot 1 empty it places nothing.
        scene_values={
            name: state.get(name)
            if 1 in occupied or pack.prose.scene_field_moves.get(name) != MOVE_LEAD
            else None
            for name in scene_globals(pack)
            if name != CONTEXT_FIELD
        },
    )
    return render_prose(scene, pack), _to_json(pack, scene)


def generate_entity(
    seed: int,
    pack: GenrePack,
    *,
    widgets: Mapping[str, Any] | None = None,
    scene_filter: str = DEFAULT_SCENE_FILTER,
) -> tuple[str, dict[str, Any]]:
    """Generate one entity. Returns ``(prompt_text, SCENE_ENTITY payload)``.

    The Scene Entity node's whole job: one slot's morphology, with no
    environment, no situation and no relations -- the scene node owns all three,
    so an entity that carried its own would fight whichever scene it was wired
    into.

    ``widgets`` is keyed by the entity node's **bare** widget keys (``kind``),
    while the constraint pass addresses the same fields at slot 1
    (``entity1.kind``). That is deliberate and is what lets one rule set govern
    both node classes: a rule written about an entity's material reaches this
    node too, without the pack having to say so twice.
    """
    register_pack(pack)
    rng = random.Random(seed)
    widgets = dict(widgets or {})
    warnings: list[str] = []

    definitions = build_resolution_definitions(pack, ENTITY_NODE_SLOTS)
    address_of = {d.path: d for d in definitions.values() if not d.control}
    locked_paths: set[str] = set()

    values, locked = _resolve_entity_fields(
        rng, pack, definitions, widgets,
        keyer=lambda name: name,
        scene_filter=scene_filter,
        locked_paths=locked_paths,
        scene_scope={},
    )

    state = {slot_path(LONE_ENTITY_SLOT, name): value for name, value in values.items()}
    _warn_masked_locks(pack, state, address_of, locked_paths, scene_filter, warnings)
    _apply_constraints(
        rng, pack, state, address_of, locked_paths, scene_filter,
        LONE_ENTITY_SLOT, warnings,
    )
    values = {
        name: state[slot_path(LONE_ENTITY_SLOT, name)] for name in pack.entity_fields
    }

    # Budgeted as a wired slot at the top level, with the archetype's own cap: the
    # node renders exactly what the entity will contribute to a one-entity scene,
    # so its own preview cannot disagree with the wired result. The archetype cap
    # is what shortens a station without shortening a creature -- an uncapped call
    # here would draw all sixteen clause heads and render a shape no scene would
    # ever produce.
    archetype = _archetype_for(pack, values)
    values = apply_budget(
        pack, values,
        budget=allowance_for(1, 1),
        archetype=archetype,
        locked=locked,
        omits=archetype.omits if archetype is not None else frozenset(),
        rng=rng,
    )

    entity = ResolvedEntity(
        index=LONE_ENTITY_SLOT,
        source=SOURCE_WIDGETS,
        genre=pack.slug,
        fields=values,
        situation=None,
    )
    # Rendered through the scene renderer rather than through ``render_entity``
    # directly, so the sentence a user reads on this node is assembled by exactly
    # the code that will assemble it once the entity is wired into a scene.
    text = render_prose(ResolvedScene(entities=(entity,)), pack)
    return text, entity_payload(pack.slug, values, locked)


def key_for(slot: int, name: str) -> str:
    """Widget key for a slot's field. Thin alias so the pipeline reads flat."""
    return f"entity{slot}_{name}"


def _resolve_one(
    rng: random.Random,
    pack: GenrePack,
    definition: FieldDef,
    widget: Any,
    scope: "Mapping[str, str | None]",
    scene_filter: str,
    locked_paths: set[str],
    banned: "frozenset[str] | set[str]" = frozenset(),
) -> str | None:
    """Turn one widget value into one resolved value.

    "Random" draws; "None" omits; anything else is a lock and is recorded as one
    so the constraint pass knows not to overrule it.
    """
    if widget == NONE or widget is None:
        return None
    if widget == RANDOM:
        return _draw(rng, pack, definition, scope, scene_filter, banned)
    locked_paths.add(definition.path)
    return widget


def _to_json(pack: GenrePack, scene: ResolvedScene) -> dict[str, Any]:
    """The ``prompt_json`` document, in the shape the plan pins.

    Every field of every entity appears, ``None`` included: a reader has to be
    able to tell "not asked for" from "not in this genre", and only an explicit
    null does that.
    """
    entities = []
    for entity in scene.entities:
        record: dict[str, Any] = {
            "index": entity.index,
            "source": entity.source,
            "genre": entity.genre,
            "archetype": archetype_name_for(
                voice_of(entity.genre, pack),
                entity.fields,
            ),
        }
        for name in pack.entity_fields:
            record[name] = entity.get(name)
        record[SITUATION_FIELD] = entity.situation
        entities.append(record)
    return {
        ENVIRONMENT_FIELD: scene.environment,
        CONTEXT_FIELD: scene.context,
        **{name: scene.scene_values.get(name) for name in scene_globals(pack) if name != CONTEXT_FIELD},
        "entities": entities,
        RELATION_FIELD + "s": [
            {
                "endpoints": list(relation.endpoints),
                "value": relation.value,
                "position": relation.position,
            }
            for relation in scene.relations
        ],
        "_meta": dict(scene.meta),
    }


def scene_json_text(document: Mapping[str, Any]) -> str:
    """``prompt_json`` as the string the node outputs."""
    return json.dumps(document, indent=2, ensure_ascii=False)
