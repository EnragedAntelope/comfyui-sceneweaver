"""A trait table written as one literal keeps only the last entry for a key.

``{**{v: ("rain-aspect",) ...}, **{v: ("weather-aspect",) ...}}`` drops the first trait
without a word. It cost three sea monsters their size and let rain fall in deserts.
"""
from __future__ import annotations

import ast
import inspect
import unittest

from data import fantasy, horror, scifi


def lost_traits(source: str, names: dict) -> list[str]:
    """Traits an ``_add_traits`` literal gives a value and then replaces."""
    found = []
    for call in ast.walk(ast.parse(source)):
        if not (isinstance(call, ast.Call) and getattr(call.func, "id", "") == "_add_traits"):
            continue
        for table in (a for a in call.args if isinstance(a, ast.Dict)):
            seen: dict = {}
            for key, value in zip(table.keys, table.values):
                part = value if key is None else ast.Dict(keys=[key], values=[value])
                # The pack's own source, already imported: nothing foreign is evaluated.
                code = compile(ast.fix_missing_locations(ast.Expression(part)), "<trait table>", "eval")
                try:
                    entries = eval(code, names)
                except NameError:  # A name the pack deletes after use.
                    continue
                for name, traits in entries.items():
                    lost = set(seen.get(name, ())) - set(traits)
                    found += [f"line {call.lineno}: {name!r} loses {sorted(lost)}"] if lost else []
                    seen[name] = traits
    return found


class TraitTableTests(unittest.TestCase):
    def test_a_planted_loss_is_found(self) -> None:
        planted = '_add_traits("aspect", {**{v: ("rain",) for v in WET}, "in rain": ("weather",)})'
        self.assertEqual(lost_traits(planted, {"WET": ("in rain",)}), ["line 1: 'in rain' loses ['rain']"])

    def test_no_trait_is_lost(self) -> None:
        for pack in (scifi, fantasy, horror):
            with self.subTest(pack=pack.__name__):
                self.assertEqual(lost_traits(inspect.getsource(pack), vars(pack)), [])


if __name__ == "__main__":
    unittest.main()
