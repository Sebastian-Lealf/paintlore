# Paintlore

[English](README.md)

**Tu IA hace el modelo 3D. Tu propio computador lo pinta.**

![Un generador antes y después](docs/before_after.jpg)

Claude, Codex y las demás ya hacen buenas formas en Blender. Lo que no saben hacer es la superficie: el modelo sale limpio, plano y con cara de plástico. Paintlore les da esa mano. Es un servidor MCP: tu IA llama a `paint`, una IA de imágenes en tu tarjeta gráfica fotografía el objeto, y esas fotos se vuelven sus texturas.

No se sube nada, no hay cuentas y no se paga por modelo.

![Tu modelo, las fotos, la textura y el resultado](docs/steps.jpg)

1. **Tu modelo, como está.** Con colores planos basta.
2. **Fotos.** La IA local convierte ocho vistas de tu modelo en fotos del objeto real, con su óxido, su polvo y sus rayones.
3. **Texturas.** Las fotos se ponen sobre la superficie: color, rugosidad y metal, y relieve.
4. **El mismo modelo, pintado.** Un `.glb` listo para Blender, Godot, Unity o Unreal.

No cambian la forma, las piezas, sus nombres ni sus pivotes. La rueda que giraba sigue girando.

## Empezar

Necesitas Windows o Linux, una tarjeta NVIDIA de 8 GB o más y [Python 3.11 o más nuevo](https://www.python.org/downloads/). Está probado con una tarjeta de 16 GB; lo de 8 y 12 GB está calculado con el tamaño de los archivos.

### Windows

1. Descarga este repositorio en una carpeta sin espacios ni tildes, como `D:\Paintlore`.
2. Abre `Install.cmd`. Dice qué falta y cuánto pesa, y lo descarga si dices que sí: Git, ComfyUI, Blender y la IA de imágenes, unos 9,7 GB en total. Lo que ya tienes no se vuelve a descargar.
3. Copia la línea que muestra al final:

```
claude mcp add paintlore -- "D:/Paintlore/app/.venv/Scripts/python.exe" -X utf8 "D:/Paintlore/paintlore.py"
```

Para Codex, la línea empieza por `codex mcp add`. Para Claude Desktop, Cursor y otros, también da el bloque de su configuración.

4. Dile a tu IA: *«Pinta generador.glb con Paintlore. Es un generador portátil viejo, con la pintura roja saltada y óxido».*

También puedes dejar que lo instale tu IA: dale la dirección de este repositorio y pídele que siga esta página.

### Linux

```
sudo apt update && sudo apt install python3-venv ffmpeg git curl
git clone https://github.com/Sebastian-Lealf/paintlore
cd paintlore
bash Install.sh
```

Pregunta lo mismo que en Windows. Al final, copia la línea que muestra para conectar tu IA y sigue con el paso 4.

El soporte de Linux es nuevo. Probado en Ubuntu 24.04 dentro de Windows (WSL) con una tarjeta NVIDIA de 16 GB: el instalador y una pintura completa (5 min 40 s, con la memoria limitada a 8 GB) funcionan y el modelo sale como el de Windows. Falta probarlo en un computador que solo tenga Linux y en otras distribuciones. En WSL, deja las IA dentro del disco de Linux: leídas desde `/mnt/c` cargan mucho más lento. Si algo falla, abre un issue.

## Probado con Claude Sonnet, sin Blender

![Un hidrante: el modelo, una foto y el resultado pintado por dos lados](docs/hydrant.jpg)

Sonnet escribió la figura con Bob y la IA local la pintó: ocho fotos, una por cada lado, en algo menos de cuatro minutos con una tarjeta de 16 GB. Nadie retocó nada.

## Dos formas de hacer la figura

| | Con Blender | Con Bob, la forma barata |
|---|---|---|
| Qué es | Tu IA modela en Blender, como siempre | [Bob](https://github.com/Bndrwe/bob) hace sólidos a partir de un guion de una página |
| Sirve para | Todo, también formas orgánicas | Muebles, herramientas, máquinas, edificios, vehículos sencillos |
| Qué IA usar | La mejor que tengas | **Con Claude Sonnet basta**: escribe una página de texto en vez de decenas de pasos |
| Texturas | `paint` | `paint`, o `texture`: materiales ya hechos, en segundos y sin tarjeta gráfica |

Bob viene dentro del mismo servidor, así que con Sonnet y Bob no tienes que abrir Blender. Paintlore usa su propia copia por detrás para mirar el modelo.

## Míralo en 3D mientras se hace

![La página en vivo: tu modelo y el pintado, las fotos y las texturas](docs/live.jpg)

Es una página en tu propio computador, sin nada que instalar. Gira el modelo con el ratón y ve cada fase cuando llega: cada versión de la figura, las ocho fotos, las texturas y una línea que arrastras para comparar tu modelo con el pintado. Tu IA la abre con `live`.

## Blender para tu IA

Si tu IA todavía no trabaja dentro de Blender, `Install.cmd` (`Install.sh` en Linux), o la pieza `hands` de `setup`, lo deja listo:

- **[MCP for Blender](https://github.com/ahujasid/mcp-for-blender)**, para que Claude, Codex, Cursor y otras trabajen en el Blender que tienes abierto. Corre su propio instalador y conecta tus aplicaciones de IA.
- **[Blender Agent Skills](https://github.com/EL4CTEO/blender-skills)**: 28 guías de modelado, UV, materiales, luz, cámaras, esqueletos, animación y revisión del resultado. Se copian a las carpetas de skills de Claude Code y Codex. Si ya tienes alguna, la tuya no se toca.

Los dos son de otras personas y conservan su licencia (GPL-3.0 y MIT). Las guías están escritas para Blender 5.2 o más nuevo.

## Sin ninguna IA conectada

```
app\.venv\Scripts\python.exe -X utf8 paintlore.py paint surtidor.glb "An old petrol pump: cream enamel with rust, black rubber hose"
```

En Linux empieza por `.venv/bin/python -X utf8 paintlore.py`.

En ese caso el juez eres tú: `mira.png`, en la carpeta del resultado, muestra cada foto junto a tu modelo. La descripción funciona mejor en inglés.

## Qué puede llamar tu IA

| Orden | Qué hace |
|---|---|
| `guide` | Cómo lograr buenas texturas y cómo trabajar con Blender o con Bob |
| `setup` | Qué tiene este computador y qué falta. Nunca descarga sin tu permiso |
| `paint`, `painting` | Pinta un modelo y muestra cómo va, fotos incluidas. Tu IA es el juez: repite las fotos que estén mal |
| `live` | Abre la página donde giras el modelo en 3D |
| `spec`, `build`, `read`, `parameter`, `transform`, `picture` | Hacen y corrigen una figura con Bob |
| `materials`, `texture` | Los materiales ya hechos |

[SKILL.md](SKILL.md) es la versión corta para las IA que usan skills. En [prompts](prompts) hay pedidos listos para copiar: pintar un modelo, modelar y pintar, hacerlo barato con Bob, o pintar una carpeta entera con el mismo estilo.

## Qué hace mal

- Letras, caras y cables muy finos.
- El interior de las cosas y lo que no ve ninguna cámara: toma el color de lo que tiene alrededor.
- Un modelo de un solo gris. Dale a cada material su propio color plano.
- El color de una pieza pequeña puede cambiar: en una de nuestras pruebas una placa gris salió roja, y el programa no lo notó.
- A veces la IA de imagen mueve una pieza, o le pone el frente del objeto a un lado que es liso. Paintlore compara cada foto con tu modelo, repite una por una las equivocadas y no usa las que sigan mal. No es infalible: mira siempre el resultado.

## Su familia

- [Framelore](https://github.com/Sebastian-Lealf/framelore): el estudio completo, con ventana. Las mismas texturas y, además, fotos, modelos 3D y cortos.
- [bob-for-local-llms](https://github.com/Sebastian-Lealf/bob-for-local-llms): cómo una IA pequeña aprende en tu computador a modelar con Bob.

## Licencia

Es gratis: puedes usarlo, cambiarlo y compartirlo, también en juegos y trabajos que vendas. Lo que no puedes es vender Paintlore, ni un servicio que en el fondo sea Paintlore: MIT con [Commons Clause](LICENSE). Por eso el código está a la vista, pero no es «open source» en sentido estricto. El nodo de `nodos/forja` corre dentro de ComfyUI y es GPL-3.0. Cada IA conserva su licencia: mira [THIRD_PARTY.md](THIRD_PARTY.md).
