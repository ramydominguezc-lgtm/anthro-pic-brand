---
name: claudetec-reels
description: Reels y videos cortos verticales (9:16, 6–15 s, sin audio) para ClaudeTec, el grupo estudiantil del Tec de Monterrey sobre las herramientas de Claude. Úsala cuando pidan un reel, un video corto, una historia animada o "algo que se mueva" para Instagram o TikTok de ClaudeTec: convocatorias, avisos de evento, tips, hackathons, ganadores, bienvenidas, resúmenes. Convierte un brief JSON corto en un MP4 1080x1920 a 30 fps con el movimiento limpio de los posts animados de Claude, con Clawd en pixel art animado cuando toca y el bloque LiFE en el cierre. Para láminas fijas o carruseles usa claudetec-posts.
---

# ClaudeTec · reels

Un brief JSON de 3 a 5 escenas se vuelve un MP4 vertical listo para subir.
El movimiento está medido cuadro por cuadro en los videos de Claude
(notas de investigación «tanda 2» del proyecto, secciones «Movimiento» y «Patrones nuevos»): el
texto aparece, no vuela; todo frena al llegar; nada rebota.

## Flujo

1. **Brief.** Escribe `brief.json` con el fondo y las escenas (formato abajo).
   Empieza copiando uno de `ejemplos/`. Una idea por escena; 3–4 escenas
   suelen bastar. Total entre 6 y 15 s.
2. **Vista rápida.** `python3 scripts/reel.py brief.json /tmp/prueba.mp4 --preview --life <ruta LiFE>`
   (mitad de tamaño, 15 fps, unos segundos). Mira la hoja
   `/tmp/prueba-cuadros.png`: un cuadro a media entrada y otro asentado por
   escena, con la zona segura de Reels marcada en rojo punteado.
3. **Render final.** `python3 scripts/reel.py brief.json salida.mp4 --life <ruta LiFE>`
   (1080x1920, 30 fps, H.264; ~1–3 min con 4 núcleos).
4. **Revisión.** `python3 scripts/revisar_reel.py brief.json salida.mp4 --life <ruta LiFE>`.
   Todo debe salir con ✓. Si algo sale ✗, corrige el brief (no el motor) y
   vuelve al paso 2. Un ⚠ avisa sin reprobar (por ejemplo, cierre sin LiFE).
5. Mira la hoja de cuadros del render final antes de entregar: texto apretado,
   cortes raros, cuadros vacíos.

Para revisar un solo momento: `python3 scripts/reel.py brief.json cuadro.png --fotograma 4.2`.

Requisitos: `resvg-py`, `pillow`, `numpy` y `ffmpeg` (si no hay ffmpeg en el
sistema: `python3 -m pip install imageio-ffmpeg`; el script lo encuentra solo).
No hace falta navegador.

## Brief

```json
{
  "nombre": "Convocatoria de staff",
  "fondo": "greige",
  "escenas": [
    {"tipo": "titular", "duracion": 3.2, "titulo": "Buscamos **staff** para este semestre",
     "subtitulo": "Diseño, eventos y contenido."},
    {"tipo": "cierre", "duracion": 4.5, "frase": "Aplica con el enlace de la **bio**"}
  ]
}
```

- `fondo`: greige `#e3dad0`, arcilla `#ebc9b9`, lavanda `#cdcada`, salvia
  `#bcd3cb`, marfil `#f8f6f1`, azul `#c5d3de`, crema `#faf9f5` o tinta
  `#141413`. Uno por reel; cada escena puede cambiarlo con su propio `fondo`.
- `**palabra**` pone esa palabra en serif 600 dentro del titular serif regular
  (el patrón "Built with **Claude**"). Una o dos palabras clave, no más.
- `\n` dentro de un texto fuerza un salto de línea.
- `transicion` (en la escena que entra): `empuje` (por defecto, 0.4 s con
  desenfoque de movimiento), `fundido` (0.4 s) o `corte`.
- `notas` (opcional, lo ignora el motor): de dónde salen los datos, qué es
  inventado, por qué va o no va Clawd.
- `life`: ruta al bloque LiFE (versión `…_negro_flor-color.png`); también
  `--life` en la línea de comandos, que gana. Ver «Bloque LiFE».
- `clawd` (en cualquier escena): ver «Clawd».

### Tipos de escena

| tipo | campos | qué hace |
|---|---|---|
| `titular` | `titulo`, `subtitulo`?, `alineacion` (`centro`/`izquierda`), `ritmo`? (0.08–0.3 s) | Titular serif que entra palabra por palabra; subtítulo sans gris después. |
| `foto` | `foto`, `texto`?, `pildora`?, `foco_x`/`foco_y` (0–1) | Foto a sangre recortada a 9:16 con zoom lento; pie serif blanco palabra por palabra sobre un velo oscuro abajo; píldora blanca con la hora o el dato. |
| `notificaciones` | `titulo`?, `tarjetas`: 2–3 × {`titulo`, `texto`, `hora`?} | Tarjetas blancas tipo notificación (glifo, título en negrita, línea gris, sombra suave) que suben y aparecen escalonadas. |
| `codigo` | `lineas` (hasta 5), `titulo`?, `estilo` (`terminal`/`plano`) | Texto mono que se escribe solo con cursor de bloque; lo que va antes de `: ` sale en gris, como clave. |
| `trazo` | `titulo`, `subtitulo`?, `forma` (`lazo`/`circulo`) | Línea naranja a mano que se dibuja sola: un lazo que cruza el cuadro bajo la frase, o un círculo alrededor de la palabra en negrita. |
| `cierre` | `frase`, `legal`? | Dos tiempos: frase serif (~2 s) y luego el logo de ClaudeTec con la línea legal. Funde a fondo en los últimos 0.5 s para que el bucle no corte. |

Las fotos se citan con ruta relativa a la raíz del repo y no se copian:
`claudetec-posts/assets/fotos/libres/…` (créditos en `FUENTES.md` de esa carpeta).
Las verticales (11 y 13) se ven mejor; las horizontales se recortan al centro
(ajusta con `foco_x`).

Duraciones por defecto: titular 3, foto 3, trazo 3, notificaciones 4, código 4,
cierre 4.5 s. Si una escena lleva Clawd, dale 0.5–1 s más para que se vea
moverse (entra cuando el titular ya está).

## Clawd

La mascota de Claude (de Anthropic) en pixel art, usada aquí por una comunidad
estudiantil. Viene de `assets/clawd/` (copia de `claudetec-posts/assets/clawd/`;
origen y reglas en su `LEEME.md`).

```json
"clawd": {"pose": "bandera", "posicion": "repisa", "ancho": 0.2, "entra": 1.2}
```

| campo | valores |
|---|---|
| `pose` | `base`, `audifonos` (fijas); `bandera`, `caminando`, `saltando`, `confeti` (animadas, en bucle) |
| `posicion` | `abajo-derecha`, `abajo-izquierda`, `arriba-derecha`, `arriba-izquierda`; `repisa` (parado en el canto de la primera tarjeta en `notificaciones`, o sobre el pie de una `foto`); `bajo-titulo` (centrado bajo el titular o la frase del cierre; el motor reserva su sitio); o `x`/`y` en px |
| `ancho` | fracción del lienzo que mide **su cuerpo** (sin confeti ni bandera), 0.15–0.25; por defecto 0.2. Nunca menos de 170 px de alto |
| `entra`, `sale` | segundos desde el inicio de la escena; casi nunca hace falta: el motor lo mete cuando el texto ya llegó y, en el cierre, lo saca antes del logo |
| `lado` | con `repisa`: `derecha` (por defecto) o `izquierda` |

Atajo: `"clawd": "base"` usa la posición por defecto de la escena.

**Cuándo va (del análisis de las publicaciones de Claude).** En el feed de
Claude, Clawd sale en eventos, hackathons, comunidad y fechas de temporada (la
tarjeta de un hackathon con Clawd y bandera, Clawd disfrazado para un hackathon
de ciencias de la vida, Clawd con trofeo para los ganadores, Santa Clawd en una
terminal en diciembre) y **no** sale en lanzamientos de modelos, guías, datos o
benchmarks, ni en carruseles de buenas prácticas. En ClaudeTec:

- **Sí:** eventos, hackathons, convocatorias de comunidad, celebraciones y
  ganadores, bienvenidas, y el cierre de reels informales.
- **No:** piezas de datos, comparativas, pasos de cómo hacer algo, tips
  técnicos, escenas de `codigo` (la revisión lo marca).

**Cómo va.**

- Uno por escena y uno o dos momentos por reel. Una sola familia de dibujo:
  `audifonos` es el dibujo de la skill de marca y no se mezcla con las otras.
- Chico (15–25 % del ancho), en una esquina o interactuando con algo: parado
  en el canto de una tarjeta, con la bandera junto a la fecha.
- Nunca sobre texto (la revisión lo comprueba), nunca junto al logo de ClaudeTec:
  en el cierre se va con la frase, antes de que entre el logo.
- Nunca estirado, girado, reflejado ni recoloreado: el motor lo escala por un
  entero con vecino más cercano y lo coloca en píxeles enteros. Solo el coral oficial.
- Nunca sobre naranja. La `bandera` (asta y damero negros) no va sobre tinta.
- Se mueve con su propia animación por cuadros y entra con la misma curva que
  el resto: opacidad y 24 px de subida en 0.6 s (en la `repisa` baja hasta
  posarse en el canto), sin rebote ni desenfoque.

## Bloque LiFE

Las publicaciones del grupo llevan el bloque LiFE (nota de marca «Logos LiFE»
del vault de ClaudeTec). El archivo no vive en este repo: se pasa la ruta con
`--life` o `"life"` en el brief. Va en la escena `cierre`:

- Fijo desde que entra el cierre: sin fundido, sin escala, sin transparencia
  (no participa del fundido final). 360 px de ancho, siempre más chico que el
  logo de ClaudeTec, que va arriba y es lo más grande.
- Abajo, centrado justo sobre la zona que tapa Reels (regla de reels del
  28/10: logos abajo para no tapar a la gente). `"life_posicion": "esquina"` lo
  manda a la esquina inferior izquierda; la línea legal sube encima de él.
- Sobre fondo tinta usa sola la versión `…_blanco_…` que está junto a la negra.
  Si el fondo lo traga, `"life_placa": true` le pone una placa crema sólida.
- Conflicto abierto: el manual LiFE pide el logo del grupo arriba y la regla
  de reels lo pone abajo. Avisar al entregar y confirmarlo con el Líder de Portafolio.

## Reglas de movimiento (no se negocian)

Están en `scripts/reel.py`; el brief no las cambia.

- **Texto palabra por palabra:** cada palabra pasa de opacidad 0 a 1 en
  ~0.45 s, de desenfoque 8 px a 0 y sube ≤ 12 px; desfase entre palabras de
  0.08–0.3 s (0.14 por defecto).
- **Curva:** `cubic-bezier(0.2, 0.8, 0.2, 1)`. Entradas de 0.4–0.7 s. Sin
  rebote, sin pasarse, sin giros, sin letras volando, sin brillos.
- **Trazo a mano:** se dibuja en ~1 s (`stroke-dashoffset`), naranja, fino.
- **Nada quieto:** zoom lento del contenido (~3 % por escena) y de las fotos
  (~5 % en 3 s). Ninguna escena se queda congelada más de 2.5 s, salvo el cierre.
- **Transiciones:** empuje horizontal de 0.4 s (lo de antes sale a la izquierda,
  lo nuevo entra por la derecha), fundido de 0.4 s o corte seco. Nada de cortinillas.
- **Código:** monoespaciada con cursor de bloque; sólido mientras escribe y
  parpadeo 0.5 s encendido / 0.5 s apagado al terminar.
- **Cierre en dos tiempos** (frase, luego logo, ~2 s cada uno) y fundido final de 0.5 s.

## Reglas visuales

- Colores: crema `#faf9f5`, tinta `#141413`, gris `#6f6d66`, línea `#dcd9cf`.
  El naranja `#d97757` solo va en el logo, en un trazo fino o en un punto:
  nunca en áreas grandes (la revisión exige ≤ 4 % del cuadro).
- Tipos: «Claudetec Serif» (Newsreader) para titulares, regular con la palabra
  clave en 600; «Claudetec Sans» (DM Sans) para texto chico; «Claudetec Mono»
  (DM Mono) para código. Están en `assets/fonts/` (OFL).
- Zona segura de Reels: nada (texto, píldoras, tarjetas, Clawd, LiFE) en los
  250 px de arriba ni en los 380 px de abajo. El motor maqueta dentro (la
  píldora de `foto` va a 90 px bajo la franja) y la revisión lo comprueba dos
  veces: con las cajas de la maqueta (zoom y subida de entrada incluidos) y
  midiendo píxeles en cuadros renderizados sin fondo ni fotos cada 0.2 s.

## Copy

- Titulares de 10 palabras o menos. Concreto: quién, qué, cuándo, dónde.
- Sin emojis, sin guiones largos, sin palabras en mayúsculas sostenidas (salvo
  siglas), máximo un «!» en todo el reel.
- Sin frases de plantilla: «revoluciona», «lleva tu… al siguiente nivel»,
  «no te lo pierdas», «desbloquea», «imperdible».
- Nunca pongas una cita inventada en boca de una persona real. Los textos de
  `ejemplos/` son inventados (ver `ejemplos/LEEME.md`).
- El cierre siempre lleva la línea legal: «Grupo estudiantil independiente. No
  es una organización oficial de Anthropic ni del Tec de Monterrey.»

## Archivos

- `scripts/reel.py`: el motor (escenas, curvas, maquetación, render, hoja de cuadros).
- `scripts/revisar_reel.py`: revisión del brief y del MP4.
- `scripts/preparar_clawd.py`: arma `assets/clawd/` (y la copia de
  `claudetec-posts`) desde la skill `clawd-biblioteca`.
- `assets/fonts/`, `assets/logos/`, `assets/clawd/`: copias de los de `claudetec-posts`.
- `ejemplos/`: briefs de muestra; `pruebas/`: sus MP4 y hojas de cuadros.

## Lo que no hace

- Audio: el MP4 sale sin pista. La música se agrega en Instagram.
- Clawd que cruza la pantalla, poses nuevas o disfraces: eso se dibuja con la
  skill `clawd-animaciones` y luego se agrega con `preparar_clawd.py`.
- Partículas, 3D con profundidad o paneles que se expanden.
- Video grabado: si hay tomas reales, se montan aparte y este motor hace solo
  las tarjetas de título y de cierre.
