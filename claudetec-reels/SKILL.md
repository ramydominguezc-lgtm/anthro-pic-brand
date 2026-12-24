---
name: claudetec-reels
description: Reels y videos verticales (9:16, unos 30 s por defecto y más largos si el contenido lo pide, sin audio) para ClaudeTec, el grupo estudiantil del Tec de Monterrey sobre las herramientas de Claude. Úsala cuando pidan un reel, un video corto, una historia animada o "algo que se mueva" para Instagram o TikTok de ClaudeTec: convocatorias, avisos de evento, tips, hackathons, ganadores, bienvenidas, resúmenes, divulgación seria con gráficas y hallazgos (estilo Ciencia e Índice Económico de Anthropic) y felicitaciones con el tema navideño (tarjeta o terminal). Convierte un brief JSON en un MP4 1080x1920 a 30 fps con el movimiento limpio de los posts animados de Claude, con Clawd en pixel art animado cuando toca y el bloque LiFE en el cierre. Para láminas fijas o carruseles usa claudetec-posts.
---

# ClaudeTec · reels

Un brief JSON se vuelve un MP4 vertical listo para subir: de unos 30 s por defecto
(5–7 escenas), más largo si el contenido lo pide (hasta ~45 s, 6–10 escenas) o un
teaser corto de 6–15 s. Ver «Duración y reels largos».
El movimiento está medido cuadro por cuadro en los videos de Claude
(notas de investigación «tanda 2» del proyecto, secciones «Movimiento» y «Patrones nuevos»): el
texto aparece, no vuela; todo frena al llegar; nada rebota.

## Flujo

1. **Brief.** Escribe `brief.json` con el fondo y las escenas (formato abajo).
   Empieza copiando uno de `ejemplos/` (01–09 cortos, 10–27 de 45 s). Una idea
   por escena. Por defecto `"duracion_objetivo": 30` y 5–7 escenas; si el contenido
   no cabe sin apretar, sube a 40–45 s y 6–10 escenas. Teaser: 3–4 escenas, 6–15 s.
2. **Vista rápida.** `python3 scripts/reel.py brief.json /tmp/prueba.mp4 --preview --life <ruta LiFE>`
   (mitad de tamaño, 15 fps, unos segundos). Mira la hoja
   `/tmp/prueba-cuadros.png`: un cuadro a media entrada y otro asentado por
   escena, con la zona segura de Reels marcada en rojo punteado.
3. **Render final.** `python3 scripts/reel.py brief.json salida.mp4 --life <ruta LiFE>`
   (1080x1920, 30 fps, H.264; ~1–3 min con 4 núcleos un reel corto, ~2–3 min uno de 30–45 s).
4. **Revisión.** `python3 scripts/revisar_reel.py brief.json salida.mp4 --life <ruta LiFE>`
   (en reels de más de 20 s revisa también el ritmo: escenas, planos, variedad, gancho).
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
  `#bcd3cb`, marfil `#f8f6f1`, azul `#c5d3de`, crema `#faf9f5`, tinta
  `#141413` o figura `#e8e5dc` (el marco de las figuras de datos; `grafica` lo
  usa sola si la escena no trae `fondo`). Uno por reel; cada escena puede
  cambiarlo con su propio `fondo`.
- `tema`: `"navidad"` con `variante` `tarjeta` o `terminal` (en el brief, para
  todo el reel). Ver «Navidad». Con tema, `fondo` y `nieve` no se usan.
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
- `animacion` (en cualquier escena): una animación de pixel art suelta; y `ventana`
  acepta una como `medio`. Ver «Animaciones de pixel art».
- `duracion_objetivo` (opcional): la duración que se buscaba; la revisión
  comprueba que el total quede cerca (±5 s en reels de 30 s o más).
- `nieve` (en el brief o en una escena): copos de pixel art que caen despacio
  detrás de todo (no en `foto`). Solo en piezas informales de temporada sin
  `tema`; ver «Temporada (informal)». Con `"tema": "navidad"` el motor la rechaza.

### Tipos de escena

| tipo | campos | qué hace |
|---|---|---|
| `titular` | `titulo`, `subtitulo`?, `alineacion` (`centro`/`izquierda`), `ritmo`? (0.08–0.3 s) | Titular serif que entra palabra por palabra; subtítulo sans gris después. |
| `foto` | `foto`, `texto`?, `pildora`?, `foco_x`/`foco_y` (0–1), `a_sangre`? | Foto a sangre recortada a 9:16 con zoom lento; pie serif blanco palabra por palabra sobre un velo oscuro abajo; píldora blanca con la hora o el dato. Con un clip horizontal o con `tema`, pasa sola a `ventana` (ver «Video»). |
| `notificaciones` | `titulo`?, `tarjetas`: 2–3 × {`titulo`, `texto`, `hora`?} | Tarjetas blancas tipo notificación (glifo, título en negrita, línea gris, sombra suave) que suben y aparecen escalonadas. |
| `codigo` | `lineas` (hasta 5), `titulo`?, `estilo` (`terminal`/`plano`) | Texto mono que se escribe solo con cursor de bloque; lo que va antes de `: ` sale en gris, como clave. Las líneas largas se parten solas (ver «Código legible»). |
| `trazo` | `titulo`, `subtitulo`?, `forma` (`lazo`/`circulo`) | Línea naranja a mano que se dibuja sola: un lazo que cruza el cuadro bajo la frase, o un círculo alrededor de la palabra en negrita. |
| `cierre` | `frase`, `legal`? | Dos tiempos: frase serif (~2 s) y luego el logo de ClaudeTec con la línea legal. Funde a fondo en los últimos 0.5 s para que el bucle no corte. |
| `pasos` | `titulo`? (etiqueta de la guía), `pasos`: 2–6 × {`titulo`, `texto`?, `muestra`?}, `estilo`? (`pantalla`/`demo`/`nodos`/`diagonal`/`tareas`), `numeral`? | Un paso por pantalla, o con capas: muestra en tarjeta, nodos con flechas, hojas en diagonal o panel de tareas. Ver «Listas numeradas». |
| `carpetas` | `titulo`?, `carpetas`: 2–5 × {`pestana`, `titulo`, `texto`?, `nivel`? 0–4}, `etiqueta_nivel`? | Cada elemento es una carpeta con pestaña que pasa al frente. Ver «Listas numeradas». |
| `camino` | `titulo`?, `modo` (`camino`/`lista`), `items`: hasta 6 × {`titulo`, `texto`?, `dato`?} | Línea de tiempo con estaciones, o lista que se va palomeando. Ver «Listas numeradas». |
| `pila` | `titulo`?, `hojas`: hasta 7 × {`etiqueta`, `lineas`? 2–3}, `marco`?, `desborde`?, `capacidad`? | Hojas blancas que caen y se apilan dentro de un marco punteado con su etiqueta en mono. Con `desborde`, cuando ya no cabe una, la de abajo (la más vieja) sale por la izquierda y las demás bajan. Para explicar cosas que se acumulan (contexto, entregas, pendientes). |
| `ventana` | `medio` (foto, clip o animación de pixel art), `titulo`?, `texto`?, `proporcion` (`4:5`, `1:1`, `3:4`, `3:2`, `16:9`), `foco_x`/`foco_y`, `inicio_video`? | La foto o el clip dentro de una tarjeta redondeada con sombra suave que sube y se asienta; adentro, zoom lento. Es la forma de meter clips horizontales sin estirarlos. |
| `grafica` | `titulo`, `subtitulo`?, `forma` (`lineas`/`barras_h`/`barras_v`/`puntos`), datos, `figura`?, `hallazgo`?, `descripcion`?, `fuente`?, `anotacion`?, `referencia`?, `bandas`? | Figura de datos vertical con el sistema de Anthropic: marco greige, tarjeta marfil, una serie resaltada y pie en dos niveles. Ver «Figuras y hallazgos». |
| `hallazgos` | `titulo`?, `estilo` (`indice`/`entradilla`/`tarjetas`), `items` (≤5; ≤6 en `tarjetas`) o `grupos` (≤2 × 3), `fuente`? | Resultados uno por uno sin «1. 2. 3.»: índice mono 01 02 03 con filetes, entrada en negrita + frase, o rejilla de tarjetas. Ver «Figuras y hallazgos». |
| `postal` | `titulo`, `bajada`?, `motivo` (`regalo`/`clawd`), `archivo`? | Solo con `tema` navidad: el regalo dibujado a mano que se abre (tarjeta) o la ventana de terminal con el regalo en braille o Clawd con gorro. Ver «Navidad». |

Las fotos se citan con ruta relativa a la raíz del repo y no se copian:
`claudetec-posts/assets/fotos/libres/…` (créditos en `FUENTES.md` de esa carpeta).
Las verticales (11 y 13) se ven mejor; las horizontales se recortan al centro
(ajusta con `foco_x`). Mira el recorte: una foto horizontal de una laptop puede
quedar como una pantalla negra a sangre.

**Video.** `foto` y `ventana` aceptan también clips (`.mp4`, `.mov`, `.webm`):
el motor los decodifica una vez a 30 fps, los recorta igual que una foto y, si
la escena dura más que el clip, se queda en su último cuadro con el zoom lento
encima. `inicio_video` salta los primeros segundos. Los clips de prueba están en
`claudetec-posts/assets/videos-prueba/` (no son material del grupo). Un clip
horizontal a sangre en 9:16 se amplía casi 3 veces y se ve blando, así que el
motor lo resuelve solo: una escena `foto` con un clip horizontal se convierte en
`ventana` `3:2` (el `texto` pasa a titular de la ventana y la `pildora` a su
línea de abajo; `clawd` y `duracion` se quedan). Lo mismo con cualquier `foto`
bajo `"tema": "navidad"` (va dentro de la tarjeta, `4:5` si es vertical o `3:2`
si es horizontal). La revisión lo avisa con una línea ℹ. Para forzar la foto a
sangre, `"a_sangre": true` en la escena (casi nunca hace falta: fotos verticales
de Unsplash, sin tema). Ejemplos: 26 (foto bajo el tema) y 27 (clip horizontal).

**Código legible.** La letra mono nunca baja de 34 px (a 1080 de ancho). Si una
línea no cabe, primero se achica hasta 42 px y luego se parte en palabras; la
continuación va con dos espacios de sangría, sin color de clave, y se escribe
sin pausa. Una URL o ruta se parte después de una `/` (`https://claude.ai/` /
`install.sh | bash`) y nunca se deja una palabra sola en su renglón
(«Termodinámica / I» se parte antes). Hasta 6 renglones contando las
continuaciones; si no caben ni a 34 px, el motor se detiene y pide acortar o
partir en dos escenas de código. Aun así, lo mejor son líneas de 30 caracteres
o menos: se leen de un vistazo y no se parten. Ejemplo: 25 (comando de instalación).

Duraciones por defecto: titular 3, foto 3, trazo 3, notificaciones 4, código 4,
cierre 4.5, camino 6.5, pila 6.5, ventana 4, grafica 7, postal 6 s; pasos 3.6 s
por paso, carpetas 3.6 s por carpeta (más la entrada) y hallazgos 1.6 s más
1.7 s por elemento (`tarjetas`: 2.6 s más 1.3 s). Si una escena lleva Clawd, dale 0.5–1 s más para que se vea
moverse (entra cuando el titular ya está).


## Animaciones de pixel art

Animaciones por cuadros de la skill clawd-animaciones de ClaudeTec, copiadas en
`assets/animaciones/` (laboratorio-microscopio, cohete, sobre, reloj, lupa, foco, check;
origen en su `FUENTES.md`). La ruta puede ser una de esas carpetas, la carpeta `fotogramas/`
de un pedido (toma el ritmo de su hoja CSS) o un `.gif`. El motor las sube por un **entero**
con vecino más cercano, las pone en píxeles enteros y no les aplica el zoom lento: nunca
salen borrosas. Corren en bucle a su propio ritmo desde que entran. Lo hace
`scripts/pixelanim.py` (copia idéntica de la de `claudetec-posts`).

**En `ventana`** (`"medio": "assets/animaciones/laboratorio-microscopio"`): la ventana mide lo
que la animación a la escala entera más grande que cabe (ancho hasta 960 px), con barra blanca
de tres puntos y `archivo` como nombre; `"marco": "ninguno"` la quita. Campos extra:

| campo | qué hace |
|---|---|
| `recorte` | [x, y, w, h] en celdas: muestra una parte y la agranda (laboratorio, 128×72 celdas: monitor `[53, 0, 32, 26]`, gráfica del pizarrón `[30, 24, 20, 19]`, pizarrón `[1, 4, 52, 42]`, microscopio `[55, 25, 27, 47]`) |
| `escala` | px por celda, entero (sin ella, la más grande que cabe; cuidado con los márgenes laterales) |
| `fondo` | color detrás (traen fondo transparente); `#faf9f5` por defecto |
| `inicio`, `hasta` | cuadro donde arranca y cuadro donde se detiene (el laboratorio borra su pizarrón al final del ciclo de 7.68 s: `"inicio": 2, "hasta": 30`; el monitor se ve apagado en los cuadros 0 a 5: `"inicio": 6`) |

**Suelta** (`"animacion": {"ruta": …, "posicion": "bajo-titulo"}` en cualquier escena): como
Clawd, en `abajo-derecha`, `abajo-izquierda`, `arriba-…`, `repisa`, `bajo-titulo` (en
`titular` y `cierre` el motor reserva su sitio y centra el grupo) o `x`/`y`; `ancho` (fracción,
0.22 por defecto) o `escala`; `recorte`, `inicio`, `hasta`, `entra`, `sale`. En el `cierre` se va
con la frase (dura poco): va mejor en el `titular` del gancho.

Qué animación para qué: laboratorio para guías de ciencia y prácticas, cohete para anuncios,
sobre para invitaciones, reloj para recordatorios de cierre, lupa para «¿sabías que?», foco para
tips y check para listas de revisión. Ejemplos: `pruebas/animaciones-pixel/` (01, laboratorio,
30 s; 02, checklist, 15 s).

## Listas numeradas

«1. 2. 3.» en tarjetas se ve genérico. Claude cuenta pasos con una idea por
plano, con carpetas que funcionan como índice, con recorridos dibujados a mano
y con casillas. Hay tres escenas para eso; las tres usan la misma curva, nada
rebota y los títulos entran palabra por palabra.

**`pasos`: un paso por pantalla.** Para guías de 3–5 pasos con orden.

- Arriba, fijos: la etiqueta de la guía (sans 34) y «Paso 2 de 4» a la derecha;
  debajo, un riel de segmentos finos que se llena (0.7 s) cada vez que empieza
  un paso. El contador cambia con un fundido corto hacia arriba.
- Al centro: el numeral en serif de 420 px en un tono claro del mismo fondo
  (20 % de tinta), que sube 14 px despacio mientras dura el paso; debajo, el
  título del paso en serif 100 (palabra por palabra) y una línea sans gris.
- Entre pasos, empuje horizontal de 0.45 s con desenfoque de movimiento (solo el
  contenido; el riel no se mueve). Cada paso dura `(duracion - 0.4) / pasos`;
  manténlo entre 2.8 y 5 s (3.6–3.8 va bien).
- `"numeral": false` quita el número grande (queda solo el riel).

**`pasos` con `estilo`: listas con capas.** El estilo de arriba es
`"pantalla"` (por defecto; se lee como documento). Para que la lista llene la
pantalla con objetos y movimiento, como los posts de Claude (tarjetas de UI con
sombra, cursor, trazos a mano, «atenuada + foco»), hay cuatro más. Mismo
formato de `pasos`; 14 s para 4 pasos va bien. Pruebas en `pruebas/listas/`.

- `"demo"`: una idea por pantalla con la acción a la vista. Cabecera fija
  (etiqueta, «02 / 04» en mono, filete que se llena), titular serif con un
  trazo a mano bajo la palabra en negrita y una tarjeta blanca flotante (dos
  hojas atenuadas detrás) donde se escribe solo el ejemplo, con cursor. Por paso,
  `muestra`: `{"etiqueta": "Pregunta", "texto": "…"}` o
  `{"tipo": "prompt", "texto": "…"}` (caja de prompt de Claude con «+» y botón
  naranja de enviar que se oprime). Sin `muestra`, no hay tarjeta. Muestras de
  14 palabras o menos. Empuje horizontal entre pasos.
- `"nodos"`: diagrama de nodos. Todos los pasos en columna, alternando un poco
  a izquierda y derecha, unidos por flechas a mano que se dibujan; los que
  faltan se ven punteados. El actual va blanco, levantado y abierto con su
  texto; los anteriores se atenúan y su chip «01» pasa a palomita. El último
  1.3 s todos vuelven a pleno como resumen.
- `"diagonal"`: «historieta en una sola imagen». Titular serif arriba; cada paso
  es una hoja blanca que entra desde la derecha con un giro leve y se asienta
  sobre la anterior, corrida en diagonal; la anterior queda como pestaña (chip,
  «Paso 1 de 4» y título). La de arriba lleva el chip naranja. Títulos de 2
  líneas como máximo; con más de 4 pasos la escalera no cabe.
- `"tareas"`: panel de tareas sobre una ventana atenuada. Cabecera con el
  `titulo` y «1/4 hechas» en mono; una fila por paso con casilla redonda. La
  fila actual se abre con fondo tenue y su texto, el cursor llega a la casilla,
  hace clic, se dibuja la palomita, el título pasa a gris y la fila se cierra.
  Es el más cercano a la UI real de Claude: úsalo cuando los pasos son cosas
  que se hacen y se palomean.

**`carpetas`: una carpeta por elemento.** Para hábitos, áreas, opciones: cosas
paralelas que se comparan. Sale del carrusel «Elegir modelo» de Claude.

- Carpetas con contorno de tinta, cada una de un pastel distinto (arcilla,
  lavanda, salvia, azul, greige; nunca el del fondo, así que el fondo va crema
  o marfil). Las de atrás suben 30 px por nivel y se ladean ±1–2°: sus pestañas
  asoman y son el índice. Las pestañas se reparten sin encimarse y la etiqueta
  se ajusta (de 30 a 22 px); usa una palabra (`"Explica"`, `"Diseño"`).
- La de enfrente lleva el título serif 76, una línea sans, puntos de nivel
  (`nivel` 0–4, rellenos = nivel, con `etiqueta_nivel` como «Esfuerzo») y, en la
  esquina inferior derecha, su número en serif de 300 px en un tono apenas más
  oscuro que la carpeta: sigue siendo una lista numerada, sin «1.».
- Para pasar a la siguiente, la de enfrente sale a la derecha (0.5 s, se ladea
  4°) y vuelve por detrás del montón (0.5 s) mientras las demás avanzan un
  nivel. Cada carpeta dura `(duracion - entrada) / carpetas`, entre 2.8 y 5 s.
- Si el texto no cabe en la carpeta, el motor se detiene y lo dice.

**`camino`: línea de tiempo o lista que se palomea.**

- `"modo": "camino"` (agenda, historia del año, etapas): estaciones circulares
  en una columna a la izquierda; una línea naranja a mano (8 px, con un vaivén
  leve) baja de una estación a la siguiente en 0.75 s; al llegar, la estación
  se rellena de tinta, se dibuja su palomita y entra el elemento (`dato` en mono
  arriba, título serif, línea sans). Lo anterior se atenúa al 45 % para que se
  lea lo nuevo y, en el último segundo, todo vuelve a pleno como resumen. Las
  estaciones que faltan se ven tenues desde el inicio: se sabe cuánto queda.
- `"modo": "lista"` (requisitos, «antes de entregar», qué buscamos): todas las
  casillas entran juntas (escalonadas 0.16 s); luego una palomita naranja se
  dibuja en cada una, con calma, y lo ya marcado pasa a gris.
- 3–5 elementos; el motor reparte el tiempo para que el último llegue ~1.5 s
  antes del final de la escena.

**Qué usar** (una sola escena de lista larga por reel, `pasos` o `carpetas`, y
si hace falta una lista corta aparte):

| Lo que cuentas | Escena | Por qué |
|---|---|---|
| Pasos con orden (instalar, entregar, pedir algo) | `pasos` | Un plano por paso; el riel dice cuánto falta |
| Pasos que se muestran con un ejemplo (qué escribir, qué preguntar) | `pasos` `demo` | La tarjeta enseña la acción, no solo la nombra |
| Un proceso donde un paso lleva al otro | `pasos` `nodos` o `diagonal` | Las flechas o la escalera dicen que hay secuencia |
| Pendientes que se cumplen («antes de entregar») en un reel de guía | `pasos` `tareas` | El cursor palomea; se ve como app |
| 3–5 cosas paralelas que merecen su propio plano (hábitos, áreas, propósitos) | `carpetas` | Las pestañas son el índice y el número va grande en la esquina |
| Fechas u horas (agenda, el año en 4 momentos) | `camino` | La línea a mano une las estaciones; el dato va en mono |
| Requisitos, pendientes, «antes de…» | `camino` modo `lista` | Se palomea uno por uno; lo hecho pasa a gris |
| Resultados, consejos o conclusiones parecidos, para leer de un vistazo | `hallazgos` (`indice` u `entradilla`) | La numeración de anthropic.com: `01` mono con filetes |
| Cifras que se comparan | `grafica` `barras_h` | La posición es la longitud de la barra, no un número |
| Cosas que se acumulan (contexto, entregas) | `pila` | Las hojas caen en un marco |
| 2–3 avisos o mensajes cortos (equipos, podio) en un reel corto | `notificaciones` | Solo si caben en 4 s; si cada uno necesita explicarse, `carpetas` |

Nunca «1. 2. 3.» en tarjetas iguales ni numerales en círculos de color. Revisión
de los ejemplos con tarjetas de `notificaciones` usadas como lista (22 dic):
01 (tres equipos) y 16 (tres categorías) quedarían mejor como `carpetas`; 08
(lunes, miércoles, viernes) como `camino`; 09 (cifras del semestre) como
`hallazgos` con `cifra` o una `grafica` `barras_h`; 05 (podio) se queda, el
orden ya lo da la hora «1.º». Los briefs viejos no se cambiaron: al rehacer uno
de esos temas, usar la escena de la tabla.

## Figuras y hallazgos (piezas serias)

Para divulgación y datos, como los posts de Ciencia y del Índice Económico de
Anthropic (investigación del 22 dic 2026, `investigacion/serios.md` del
proyecto). Nunca llevan Clawd. Una figura o un bloque de hallazgos por escena;
el texto largo va en el copy de Instagram.

**`grafica`.** Marco greige `#e8e5dc` (el fondo `figura`), arriba el título corto
en sans negrita (2–5 palabras: «Inscripciones al taller», no el hallazgo) y un
subtítulo gris con el conjunto de datos («Ejemplo inventado, 20 personas por
grupo»). Debajo, la tarjeta marfil `#faf9f5` con la gráfica, y abajo el pie en
dos niveles: `figura` («Figura 1», mono gris, tal cual se escribe, sin
mayúsculas), el `hallazgo` en una frase en sans negrita (6–14 palabras), la
`descripcion` del método en gris y la `fuente` en mono. Todo cabe en la zona
segura; si la tarjeta queda de menos de 560 px, el motor lo dice.

| forma | datos | movimiento |
|---|---|---|
| `lineas` | `categorias` (eje x; `"\n"` parte una etiqueta), `series`: ≤4 × {`nombre`, `valores`, `resaltar`? o `comparar`?}, `eje_y` {`min`, `max`, `paso`, `titulo`}, `unidad`, `decimales` | Las líneas se dibujan de izquierda a derecha y los puntos aparecen cuando la línea llega; primero las grises y al final la resaltada (es lo último que se mira). El nombre de cada serie va al final de su línea, sin leyenda. |
| `barras_h` | `barras`: ≤6 × {`etiqueta`, `valor`, `resaltar`? o `gris`?}, `ordenar` (de mayor a menor por defecto) | Ranking: la etiqueta encima de su barra, el valor al final, sin rejilla. Las barras crecen desde el eje, escalonadas 0.3 s. |
| `barras_v` | `barras` como arriba, `eje_y` | Columnas con eje y rejilla horizontal; crecen desde la base y el valor aparece encima. Sin `resaltar`, la última va en naranja. |
| `puntos` | `series`: {`nombre`, `puntos`: [[x, y], …], `tendencia`?, `rotulo_en`? [x, y]}, `eje_x`, `eje_y` | Los puntos aparecen uno por uno; con `tendencia`, una recta discontinua del mismo color se dibuja después. |

- **Color:** un solo color de dato por figura. La serie con `resaltar` va en
  naranja de datos `#eb6834` (no el `#d97757` del logo); `comparar` en azul
  `#4a8fde`; lo demás en gris `#73726d` y lo muy secundario (`gris`) en
  `#cfcbc2`. La revisión cuenta los dos naranjas en el límite de 4 %.
- **Anotaciones:** `anotacion` {`texto`, `x`, `y` en 0–1 del área} es una
  píldora con borde que entra al final («El eje empieza en 49»);
  `referencia` {`valor`, `rotulo`} una línea discontinua («Sin diferencia»);
  `bandas` [{`desde`, `hasta`, `rotulo`}] sombrea un tramo del eje x.
- **Ejes:** el eje y empieza en cero salvo que el brief diga `min`. Si lo
  recortas, dilo en la figura (la anotación) y en el pie: así lo hace Claude y
  así se enseña a leer gráficas (ver ejemplo 18).
- **Tiempo:** la tarjeta sube a los 0.25 s, los ejes a los 0.6 s, los datos
  después; el motor estira o comprime la animación para que el pie entre ~2.5 s
  antes del final y se alcance a leer. Duración: 6.5–8 s.
- **Datos:** reales con su `fuente`, o inventados y marcados como ejemplo en el
  subtítulo y en la fuente («Datos de ejemplo, no son reales»). Nunca cifras
  inventadas sin marca.

**`hallazgos`.** Para 2–5 resultados, consejos o conclusiones con peso
parecido. Entran uno cada 0.8–2.4 s (el motor reparte la escena) y no se
atenúan: al final se lee la lista completa.

- `"estilo": "indice"`: cada fila abre con un filete fino que se dibuja en
  tinta y luego se aclara, el número en mono gris (`01`, `02`), el título en sans
  negrita y una línea serif gris; `cifra` pone un número serif grande a la
  derecha. Es la forma de numerar de anthropic.com.
- `"estilo": "tarjetas"`: rejilla de tarjetas blancas con sombra (2 o 4 → 2
  columnas; 3 → una columna de 3; 5–6 → 2×3) que entran escalonadas; cada una
  con chip mono arriba, flechita de enlace y, abajo, título serif y línea sans
  (como las tarjetas de anthropic.com). Luego cada tarjeta se levanta por turno
  con su título subrayado a mano y las demás se atenúan; al final, todas
  iguales. Llena la pantalla: úsalo cuando `indice` se ve vacío. ~8 s para 4.
- `"estilo": "entradilla"`: «**Entrada en negrita.** Una frase.» en serif. Con
  `grupos` [{`nombre`, `items`}] (máximo 2 de 3) se contraponen dos bloques
  («Lo que funciona» / «Lo que no»), cada uno con su nombre y una rayita naranja
  o gris.
- Títulos de elemento de 10 palabras o menos; líneas de apoyo de 14 o menos.
- `pasos` sigue siendo para lo que tiene orden; `hallazgos` para lo que es
  paralelo y se lee de un vistazo; `carpetas` cuando cada elemento merece su
  propio plano.

Plantillas: `18` (cómo leer una gráfica: líneas con eje recortado y desde cero,
ranking), `19` (qué hace un buen experimento: columnas, dispersión, índice) y
`24` (correlación no es causalidad: dispersión con tendencia, índice de
explicaciones, dos líneas que siguen a un tercer factor).

- El nombre de una serie (`nombre`) va en una sola línea: sin `\n`.

## Navidad (tema)

De las piezas de diciembre de 2025 de Claude: una felicitación sobria con un
solo dibujo a mano y una variante de terminal para lo técnico. Sin nieve, sin
estrellas, sin pinos, sin dorado ni rojo y verde saturados juntos.

```json
{"tema": "navidad", "variante": "tarjeta", "escenas": [{"tipo": "postal", "titulo": "Gracias por este **año**", "bajada": "…"}, …]}
```

- **`tarjeta`:** marco salvia `#728a5a` con líneas onduladas tenues que se
  desplazan despacio y una tarjeta marfil `#f6f6f0` casi a sangre. Todo lo de
  encima va a tamaño normal: la tarjeta deja 48 px de marco a los lados y el
  contenido va a 90 px del borde, así que hay aire sin encoger nada. Solo una
  escena que no quepa con 24 px de aire se encoge, lo justo (nunca menos de
  90 %; la terminal de `codigo` queda al 98 %). Lo que cruza el cuadro (el lazo
  del `trazo`) se recorta en el canto de la tarjeta. Los trazos a mano y las palomitas pasan al salvia. Sin
  Clawd: Claude no lo puso en su felicitación general.
- **`terminal`:** fondo `#1e1e1c` con borde punteado rosa viejo `#b86a80`;
  acentos en verde apagado (`#427260`, `#6fa58c`) y rosa viejo; las claves de
  `codigo` en verde. Aquí sí puede ir Clawd con gorro, en un solo momento
  (la `postal` de apertura), chico y centrado, como «santa-clawd».
- **`postal`:** en tarjeta, un regalo con moño y etiqueta de trazo irregular
  se dibuja solo (1.4 s), la tapa se levanta una vez y se asienta, salen tres
  rayitas de brillo y entra el titular serif con su bajada. En terminal, la
  ventana (barra con semáforo y `archivo`, por ejemplo `guia-enero.md`) y el
  regalo en puntos braille que se imprime por filas (`"motivo": "regalo"`) o
  Clawd con gorro (`"motivo": "clawd"` con `"clawd": {"pose": "caminando"}`; el
  gorro se pone solo); el texto en mono con cursor de bloque.
- `foto` pasa sola a `ventana` dentro de la tarjeta o la terminal (con
  `"a_sangre": true` taparía el marco; la revisión avisa).
- Copy: agradecimiento o un regalo real (una guía, un recurso), sin «Feliz
  Navidad» genérico. Si se menciona un evento del grupo y no hay fecha
  confirmada, escribir «[fecha por confirmar]».

Plantillas: `20` (tarjeta, agradecimiento), `21` (terminal con Clawd con gorro,
guía para enero) y `26` (tarjeta, año nuevo: propósitos en `carpetas`, foto que
pasa sola a ventana, prompt en `codigo` plano).

## Pantalla completa, sin espacios vacíos

Pedido de Ramses (23 dic 2026): "Pantalla completa creo que será lo mejor, pero que esté bien
proporcionada la información para que no haya espacios vacíos." Y: "Hay veces en que va a haber
posts que se van a hacer reels. Entonces hay que considerar siempre esos márgenes."

- **La imagen llena el 9:16 de borde a borde.** Nunca una lámina 4:5 puesta sobre un fondo vacío ni
  franjas arriba y abajo.
- **Información solo en la zona segura:** entre y = 250 y y = 1540 (`ZONA_SUP` y `ZONA_INF` de
  `reel.py`) y a 90 px de los lados (`MARGEN`). Abajo a la derecha Instagram pone sus botones:
  deja unos 140 px libres de texto en esa esquina.
- **Fuera de la zona segura no va información, pero tampoco vacío:** ahí sigue la foto, un bloque de
  color, una tarjeta que se sale del cuadro o un recurso gráfico.
- **Proporción:** reparte el alto entre los bloques (foto más alta, titulares y tarjetas más
  grandes, aire parejo entre bloques). Una escena que deja una banda vacía de más de un tercio de la
  zona segura se rehace: crece el objeto o el texto, o se agrega un recurso que la ocupe.
- **De post 4:5 a reel:** el 9:16 tiene 570 px más de alto. No basta con bajar todo: se reacomodan los
  bloques del post (foto, tarjeta, titular, pie) con más tamaño y aire, y la foto se vuelve a recortar
  desde el original.
- **El cierre** con solo el logo sobre el fondo sí puede quedar con aire.
- **Revisión:** además de `revisar_reel.py`, mira la hoja de cuadros con las líneas de 250 y 1540 en
  mente y pregúntate: ¿hay una banda vacía? ¿Instagram taparía algún texto?
- **Duración:** ver «Duración y reels largos». Con voz, la duración la marca la voz, con pausas de
  1 a 2 s como máximo. La skill no genera audio: la voz se monta aparte.

## Duración y reels largos

Decisión de Ramses (24 dic 2026): "De duración de la skill promedio debe ser 30s pero dependiendo
el contenido puede ser más largo el reel".

- **Por defecto, unos 30 s** (`"duracion_objetivo": 30`, 5–7 escenas).
- **Más largo solo si el contenido lo pide:** muchos pasos, una gráfica con varios hallazgos o una
  guía que no cabe sin apretar el ritmo. Entonces 40–45 s y 6–10 escenas. Nunca se alarga con
  relleno ni escenas quietas.
- Los ejemplos 10–27 son de 45 s: úsalos para el ritmo y recórtalos a 30 s cuando el contenido quepa.

Las reglas de ritmo de abajo valen para cualquier reel de 20 s o más:

Ritmo medido en los videos largos de Claude (planos de UI de 3–6 s, títulos de
1.5–2.5 s, algo se mueve siempre) y aplicado a Instagram:

- **Arco.** Gancho en los primeros 2 s (titular, trazo o foto con texto: a los
  1.2 s ya debe haber texto), desarrollo (la lista, el ejemplo, la foto o el
  clip) y cierre con llamado (`cierre`, 5–6 s).
- **6–10 escenas**, cada una de 3–7 s. `pasos` y `carpetas` cuentan un plano
  por elemento (2.8–5 s cada uno) y por eso pueden durar 13–20 s en total;
  `grafica` puede durar hasta 8.5 s y `hallazgos` hasta 10 s (pasa algo cada
  1–2 s).
- **Variedad:** al menos 4 tipos de escena y nunca 3 seguidas del mismo tipo.
  Alterna texto puro con algo visual (foto, ventana, pila, código).
- **Nada quieto más de 2.5 s** (salvo el cierre): en escenas de más de 5 s el
  zoom lento sigue el mismo ritmo en vez de diluirse; las listas tienen eventos
  cada 1–2 s; la nieve y Clawd también cuentan como movimiento.
- Transiciones de 0.4 s (empuje por defecto; `fundido` para cambiar de tono).
  Un cambio de fondo a mitad (azul → tinta, crema → tinta) marca capítulos.
- **Peso:** con crf 22 un reel de 45 s queda en 2–6 MB; si pasa de 8 MB, sube
  `--crf` a 24–26.

Plantillas: `10`–`27` en `ejemplos/` (temporada, divulgación, guías, comunidad,
piezas serias con figuras, tema navidad y publicables con fuentes).

**Publicables.** Un reel para publicar de verdad sale solo de datos
verificados (`publicables/datos-verificados.md` del proyecto, nunca un dato
marcado [VERIFICAR]) y lleva junto al brief un `NN-nombre.fuentes.md` con la
URL de cada escena con un dato y el texto sugerido para Instagram (80 palabras o
menos, 3–5 hashtags en minúsculas). Ver `22`, `23` y `25`.

## Temporada (informal)

Para una pieza de temporada formal usa el tema `navidad` (arriba). Esto es lo
anterior, para piezas informales de comunidad: la investigación de diciembre
encontró que Claude **no** usa nieve, así que la nieve queda solo como guiño de
grupo y nunca con el tema. Del feed de Claude: en diciembre de 2025 puso a Clawd
con gorro de Navidad en una tarjeta de terminal («santa-clawd»). Guiños chicos,
el resto sobrio.

- `"accesorio": "gorro"` en `clawd` pinta un gorro rojo con borde y pompón
  blancos sobre la cabeza, en la misma retícula de pixel art (no toca a Clawd).
  Va con `base`, `caminando` (el gorro sigue la cabeza al caminar) y `saltando`.
  No sobre crema ni marfil (el borde blanco se pierde; la revisión lo marca).
- `"nieve": true` en el brief: 16 copos de pixel art (cruces y puntos de 7 px),
  blancos sobre fondos claros y crema sobre tinta, que caen a 34–60 px/s con un
  vaivén leve. Van detrás del texto y no entran en las fotos.
- Paleta: azul o arcilla con nieve y el cierre en tinta. Nada de rojo y verde
  juntos, nada de clip art, y el naranja de marca sigue chico (trazo y logo).
- Clawd en una pieza de temporada: uno o dos momentos, como siempre. En una
  guía de temporada, solo en la apertura.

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
| `accesorio` | `gorro` (temporada; con `base`, `caminando` o `saltando`) |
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
  técnicos, divulgación seria, y escenas de `codigo`, `pasos`, `carpetas`,
  `pila`, `grafica` o `hallazgos` (la revisión lo marca). Con el tema navidad:
  nunca en la variante tarjeta; en la terminal, con gorro y en un solo momento.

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
  nunca en áreas grandes. En las figuras, la serie resaltada va en naranja de
  datos `#eb6834`. La revisión exige que los dos juntos no pasen de 4 % del cuadro.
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
- `ejemplos/`: briefs de muestra (01–09 cortos, 10–27 de 45 s; 22, 23 y 25 con su
  `.fuentes.md`); `pruebas/`: sus
  MP4 y hojas de cuadros (hasta 16 cuadros en los reels largos).

## Lo que no hace

- Audio: el MP4 sale sin pista. La música se agrega en Instagram.
- Clawd que cruza la pantalla, poses nuevas o disfraces: eso se dibuja con la
  skill `clawd-animaciones` y luego se agrega con `preparar_clawd.py`.
- Partículas (fuera de la nieve de pixel art) o 3D con profundidad.
- Gráficas de pastel, barras 3D, degradados, leyendas separadas o tablas (las
  tablas están en las láminas de `claudetec-posts`). Diagramas de nodos, solo los
  de `pasos` `nodos`.
- Montaje de video: mete clips dentro de `foto` o `ventana`, pero no corta,
  no sincroniza con música ni mezcla audio.
