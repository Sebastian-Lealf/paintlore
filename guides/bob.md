# With Bob: the cheap way
Bob makes exact solids from a short script. The whole model is a page of text, so it costs an AI far less than driving Blender step by step, and it needs no graphics card. Claude Sonnet is enough for it; keep the biggest model for organic or very complex shapes.

1. `spec` without a topic lists the reference. Read `solids`, `profiles` and `materials` before writing.
2. `build` with the whole script. It answers with every part, or with the error and its line. Repeat until every part is a closed solid.
3. `picture` to look at it. Correct with `parameter` and `transform` when only a number changes.
4. Colours: one material for each real material, with a colour close to it.
5. Then choose:
   - `texture` with names from `materials`: ready-made materials, in seconds, without a graphics card and without downloading anything.
   - `paint`: photographs of that exact object, in minutes, with an NVIDIA card. Give it the same .pipe file.

Bob is good for furniture, tools, boxes, machines, buildings and simple vehicles. For people, animals, cloth and plants use Blender.
