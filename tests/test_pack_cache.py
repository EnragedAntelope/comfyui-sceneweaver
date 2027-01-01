"""``per_pack`` answers from its table only for the very pack it asked."""
from __future__ import annotations

import dataclasses
import unittest

from data.genre import RULE_EXCLUDE, ConstraintRule
from data.scifi import SCIFI_PACK
from engine import scene
from engine.pack_cache import per_pack


class PerPackTests(unittest.TestCase):
    def setUp(self) -> None:
        self.calls: list[tuple] = []

        @per_pack(3)
        def ask(pack, *args):
            self.calls.append((pack, *args))
            return [pack.slug, *args]

        self.ask = ask

    def test_a_question_is_worked_out_once(self) -> None:
        first = self.ask(SCIFI_PACK, 1)
        self.assertIs(self.ask(SCIFI_PACK, 1), first)
        self.assertEqual(self.ask(SCIFI_PACK, 2), ["scifi", 2])
        self.assertEqual(len(self.calls), 2)

    def test_a_pack_with_the_same_slug_is_another_pack(self) -> None:
        other = dataclasses.replace(SCIFI_PACK)
        for pack in (SCIFI_PACK, other, SCIFI_PACK):
            self.ask(pack, 1)
        # Two calls, not three: neither pack pushes the other's answer out.
        self.assertEqual([call[0] is other for call in self.calls], [False, True])

    def test_a_recycled_id_is_not_taken_for_the_old_pack(self) -> None:
        other = dataclasses.replace(SCIFI_PACK)
        self.ask.table[(id(other), 1)] = (SCIFI_PACK, "the old pack's answer")
        self.assertEqual(self.ask(other, 1), ["scifi", 1])

    def test_the_table_stays_within_its_limit(self) -> None:
        for n in range(20):
            self.ask(SCIFI_PACK, n)
            self.assertLessEqual(len(self.ask.table), 3)

    def test_a_modified_pack_gets_its_own_rules(self) -> None:
        rule = ConstraintRule(
            type=RULE_EXCLUDE, field="entity*.kind", value="starship",
            excludes_field="entity*.scale", excludes_values=("planted",), reason="planted",
        )
        changed = dataclasses.replace(SCIFI_PACK, constraints=(*SCIFI_PACK.constraints, rule))
        state = {"entity1.kind": "starship"}
        for pack, planted in ((SCIFI_PACK, False), (changed, True), (SCIFI_PACK, False)):
            banned = scene._banned_by_state(pack, state, {}, "Any", 1)
            self.assertEqual("planted" in banned.get("entity1.scale", ()), planted)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
