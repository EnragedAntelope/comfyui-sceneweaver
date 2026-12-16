# Round XXXII content: render status

The Round XXXII content (new subjects, places and acts) ships in 0.10.0. Each
entry below was judged from renders with the example workflow: the earlier
test batches, then batch `n1` (two renders of every new subject and place
after the reworks) and batch `n2` (re-renders of every fix `n1` asked for).
Only what renders well ships; what failed was pulled.

Verdicts: **works** (right in every render), **weak** (coherent, but the act
reads in only some renders), **pulled** (removed), **killed** (removed for
good after repeated failures).

## Sci-fi

Subjects:

- works: abyssal hunter, shell-backed reef grazer, cloud-grazing soarer (the
  dive is now spoken as coming down out of the sky), hound unit, serpent unit,
  scarab unit (spoken as "robot scarab"), void combat mech, hull-crawler robot,
  stellar collector array, hollowed moon fortress, membrane-winged hunter
  (wings named membranous, so they are no longer drawn feathered), hover skiff,
  maglev train
- weak: salvage construction mech (right in two of three renders in each of
  `n2` and `n3`; the miss reads as a ship). The 0.10.1 audit drew a mech in
  all six renders of its generic acts (`q1`), so the miss did not recur.
- pulled: broken ringworld (drawn as a toy gyroscope or an abstract ribbon in
  every round)

Places: all work.

Acts dropped by the concern audit, not by a render: the hull-crawler's and the
war robot's acts that hauled, towed or cut with an arm, and lost-limb acts. The
hull-crawler gained three acts to keep its variety floor, each rendered in `n3`
to `n5` before it shipped. Two first wordings failed there: a sealant spray
was never drawn, and a "scorched" crater drew fire in vacuum. The hound's
"pinning a raider" act dropped the raider in half its renders; "snarling over
a fallen armoured raider" drew him in both.

Batch `n6` rendered the values the reach audit revived. The avian's renamed
act, "wheeling in slow circles high overhead", works. Four combat acts moved to
the void combat mech failed (the rival mech was never drawn, the boarding pod
in one of two) and were dropped. The salvage mech's "hauling a dead engine
block by one arm" tripped the drag-without-grip concern class and became
"lifting a dead engine block out of a wreck", right in all three `n8` renders.

## Fantasy

Subjects:

- works: giant eagle, giant toad, lamia, lizardfolk warrior, queen, court
  jester, farmer, djinn, celestial guardian, river ferry, hot-air balloon,
  reindeer sleigh and dog sled (never worn; a festival or gilded look),
  werewolf (spoken as "he", drawn once), fisher (the act no longer has a
  haggling cook, who was drawn as a clone)

The farmer's wolf act was dropped (a farmer never fights, so it was never
drawn). Its first replacement, chasing an escaped goose, drew no goose in
`n6`; "carrying a squealing piglet under one arm" replaced it.

Places: all work.

## Horror

Subjects:

- works: fungus-ridden corpse, drowned bride, headless horseman, horned demon,
  gargoyle, doppelganger (exactly two people), ghost train, ghost ferry, murder
  of crows, swarm of moths, swarm of bats, swarm of wasps, cackling imp (the
  crucifix is held up by a trembling priest, so the imp no longer holds it)
- weak: strangling thorn vine, living marionette, antique hearse (the victim
  is missing in one render of each); the vine's open-grave act was dropped,
  since the vine never stands in a grave place. 0.10.1 re-rendered the acts
  that lost the victim (`q1` to `q3`): the marionette's drag and the vine's pin
  were renamed to acts that drew the victim in 3 of 3, and the shared "passing
  straight through" act was dropped from the hearse, ghost train and ghost
  ferry (0.10.1 in `docs/architecture.md`). Their other acts are unchanged and
  stay weak until rendered again.
- killed: television set (consistently weak)

The gargoyle's "blank stone eyes" are now drawn (they were silenced by a
borrowed "burning eye") and work in `n6`.

Places: all work. The upside-down manor hall is spoken as a hall whose
furniture hangs from the ceiling; "turned upside down" drew upside-down people.

## Lessons for the next content round

- Test a new subject's wording on the model before authoring its whole card.
- A far placement, or extra detail sentences, erase the act.
- A horror act needs an awake victim in contact with the menace.
- A subject needs a home place; a two-person hand-off of a weapon renders wrong.
- A person spoken as "they" is drawn twice. A subject whose noun names a man
  or a woman is spoken as "he" or "she" (`masculine` and `feminine` in
  `data/genre.py`).
- A second person named only by role in the act ("a haggling cook") is drawn
  as a copy of the subject.
- An object the subject acts on needs a holder in the frame, or the subject
  holds it ("a crucifix blackens" put it in the imp's hand).
- Giant space structures render small and toy-like when nothing in frame gives
  scale; the ringworld never recovered.
- The concern instruments read the raw value, not the spoken text, so a
  flagged unreleased value is renamed, not reworded through `SPOKEN`.
- The maintainer's bar is "would I put this in production"; a render that is
  merely recognisable is weak, not works.
