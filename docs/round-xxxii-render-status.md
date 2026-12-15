# Round XXXII content: render status

This branch holds the Round XXXII content (new subjects, places and acts). It is
not released: 0.9.0 shipped only the audit fixes. Each entry below was judged
from renders with the example workflow (two or more images per subject or
place, `review2` and the earlier test batches), by the maintainer and in
review. A subject comes back in a release only after a passing render round.

Verdicts: **works** (both renders right), **weak** (usable, one defect seen),
**fails** (wrong in both renders), **reworked** (changed after a failing
render, not yet re-rendered), **killed** (removed for good).

## Sci-fi

Subjects:

- works: abyssal hunter, shell-backed reef grazer, cloud-grazing soarer, hound
  unit, serpent unit, scarab unit
- weak: void combat mech (unclear what it stands on), hull-crawler robot (odd
  scale), hover skiff (reads as a hovercraft boat)
- reworked: membrane-winged hunter (the kill was not drawn; the act is now
  "crouching over the torn carcass of a horned beast")
- fails: broken ringworld (drawn as a bracelet), stellar collector array,
  hollowed moon fortress (set on the ground, strike not drawn), salvage
  construction mech (stands on a snowfield in open space), maglev train
  (drawn running through a market hall)

Places:

- works: megacity thoroughfare, megacity tower rooftop, crowded alien bazaar,
  prison colony yard, giant frond thicket, ruined alien temple complex
- weak: starship breaking yard (escape pods drawn hanging like lamps),
  dockside spacer cantina (a large mech was placed in it; fixed with the
  `headroom` token, not re-rendered)

Space scenes in general were judged lackluster: giant structures render small
and toy-like, and acts at that scale (tumbling, being struck) are not drawn.

## Fantasy

Subjects:

- works: river ferry
- weak: queen (the knighting act cut her hand; replaced with "placing a medal
  around a kneeling warrior's neck"), djinn (a small djinn drawn towering)
- reworked: lamia (drawn in a kitchen and a ballroom; now lairs in ruins and
  caverns, spoken as "she"), werewolf and lizardfolk warrior (home places
  added), fisher and farmer (did not read as their trade), court jester (the
  pie act was not drawn and was removed)
- fails: hot-air balloon (envelope shape)
- dropped: spider-centaur and spider-folk (the hybrid body looks wrong)
- not judged on their own: giant eagle, giant toad, celestial guardian, dog
  sled, reindeer sleigh

Places:

- works: towering bamboo forest, terraced hillside vineyard, plunging waterfall
  gorge, bustling night market, canal city of arched bridges, weathered ship
  deck at sea, grand palace ballroom, domed star observatory
- castle kitchen: the place renders; the lamia placed in it did not belong

## Horror

Subjects:

- fails: murder of crows, swarm of moths, swarm of bats, swarm of wasps (the
  swarm is drawn as a few large, tidy insects or birds, the attack is not
  drawn, and the context is pulled into the foreground), ghost ferry,
  doppelganger (draws three people), strangling thorn vine (victims not
  readable), living marionette
- weak: headless horseman (the missing head does not read), horned demon (a
  ring of candles on a highway; now indoors only), gargoyle (placed away from
  stonework; now only in gothic places), ghost train (does not read as a
  ghost), drowned bride (does not read as horror)
- killed: television set (consistently weak)
- not judged on their own: fungus-ridden corpse, cackling imp, antique hearse

Places:

- works: deserted forest campsite, overgrown playground, abandoned school
  corridor, derelict subway platform, mildewed old library, derelict nursery,
  church belfry, upside-down manor hall, flooded hall of endless doors
- weak: abandoned train carriage and endless staircase over a black void (a
  far placement erased the act; far placement is now kept for idle acts only)

## Lessons for the next content round

- Test a new subject's wording on the model before authoring its whole card.
- A far placement, or extra detail sentences, erase the act.
- A horror act needs an awake victim in contact with the menace.
- A subject needs a home place; a two-person hand-off of a weapon renders wrong.
- A person spoken as "they" is often drawn twice; a subject whose noun says
  "she" is spoken as "she".
- Swarms are drawn as a few large, tidy animals, and old photographs in a
  scene read as part of the swarm. Do not retry a swarm subject without a new
  idea for how a model draws "many small things".
- Giant space structures (ringworld, collector array, moon fortress) render
  small and toy-like; a scale word alone does not fix it.
- A vehicle whose act names a setting (maglev train) is drawn in whatever
  place was drawn; it needs a home place, not just a guideway word.
- The maintainer's bar is "would I put this in production"; a render that is
  merely recognisable is weak, not works.

## Resuming this branch

- 0.9.0 (`temp/fixes-0.9.0`) was built by porting the fixes out of this branch,
  so after 0.9.0 merges, rebase or merge this branch onto `main`: expect
  conflicts in `data/*.py`, `tests/test_concern_regressions.py`,
  `docs/architecture.md` and `AGENTS.md`, and keep `main`'s side for every fix.
- Ship content in small batches: only "works" entries, each with a fresh
  render pair at release time. Re-render every "reworked" entry first.
- The test changes left here and not in 0.9.0: `_PRONOUN_FREE` additions, the
  `_EARTH` hover change, `test_content_additions`, the relation rows in
  `test_situations`, the `test_boundary` change, and the script updates.
- Answers already given to the maintainer: the reindeer sleigh shows its
  reindeer and is never worn; the doppelganger is meant to show a second
  person (it drew three, so it fails); the demon's ring of candles is indoor
  only; the gargoyle needs a stonework place.
