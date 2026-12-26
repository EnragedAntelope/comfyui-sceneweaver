"""The 0.14.0 content round: a new subject has a body of its own, and what failed stays out."""
from __future__ import annotations

import unittest

import data.genre as G
from data.fantasy import FANTASY_PACK
from data.horror import HORROR_PACK
from data.scifi import SCIFI_PACK
from engine.scene import generate_scene
from tests.boundary import negation_findings, rendering_findings

NEW_SUBKINDS = {
    "scifi": (SCIFI_PACK, (
        "seed-vault conservatory", "celestial astrolabe", "prismatic crystal pylon", "ice-boring rig",
    )),
    "fantasy": (FANTASY_PACK, (
        "anglerfish-headed serpent", "obsidian-feathered raven",
        "antlered frost hound", "moss-backed giant tortoise", "mushroom creature", "bog sprite",
        "bone-cage colossus", "coloured-glass knight", "wicker harvest giant",
        "porcelain court sentinel", "brass owl",
    )),
    "horror": (HORROR_PACK, (
        "lantern-bearing drowned sailor", "ink-dripping phantom", "static-flickering apparition",
        "porcelain-masked leviathan", "mirror-faced polyhedron",
        "mass of crawling porcelain hands",
    )),
}
#: Rendered, judged and dropped; docs/round-xxxiv-render-status.md says why.
DROPPED = {
    "scifi": (SCIFI_PACK, (
        "deep-space isolation station", "articulated rail-crawler", "shielding", "boarding", "hazmat-sealed",
        "under a total solar eclipse", "bioluminescent spore cloud deck",
    )),
    "fantasy": (FANTASY_PACK, (
        "brass homunculus", "ash gremlin", "tomb wight", "blight-shroud zealot", "stained-glass automaton",
        "summoning", "shielding", "beside a luminous silver lantern post", "beside a tall hanging lantern",
        "tarnished hand bell", "blessing", "chaining", "iron-rammed", "lantern-strung",
        "stern lantern", "lantern-hung window", "lantern pole", "tiny brass candle snuffer",
        "candle-wax imp", "skeletal warhorse",
    )),
    "horror": (HORROR_PACK, (
        "brass gramophone", "taxidermy stag head", "cracked stained-glass triptych", "iron birdcage",
        "sewing machine", "funeral wreath", "bell-ringing plague shade", "cathedral-ribbed sky tendril",
        "drowning", "circling", "crawling mass of fused hands", "tide of black leeches",
        "blocking the doorway from", "offering a rusted key to", "static-warped", "geometry-fractured",
        "music box", "spirit board", "puzzle box", "cracked mirror", "haunted family picture",
        "antique rocking chair", "grandfather clock", "dressmaker's mannequin",
        "ringing a ward bell over and over",
    )),
}


def _authored(pack: G.GenrePack) -> set[str]:
    found: set[str] = set()
    for pool in pack.pools.values():
        for values in (pool.values() if hasattr(pool, "values") else (pool,)):
            found.update(values)
    return found


class NewSubjectTests(unittest.TestCase):
    def test_a_new_subject_owns_its_silhouette(self) -> None:
        # Drawn from its group's pool, a glass knight was a clay golem in cast iron.
        for slug, (pack, subkinds) in NEW_SUBKINDS.items():
            for subkind in subkinds:
                with self.subTest(pack=slug, subkind=subkind):
                    self.assertTrue(pack.pools["form"].get(subkind))

    def test_a_new_subject_reads_clean(self) -> None:
        for slug, (pack, subkinds) in NEW_SUBKINDS.items():
            for subkind in subkinds:
                for seed in range(4):
                    text, doc = generate_scene(
                        seed, pack, widgets={"entity1_subkind": subkind}, entity_count=1)
                    with self.subTest(pack=slug, subkind=subkind, seed=seed):
                        self.assertEqual([e["subkind"] for e in doc["entities"]], [subkind])
                        self.assertEqual(rendering_findings(text) + negation_findings(text), [], text)

    def test_what_failed_in_render_stays_out(self) -> None:
        for slug, (pack, values) in DROPPED.items():
            with self.subTest(pack=slug):
                self.assertEqual(sorted(_authored(pack) & set(values)), [])


class PlaceAndBodyTests(unittest.TestCase):
    def test_a_doll_is_never_painted_black(self) -> None:
        # A black-painted dummy with red cheeks and lips was drawn as a minstrel doll.
        for subkind in ("porcelain doll", "ventriloquist dummy", "living marionette"):
            pools = HORROR_PACK.pools
            looks = pools["primary_color"].get(subkind, pools["primary_color"]["cursed object"]) + \
                pools["material"][subkind]
            with self.subTest(subkind=subkind):
                self.assertEqual([v for v in looks if "black" in v or "soot" in v or "charred" in v], [])

    def test_deep_snow_is_not_rained_on(self) -> None:
        for place in ("snow-drifted hillside cemetery", "snowbound pine woods"):
            drawn = {generate_scene(seed, HORROR_PACK, widgets={"environment": place}, entity_count=1)[1]["aspect"]
                     for seed in range(60)}
            with self.subTest(place=place):
                self.assertEqual({a for a in drawn if a and ("rain" in a or "drizzle" in a or "leaves" in a)}, set())

    def test_nothing_huge_stands_on_the_slender_bridge(self) -> None:
        place = "slender silver bridge over a bottomless chasm"
        for seed in range(60):
            _, doc = generate_scene(seed, FANTASY_PACK, widgets={"environment": place}, entity_count=1)
            with self.subTest(seed=seed):
                self.assertNotIn(doc["entities"][0]["subkind"], (
                    "woolly mammoth", "hill giant", "frost giant", "cyclops", "ettin", "bone-cage colossus",
                    "painted travelling wagon"))


class RefillLockTests(unittest.TestCase):
    def test_a_refilled_type_still_holds_the_locked_part(self) -> None:
        # The refill after the constraint pass ignored the lock: an ice moon's mantle was
        # put on a star, a black hole or a rogue planet in about a third of the seeds.
        for seed in (4, 5, 13, 15, 16, 17, 18, 22, 24, 26):
            _, doc = generate_scene(
                seed, SCIFI_PACK, widgets={"entity1_material": "ice-and-dust mantle"}, entity_count=1)
            with self.subTest(seed=seed):
                self.assertEqual([e["subkind"] for e in doc["entities"]], ["ice moon"])


if __name__ == "__main__":
    unittest.main()
