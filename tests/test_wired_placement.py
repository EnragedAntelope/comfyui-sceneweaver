"""The place adapts to a wired subject before the subject adapts to the place."""
from __future__ import annotations

import dataclasses
import random
import unittest

from data.fantasy import FANTASY_PACK
from data.genre import affordances_of, pool_options
from data.horror import HORROR_PACK
from data.scifi import SCIFI_PACK
from data.user_options import merge_user_options
from engine.foreign import homes, mask_for_filter
from engine.scene import (
    JSON_SCHEMA_VERSION,
    entity_payload,
    generate_entity,
    generate_scene,
)
from nodes.readout import scene_readout


def _drawn_vehicles(limit: int):
    """Scene Entity payloads whose kind was drawn as a surface vehicle."""
    found = 0
    for seed in range(2000):
        _text, payload = generate_entity(seed, SCIFI_PACK)
        if payload["fields"].get("kind") == "surface vehicle":
            found += 1
            yield seed, payload
            if found >= limit:
                return


class WiredPlacementTests(unittest.TestCase):
    def test_the_scene_keeps_the_subject_the_entity_node_showed(self) -> None:
        rng = random.Random(4242)
        kept_type = kept_form = total = 0
        for _ in range(600):
            _text, payload = generate_entity(rng.randrange(2**48), SCIFI_PACK)
            _text, document = generate_scene(
                rng.randrange(2**48), SCIFI_PACK, wired_entities={1: payload}, entity_count=1
            )
            record = document["entities"][0]
            total += 1
            kept_type += record["subkind"] == payload["fields"]["subkind"]
            kept_form += record["form"] == payload["fields"]["form"]
        self.assertGreaterEqual(kept_type / total, 0.98, f"type kept {kept_type}/{total}")
        self.assertGreaterEqual(kept_form / total, 0.95, f"form kept {kept_form}/{total}")

    def test_a_locked_place_re_draws_a_drawn_subject_that_cannot_exist_there(self) -> None:
        seen = 0
        for seed, payload in _drawn_vehicles(20):
            seen += 1
            _text, document = generate_scene(
                seed, SCIFI_PACK, widgets={"environment": "deep interstellar void"},
                wired_entities={1: payload}, entity_count=1,
            )
            record = document["entities"][0]
            with self.subTest(seed=seed):
                self.assertNotEqual(record["kind"], "surface vehicle")
                self.assertIsNotNone(record["form"])
        self.assertGreater(seen, 0)

    def test_re_drawn_wired_fields_are_recorded_and_shown(self) -> None:
        self.assertGreaterEqual(JSON_SCHEMA_VERSION, 3)
        for seed, payload in _drawn_vehicles(20):
            text, document = generate_scene(
                seed, SCIFI_PACK, widgets={"environment": "deep interstellar void"},
                wired_entities={1: payload}, entity_count=1,
            )
            redrawn = document["_meta"]["redrawn_fields"].get("1", [])
            self.assertIn("kind", redrawn)
            if not document["_meta"]["warnings"]:
                self.assertIn("re-drawn to fit", scene_readout(document, text)[-1])
            return
        self.fail("no drawn surface vehicle found to wire")

    def test_a_wired_entity_with_no_kind_yields_to_its_slot(self) -> None:
        for seed in range(30):
            _text, payload = generate_entity(seed, SCIFI_PACK, widgets={"kind": "None"})
            self.assertIsNone(payload["fields"]["kind"])
            _text, document = generate_scene(
                seed + 1000, SCIFI_PACK, wired_entities={1: payload}, entity_count=1
            )
            record = document["entities"][0]
            with self.subTest(seed=seed):
                self.assertIsNotNone(record["kind"])
                self.assertTrue(
                    any("has no kind" in message
                        for message in document["_meta"]["warnings"]),
                    document["_meta"]["warnings"],
                )


def _guest(pack, kind: str, subkind: str) -> dict:
    """A Scene Entity payload of ``subkind``, drawn (not locked) under a locked kind."""
    for seed in range(4000):
        _text, payload = generate_entity(seed, pack, widgets={"kind": kind})
        if payload["fields"].get("subkind") == subkind:
            return payload
    raise AssertionError(f"no {subkind} drawn")


class CrossGenrePlacementTests(unittest.TestCase):
    """Round XXV: a guest keeps its habitat even where the host has no word for it."""

    def _places(self, guest_pack, kind, subkind, host):
        payload = _guest(guest_pack, kind, subkind)
        for seed in range(25):
            _text, document = generate_scene(seed, host, wired_entities={1: payload}, entity_count=1)
            yield affordances_of(host, document["environment"]), document["environment"]

    def test_a_planet_in_a_genre_without_space_hangs_in_the_sky(self) -> None:
        # A rogue planet was put in a manor ballroom (#1136).
        for afforded, place in self._places(SCIFI_PACK, "celestial body", "rogue planet", HORROR_PACK):
            with self.subTest(place=place):
                self.assertIn("sky", afforded)

    def test_a_flying_ship_in_a_genre_without_gravity_words_still_flies(self) -> None:
        # Horror has no word for gravity, so a cloud skiff failed every strict placement (#1131).
        for afforded, place in self._places(FANTASY_PACK, "vessel", "cloud skiff", HORROR_PACK):
            with self.subTest(place=place):
                self.assertIn("sky", afforded)

    def test_a_guest_no_host_place_lets_stand_keeps_its_needs(self) -> None:
        # A war galley went into a cloud deck (#1036), a sunken submersible into an apothecary (#1089).
        for afforded, place in self._places(FANTASY_PACK, "vessel", "war galley", SCIFI_PACK):
            with self.subTest(place=place):
                self.assertIn("shoreline", afforded)
        for afforded, place in self._places(SCIFI_PACK, "wreck", "sunken submersible", FANTASY_PACK):
            with self.subTest(place=place):
                self.assertIn("submerged", afforded)

    def test_a_keepsake_is_not_set_in_an_open_landscape(self) -> None:
        # A cursed keepsake in an open dune sea was drawn the size of a house (#899).
        for host in (SCIFI_PACK, FANTASY_PACK):
            payload = _guest(HORROR_PACK, "cursed object", "porcelain doll")
            for seed in range(25):
                _text, document = generate_scene(seed, host, wired_entities={1: payload}, entity_count=1)
                with self.subTest(host=host.slug, place=document["environment"]):
                    self.assertNotIn(
                        "open-landscape", host.value_traits["environment"].get(document["environment"], ())
                    )


class CrossGenreVocabularyTests(unittest.TestCase):
    """0.10.1: a guest keeps its own parts; the host's stranger pool never replaces them."""

    def test_every_guest_value_is_one_its_own_pack_can_draw(self) -> None:
        # A manticore in a sci-fi scene had "a pair of folding vanes" and a
        # werewolf in a pirate cove became "a cryptid ... with a carved finial".
        packs = (SCIFI_PACK, FANTASY_PACK, HORROR_PACK)
        for host in packs:
            for guest in packs:
                if guest is host:
                    continue
                for seed in (0, 1, 2, 4, 5, 64, 205, 266):
                    _text, payload = generate_entity(seed * 7 + 1, guest)
                    _text, document = generate_scene(
                        seed, host, wired_entities={1: payload}, entity_count=1
                    )
                    entity = document["entities"][0]
                    with self.subTest(host=host.slug, guest=guest.slug, seed=seed):
                        self.assertEqual(entity["subkind"], payload["fields"]["subkind"])
                        for name in guest.entity_fields:
                            value = entity.get(name)
                            if isinstance(value, str) and value != payload["fields"].get(name):
                                self.assertIn(value, pool_options(guest, name), name)

    def test_host_filter_does_not_overwrite_foreign_guest_fields(self) -> None:
        fantasy_payload = entity_payload(
            "fantasy",
            {
                "kind": "undead",
                "subkind": "skeleton",
                "surface_detail": "exposed ribs",
            },
            locked=(),
        )
        _text, document = generate_scene(
            1, HORROR_PACK, wired_entities={1: fantasy_payload},
            scene_filter="No gore", entity_count=1,
        )
        self.assertEqual(document["entities"][0]["surface_detail"], "exposed ribs")

        horror_payload = entity_payload(
            "horror",
            {
                "kind": "cryptid",
                "subkind": "mothman",
                "armament": "barbed stinger",
                "armament_count": "a pair of",
            },
            locked=(),
        )
        _text, document = generate_scene(
            1, SCIFI_PACK, wired_entities={1: horror_payload},
            scene_filter="Peaceful", entity_count=1,
        )
        self.assertEqual(document["entities"][0]["armament"], "barbed stinger")
        self.assertEqual(document["entities"][0]["armament_count"], "a pair of")

    def test_host_rules_do_not_mutate_overlapping_foreign_guest_values(self) -> None:
        for host, guest in ((FANTASY_PACK, HORROR_PACK), (HORROR_PACK, FANTASY_PACK)):
            kind = next(
                k for k in guest.kinds
                if "drowned revenant" in guest.pools["subkind"].get(k, ())
            )
            payload = entity_payload(
                guest.slug,
                {
                    "kind": kind,
                    "subkind": "drowned revenant",
                    "condition": "wild-eyed",
                    "variant": None,
                },
                locked=(),
            )
            for place in pool_options(host, "environment")[:15]:
                with self.subTest(host=host.slug, guest=guest.slug, place=place):
                    _text, document = generate_scene(
                        1, host, widgets={"environment": place},
                        wired_entities={1: payload}, entity_count=1,
                    )
                    entity = document["entities"][0]
                    self.assertEqual(entity["subkind"], "drowned revenant")
                    self.assertEqual(entity["condition"], "wild-eyed")
                    self.assertIsNone(entity["variant"])

    def test_mask_for_filter_clears_all_companions_of_masked_field(self) -> None:
        fields = {
            "kind": "starship",
            "emitters": "plasma vent",
            "emitter_count": "a pair of",
            "emitter_color": "amber",
        }
        pack = dataclasses.replace(
            SCIFI_PACK,
            entity_fields={
                **SCIFI_PACK.entity_fields,
                "emitters": dataclasses.replace(
                    SCIFI_PACK.entity_fields["emitters"], tag_scoped=True
                ),
            },
            tags={
                **SCIFI_PACK.tags,
                "emitters": {"plasma vent": "conflict_only"},
            },
        )
        mask_for_filter(pack, fields, frozenset(), "Peaceful")
        self.assertIsNone(fields["emitters"])
        self.assertIsNone(fields["emitter_count"])
        self.assertIsNone(fields["emitter_color"])

    def test_homes_cache_distinguishes_modified_pack_with_same_slug(self) -> None:
        identity = {
            "kind": "starship",
            "subkind": "scout ship",
            "form": "needle hull",
            "scale": "large",
        }
        _ = homes(SCIFI_PACK, identity)
        merged = merge_user_options(
            SCIFI_PACK, {"pools": {"environment": {"orbit": ["zzz-custom-orbit"]}}}
        )
        modified = dataclasses.replace(
            merged,
            place_affordances={
                **merged.place_affordances,
                "zzz-custom-orbit": frozenset({"open-space", "vast", "custom-aff"}),
            },
        )
        updated = homes(modified, identity)
        self.assertTrue(any("custom-aff" in shape for shape in updated))
