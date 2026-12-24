# Paintlore

[Español](README.es.md)

**Your AI makes the 3D model. Your own computer paints it.**

![A generator before and after](docs/before_after.jpg)

Claude, Codex and the like already make good shapes in Blender. What they cannot do is the surface: the model comes out clean, flat and plastic. Paintlore gives them that hand. It is an MCP server: your AI calls `paint`, an image AI on your graphics card photographs the object, and the photographs become its textures.

Nothing is uploaded, there is no account, and it costs nothing per model.

![Your model, the photographs, the texture and the result](docs/steps.jpg)

1. **Your model, as it is.** Flat colours are enough.
2. **Photographs.** The local AI turns eight views of your model into photographs of the real object, with its rust, its dust and its scratches.
3. **Textures.** The photographs are laid on the surface: colour, roughness and metal, and relief.
4. **The same model, painted.** A `.glb` ready for Blender, Godot, Unity or Unreal.

The shape does not change, nor do the parts, their names or their pivots. The wheel that turned still turns.

## Start

You need Windows or Linux, an NVIDIA card with 8 GB or more, and [Python 3.11 or newer](https://www.python.org/downloads/). It has been tried on a 16 GB card; 8 and 12 GB are calculated from the size of the files.

### Windows

1. Download this repository into a folder without spaces or accents, such as `D:\Paintlore`.
2. Open `Install.cmd`. It says what is missing and how much it weighs, and downloads it if you say yes: Git, ComfyUI, Blender and the image AI, about 9.7 GB in total. What you already have is not downloaded again.
3. Copy the line that it shows at the end:

```
claude mcp add paintlore -- "D:/Paintlore/app/.venv/Scripts/python.exe" -X utf8 "D:/Paintlore/paintlore.py"
```

For Codex the line begins with `codex mcp add`. For Claude Desktop, Cursor and others it also prints the block for their settings.

4. Tell your AI: *"Paint generator.glb with Paintlore. It is an old portable generator, with chipped red paint and rust."*

You can also let your AI install it: give it the address of this repository and ask it to follow this page.

### Linux

```
sudo apt update && sudo apt install python3-venv ffmpeg git curl
git clone https://github.com/Sebastian-Lealf/paintlore
cd paintlore
bash Install.sh
```

It asks the same things as on Windows. At the end, copy the line that it shows to connect your AI, and go on with step 4.

Linux support is new. Tried on Ubuntu 24.04 inside Windows (WSL) with a 16 GB NVIDIA card: the installer and a whole painting (5 min 40 s, with the memory limited to 8 GB) work and the model comes out like the Windows one. Not tried yet on a computer with only Linux, nor on other distributions. On WSL, keep the AIs inside the Linux disk: read from `/mnt/c` they load much slower. If something fails, open an issue.

## Tried with Claude Sonnet, without Blender

![A fire hydrant: the model, a photograph and the painted result from two sides](docs/hydrant.jpg)

Sonnet wrote the shape with Bob, and the local AI painted it: eight photographs, one for each side, in just under four minutes on a 16 GB card. Nobody retouched anything.

## Two ways to make the shape

| | With Blender | With Bob, the cheap way |
|---|---|---|
| What it is | Your AI models in Blender as always | [Bob](https://github.com/Bndrwe/bob) makes solids from a script of one page |
| Good for | Anything, also organic shapes | Furniture, tools, machines, buildings, simple vehicles |
| Which AI | The best you have | **Claude Sonnet is enough**: it writes one page of text instead of dozens of steps |
| Textures | `paint` | `paint`, or `texture`: ready-made materials in seconds, without a graphics card |

Bob comes inside the same server, so with Sonnet and Bob you do not need to open Blender at all. Paintlore uses its own copy in the background to look at the model.

## Watch it in 3D while it is being made

![The live page: your model and the painted one, the photographs and the textures](docs/live.jpg)

A page on your own computer, with nothing to install. Turn the model with the mouse and see each phase as it arrives: every version of the shape, the eight photographs, the textures, and a line that you drag to compare your model with the painted one. Your AI opens it with `live`.

## Blender for your AI

If your AI does not work inside Blender yet, `Install.cmd` (`Install.sh` on Linux), or the piece `hands` of `setup`, leaves it ready:

- **[MCP for Blender](https://github.com/ahujasid/mcp-for-blender)**, so that Claude, Codex, Cursor and others can work in the Blender that is open. Its own installer runs, and your AI apps are connected.
- **[Blender Agent Skills](https://github.com/EL4CTEO/blender-skills)**: 28 guides about modelling, UVs, materials, light, cameras, rigging, animation and checking the result. They are copied to the skills folders of Claude Code and Codex. If you already have one, yours is not touched.

Both are made by other people and keep their licences (GPL-3.0 and MIT). The guides are written for Blender 5.2 and newer.

## Without any AI connected

```
app\.venv\Scripts\python.exe -X utf8 paintlore.py paint pump.glb "An old petrol pump: cream enamel with rust, black rubber hose"
```

On Linux it begins with `.venv/bin/python -X utf8 paintlore.py`.

Then you are the judge: `mira.png`, in the folder of the result, shows each photograph next to your model.

## What your AI can call

| Tool | What it does |
|---|---|
| `guide` | How to get good textures, and how to work with Blender or with Bob |
| `setup` | What this computer has and what is missing. It never downloads without your yes |
| `paint`, `painting` | Paints a model, and shows how it goes, photographs included. Your AI is the judge: it repeats the photographs that are wrong |
| `live` | Opens the page where you turn the model in 3D |
| `spec`, `build`, `read`, `parameter`, `transform`, `picture` | Make and correct a shape with Bob |
| `materials`, `texture` | The ready-made materials |

[SKILL.md](SKILL.md) is the short version for AIs that use skills, and [prompts](prompts) has requests ready to copy: paint one model, model and paint, do it cheaply with Bob, or paint a whole folder with the same look.

## What it does badly

- Text, faces and very thin wires.
- The inside of things, and the parts that no camera sees: they get the colour of their surroundings.
- A model of one single grey. Give each material its own flat colour.
- The colour of a small part can change: in one of our tests a grey plate came out red, and the program did not notice.
- Sometimes the image AI moves a part, or puts the front of the object on a side that is plain. Paintlore compares every photograph with your model, repeats the wrong ones one by one, and does not use the ones that are still wrong. It is not infallible: look at the result.

## Its family

- [Framelore](https://github.com/Sebastian-Lealf/framelore): the whole studio, with a window. The same textures, and also photographs, 3D models and short films.
- [bob-for-local-llms](https://github.com/Sebastian-Lealf/bob-for-local-llms): how a small AI on your computer learns to model with Bob.

## Licence

Free to use, change and share, also for games and works that you sell. What you may not do is sell Paintlore itself, or a service that is basically Paintlore: MIT with the [Commons Clause](LICENSE). That makes it source-available, not "open source" in the strict sense. The node in `nodos/forja` runs inside ComfyUI and is GPL-3.0. Every AI keeps its own licence: see [THIRD_PARTY.md](THIRD_PARTY.md).
