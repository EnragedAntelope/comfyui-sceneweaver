# Scene Weaver

Writes a whole scene as prose: a place, one to four subjects, what each is doing
and how they relate. It works on its own; leave everything on `Random` and run it.

## Quick start

1. Wire `prompt_text` into your text encoder.
2. Put your style in front of it, for example `cinematic analog film still.` The
   node never mentions lighting, lens or medium, so without a style the image looks flat.
3. Run a few seeds. When you like something, lock the two or three fields that
   made it work and leave the rest on `Random`.

## What a dropdown can be

- `Random`: drawn fresh each seed.
- A value: locked. Random fields are drawn to fit around it.
- `None`: left out. Set a slot's **Kind** to `None` to remove that subject.

Set **Kind** first, then **Type**: the other lists shorten to what fits them.

## The controls that are not descriptions

- **Entities**: how many subjects. One renders best, two is usually fine, and three
  or four read as a crowd. More rows appear as you raise it.
- **Scene filter**: what random draws may pick. A value you lock is always kept.
- **Bulk edit widgets**: turns every `None` into `Random` or back, once. Locked
  values are not touched.
- **Relation** and **Position**: how two subjects relate. They start on `None`.
- **Guest genre**: brings in one subject from another genre.

## Inputs and outputs

- `entity_1_in` to `entity_4_in`: optional. A **Scene Entity** wired here describes
  that slot. This node still decides what the subject is doing.
- `prompt_text`: the prompt.
- `prompt_json`: the same scene as data. Do not wire it into a text encoder.

## The lines under the node

After a run they show the place and subjects, then the length and any warnings. A
warning means two of your choices disagree, and says which one was kept. Hover the
lines to read them in full.

Hover any control for its own explanation. The full guide is in the
[README](https://github.com/EnragedAntelope/comfyui-sceneweaver#readme).
