# Scene Entity

Describes one subject in full, for a **Scene Weaver** slot. It is optional: the Scene
Weaver already describes its own subjects. Use this node to build one subject and
reuse it across many scenes, to describe a second one just as richly, or to bring in
a subject from another genre.

## Quick start

1. Set **Kind**, then **Type**. The other lists shorten to what fits them.
2. Lock the fields you care about and leave the rest on `Random`. `None` leaves a
   field out.
3. Wire `entity` into `entity_1_in` (or 2, 3, 4) on a Scene Weaver of any genre.

## What the Scene Weaver still decides

- The place, what the subject is doing, and how it relates to the others.
- A field you **locked** here is kept. A field drawn at **random** here can be drawn
  again when no place suits it; the lines under the Scene Weaver say when that happens.

## Outputs

- `entity`: wire this into a Scene Weaver.
- `entity_text`: this subject alone, as prose, for reading or for a prompt of its own.

Hover any control for its own explanation. The full guide is in the
[README](https://github.com/EnragedAntelope/comfyui-sceneweaver#readme).
