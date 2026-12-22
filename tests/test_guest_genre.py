"""The Guest genre control: one subject from another genre, placed where it lives."""
from __future__ import annotations

import json
import unittest
from typing import Any

from data.fantasy import FANTASY_PACK
from data.genre import (
    ENVIRONMENT_FIELD,
    GUEST_OFF,
    guest_genre_options,
    parse_guest_genre,
    pool_options,
)
from data.horror import HORROR_PACK
from data.scifi import SCIFI_PACK
from engine.foreign import guest_fits_place
from engine.scene import SOURCE_GUEST, SOURCE_WIRED, generate_entity, generate_scene
from nodes.readout import scene_readout
from nodes.scene_entity import build_entity_node
from nodes.scene_weaver import build_scene_node, entity_socket_key

PACKS = (SCIFI_PACK, FANTASY_PACK, HORROR_PACK)
ALWAYS = "Any genre, always"
RANDOM = "Random"
SCIFI_ENTITY_NODE = build_entity_node(SCIFI_PACK)
SCIFI_SCENE_NODE = build_scene_node(SCIFI_PACK, PACKS)


def _scene(seed, host, choice=ALWAYS, **kwargs):
    return generate_scene(seed, host, guest_genre=choice, guest_packs=PACKS, **kwargs)


def _guest(document) -> Any:
    meta = document["_meta"]["guest"]
    return None if meta is None else document["entities"][meta["slot"] - 1]


class OptionTests(unittest.TestCase):
    def test_the_dropdown_offers_every_other_genre_twice(self) -> None:
        options = guest_genre_options(SCIFI_PACK, PACKS)
        self.assertEqual(options[0], GUEST_OFF)
        self.assertIn("Any genre, sometimes", options)
        self.assertIn(f"{FANTASY_PACK.display}, always", options)
        self.assertNotIn(f"{SCIFI_PACK.display}, always", options)
        self.assertEqual(len(options), 1 + 2 * len(PACKS))

    def test_every_option_parses_back(self) -> None:
        for option in guest_genre_options(HORROR_PACK, PACKS)[1:]:
            name, how = parse_guest_genre(option)
            self.assertIsNotNone(name, option)
            self.assertIn(how, ("always", "sometimes"))
        self.assertEqual(parse_guest_genre(GUEST_OFF), (None, None))
        self.assertEqual(parse_guest_genre("Fantasy, often"), (None, None))


class OffTests(unittest.TestCase):
    def test_off_is_the_scene_without_the_control(self) -> None:
        for host in PACKS:
            for seed in range(40):
                with self.subTest(host=host.slug, seed=seed):
                    plain = generate_scene(seed, host)
                    off = _scene(seed, host, GUEST_OFF)
                    self.assertEqual(plain, off)
                    self.assertIsNone(off[1]["_meta"]["guest"])


class AlwaysTests(unittest.TestCase):
    def test_always_adds_a_guest_of_another_genre_in_the_last_slot(self) -> None:
        for host in PACKS:
            for count in (1, 2, 3):
                for seed in range(15):
                    with self.subTest(host=host.slug, count=count, seed=seed):
                        _text, document = _scene(seed, host, entity_count=count)
                        guest = _guest(document)
                        self.assertIsNotNone(guest, document["_meta"]["warnings"])
                        self.assertEqual(document["_meta"]["guest"]["slot"], count)
                        self.assertEqual(guest["source"], SOURCE_GUEST)
                        self.assertNotEqual(guest["genre"], host.slug)

    def test_a_named_genre_is_the_only_guest(self) -> None:
        for seed in range(20):
            _text, document = _scene(seed, SCIFI_PACK, f"{HORROR_PACK.display}, always")
            self.assertEqual(document["_meta"]["guest"]["genre"], HORROR_PACK.slug)

    def test_the_guest_stands_in_one_of_its_homes(self) -> None:
        """A native subject's rule once re-drew the place: a pale crawler in orbit."""
        for host in PACKS:
            for seed in range(60):
                with self.subTest(host=host.slug, seed=seed):
                    _text, document = _scene(seed, host, entity_count=2)
                    guest = _guest(document)
                    pack = next(p for p in PACKS if p.slug == guest["genre"])
                    self.assertTrue(guest_fits_place(
                        pack, host, guest, document["environment"], any_stance=True,
                    ), (guest["kind"], guest["subkind"], document["environment"]))

    def test_a_locked_place_gets_a_guest_that_lives_there(self) -> None:
        for place in pool_options(FANTASY_PACK, ENVIRONMENT_FIELD)[:12]:
            with self.subTest(place=place):
                _text, document = _scene(3, FANTASY_PACK, widgets={ENVIRONMENT_FIELD: place})
                self.assertEqual(document["environment"], place)
                guest = _guest(document)
                if guest is None:
                    self.assertTrue(document["_meta"]["warnings"])
                    continue
                pack = next(p for p in PACKS if p.slug == guest["genre"])
                self.assertTrue(guest_fits_place(pack, FANTASY_PACK, guest, place, any_stance=True))

    def test_a_locked_slot_is_never_taken(self) -> None:
        """The guest is added beside a locked subject, never over it."""
        kind = pool_options(SCIFI_PACK, "kind")[0]
        _text, document = _scene(5, SCIFI_PACK, entity_count=1, widgets={"entity1_kind": kind})
        self.assertEqual(document["entities"][0]["kind"], kind)
        self.assertEqual(document["_meta"]["guest"]["slot"], 2)

    def test_a_wired_entity_gets_a_guest_beside_it(self) -> None:
        """0.11.0: Entities 1 with a Scene Entity wired in never drew a guest."""
        for host in PACKS:
            for seed in range(15):
                with self.subTest(host=host.slug, seed=seed):
                    _t, wired = generate_entity(seed, host)
                    _text, document = _scene(
                        seed, host, entity_count=1, wired_entities={1: wired}
                    )
                    self.assertEqual(document["_meta"]["guest"]["slot"], 2,
                                     document["_meta"]["warnings"])
                    first, guest = document["entities"][:2]
                    self.assertEqual(first["source"], SOURCE_WIRED)
                    self.assertEqual(guest["source"], SOURCE_GUEST)
                    self.assertNotEqual(guest["genre"], host.slug)
                    pack = next(p for p in PACKS if p.slug == guest["genre"])
                    self.assertTrue(guest_fits_place(
                        pack, host, guest, document["environment"], any_stance=True,
                    ), (guest["kind"], guest["subkind"], document["environment"]))

    def test_the_scene_node_adds_a_guest_beside_a_wire(self) -> None:
        """The user's graph: Scene Entity into entity_1_in, Entities 1, always."""
        _t, wired = SCIFI_ENTITY_NODE.execute(
            seed=4, **{name: RANDOM for name in SCIFI_PACK.entity_fields}
        ).args
        for seed in range(10):
            with self.subTest(seed=seed):
                _text, raw = SCIFI_SCENE_NODE.execute(
                    seed=seed, entity_count=1, guest_genre=ALWAYS,
                    **{entity_socket_key(1): wired},
                ).args
                self.assertEqual(json.loads(raw)["_meta"]["guest"]["slot"], 2)

    def test_every_slot_taken_says_why(self) -> None:
        kind = pool_options(SCIFI_PACK, "kind")[0]
        widgets = {f"entity{n}_kind": kind for n in (1, 2, 3, 4)}
        _text, document = _scene(5, SCIFI_PACK, entity_count=4, widgets=widgets)
        self.assertIsNone(document["_meta"]["guest"])
        self.assertTrue(any("guest" in w for w in document["_meta"]["warnings"]))

    def test_the_same_seed_gives_the_same_guest(self) -> None:
        self.assertEqual(_scene(77, HORROR_PACK), _scene(77, HORROR_PACK))

    def test_the_readout_names_the_guest(self) -> None:
        text, document = _scene(9, FANTASY_PACK)
        display = document["_meta"]["guest"]["display"]
        self.assertIn(f"{display} guest", " ".join(scene_readout(document, text)))

    def test_the_readout_says_where_the_guest_went(self) -> None:
        text, document = _scene(9, FANTASY_PACK, entity_count=2)
        self.assertTrue(scene_readout(document, text)[2].endswith(", in slot 2"))
        _t, wired = generate_entity(9, FANTASY_PACK)
        text, document = _scene(9, FANTASY_PACK, entity_count=1, wired_entities={1: wired})
        self.assertTrue(document["_meta"]["guest"]["added"])
        self.assertIn("added beside your subjects", scene_readout(document, text)[2])

    def test_the_readout_names_the_guest_when_an_earlier_slot_is_empty(self) -> None:
        text, document = _scene(
            5, SCIFI_PACK, entity_count=3, widgets={"entity1_kind": "None"}
        )
        slot = document["_meta"]["guest"]["slot"]
        guest = next(e for e in document["entities"] if e["index"] == slot)
        self.assertIn(guest["subkind"], scene_readout(document, text)[2])

    def test_a_guest_warning_fits_on_the_node_face(self) -> None:
        kind = pool_options(SCIFI_PACK, "kind")[0]
        widgets = {f"entity{n}_kind": kind for n in (1, 2, 3, 4)}
        text, document = _scene(5, SCIFI_PACK, entity_count=4, widgets=widgets)
        line = scene_readout(document, text)[2]
        self.assertFalse(line.endswith("..."), line)
        self.assertIn("set one to Random", line)


class SometimesTests(unittest.TestCase):
    def test_sometimes_adds_a_guest_to_about_one_scene_in_three(self) -> None:
        for host in PACKS:
            with self.subTest(host=host.slug):
                hits = sum(
                    _scene(seed, host, "Any genre, sometimes")[1]["_meta"]["guest"] is not None
                    for seed in range(240)
                )
                self.assertGreater(hits, 240 * 0.22)
                self.assertLess(hits, 240 * 0.45)

    def test_a_scene_without_a_guest_is_the_scene_with_it_off(self) -> None:
        for seed in range(30):
            document = _scene(seed, SCIFI_PACK, "Any genre, sometimes")
            if document[1]["_meta"]["guest"] is None:
                self.assertEqual(document, _scene(seed, SCIFI_PACK, GUEST_OFF))


if __name__ == "__main__":
    unittest.main()
