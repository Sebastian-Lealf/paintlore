# Good textures, step by step
You make the shape and decide the materials. The image AI on this computer makes the photographs and turns them into textures.

1. `setup` once, to know if everything is here. Then `live`: it opens a page where the person turns the model and sees each phase. Give them the link.
2. Finish the shape first. A texture does not fix a bad shape: look at it from four sides and correct it.
3. Give every part its own material with a flat colour close to the real one. The painter uses those colours to know what is what: black tyres, grey steel, red tank. A model of one single grey gives poor results.
4. Do not model or paint wear, rust, dirt or letters. The photographs bring the wear. Letters come out invented: add them later yourself.
5. Export one .glb to the working folder, with real size in metres.
6. `paint` with one or two sentences in English: what it is, the material and colour of each part, how old it is, and where the wear is. Name only parts that the model has.
   Good: "An old portable generator: red painted steel tank, black tube frame with chipped paint, bare aluminium engine with oil stains, rubber wheels with dried mud."
   Bad: "A cool realistic generator, 4k, highly detailed."
7. `painting` every minute. While it works it shows the photographs it is making: if they are of another object, the words were wrong.
8. When it is done you get two pictures: the result, and a sheet with the eight views, your model above and its photograph below. **You are the judge.** The program only discards the photographs whose outline does not fit; it does not see a cap where your model is plain, or the front of the object on its back. Go view by view and ask: does the photograph have the same parts, in the same places?
9. For the wrong ones, `paint` again with the same model and the same description, `redo` with their numbers, and a `note` that says only what must be seen: "The back is one plain red surface with chipped paint". Do not name the part that is too many, not even to forbid it: the image AI draws what it reads. It takes about four minutes, most of it loading the AI.
10. If a view is wrong a second time, `redo` it with `strict`: the image AI then sees only your model and no sample of the other photographs, so there is nothing else to copy.
11. If what is wrong is the material or the look of everything, change the description instead.

You get the finished .glb and the loose textures: colour, roughness and metal (`orm`), and relief (`normal`). The parts keep their names, their pivots and their shape. They get new UVs, so a texture of before no longer fits.

What it does badly: the inside of things and the parts that no camera sees, thin wires, faces, and text.
