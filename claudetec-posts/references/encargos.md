# Cómo se escribe un encargo de láminas

El motor es `scripts/laminas.py`. Un encargo es un JSON: una lámina suelta o un carrusel.

```json
{"carrusel": true, "fondo": "greige", "formato": "post", "trazo": false, "contador": false,
 "foto_fondo": null, "laminas": [ {"tipo": "portada", ...}, {"tipo": "paso", ...} ]}
```

- `fondo`: `greige`, `arcilla`, `lavanda`, `salvia`, `marfil`, `azul`, `crema`, `figura` (greige de las figuras de Anthropic, para `grafica` y `diagrama`), `melocoton` (diagrama `apilado`) o un hex. Un solo fondo para todo el carrusel (así lo hace Claude). Una lámina puede cambiarlo con su propio `fondo`, pero úsalo poco.
- `trazo: true`: una línea naranja con rizos que cruza todas las láminas (guía de Claude Duet). Va mejor con `crema` y con foto. No se pinta en el cierre.
- `foto_fondo`: foto desenfocada detrás de la portada y el cierre; el texto pasa a blanco.
- `contador: true`: "2/5" abajo a la derecha. Úsalo en series largas, no siempre.
- Lámina suelta: el mismo objeto de una lámina, con `fondo` arriba. No lleva `laminas`.
- Fotos: rutas relativas a la carpeta de la skill, p. ej. `assets/fotos/libres/05-laptop-cafe-escritorio.jpg` (créditos en `assets/fotos/libres/FUENTES.md`).
- Texto rico: `**palabra**` va en serif negrita. Una o dos palabras por titular, la marca o la idea clave.
- Iconos para píldoras (`datos`): `calendario`, `lugar`, `reloj`, `globo`, `usuarios`.
- Video: `foto`, `foto_fondo`, `captura` y cada elemento de `medios` pueden ser un
  `.mp4`, `.mov` o `.webm` (ruta relativa a la skill, como las fotos). `inicio_video`
  (segundos, 0 por defecto; en un collage puede ser una lista, uno por medio) dice desde
  dónde corre. La lámina fija usa el cuadro de `inicio_video + 1` s como póster: elige
  un inicio en el que la toma ya se entienda. En la animada el video corre en su lugar,
  al ritmo de la lámina, y se repite si es más corto. `foco` también recorta videos.
  Clips de relleno en `assets/videos-prueba/` (ver su LEEME).

## Tipos

| Tipo | Para qué | Campos |
|---|---|---|
| `portada` | Primera lámina de un carrusel | `titulo` (≤10 palabras, con `**clave**`), `bajada`, `serie` (píldora "Nombre · Ep. 2"), y una demostración: `prompt` (+ `pasos` o `respuesta`), `notificaciones` [[título, texto]×2–3] o `carpetas` [[nombre, color]×3–4]. `foto` (foto o video): tarjeta de ~50 % del alto bajo el titular que se sale por abajo; el `prompt` o las `notificaciones` montan sobre su canto (con foto el logo sube y la `flecha` va apagada; con bloque LiFE la foto termina arriba de él). `flecha` (true), `logo` (true) |
| `paso` | Una idea por lámina; el titular alterna arriba y abajo | `titulo` (≤14), `texto`, y un objeto: `ui` {encabezado, sub, filas [[nombre, desc]]} (se sale por abajo; `flecha` señala la primera fila), `prompt` (+ `respuesta`), `notificaciones`, o `foto` (media lámina) con `pildora`, `notificacion` [título, texto], `hora`. `texto_arriba` fuerza el lado |
| `pasos` | "Empieza en 3 pasos" | `titulo`, `enlace`, `pasos` [3]. La lista sale como índice (01 02 03 en mono gris, filete arriba de cada paso), no «1. 2. 3.»; 44 px si cada paso cabe en dos renglones |
| `nivel` | Una opción dentro de una carpeta con puntos de nivel | `pestana`, `color` (marfil, salvia, lavanda, arcilla, azul, greige), `para`, `nivel` (1–4), `nombre`, `texto`, `lista` [3], `etiqueta_lista` |
| `tabla` | Resumen o comparación | `titulo`, `filas` (la primera es encabezado), `anchos`, `resaltar_columna` o `resaltar_fila` (índice; se tiñe de salvia), `carpeta` (nombre de la pestaña, opcional), `fuente`. Con 2 a 4 filas de datos el encabezado es bajo (110 px), la letra crece un escalón (hasta 57/40 px, sin pasar de dos renglones por celda) y las filas reparten el alto: no hace falta rellenar con filas de más |
| `resultado` | Datos como resultado tangible | `titulo` (dice la conclusión), `texto`, `opciones` [{nombre, valor, de, propia, nota}], `fuente` |
| `practica` | Buena práctica: así no y mejor así | `titulo`, `mal`, `bien` (prompt), `por_que`, `rotulo` (lo que dice arriba de la tarjeta de prompt; por defecto "Prompt") |
| `convocatoria` | Llamado abierto | `estado` ("Abierta · cierra el 30 de enero"), `pregunta` (elegibilidad), `titulo`, `texto`, `datos` [[icono, texto]], `foto`, `pie` |
| `evento` | Taller, charla, hackathon | `titulo`, `subtitulo`, `datos` [[icono, texto]], `agenda` [[lugar o tema, cuándo]], `foto`, `foco` (`xMidYMax` por defecto: muestra la parte de abajo de la foto, donde suele estar la gente; `xMidYMid` o `xMidYMin` si lo importante está arriba) |
| `texto` | Solo información, sin imagen | `texto` (1–3 frases), `marcar` (2–4 palabras exactas del texto), `pie`, `logo` |
| `collage` | Varias fotos o videos: recap de un evento, ganadores, una semana de talleres | `titulo` (≤10, con `**clave**`), `texto`, `medios` [2–4 rutas de foto o video], `disposicion`: `mosaico` (una grande y las demás en columna, se sale por abajo o, si hay `pie` o LiFE, por la derecha), `tira` (3–4 piezas altas lado a lado que se salen por izquierda y derecha) o `pila` (tarjetas apiladas como documentos, en abanico de 5 a 6° con las de atrás corridas ~90 px para que se vean, la de enfrente derecha y la más grande; titular centrado. La última de `medios` va enfrente: pon ahí la toma que se entiende sola y un video atrás, que corre asomado). `focos` [uno por medio], `pie` (pie de foto sans), `logo` (false), `inicio_video` (número o lista) |
| `cierre` | Última lámina | `frase` (≤10), `enlace`, `aviso` (obligatorio: "Grupo estudiantil independiente. No es una organización oficial de Anthropic ni del Tec de Monterrey.") |

## Clawd (opcional)

`"clawd": {"pose": "...", "posicion": "...", "ancho": 216}` en `portada`,
`convocatoria`, `evento`, `cierre`, `texto` o `collage`.

- `pose`: `base`, `audifonos` (fijas), `bandera`, `caminando`, `saltando`, `confeti`
  (animadas: en la lámina fija sale su `estatico.png`; en el video, su bucle de cuadros).
- `posicion`: `esquina-inf-der`, `esquina-inf-izq`, `repisa` (parado en el canto de
  arriba de la tarjeta o foto principal: la foto de la convocatoria o el evento, la
  tarjeta del prompt, la tarjeta de enfrente de la pila, la píldora del enlace del
  cierre) o `junto-fecha` (junto a la píldora de fecha; el titular y el texto dejan
  libre una columna a la derecha para que quepa).
- `ancho`: px del cuerpo (sin bandera ni confeti). Por defecto 20 % del ancho; queda
  entre 15 y 25 % y nunca de menos de 170 px de alto, siempre a un múltiplo entero de
  su celda (pixel art nítido, vecino más cercano). `base` y `audifonos` solo caben a
  264 px.
- El motor busca el sitio: si lo pedido pisa texto, una foto, el logo o el bloque
  LiFE, lo sube por el costado, lo corre por el canto, prueba las otras posiciones y
  luego lo achica. Si no hay sitio libre lo dice con un AVISO al componer.
- En el video entra después de lo demás con la curva de siempre (opacidad y una subida
  corta; parado en un canto, baja hasta posarse), sin rebote, y se va con el fundido.
- Cuándo sí y cuándo no (de `assets/clawd/LEEME.md`): eventos, hackathons,
  convocatorias de comunidad, celebraciones y ganadores, bienvenidas, cierres
  informales. Nunca en datos, comparativas ni pasos. Uno por lámina, nunca junto al
  logo, nunca sobre fondo naranja, y la `bandera` nunca sobre fondo oscuro.
  `revisar.py` marca como vicio Clawd en `tabla`, `resultado`, `practica`, `pasos`,
  `nivel` o `paso`, y la bandera sobre fondo oscuro o foto de fondo.

## Reglas de contenido

- La cifra que importa va en el texto del post; en la imagen, el dato como resultado ("31 de 40") y el titular dice la conclusión.
- Datos inventados: dilo en `fuente` ("Datos de ejemplo").
- Nada de emoji, guion largo, mayúsculas sostenidas, más de un "!", ni frases de plantilla (ver `vicios.md`).
- Personas: nunca una cita inventada a nombre de alguien real.
- Un carrusel tiene 3 a 6 láminas: portada, el desarrollo (una idea por lámina) y un cierre o "pasos".

## Animación (opcional)

Una lámina puede salir también como video corto en bucle (MP4 1080×1350, 30 fps,
H.264, sin audio, 4 a 7 s). La lámina fija sigue siendo lo principal: el PNG y el
SVG salen igual que siempre y son el estado final del video. Instagram acepta
mezclar imágenes y videos en un mismo carrusel.

- `"animar": true` en el encargo anima todas sus láminas; en una lámina, solo esa
  (`"animar": false` en una lámina la deja fija aunque el encargo diga que sí).
- Por línea de comandos: `python3 scripts/laminas.py encargo.json salida/ --animar`
  (todas) y `--vista` para revisar rápido (mitad de tamaño, 15 fps). Con
  `ronda_laminas.py ... --animar` salen además los MP4 y una hoja de cuadros por
  lámina (`<nombre>-N-cuadros.jpg`, 6 cuadros con su segundo); la revisión corre
  sobre el PNG fijo.
- Cada lámina sigue el mismo orden: titular palabra por palabra (0.35 s por palabra,
  0.09 s de desfase), luego el objeto, luego los detalles; ~3 s de entradas, quieto
  unos 2.4 s y un fundido de 0.4 s al fondo vacío para que el bucle no corte. Curva
  `cubic-bezier(0.2, 0.8, 0.2, 1)`, sin rebote. El logo del grupo y el bloque LiFE
  quedan fijos desde el primer cuadro y nunca se transparentan.
- `"bucle": "barajar"` en una `portada` con `carpetas`: después del clic, las
  carpetas se barajan una vuelta completa (como la portada animada de "Elegir modelo").
- Una foto (media lámina, captura, convocatoria, evento) hace un acercamiento lento
  de 3.5 % durante todo el clip; es lo único que no queda igual al PNG fijo (el PNG
  es la foto sin acercar). Un video no se acerca: corre en su hueco desde
  `inicio_video` (el PNG fijo es su cuadro de `inicio_video + 1` s). Un fondo de video
  (`foto_fondo`) se desenfoca cuadro por cuadro, así que tarda más en armarse.

| Tipo | Qué se mueve |
|---|---|
| `portada` + `prompt` | La tarjeta sube, el prompt se escribe con cursor de texto, el cursor entra por una curva, hace clic en enviar (el botón se oscurece un instante) y se va; aparecen la respuesta y los pasos uno por uno; la flecha "desliza" se dibuja |
| `portada` + `carpetas` | Las carpetas caen una por una sobre el montón; el cursor llega, hace clic y la de enfrente se levanta (o se barajan con `bucle`) |
| `portada` + `notificaciones` | Las notificaciones se apilan una tras otra (0.25 s de desfase); el `trazo` naranja se dibuja en ~1 s |
| `paso` + `ui` | El panel sube, las filas aparecen en orden y cada interruptor se enciende; la flecha curva se dibuja |
| `paso` + `prompt` | La tarjeta mono sube y el prompt se escribe con cursor de bloque que parpadea; la respuesta aparece y la flecha se dibuja |
| `paso` + `notificaciones` / `foto` | Notificaciones apiladas; la foto aparece y se acerca despacio, luego la píldora y la notificación |
| `pasos` | La tarjeta de enlace entra desde la derecha; el cursor llega, hace clic y la tarjeta se levanta; la lista aparece paso por paso |
| `nivel` | La carpeta entra deslizándose; los puntos de nivel se rellenan uno por uno; nombre, texto y lista |
| `tabla` | Filas en orden con su filete dibujándose de izquierda a derecha; líneas de columna de arriba abajo; el resalte barre al final |
| `resultado` | Cada tarjeta sube y sus puntos se rellenan uno por uno, rápido (todos en ~1 s) |
| `practica` | La tachadura naranja cruza el ejemplo malo, aparece la X y el prompt bueno se escribe |
| `convocatoria` / `evento` | Píldoras en fila; agenda con sus líneas guía dibujándose; la foto sube desde abajo |
| `texto` | El párrafo aparece palabra por palabra y el marcatexto crece de izquierda a derecha detrás de las palabras |
| `cierre` | Frase palabra por palabra, la tarjeta del enlace aparece y luego el aviso |
| `portada` + `foto` | La tarjeta de foto o video sube desde abajo; encima, el prompt o las notificaciones como siempre |
| `collage` | Las piezas aparecen escalonadas (0.2 s) y cada una se acerca 3 % despacio (los videos corren); en la `pila` las tarjetas caen una por una sobre el montón |
| Clawd | Entra al final (opacidad y subida corta, o baja hasta posarse en el canto) y repite su animación por cuadros |

## Tipos serios (ciencia, investigación, datos)

Salen de `investigacion/serios.md` (40 piezas de Anthropic y Claude: Índice Económico 2026,
Science Blog, interpretabilidad) y viven en `scripts/laminas_serios.py`; `laminas.py` lo carga
solo cuando un encargo los pide. Sirven para posts serios: una figura con su hallazgo, un
reporte citado, varios resultados, un flujo. La revisión los mide con la familia `figura` de
`rangos.json`.

**Regla de color:** un solo color de dato por lámina. Lo protagonista va en naranja de datos
`#eb6834`, la comparación en azul `#4a8fde` y lo demás en grises (`#73726d`, `#cfcbc2`). No
pongas el naranja del logo en datos. Datos inventados: «Datos de ejemplo» en `fuente`.
Nunca personas reales con frases inventadas; en `paper`, autores solo si el texto es real.

| Tipo | Para qué | Campos |
|---|---|---|
| `grafica` | Una figura de datos con su hallazgo | `titulo` (corto, ≤5 palabras: va en sans negrita arriba), `subtitulo` (opcional), `grafica` {…} (abajo), y el pie de figura: `figura` («Figura 1»; sale en mono mayúsculas), `hallazgo` (la conclusión en una frase, sans negrita), `descripcion` (método, gris), `fuente` (mono gris). Usa `"fondo": "figura"` (greige `#e8e5dc`): es el marco; la gráfica va en una tarjeta marfil |
| `hallazgos` | Varios resultados sin «1. 2. 3.» | `titulo` (serif, `**clave**`), `texto` (opcional), `estilo`, `items` o `grupos`, `fuente`. Estilos abajo |
| `paper` | Citar un paper, reporte o artículo | `titulo` (primera línea, sans negrita; termina en «:» si sigue el subtítulo), `subtitulo` (segunda línea, serif), `autores` (opcional, serif itálica), `boton` («Leer el estudio»), `imagen` (foto o video, miniatura 16:9) o `collage` {…} (ver `titulo_partido`), ficha: `fecha` (Publicado), `equipo` (Equipo), `temas` [hasta 3] (Temas), `resumen` (opcional, serif itálica con filete), `enlace` (mono, abajo), `logo` (false) |
| `cifra_contexto` | Una cifra con su comparación y su fuente | `titulo` (opcional), `antes` {`cifra`, `etiqueta`} (opcional, serif gris), `despues` {`cifra`, `etiqueta`} (serif tinta con subrayado naranja de datos), `frase` (contexto, serif; obligatoria si no hay `antes`), `fuente` |
| `diagrama` | Un flujo de 3 a 8 nodos, de arriba abajo | `titulo` (corto, sans negrita), `estilo` (`regiones` o `apilado`), `nodos` [{`id`, `texto`, `codigo` (mono, opcional), `grupo`, `final`, `fila`}], `flechas` [[desde, hasta]], `grupos` [{`id`, `nombre`, `sub`, `color`: salvia, azul, rosa, greige}], `numerar` (01, 02… en mono en la esquina del nodo). Con pocos nodos el texto crece hasta 40 px y el nombre de cada región no baja de 22 px (se parte en dos renglones si no cabe a la izquierda de la flecha). Y el mismo pie que `grafica` (`figura`, `hallazgo`, `descripcion`, `fuente`). Usa `"fondo": "figura"`, o `"melocoton"` para `apilado` |
| `titulo_partido` | Portada de un carrusel de ciencia | `titulo` (sans negrita), `subtitulo` (serif), `bajada` (opcional), `boton` (opcional), `collage` {`foto`, `panel`, `resalte`, `division`, `foco`}, `pie`, `logo` |

### `grafica` {…}

| Campo | Qué es |
|---|---|
| `forma` | `lineas`, `barras_h`, `barras_v` o `puntos` |
| `categorias` | Etiquetas del eje x (`lineas`, `barras_v`; en `barras_h` los nombres de las barras si usas `series`). `\n` parte una etiqueta en dos renglones |
| `series` | [{`nombre`, `valores` [uno por categoría; `null` deja hueco], `resaltar` (la protagonista, naranja; solo una), `comparar` (azul), `color` (hex, si hace falta), `error` [± por categoría, en `barras_v`]}]. Máximo 4. Sin `resaltar`, la primera es la naranja |
| `barras` | Solo `barras_h`: [{`nombre`, `valor`, `otros` (gris, va al final), `resaltar` (esa en naranja y las demás tenues)}]. Máximo 12. Se ordenan de mayor a menor (`"ordenar": false` lo evita) |
| `eje_y`, `eje_x` | {`titulo`, `min`, `max`, `paso`}. Lo que falte se redondea solo |
| `unidad`, `decimales` | Para los valores que se escriben («%», 1) |
| `bandas` | `lineas`: [{`desde`, `hasta`, `rotulo`}] en posiciones de categoría (0 = la primera; acepta decimales) |
| `referencia` | `lineas`: {`valor`, `rotulo`} línea punteada horizontal. `puntos`: {`diagonal`: true, `rotulo`, `posicion` (0 a 1 a lo largo de la diagonal; 0.16 por defecto)} |
| `anotacion` | {`texto`, `x`, `y`} píldora con borde; x, y de 0 a 1 dentro del área (y = 1 arriba) |
| `error` | `barras_v`: true para dibujar las barras de error de cada serie |
| `eje` | `barras_h`: false quita el eje de abajo (ranking) |
| `valores_visibles` | `barras_v`: escribe el valor sobre cada barra (por defecto sí con 10 barras o menos y sin error) |
| `puntos` (en cada serie) | `puntos`: [[x, y], …]; `tendencia`: true dibuja la recta de ajuste punteada; `rotulo_en` [x, y] pone el nombre de la serie ahí |

Las etiquetas van al final de cada línea, no en leyenda. El texto de la gráfica (números, categorías,
rótulos) va a 24 px y los títulos de eje a 25: se leen en el teléfono. En `lineas`, si las categorías
no caben todas, se escriben con paso regular contado desde la última (Día 2, 4… 10). En `barras_v`
cada barra mide como mucho 150 px; en `barras_h`, «otros» va tenue cuando hay una barra resaltada. `barras_v` con dos series sí lleva una
leyenda chica arriba (punto + nombre).

### `hallazgos`: estilos

| Estilo | Cómo se ve | `items` |
|---|---|---|
| `indice` (por defecto) | Filas con filete: 01, 02… en mono gris, título del ítem en sans negrita, una o dos frases en serif gris (`texto` opcional por ítem); `cifra` opcional a la derecha en serif. Hasta 5; con 2 a 4 ítems la letra crece hasta 44/36 px para no dejar media lámina vacía | [{`titulo`, `texto`, `cifra`}] |
| `entradilla` | Párrafos de entrada en negrita + frase serif, en la misma línea; hasta 4 sin grupos, y la letra crece (hasta 46 px) si sobra lugar. Con `grupos` [{`nombre`, `items`}] (máximo 2 de 3) cada grupo lleva su nombre con un filete corto: naranja el primero, gris el segundo («Lo que hace bien» / «Lo que todavía falla») | [{`titulo`, `texto`}] (el texto empieza con mayúscula) |
| `ranking` | Barras con la etiqueta encima y el valor al final, sin eje; la primera en naranja de datos y las demás en gris (`todas_iguales`: todas en naranja). `unidad`, `decimales` | [{`titulo`, `valor`, `texto` (opcional, al lado)}] |

### `collage` {…} (en `titulo_partido` y `paper`)

Díptico de archivo: a la izquierda la `foto` en dos tonos (tinta y papel) con grano y un
margen de papel; a la derecha un panel plano (`panel`: `noche` `#0f2f5c` por defecto, `salvia`,
`lavanda`, `tinta` o un hex) con retícula de puntos y **un** punto distinto, corrido de su lugar
(`resalte` {`fila`, `col`, `color`: `dato` o `amarillo`}). `division` (0.5) es la parte de la
foto; `foco` como en las fotos. Un video se usa por su cuadro de póster. El lugar que deja el
punto queda como un anillo vacío.

`motivo` cambia lo que va en el panel (uno distinto por carrusel ayuda a que las portadas no se
repitan):

| `motivo` | Qué dibuja | Va bien con | `resalte` |
|---|---|---|---|
| `puntos` (por defecto) | Retícula de puntos, uno corrido de su lugar | Un hallazgo, una anomalía, valores | `fila`, `col` |
| `digitos` | Dígitos mono con una columna amarilla (portada de Natural Language Autoencoders) | Tokens, contexto, datos | `col`; `semilla` cambia los dígitos |
| `cuadricula` | Papel cuadriculado (`panel` `papel` por defecto) con una fila de puntos y uno en un cuadro amarillo | Etapas, pasos, secuencias; `puntos` (3 a 7) | `col`, `altura` (0 a 1) |
| `red` | Nodos en columnas con enlaces tenues y un camino naranja | Interpretabilidad, circuitos, atención; `columnas`, `filas` | `camino` [fila por columna]; `semilla` |

En `diagrama`, el `codigo` de cada nodo va a 20-24 px y se achica solo si no cabe en el nodo.

## Tema navidad

`"tema": "navidad"` en el encargo (o en una lámina) con `"variante": "tarjeta"` (por defecto) o
`"terminal"`. No cambia los tipos: cambia el fondo y agrega el tipo `postal`. Sin nieve, pinos,
dorado ni rojo y verde saturados juntos; un motivo por lámina. La revisión usa la familia
`navidad`.

| Variante | Qué hace con las láminas | `postal` |
|---|---|---|
| `tarjeta` | Marco salvia `#728a5a` con líneas onduladas tenues y una tarjeta marfil `#f6f6f0` encima (como la felicitación de dic 2025). El margen sube para que todo quede dentro de la tarjeta: úsala con `postal`, `texto`, `hallazgos`, `cifra_contexto` y `cierre` (los tipos que se salen por un borde quedarían sobre el marco) | Regalo dibujado a mano, `titulo` serif y `bajada` serif, centrados; logo abajo (o arriba con LiFE) |
| `terminal` | La `postal` es una ventana de terminal `#1e1e1c` (barra con semáforo y nombre de archivo, borde punteado rosa viejo `#b86a80`); las demás láminas van en greige `#e8e5dc` con el mismo borde punteado | `motivo`: `regalo` (regalo en puntos braille, verde `#427260` y rosa) o `clawd` (Clawd pixel con gorro de Santa; `pose_clawd`: `base`, `caminando` o `saltando`), `archivo` («regalo.txt», «santa-clawd»), `titulo` y `bajada` en mono, cursor de bloque al final. LiFE y logo en su versión clara |

El copy es un guiño, no «¡Feliz Navidad!» en grande: «Un poco más de tiempo para pensar»,
«Lo que construimos este semestre», «Nos vemos en enero».

### Animación de los tipos serios

| Tipo | Qué se mueve |
|---|---|
| `grafica` `lineas` | La tarjeta aparece, ejes y bandas en 0.4 s; cada línea se dibuja de izquierda a derecha en 1.2 s (la naranja primero) y su etiqueta aparece al llegar; la anotación entra al final y luego el pie |
| `grafica` `barras_h` / `barras_v` | Las barras crecen desde el eje con 60 ms de desfase y su valor aparece al terminar |
| `grafica` `puntos` | Los puntos aparecen uno tras otro (la serie gris primero), luego la recta de tendencia se dibuja |
| `hallazgos` | Fila por fila: el filete se dibuja y luego entra su texto; en `entradilla` el filete corto de cada grupo; en `ranking` cada barra crece |
| `paper` / `titulo_partido` | Título por palabras (la línea serif después), el botón con escala, el collage se revela con un barrido y el punto distinto aparece al final con un anillo |
| `cifra_contexto` | `antes` sube, el filete con flecha se dibuja, la cifra de `despues` cuenta hacia arriba y su subrayado se dibuja |
| `diagrama` | Las regiones aparecen, cada flecha se dibuja antes de su nodo, los nodos entran en orden de fila y el final hace un pulso; en `apilado` las tres tarjetas de cada pila caen una sobre otra |
| `postal` `tarjeta` | El regalo se dibuja trazo por trazo, sale la etiqueta, tres rayitas de brillo y luego el titular; las líneas del marco se corren 20 px en todo el clip |
| `postal` `terminal` | El regalo braille se imprime por filas (40 ms por fila) o Clawd con gorro entra y repite su paso; el texto y el cursor de bloque parpadeando |
