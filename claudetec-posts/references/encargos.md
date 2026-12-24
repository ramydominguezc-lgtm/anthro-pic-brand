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
| `portada` | Primera lámina de un carrusel | `titulo` (≤10 palabras, con `**clave**`), `bajada`, `serie` (píldora "Nombre · Ep. 2"), y una demostración: `prompt` (+ `pasos` o `respuesta`), `notificaciones` [[título, texto]×2–3] o `carpetas` [[nombre, color]×3–4]. `foto` (foto o video): tarjeta de ~50 % del alto bajo el titular que se sale por abajo; el `prompt` o las `notificaciones` montan sobre su canto (con foto el logo sube y la `flecha` va apagada; con bloque LiFE la foto termina arriba de él). `flecha` (true), `logo` (true). Con `notificaciones`: cada una [título, texto] o [título, texto, hora] (la hora va gris a la derecha, p. ej. «Abierta»); `notif_x` [x por tarjeta] para moverlas (por defecto una se sale por la izquierda) |
| `paso` | Una idea por lámina; el titular alterna arriba y abajo | `titulo` (≤14), `texto`, y un objeto: `ui` {encabezado, sub, filas [[nombre, desc]]} (se sale por abajo; `flecha` señala la primera fila), `prompt` (+ `respuesta`), `notificaciones`, o `foto` (media lámina) con `pildora`, `notificacion` [título, texto], `hora`. `texto_arriba` fuerza el lado |
| `pasos` | "Empieza en 3 pasos" | `titulo`, `enlace`, `pasos` [3]. La lista sale como índice (01 02 03 en mono gris, filete arriba de cada paso), no «1. 2. 3.»; 44 px si cada paso cabe en dos renglones. Con `estilo` (`demo`, `nodos`, `diagonal`, `tareas`, `tarjetas` y la familia `demo_ventana`, `demo_foto`, `demo_antes_despues`, `demo_anotado`, `demo_pila`) sale con los estilos de los reels: ver «`pasos` con estilo» abajo |
| `nivel` | Una opción dentro de una carpeta con puntos de nivel | `pestana`, `color` (marfil, salvia, lavanda, arcilla, azul, greige), `para`, `nivel` (1–4), `nombre`, `texto`, `lista` [3], `etiqueta_lista` |
| `tabla` | Resumen o comparación | `titulo`, `filas` (la primera es encabezado), `anchos`, `resaltar_columna` o `resaltar_fila` (índice; se tiñe de salvia), `carpeta` (nombre de la pestaña, opcional), `fuente`. Con 2 a 4 filas de datos el encabezado es bajo (110 px), la letra crece un escalón (hasta 57/40 px, sin pasar de dos renglones por celda) y las filas reparten el alto: no hace falta rellenar con filas de más |
| `resultado` | Datos como resultado tangible | `titulo` (dice la conclusión), `texto`, `opciones` [{nombre, valor, de, propia, nota}], `fuente` |
| `practica` | Buena práctica: así no y mejor así | `titulo`, `mal`, `bien` (prompt), `por_que`, `rotulo` (lo que dice arriba de la tarjeta de prompt; por defecto "Prompt") |
| `codigo` | Enseñar un prompt o un fragmento de código | `diseno` (diez diseños, ver «Lámina `codigo`» abajo) y sus campos. Lámina interior: titular hasta 14 palabras |
| `convocatoria` | Llamado abierto | `estado` ("Abierta · cierra el 30 de enero"), `pregunta` (elegibilidad), `titulo`, `texto`, `datos` [[icono, texto]], `foto`, `pie` |
| `evento` | Taller, charla, hackathon | `titulo`, `subtitulo`, `datos` [[icono, texto]], `agenda` [[lugar o tema, cuándo]], `foto`, `foco` (`xMidYMax` por defecto: muestra la parte de abajo de la foto, donde suele estar la gente; `xMidYMid` o `xMidYMin` si lo importante está arriba) |
| `texto` | Solo información, sin imagen | `texto` (1–3 frases), `marcar` (2–4 palabras exactas del texto), `pie`, `logo` |
| `collage` | Varias fotos o videos: recap de un evento, ganadores, una semana de talleres | `titulo` (≤10, con `**clave**`), `texto`, `medios` [2–4 rutas de foto o video], `disposicion`: `mosaico` (una grande y las demás en columna, se sale por abajo o, si hay `pie` o LiFE, por la derecha), `tira` (3–4 piezas altas lado a lado que se salen por izquierda y derecha) o `pila` (tarjetas apiladas como documentos, en abanico de 5 a 6° con las de atrás corridas ~90 px para que se vean, la de enfrente derecha y la más grande; titular centrado. La última de `medios` va enfrente: pon ahí la toma que se entiende sola y un video atrás, que corre asomado). `focos` [uno por medio], `pie` (pie de foto sans), `logo` (false), `inicio_video` (número o lista) |
| `vacante` | Convocatoria de puestos (coordinaciones, staff, voluntariado) como carrusel completo | `diseno` y `parte`: ver «Lámina `vacante`» abajo |
| `escena` | Una animación de pixel art grande como objeto principal (laboratorio, cohete, foco…) | Ver «Animaciones de pixel art» abajo |
| `cierre` | Última lámina | `frase` (≤10), `enlace`, `aviso` (obligatorio: "Grupo estudiantil independiente. No es una organización oficial de Anthropic ni del Tec de Monterrey."), `datos` [[icono, texto]] (píldoras con contorno bajo el enlace, p. ej. la fecha de cierre) |

## Animaciones de pixel art (`escena` y campo `animacion`)

Animaciones por cuadros de la skill clawd-animaciones de ClaudeTec (laboratorio con microscopio,
cohete, sobre, reloj, lupa, foco, check). Viven en `scripts/laminas_animacion.py` y
`scripts/pixelanim.py`; las que ya están en la skill, en `assets/animaciones/` (origen en su
`FUENTES.md`). Ejemplos: `pruebas/animaciones-pixel/encargos/`.

`ruta` puede ser una carpeta de `assets/animaciones/`, la carpeta `fotogramas/` de un pedido de
clawd-animaciones (toma el ritmo de su hoja CSS) o un `.gif` (el ritmo de cada cuadro). Siempre
se sube por un **entero** con vecino más cercano y se pone en píxeles enteros: nítida, nunca
borrosa. En la lámina fija sale el cuadro representativo (el que dice su `animacion.json`, o
`cuadro`); en la animada corre en bucle a su ritmo desde que entra.

| Campo de `animacion` | Qué hace |
|---|---|
| `ruta` | La animación (obligatorio) |
| `recorte` | [x, y, w, h] en celdas (o fracciones ≤ 1): muestra una parte y la agranda. El laboratorio (128×72 celdas): pizarrón `[1, 4, 52, 42]`, gráfica del pizarrón `[30, 24, 20, 19]`, monitor `[53, 0, 32, 26]`, microscopio `[55, 25, 27, 47]`, mesa con microscopio `[30, 24, 72, 48]` |
| `marco` | `ventana` (por defecto en `escena`: barra con tres puntos y `titulo`), `tarjeta` (blanca con borde), `pantalla` (bisel tinta) o `ninguno` (por defecto en el campo suelto) |
| `titulo` | Nombre en la barra de la ventana («laboratorio», «lectura.pdf») |
| `fondo` | Color detrás de la animación (traen fondo transparente); `#faf9f5` por defecto, `"none"` sin fondo |
| `escala` | Px por celda (entero). Sin ella, la más grande que cabe |
| `inicio`, `hasta` | Cuadro donde arranca el bucle y cuadro donde se detiene (el laboratorio borra el pizarrón al final de su ciclo de 7.68 s: `"inicio": 2, "hasta": 30` lo deja escribirse y quedarse lleno) |
| `cuadro` | El cuadro de la lámina fija, si no quieres el representativo |
| `caja` | Solo en el campo suelto: [x, y, w, h] en px de la lámina; la animación (con su marco) se centra ahí |
| `posicion`, `ancho` | Solo en el campo suelto y sin marco: `esquina-inf-der`, `esquina-inf-izq`, `repisa` o `junto-fecha`; el motor busca sitio libre como con Clawd (no pisa texto, fotos, logos ni LiFE). `ancho` en px (20 % del ancho por defecto) |
| `entra` | Solo en el campo suelto: segundo en que aparece (por defecto, al final de las entradas) |

**Tipo `escena`.** La animación grande en su marco, como la ventana de UI de las guías de Claude.
Titular serif a la izquierda con `texto` (bajada), el marco debajo (o arriba con `"orden": "abajo"`;
`"sale": "derecha"` o `"izquierda"` lo deja salirse por ese borde), y lo que le dé contenido:
`prompt` (caja de claude.ai que monta sobre el canto del marco; se escribe y el cursor la envía),
`respuesta` (de Claude, serif con el asterisco), `notas` [{`texto` (2 a 5 palabras), `punto`
[fx, fy] dentro de lo que se ve, `lado`: `arriba` o `abajo`}] (nota a mano con flecha a esa
parte de la escena) y `tip` (ficha «Tip:» al pie). `grande` sube el titular (portada); `logo`
pone el logo arriba (sale solo con LiFE). Una lámina con solo la animación se ve vacía: ponle
prompt y respuesta, o notas. En video la escena entra después del titular y el clip dura 7 s
para que la animación se vea correr.

**Como foto.** `foto` (y `captura` o cada elemento de `medios`) también acepta una animación: va a
la escala entera más grande que cabe en el hueco, centrada sobre `#faf9f5` (`foco` la alinea), sin
recortar el icono. Ejemplo: la convocatoria con el sobre (`03-invitacion-sobre.json`).

**Campo suelto.** `"animacion": {...}` en cualquier otro tipo (`texto`, `cierre`, `convocatoria`…)
la pone encima, como Clawd: un icono chico que se mueve. Uno por lámina y no junto a Clawd.

Qué animación para qué pieza: laboratorio-microscopio para guías de ciencia y prácticas; cohete
para anuncios y lanzamientos; sobre para invitaciones y newsletters; reloj para recordatorios de
cierre; lupa para «¿sabías que?» e investigación; foco para tips; check para listas de revisión.
Fechas que no estén confirmadas van como «[fecha por confirmar]».

## Lámina `codigo`: enseñar un prompt o un fragmento de código

Diez diseños de la misma idea (dic 2026: la lámina de una sola tarjeta con una flecha se veía
vacía). Todos usan el lenguaje de Claude: ventana de UI de base y tarjetas flotantes encima,
«atenuada + foco», notas con flecha a mano que señalan una parte concreta, cursor y la ficha
«Tip:». Viven en `scripts/laminas_codigo.py`. Ejemplos en `pruebas/disenos-codigo/encargos/`.
No hay «modo de aprendizaje» en Claude: el «no me des la respuesta» se le pide en el chat.

| `diseno` | Qué se ve | Campos |
|---|---|---|
| `conversacion` | Ventana de chat (se sale por la derecha y abajo) con la conversación completa, la caja para responder abajo y notas a mano en el margen izquierdo; la frase que hace el trabajo va subrayada a mano | `titulo`, `texto`, `chat` (nombre de la conversación), `mensajes` [{`de`: `tu` o `claude`, `texto`}] (2 a 4), `notas` [{`mensaje` (índice), `frase` (palabras exactas del mensaje), `texto` (2 a 5 palabras), `baja`}], `inicial`, `entrada` |
| `editor` | Editor claro con pestañas, números de línea, la línea con el problema resaltada y con subrayado ondulado; el comentario de Claude en una tarjeta flotante con dos botones y flecha a la línea. Titular abajo | `titulo`, `texto`, `archivo`, `archivo2`, `ruta`, `codigo` [líneas], `resaltar` (número de línea), `subrayar` (texto exacto de esa línea), `comentario`, `sobre`, `botones` [2] |
| `terminal` | Terminal de Claude Code (oscura, se sale por la izquierda): el pedido en su caja que se escribe, herramientas con su punto, salida, diff en verde y rojo, prueba que pasa; nota blanca «Tip:» con flecha | `titulo`, `texto`, `carpeta`, `pedido`, `lineas` [{`tipo`: `herramienta` («Read(archivo)»), `salida`, `mas`, `menos`, `ok`, `texto`; `texto`}], `nota`, `apunta` (índice de la línea a la que señala la nota) |
| `contraste` | Así no / mejor así lado a lado, cada uno con la respuesta que provoca: el malo atenuado y tachado, el bueno blanco y levantado; abajo «Por qué:» | `titulo`, `mal` {`prompt`, `respuesta`}, `bien` {`prompt`, `respuesta`}, `por_que`, `etiqueta_mal`, `etiqueta_bien` |
| `foco` | Inicio de claude.ai atenuado (barra lateral, saludo serif) y la caja del prompt blanca, levantada y más ancha; el cursor hace clic en enviar; una frase subrayada con su nota y «Tip:» abajo | `titulo`, `saludo`, `prompt`, `frase`, `nota`, `sugerencias` [chips], `modelo`, `tip` |
| `diagonal` | Prompt, respuesta y resultado como tres tarjetas apiladas en diagonal (historieta), con pestaña (chip mono y etiqueta) y flechas a mano entre ellas | `titulo`, `tarjetas` [{`tipo`: `prompt`, `respuesta` o `resultado`, `etiqueta`, `texto`; en `resultado`: `boton`, `pie`, `total`}] |
| `anotado` | El prompt en una caja de claude.ai partido en partes, cada una con marcatexto pastel y una llave a mano con su etiqueta a la derecha | `titulo`, `partes` [{`etiqueta`, `texto`, `color`: salvia, azul, lavanda, arena, rosa}] (3 o 4), `tip` |
| `foto` | Foto real a sangre arriba; sobre su canto la caja del prompt que se escribe y la respuesta de Claude corrida; titular abajo | `foto`, `foco`, `alto_foto` (0.5), `prompt`, `respuesta`, `titulo`, `texto` |
| `antes_despues` | Apuntes revueltos en una hoja girada y atenuada, el prompt debajo y la guía de estudio limpia que se sale por la derecha y abajo | `titulo`, `antes` {`lineas` [hasta 8], `tachar` [índices]}, `prompt`, `despues` {`titulo`, `secciones` [{`titulo`, `texto`}], `preguntas` [3]} |
| `plantilla` | Plantilla en mono con los [huecos] como píldoras punteadas, botón Copiar que el cursor pulsa y «Así queda» con los valores en marcatexto | `titulo`, `plantilla` (huecos entre corchetes), `ejemplo`, `valores` [frases exactas del ejemplo], `rotulo`, `rotulo_sub`, `tip` |

Animación: el titular palabra por palabra, la ventana o tarjeta sube, el prompt se escribe con
cursor, el cursor hace clic en enviar, la respuesta aparece por palabras y al final se dibujan
los subrayados, las llaves y las flechas. Si la escena no cabe en el clip de 7 s, el reloj de
esa lámina corre más rápido en vez de cortar lo último (también en `pasos` con `estilo`).

En el texto de código (`codigo`, `subrayar`, `lineas`, `pedido`) la revisión no marca « / »
como separador. Evita palabras de 5 o más mayúsculas (p. ej. `README`): cuentan como vicio.

## Lámina `vacante`: convocatoria de puestos

Diez direcciones de diseño (las cinco de la v3 y cinco de la v4, abajo) con sus partes de carrusel (dic 2026: la convocatoria
de directores con `notificaciones`, `tareas` y `diagonal` se veía simple). Viven en
`scripts/laminas_convocatoria.py`. Ejemplo completo de cada diseño (5 láminas: portada, dos
puestos, postula y cierre) en `pruebas/convocatoria-v3/encargos/`. `parte: "cierre"` lleva el
bloque LiFE como el tipo `cierre`. Clawd va en portada, postula o cierre, nunca en `puesto`.

| `diseno` | Qué se ve | Fondo que le va |
|---|---|---|
| `foto` | Editorial: foto real a sangre y tarjetas de UI montadas sobre su canto (tarjetas de puesto en la portada, ficha del puesto con etiquetas sobre la foto, navegador con el formulario de postulación, foto de grupo en el cierre) | `marfil` |
| `chat` | Cada parte es una conversación en claude.ai: inicio atenuado con la caja del prompt en foco, la respuesta de Claude con su frase subrayada y el documento con las tareas, notas a mano en el margen | `arcilla` |
| `antes_despues` | Hoja de apuntes girada y atenuada («Sin este rol», preguntas sin dueño) → ficha blanca del puesto, con flecha a mano; calendario con el día encerrado → página de postulación; lugares vacíos «¿Tú?» en el cierre | `salvia` |
| `anotado` | El texto partido en partes con marcatexto pastel y una llave con su etiqueta a la derecha (convocatoria, tareas del puesto, cómo postularse); frase del cierre con marcatexto | `lavanda` |
| `expediente` | Carpetas y fichas con pestaña apiladas en diagonal: la oferta completa (chips, tareas, botón con cursor) con la otra vacante asomando atrás; ficha de postulación; carpeta del equipo en el cierre | `azul` |

| `parte` | Campos |
|---|---|
| `portada` | `titulo`, `texto`, `estado` (píldora con punto verde), `puestos` [{`nombre`, `resumen`, `icono`, `pestana`}]; `foto` (foto); `pregunta`, `respuesta`, `frase`, `saludo` (chat); `antes`, `titulo_antes`, `fecha` (antes_despues); `partes` [{`texto`, `etiqueta`, `color`}] y `encabezado` (anotado) |
| `puesto` | `titulo`, `puesto`, `sub`, `icono`, `color` (cuadro del icono: salvia, azul, lavanda, arena, rosa), `descripcion`, `tareas` [{`texto`, `icono`, `etiqueta`}], `rotulo` («Qué harás»); `foto`, `alto_foto` (foto); `pregunta`, `previo`, `respuesta`, `frase`, `notas` [{`texto`, `a`: pregunta, respuesta o tareas}] (chat); `texto`, `antes` [preguntas], `pie` (antes_despues); `tip`, `tip_rotulo` (anotado); `pestana`, `chip_n`, `otra`, `otra_n`, `fecha`, `enlace` (expediente) |
| `postula` | `titulo`, `texto`, `enlace`, `fecha`, `bio`, `puestos` (para el formulario); `foto` (foto); `pregunta`, `respuesta`, `frase`, `nota` (chat); `nota`, `etiqueta_antes`, `etiqueta_despues` (antes_despues; el calendario sale de `anio`, `mes`, `dia`); `partes` (anotado) |
| `cierre` | `titulo`, `enlace`, `fecha`, `aviso`, `clawd`; `foto` (foto); `pregunta` (chat: lo que se escribe en la caja); `puestos` (antes_despues); `nota`, `marca` (anotado); `pestana` (expediente) |

**Convocatoria v4 (24 dic 2026).** De la v3 a Ramses le gustó el editorial (`foto`) y, del
expediente, la portada y el cierre; `chat`, `antes_despues` y `anotado` no le gustaron como carrusel
completo (sus toques sueltos, marcatexto, subrayado o nota a mano, sí sirven de acento). Pidió tres
editoriales «más maximalistas» sin perder lo formal y tres con la portada del expediente y otros
diseños dentro. Para eso hay cinco diseños más; una lámina puede llevar el `diseno` que quiera, así
que se mezclan dentro de un carrusel. Encargos de las seis versiones en
`pruebas/convocatoria-v4/encargos/` (A1 a A3 editoriales, B1 a B3 portada y cierre de expediente),
ya con los cambios de la v5 de abajo (fondo crema en todas).

| `diseno` | Partes | Qué se ve | Fondo que le va |
|---|---|---|---|
| `collage` | las cuatro | El editorial con 2 o 3 fotos en mosaico a sangre (`fotos`, `focos`), las tarjetas de UI encima, el subrayado a mano bajo la palabra clave del titular y, en la portada, una `nota` a mano que señala las tarjetas | `marfil` |
| `sangre` | las cuatro | Foto grande a sangre con UI que flota encima: barra blanca de sitio con el logo y el estado (portada y cierre), titular grande en una tarjeta blanca sobre el canto de la foto, tareas como tres tarjetas en cascada con su etiqueta, hoja de calendario con el día (`mes`, `dia`, `pie_dia`) junto al formulario. En `greige` o pastel las tarjetas blancas cuentan como tinta y la densidad pasa de 0.6 | `marfil` |
| `revista` | las cuatro (cierre = el del expediente) | Página de revista: filete grueso, titular muy grande, cabecera con filete (`cabecera`, `sub_cabecera`), columnas: foto a sangre con las etiquetas apiladas, descripción en serif grande con marcatexto, cifras en serif (`cifras` [[número, texto]], solo datos de la convocatoria) y el día de cierre como cifra gigante | `crema` |
| `web` | `puesto`, `postula` | La página de claudetec.com en un navegador grande que se sale por la derecha y abajo: foto de cabecera con las etiquetas, ficha del puesto, tareas y «Postularme» con el cursor; o las dos coordinaciones como opciones grandes, la fecha y la notificación de la bio | `salvia`, `azul` |
| `ficha` | `puesto`, `postula` | Ficha tipo artifact (v5: blanca con la banda de arriba del color del puesto): icono en cuadro blanco, chips (coordinación, abierta, cierre), puesto en serif, descripción con marcatexto blanco, tareas como renglones blancos con casilla que se palomea, botón con el cursor; detrás asoma la ficha de la otra vacante (`otra`, `otra_color`, `otra_icono`). En `postula`: opciones grandes, dónde y cuándo en chips y botón (`color`, `encabezado`) | `marfil` |

Campos nuevos que también aceptan los diseños de antes (sin ellos salen igual que en la v3):
`resalta` y `color_resalta` en `foto` `puesto` (marcatexto pastel detrás de una frase exacta de la
descripción; también en `sangre`, `revista` y `web`; en `ficha` el marcatexto es blanco);
`pestana`, `chip_n`, `otra`, `otra_n` en `foto` `puesto` (la ficha sobre la foto lleva pestaña de
carpeta y la carpeta de la otra vacante asoma detrás: el puesto editorial que conversa con la
portada del expediente); `subraya_titulo` en `foto` `puesto` (en `collage` va por defecto); `foto` y
`foco` en `expediente` `portada` (lo que asoma de la carpeta de atrás es una foto impresa en vez de
la hoja en blanco). En `puestos` de `web` y `ficha` cada puesto lleva `nombre`, `resumen` e `icono`.

Mezclas probadas (v5): B1 expediente + `foto` en puestos (sin pestaña) + `sangre` postula; B2
expediente con `foto` en la portada + `ficha` en puestos y postula; B3 expediente + `web` en puestos y
postula. En las B solo la portada y el cierre son expediente: nada de pestañas ni carpetas asomando en
las láminas de en medio (Ramses, 24 dic: "ya no quiero que haya más expedientes, si acaso nada más la
portada y en la última"). Clawd en `sangre` `cierre` se para a la derecha de la tarjeta, sobre el fondo.

**Color e iconos (v5, 24 dic 2026).** Fondo `crema` en las seis versiones; el color va en acentos,
nunca en el fondo ni en bloques pastel completos (Ramses: "el fondo crema, ese sí quiero que esté así...
nada más para lugares muy específicos o que agregues más recursos visuales de otros colores"):

- **Hojas de color** detrás de las tarjetas, fichas, navegadores y ventanas (giradas, sin sombra); salen
  solas. `hoja` (un color: azul, salvia, lavanda, arena, rosa) cambia la del navegador o la ventana;
  `"hoja": false` en un `puesto` de `foto` o `collage` la quita.
- **Chips de color** para «Qué harás», las etiquetas de las tareas, «Cierra el 18 de diciembre» y el
  enlace (`chip_color`). Nada de píldoras con solo contorno sobre el fondo.
- **Marcatexto de color** (`MARCAS_V`) en la palabra clave del titular (`sangre` y `revista` portada),
  en la frase de `resalta`, detrás de las cifras de la `revista` y del día de cierre.
- **Sello** de color en el cierre (`collage`, `sangre`, `expediente`/`revista`): «Convocatoria abierta»
  en arco, el día de cierre al centro (`dia` o el número de `fecha`) y «cierra en diciembre».
  `"sello": false` lo quita; `color_sello` y `sello_arco` lo cambian.
- **Ficha** (`ficha`): tarjeta blanca tipo artifact con la banda de arriba en el color del puesto, las
  tareas en renglones crema con la casilla del color del puesto y una hoja de color que asoma
  (`color_hoja`).
- **Tarjetas de los puestos más grandes** en todas las portadas (icono de 104 px, nombre a 38–40 px).

**Iconos ilustrados** (contorno tinta, colores planos, lienzo de 64 × 64; Ramses: "un icono que no sea
genérico"): `codigo` (terminal), `llave` (gafete con lupa: cuentas y accesos), `web` (página), `soporte`
(proyector: talleres), `planta` (brote en tierra: el puesto de Sostenibilidad), `vaso`, `hoja`
(huella con flecha que baja: reducir el impacto), `brote` (brote sobre un chip: IA con impacto),
`grafica` (megáfono y barras: medir y comunicar), `enlace` (teléfono con botón: link en la bio),
`calendario`, `globo`, `maletin` y `chispa`. Van solos en las tareas, en un cuadro pastel en la
cabecera del puesto y en las tarjetas, y a 36 px en las etiquetas sobre la foto. Otros nombres de
`icono` caen al icono de línea. En el cierre, junto a Clawd, los iconos son de línea (Clawd no convive
con otra ilustración).

**Crédito de foto** (`credito`): las fotos con licencia que lo pide (la 14, CC BY-SA 4.0) llevan
«Foto: Robbieross123, Wikimedia Commons, CC BY-SA 4.0» en una píldora tinta translúcida sobre la foto
(vertical por el canto en `sangre` y `revista`). En `sangre` `puesto`, `ancho_tarjeta` (fracción del
ancho, 0.80 por defecto) angosta la tarjeta del titular para que no tape el centro de la foto.

**Cierre con la pose `computadora`** (Clawd tecleando frente a su computadora, de jin3107/pixel-pet,
MIT; ver `assets/clawd/FUENTES.md`): `"clawd": {"pose": "computadora", "posicion": "repisa"}` (o
`junto-fecha` en `collage`).

Los nombres de UI («Convocatoria de directores», «Elige la coordinación», «Postularme») son
etiquetas ilustrativas: no escribas en ellas datos que la convocatoria no dé (horas, requisitos).
Animación: titular por palabras, tarjetas y ventanas que suben, prompts que se escriben, cursor
que hace clic en enviar o en «Postularme», marcatexto que barre, llaves, flechas y subrayados que
se dibujan; el reloj se acelera si la escena no cabe en 7 s (como en `codigo`).

### Cómo inspirarse en A3, B1, B2 y B3 (referencia, no plantilla)

Ramses (24 dic 2026) eligió estas cuatro versiones de la convocatoria de directores "solamente como
aire en cuanto al acomodo de la información y recursos gráficos, no tanto el color. El color es
prescindible y cambia de acuerdo a la temática de cada post." Úsalas para decidir dónde va cada
cosa y qué recurso cumple cada función en cualquier post con información por bloques (puestos,
opciones, pasos, eventos), no solo en convocatorias. No copies su color: el fondo y los acentos
salen del tema del post. Ejemplos en `/mnt/project-files/skill-claude-posts/convocatoria-directores/v4/`
y encargos en `pruebas/convocatoria-v4/encargos/`.

- **A3 revista**: para cuando el post tiene cifras o datos cortos que ordenan todo.
  - Arriba, una cabecera de página con filete fino y rótulos pequeños (nombre de la serie, de qué
    trata la lámina, estado). Da sensación de publicación seria.
  - Titular serif grande arriba a la izquierda; la palabra clave con marcatexto.
  - Dos columnas: a la izquierda una foto vertical a sangre con chips apilados encima (las etiquetas
    del contenido); a la derecha el texto dentro de una hoja blanca: la descripción en serif grande y
    la lista con iconos ilustrados, y al pie un chip con la fecha o el dato clave.
  - Una cifra gigante como ancla visual solo si es un dato que el contenido ya da (en la convocatoria,
    el 2 y el 18); la cifra va con su explicación corta al lado.
- **B1 portada de carpeta + editorial**: para presentar varias opciones y luego desarrollar cada una.
  - Portada: las opciones como carpetas apiladas con pestaña; la de enfrente lleva icono, nombre,
    resumen y chips, y las de atrás solo asoman su pestaña. Cuenta "hay varias" sin texto extra.
  - Láminas interiores: foto a sangre en el tercio de arriba con chips de etiquetas encima; una ficha
    blanca montada sobre el canto de la foto con cabecera (icono ilustrado, nombre, chip de estado),
    la descripción con marcatexto en la frase clave y la lista con iconos; titular serif abajo con
    subrayado a mano. La foto da contexto; la ficha da la información.
  - Lámina de acción: titular arriba, una hoja de calendario con la fecha grande y el navegador con
    el formulario encima de una foto.
- **B2 ficha tipo artifact**: para cuando la información se presta a algo que se marca o se elige.
  - Una tarjeta blanca grande con una banda de color arriba (icono y chips de estado y fecha), el
    nombre en grande, la descripción con marcatexto y las tareas en recuadros tenues con casilla
    palomeada; al final, botón con cursor y el enlace. Una hoja de color desplazada detrás le da
    profundidad sin llenar el fondo.
  - La lámina de acción es un formulario: tarjetas de opción seleccionables (una marcada), un bloque
    «dónde y cuándo» en chips y el botón. Se lee como una app, no como un cartel.
- **B3 página web**: para cuando el contenido vive en un sitio o se va a consultar ahí.
  - Titular serif arriba y, abajo, una ventana de navegador con la dirección real; dentro, una foto de
    cabecera con chips, la ficha, la lista con iconos y el botón con cursor.
  - La lámina de acción repite la ventana con las opciones grandes y el botón, para que el post se
    sienta como un recorrido por la página.
- **Común a las cuatro**: el texto largo siempre dentro de una tarjeta, hoja o ventana, nunca suelto
  sobre el fondo (el titular sí puede ir suelto); iconos ilustrados propios en vez de iconos de línea;
  chips para etiquetas cortas y estados; marcatexto solo en una frase por lámina; una sola acción
  clara (botón con cursor) en la lámina de acción; la portada y el cierre de carpeta (expediente) son
  la apertura y el cierre que le gustan, con sello y Clawd en el cierre.
- **Cómo decidir**: elige el acomodo por el contenido de cada lámina (regla de SKILL.md). Si hay cifras,
  piensa en A3; si hay opciones que se presentan y luego se explican, en B1; si se marca o se elige
  algo, en B2; si hay un sitio detrás, en B3. Puedes mezclar piezas entre ellas dentro de un mismo
  carrusel, cuidando que el arte no se pelee.

## `pasos` con estilo

Los estilos de lista de los reels en una sola lámina 4:5. `pasos` lleva cadenas o
{`titulo` (con `**clave**`), `texto`, `muestra`}; `titulo` y `texto` de la lámina van arriba
(serif + bajada sans). Con bloque LiFE el logo sube arriba. Viven en `scripts/laminas_listas.py`.
Ejemplos: `pruebas/listas-laminas/encargos/` y `pruebas/listas-demo/encargos/`.

**Referencias** (elección de Ramses, 23 dic 2026; no es formato fijo, decide por contenido, ver SKILL.md): para una lista o unos pasos, parte de `demo_anotado` o
`demo_pila`. `demo_anotado` cuando los pasos caben como partes de un solo pedido a Claude (cómo
pedir algo bien); `demo_pila` cuando cada paso necesita su propio ejemplo y conviene ver qué sigue.
`demo_antes_despues` es para explicar una transformación (de apuntes revueltos a guía, de pregunta
vaga a pregunta medible), no para una lista de conceptos. Los demás estilos de esta tabla no le
convencieron: déjalos para cuando se pidan.

| `estilo` | Qué se ve | Campos extra |
|---|---|---|
| `demo` | Cabecera (nombre, contador mono «02 / 04» y filete que se llena), el paso en foco en grande con su palabra subrayada a mano, la tarjeta de su `muestra` con dos hojas atenuadas detrás (se escribe sola; si es `prompt`, el cursor hace clic en enviar) y abajo la tira de todos los pasos con el actual levantado | `foco` (índice; por defecto el último), `muestra` {`tipo`: `prompt` o etiqueta + texto; o `terminal`, `editor`, `app`, `navegador` (la UI en grande)} |
| `nodos` | Tarjetas-nodo en zigzag unidas por flechas a mano: las hechas atenuadas con palomita, la actual blanca, levantada y subrayada, las que faltan punteadas | `foco` (por defecto el último) |
| `diagonal` | Tarjetas apiladas en diagonal como documentos, con pestaña (chip mono, «Paso 1 de 4», tres puntos); la de arriba con chip naranja. Si caben, todas muestran su texto; si no, las de atrás solo su pestaña | `rotulo_paso` («Paso {k} de {n}») |
| `tareas` | Ventana atenuada de base y panel de tareas tipo app: casillas hechas, la actual con fondo tenue y cursor, las demás abiertas | `panel` (nombre del panel), `contador` (por defecto «2/4 hechas»), `foco` (cuántas van hechas) |
| `tarjetas` | Rejilla de tarjetas (2×2, 1×3, 2×3) con chip mono, flecha ↗, la `muestra` en chico (terminal, editor, app, navegador o prompt), título serif y línea sans; la `foco` blanca, levantada y subrayada. Para listas que no son secuencia | `foco`, `muestra` |
| `demo_ventana` | El paso actual como chat de claude.ai: titular del paso arriba; la ventana trae los pasos como pestañas (la actual abierta con su número, las hechas con palomita), la ruta «Título › Paso 2 de 4», el prompt que se escribe, la respuesta de Claude con su `frase` en marcatexto, el documento que entrega y la caja para responder que se sale por abajo | `foco` (por defecto 0), `inicial` |
| `demo_foto` | Foto real a sangre arriba (48 % del alto) con los pasos como etiquetas encima; sobre su canto el prompt que se escribe y el cursor hace clic, la respuesta corrida; abajo «Título · Paso 3 de 4», el titular del paso y el pie «Sigue: siguiente paso →» | `foto` (en la lámina o en cada paso), `foco_foto` (`xMidYMid`…), `alto_foto`, `sigue` (false quita el pie) |
| `demo_antes_despues` | El paso como transformación: «Antes» en hoja girada y atenuada (`antes`), «Le pides» (`prompt`) abajo a la izquierda y «Después» en tarjeta blanca que se sale por la derecha con la respuesta de Claude y el resultado; flechas a mano; abajo la línea de avance con todos los pasos | `foco`, `etiqueta_antes`, `etiqueta_prompt`, `etiqueta_despues`, `rotulo_entrega` |
| `demo_anotado` | Todos los pasos en un solo prompt: cada paso es una parte (`parte`) con marcatexto pastel y una llave a mano con su número y su titular; debajo la respuesta de Claude corrida y la ficha «Tip:». Titular de la lámina arriba | `respuesta`, `frase` (de la respuesta), `tip`, `foco` (opcional: atenúa las demás partes) |
| `demo_pila` | El paso actual en una tarjeta grande (chip, titular subrayado, conversación y documento) y detrás, asomando por arriba, los pasos que siguen con su número, titular y «Sigue»; los hechos en una fila «Listo:» con palomitas | `foco` (por defecto 0), `rotulo_paso` |

**Familia `demo_*` (dic 2026).** Ramses vio la comparativa de estilos y solo le vio potencial a `demo`
(cada paso muestra la acción real), pero la tarjeta se veía sola. Estos cinco demuestran cada paso
con algo concreto. Cada paso puede traer `nombre` (corto, para pestañas, etiquetas y la línea de
avance; si no, la palabra en negrita del titular) y una `muestra` con lo que el estudiante le pide a
Claude y lo que sale:

```json
{"titulo": "Haz una **pregunta** que se pueda medir", "texto": "...", "nombre": "Pregunta",
 "muestra": {"prompt": "...", "respuesta": "...", "frase": "palabras exactas de la respuesta",
             "antes": "lo que harías sin pensarlo", "despues": {"titulo": "...", "texto": "..."},
             "parte": "el trozo del prompt único (demo_anotado)"}}
```

Cada diseño usa lo suyo y omite lo que falte: `ventana` y `pila` usan prompt, respuesta, frase y
`despues` (como documento); `foto`, prompt, respuesta y frase; `antes_despues`, todo menos `parte`;
`anotado`, solo `parte`. Las respuestas inventadas deben sonar a Claude (concretas, cortas, con una
pregunta de vuelta cuando toca). Nada de «1. 2. 3.» ni numerales grandes. Ejemplos (dos encargos por
diseño): `pruebas/listas-demo/encargos/`.

## Clawd (opcional)

`"clawd": {"pose": "...", "posicion": "...", "ancho": 216}` en `portada`,
`convocatoria`, `evento`, `cierre`, `texto` o `collage`.

- `pose`: `base`, `audifonos` (fijas), `bandera`, `caminando`, `saltando`, `confeti`
  (animadas: en la lámina fija sale su `estatico.png`; en el video, su bucle de cuadros).
  Poses de comunidad (animadas): `durmiendo` (vacaciones, descanso, «nos vemos en
  enero»), `saludando` (bienvenidas, hola/adiós), `programando` (Clawd en su laptop:
  proyectos, finales, hackathon), `pensando` (con foco: glosario, skills, «¿sabías
  que…?» en portada o cierre), `cafe` (desvelos, semana de finales, coworking) y
  `navidad` (gorro de Santa, saluda: diciembre). De dónde sale cada una y su licencia:
  `assets/clawd/FUENTES.md`.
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
| `pasos` `demo_*` | `ventana`: la ventana sube, las pestañas aparecen en orden, el prompt se escribe en su burbuja, la respuesta de Claude sale por palabras y se marca su frase, el documento sube; `foto`: la foto aparece, las etiquetas caen, el prompt se escribe y el cursor hace clic en enviar, la respuesta y el pie «Sigue» con su flecha; `antes_despues`: la línea de avance se barre, la hoja de antes sube, la flecha se dibuja, el prompt se escribe, la tarjeta de después sube con la respuesta y el resultado; `anotado`: cada parte se escribe con su marcatexto, su llave y su etiqueta, luego la respuesta y el tip; `pila`: las tarjetas de atrás caen una por una, la del paso sube, el titular se subraya y la conversación se escribe |
| `pasos` con `estilo` | `demo`: la cabecera y la tira, el titular por palabras, la tarjeta sube y su muestra se escribe; `nodos`: cada nodo entra de su lado y la flecha se dibuja antes; `diagonal`: cada hoja entra desde la derecha girada y se asienta; `tareas`: la ventana y el panel suben, filas en orden, el cursor llega a la casilla; `tarjetas`: entran escalonadas y se subraya la de foco |
| `pasos` | La tarjeta de enlace entra desde la derecha; el cursor llega, hace clic y la tarjeta se levanta; la lista aparece paso por paso |
| `nivel` | La carpeta entra deslizándose; los puntos de nivel se rellenan uno por uno; nombre, texto y lista |
| `tabla` | Filas en orden con su filete dibujándose de izquierda a derecha; líneas de columna de arriba abajo; el resalte barre al final |
| `resultado` | Cada tarjeta sube y sus puntos se rellenan uno por uno, rápido (todos en ~1 s) |
| `codigo` | Ver «Lámina `codigo`» |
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
