# Content Ideas Todo (Parked for Future Review)

Status: **parked for future review; nothing below is authored or committed to data modules yet.**

Every accepted entry must be added with its full card (pool literal, tag, tier, needs, stances,
traits, cardinality class, and spoken form where needed) per `docs/architecture.md`, then checked
with `python tests/validate_data.py`, `scripts/reach_audit.py`, and render-testing. Check live pool
sizes with `python tests/validate_data.py` or `python scripts/builtin_options.py`.

Watch the existing authoring rules during review:
- single-frame legibility with no off-frame actors or negations
- no rendering, lighting, camera, or style words
- no Earth-object render traps (see `TRAP_PHRASES` and `foreign_nouns`)
- horror acts name the victim or menace; haunted-place acts unsettle while empty

---

## 1. Sci-Fi

Thinner areas to widen: `space station` and `alien artifact` variants, the `cloud layer` band, and
non-hull aesthetics.

### Variants (`variant`)
- `space station`:
  - `monastic-order` (cloistered void-order domes and censer vents)
  - `quarantine-sealed` (amber hazard bulkheads and airlock bars)
  - `salvage-welded` (mismatched donor hulls)
  - `research-chartered` (white thermal foil and sensor trusses)
- `alien artifact`:
  - `crystalline-grown`
  - `obsidian-carved`
  - `brass-inlaid`
  - `coral-calcified`
  - `abyssal-sunk`
- `starship` / `wreck`:
  - `scout-rigged` (long sensor booms and bare struts)
  - `colony-ark` (drum-shaped hab rings and seed vaults)
  - `quarantine-sealed`
  - `cathedral-spired` (pairs well with void-order rites)
- `surface vehicle`:
  - `arctic-rigged` (wide ice-cleats and thermal shrouds)
  - `hazmat-sealed`
  - `dune-rigged` (sand-skirts and elevated intakes)

### Locations (`environment`)
- `cloud layer`:
  - `bioluminescent spore cloud deck`
  - `floating gas-harvester tether platform`
  - `frozen cirrus ice-crystal band`
  - `methane-rain cloud chasm`
  - `high-altitude solar-sail mooring deck`
- `interior`:
  - `hydroponic kelp-tank gallery`
  - `zero-g centrifuge garden`
  - `cryo-berth vault`
  - `orbital elevator counterweight shaft`
  - `decommissioned reactor hall`
- `planetary surface`:
  - `tidal salt-flat basin`
  - `petrified fungal forest`
  - `sinkhole cenote of a karst world`
  - `geothermal silica terraces`

### Subjects (`subkind`)
- `alien artifact`:
  - `star-map astrolabe`
  - `singing crystal pylon`
  - `suspended stasis sarcophagus`
  - `gravity-well anchor`
- `surface vehicle`:
  - `walking cargo crane`
  - `ice-boring rig`
  - `articulated rail-crawler`
  - `cable-winch cliff climber`
- `space station`:
  - `solar-mirror array`
  - `orbital tether counterweight`
  - `seed-vault conservatory`
  - `deep-space quarantine hulk`

### Situations (`situation`)
- `starship`:
  - `venting a silver plume of frozen coolant into vacuum`
  - `scraping a shower of sparks along a docking cradle`
  - `lowering a tethered cargo frame onto a landing pad`
  - `banking hard through a curtain of ash`
- `space station`:
  - `unfolding a vast petal array of solar mirrors`
  - `releasing a ring of escape pods into the void`
  - `catching a tumbling freighter with grappling arms`
- `alien artifact`:
  - `lifting a ring of loose boulders into slow orbit around itself`
  - `casting a crisp geometric grid across the surrounding stone`

---

## 2. Fantasy

Thinner areas to widen: `sky`, `underwater`, and `otherworld` bands, plus `small folk` and `undead`
subkinds.

### Locations (`environment`)
- `sky`:
  - `wind-carved stone spire above the clouds`
  - `chained floating citadel rampart`
  - `sky-dock lashed to a drifting crag`
  - `rainbow-mist cataract spilling off a sky island`
- `underwater`:
  - `giant ribcage reef`
  - `flooded bell-tower belfry`
  - `thermal vent field of black chimneys`
  - `bioluminescent pearl grotto`
- `otherworld`:
  - `mirror-still salt sea of reflections`
  - `endless stepped clockwork terrace`
  - `petrified forest of giant glass trees`
  - `bridge of woven starlight over a chasm`
- `settlement` / `interior`:
  - `terraced hillside vineyard`
  - `stone aqueduct viaduct`
  - `clockmaker's bell-tower loft`
  - `sunken bathhouse courtyard`

### Subjects (`subkind`)
- `small folk`:
  - `bog sprite`
  - `ash gremlin`
  - `mushroom folk`
  - `clockwork homunculus`
  - `candle-wax imp`
- `undead`:
  - `bone-cage colossus`
  - `barrow wight`
  - `skeletal warhorse`
  - `plague-shroud zealot`
  - `amber-preserved corpse`
- `construct`:
  - `stained-glass automaton`
  - `wicker harvest giant`
  - `porcelain court sentinel`
  - `clockwork owl`
- `mythic beast`:
  - `antlered frost hound`
  - `moss-backed tortoise giant`
  - `obsidian-feathered raven`
  - `lantern-jawed deep serpent`

### Variants (`variant`)
- `dragon`:
  - `jade-scaled`
  - `reef-encrusted`
  - `volcanic-plated`
  - `bone-crested`
  - `storm-maned`
- `structure`:
  - `cliff-carved`
  - `root-bound`
  - `salt-bleached`
  - `gilded-dome`
  - `ice-hewn`
- `vessel`:
  - `bone-ribbed`
  - `swan-prowed`
  - `iron-rammed`
  - `lantern-strung`

### Situations (`situation`)
- `dragon`:
  - `clinging vertically to a sheer castle tower wall`
  - `curling tightly around a stone spire`
  - `dragging a shattered longship across the shallows`
- `construct`:
  - `lifting a fallen stone arch back into place`
  - `splitting a boulder cleanly with one raised fist`
  - `kneeling beside a shattered forge anvil`
- `artifact`:
  - `hovering above a cracked marble plinth while pebbles orbit it`
  - `splitting a stone floor with glowing root-like cracks`
  - `freezing a pool of water outward in jagged rings`

---

## 3. Horror

Thinner areas to widen: `eldritch horror`, `spirit`, and `cursed object` subkinds; `graveyard`,
`waterside`, and `underwater` bands; and threat-bearing acts for non-mausoleum haunted places.

### Haunted-place threat acts (`situation`)
- `bleeding thick black tar down every boarded window as a trespasser backs away`
- `slamming its cellar doors shut over a clutching hand`
- `spilling a tide of pale grasping arms out from under its front porch`
- `bending its iron railings inward around a cornered lantern-bearer`
- `swallowing a fleeing figure through a sagging doorway filled with pitch-black water`

### Subjects (`subkind`)
- `eldritch horror`:
  - `geometric folding-plane entity`
  - `hollow porcelain-masked Leviathan`
  - `cathedral-ribbed sky tendril`
  - `crawling choir of fused hands`
  - `shifting staircase organism`
  - `mirror-surfaced polyhedron mass`
- `spirit`:
  - `lantern-bearing drowned sailor`
  - `headless coachman`
  - `ink-dripping shadow figure`
  - `bell-ringing plague shade`
  - `static-flickering hallway silhouette`
- `cursed object` (each needs an act showing a named witness or distortion of the place):
  - `brass gramophone`
  - `taxidermy stag head`
  - `cracked stained-glass triptych`
  - `iron birdcage`
  - `sewing machine`
  - `funeral wreath`
- `swarm`:
  - `swarm of pale moths`
  - `tide of black leeches`
  - `flocking eyeless crows`
  - `mass of crawling porcelain hands`

### Locations (`environment`)
- `graveyard`:
  - `flooded potter's field`
  - `columbarium wall of cracked niches`
  - `snow-drifted hillside cemetery`
  - `abandoned plague pit mound`
- `waterside`:
  - `fog-bound salt marsh causeway`
  - `collapsed stone breakwater`
  - `beached iron trawler hull`
  - `stagnant canal lock`
- `underwater`:
  - `flooded subway tunnel`
  - `sunken carnival carousel`
  - `submerged orchard of dead trees`
  - `drowned mine gallery`
- `town` / `interior`:
  - `empty laundromat after midnight`
  - `shuttered movie palace auditorium`
  - `abandoned meatpacking cold room`
  - `foggy highway rest stop`
  - `derelict greenhouse of dead vines`

### Variants (`variant`)
- `eldritch horror`:
  - `barnacle-crusted`
  - `static-warped`
  - `insect-chitin`
  - `wax-melted`
  - `geometry-fractured`
- `spirit`:
  - `frost-trailing`
  - `soot-smudged`
  - `water-logged`
  - `ash-scattering`
  - `wire-tangled`

---

## 4. Cross-Pack Additions

### Place states (`aspect`)
- Sci-Fi:
  - `under an eclipse of its parent gas giant`
  - `laced with drifting static arcs`
  - `strewn with cracked cryo-pods`
  - `veiled in rising coolant mist`
- Fantasy:
  - `blanketed in drifting autumn leaves`
  - `shrouded in knee-deep valley mist`
  - `during a shower of falling stars`
  - `strewn with shattered siege timbers`
- Horror:
  - `blanketed in thick drifting ash`
  - `slick with black frost`
  - `under a swarm of circling crows`
  - `strewn with overturned folding chairs`

### Pairwise relations (`relation`)
- Sci-Fi:
  - `tethering`
  - `salvaging`
  - `shielding`
  - `boarding`
  - `jamming`
  - `orbiting closely around`
- Fantasy:
  - `blessing`
  - `chaining`
  - `summoning`
  - `feasting beside`
  - `cornering`
  - `shielding`
- Horror:
  - `dragging under`
  - `mimicking`
  - `circling`
  - `pulling into a doorway`
  - `looming behind`
  - `offering a rusted key to`
