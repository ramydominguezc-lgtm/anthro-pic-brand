# Cómo se escribe un encargo de láminas

El motor es `scripts/laminas.py`. Un encargo es un JSON: una lámina suelta o un carrusel.

```json
{"carrusel": true, "fondo": "greige", "formato": "post", "trazo": false, "contador": false,
 "foto_fondo": null, "laminas": [ {"tipo": "portada", ...}, {"tipo": "paso", ...} ]}
```

- `fondo`: `greige`, `arcilla`, `lavanda`, `salvia`, `marfil`, `azul`, `crema` o un hex. Un solo fondo para todo el carrusel (así lo hace Claude). Una lámina puede cambiarlo con su propio `fondo`, pero úsalo poco.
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
| `pasos` | "Empieza en 3 pasos" | `titulo`, `enlace`, `pasos` [3] |
| `nivel` | Una opción dentro de una carpeta con puntos de nivel | `pestana`, `color` (marfil, salvia, lavanda, arcilla, azul, greige), `para`, `nivel` (1–4), `nombre`, `texto`, `lista` [3], `etiqueta_lista` |
| `tabla` | Resumen o comparación | `titulo`, `filas` (la primera es encabezado), `anchos`, `resaltar_columna` o `resaltar_fila` (índice; se tiñe de salvia), `carpeta` (nombre de la pestaña, opcional), `fuente` |
| `resultado` | Datos como resultado tangible | `titulo` (dice la conclusión), `texto`, `opciones` [{nombre, valor, de, propia, nota}], `fuente` |
| `practica` | Buena práctica: así no y mejor así | `titulo`, `mal`, `bien` (prompt), `por_que`, `rotulo` (lo que dice arriba de la tarjeta de prompt; por defecto "Prompt") |
| `convocatoria` | Llamado abierto | `estado` ("Abierta · cierra el 30 de enero"), `pregunta` (elegibilidad), `titulo`, `texto`, `datos` [[icono, texto]], `foto`, `pie` |
| `evento` | Taller, charla, hackathon | `titulo`, `subtitulo`, `datos` [[icono, texto]], `agenda` [[lugar o tema, cuándo]], `foto`, `foco` (`xMidYMax` por defecto: muestra la parte de abajo de la foto, donde suele estar la gente; `xMidYMid` o `xMidYMin` si lo importante está arriba) |
| `texto` | Solo información, sin imagen | `texto` (1–3 frases), `marcar` (2–4 palabras exactas del texto), `pie`, `logo` |
| `collage` | Varias fotos o videos: recap de un evento, ganadores, una semana de talleres | `titulo` (≤10, con `**clave**`), `texto`, `medios` [2–4 rutas de foto o video], `disposicion`: `mosaico` (una grande y las demás en columna, se sale por abajo o, si hay `pie` o LiFE, por la derecha), `tira` (3–4 piezas altas lado a lado que se salen por izquierda y derecha) o `pila` (tarjetas apiladas como documentos, giradas 3 a 5°, la de enfrente derecha; titular centrado). `focos` [uno por medio], `pie` (pie de foto sans), `logo` (false), `inicio_video` (número o lista) |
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
