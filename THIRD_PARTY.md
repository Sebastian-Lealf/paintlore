# What Paintlore uses

None of these programs or models is inside this repository. `Install.cmd` downloads each one from its author, only if you want it, and each one keeps its own licence. Licences read at their source on 24 December 2026.

| What | What it does here | Licence |
|---|---|---|
| [FLUX.2 klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B) and its [VAE](https://bfl.ai/blog/flux-2) | Makes the photographs | Apache 2.0. The 9B version is not commercial: it is not used |
| [Qwen3 4B](https://huggingface.co/Qwen/Qwen3-4B) | Reads the description for FLUX.2 | Apache 2.0 |
| [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) | Doubles the size of the photographs | BSD 3-Clause |
| [ComfyUI](https://github.com/comfyanonymous/ComfyUI) | Runs the image AI | GPL-3.0, run as a separate program |
| [ComfyUI-GGUF](https://github.com/city96/ComfyUI-GGUF) | Reads compressed models | Apache 2.0 |
| [Blender](https://www.blender.org) | Looks at the model and writes the .glb | GPL-3.0, run as a separate program |
| [Bob](https://github.com/Bndrwe/bob) | Makes shapes by script. Optional | MIT |
| [Git for Windows](https://gitforwindows.org) | Runs the steps | GPL-2.0 |
| [xatlas](https://github.com/jpcy/xatlas), [NumPy](https://numpy.org), [Pillow](https://python-pillow.org) | UVs, numbers and pictures | MIT, BSD 3-Clause, MIT-CMU |
| [three.js](https://threejs.org) | The live 3D page. Included in `app/forja3d/web/vendor` | MIT |
| [MCP for Blender](https://github.com/ahujasid/mcp-for-blender) | Lets an AI work inside Blender. Optional, installed by its own installer | GPL-3.0, run as a separate program |
| [Blender Agent Skills](https://github.com/EL4CTEO/blender-skills) 1.3.2 | 28 guides. Included without changes in `app/forja3d/blender_skills`, with their licence | MIT |

The ready-made materials in `app/forja3d/materials` were made for this project with [Z-Image Turbo](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo) (Apache 2.0).

Paintlore is an independent project. It is not made or endorsed by the authors of any of them.
