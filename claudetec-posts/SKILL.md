---
name: claudetec-posts
description: Láminas y carruseles de Instagram para ClaudeTec con el lenguaje visual de las publicaciones de @claudeai (guías paso a paso, convocatorias, eventos, buenas prácticas, para qué sirve algo, datos, cierres). Úsala para cualquier post, carrusel o story de ClaudeTec. Escribe un encargo JSON, el script compone las láminas y las revisa contra rangos medidos en Claude. Para reels o videos usa claudetec-reels.
---

# ClaudeTec · láminas y carruseles

Esta skill no diseña cada pieza desde cero. **Escribe el contenido, elige el tipo
de lámina y la foto, y deja que el script ponga tamaños, colores y acomodo.** Las
piezas robóticas salían de improvisar eso en cada encargo; aquí está fijo y medido
contra las publicaciones de Claude.

## Flujo

1. **Decide qué es:** guía o "para qué sirve" (carrusel de pasos), convocatoria,
   evento, buena práctica, dato, o solo información. Los carruseles aprobados tienen 7 u 8
   láminas y los serios 10 u 11: portada, una idea por lámina que sigue de la anterior, un
   llamado a la acción y el cierre. Antes de escribir, lee
   `references/carruseles-aprobados.md` de la skill anthro-pic-brand: qué pide Ramses, qué rechaza y qué pasó.
2. **Escribe el encargo** en JSON con `references/encargos.md` (formato y los
   tipos de lámina). Lee antes `references/vicios.md`: es corto y es donde se cae
   la mayoría.
3. **Compón:** `python3 scripts/laminas.py encargo.json salida/` (saca un PNG y un
   SVG editable por lámina).
4. **Revisa:** `python3 scripts/ronda_laminas.py carpeta_de_encargos/ salida/`
   compone y revisa todo, lámina por lámina, y arma una hoja de contactos. Pasa
   con 8 de 9 métricas dentro del rango de Claude y cero vicios. Un encargo que no se
   puede componer sale en la tabla como «NO SE COMPUSO» con el motivo; la ronda sigue.
5. **Mírala tú.** Abre la hoja. Las métricas no ven todo: texto encimado, una foto
   mal recortada (usa `foco`), una lámina que se siente vacía. Prueba del logo:
   tápalo; ¿se sigue viendo de la familia de Claude?

Requisitos: `pip install resvg-py pillow numpy`. No necesita navegador.

**Animación (opcional).** Con `"animar": true` (en el encargo o en una lámina) o
`--animar`, la lámina sale además como MP4 en bucle de 4 a 7 s, con cursor que hace
clic, trazos y flechas que se dibujan, tarjetas y carpetas que se apilan y prompts que
se escriben (ffmpeg; `--vista` para revisar rápido). Anima la portada, los `pasos`, una
lámina de datos o una guía; deja fijas casi todas las interiores. Instagram acepta
mezclar imágenes y videos en un carrusel. Detalle por tipo en `references/encargos.md`.

**Video y Clawd (opcionales).** Cualquier foto puede ser un video (.mp4, .mov,
.webm): en la lámina fija sale su cuadro de `inicio_video + 1` s y en la animada corre
en su lugar. `collage` junta 2 a 4 fotos o videos (`mosaico`, `tira` o `pila`). Clawd
(`"clawd": {"pose", "posicion"}`) va solo en eventos, convocatorias, celebraciones,
bienvenidas y cierres; el motor busca dónde no pise texto ni logos. Ver
`references/encargos.md` y `assets/clawd/LEEME.md`; clips de relleno en
`assets/videos-prueba/`.

**Animaciones de pixel art (opcionales).** El tipo `escena` pone una animación por cuadros de
clawd-animaciones (laboratorio con microscopio, cohete, sobre, reloj, lupa, foco, check) grande en
una ventana, tarjeta o pantalla, con titular, prompt, respuesta, notas y tip; el campo `animacion`
la pone suelta en cualquier lámina, y `foto` también acepta una. Siempre a escala entera, nítida.
Ver «Animaciones de pixel art» en `references/encargos.md`; las animaciones, en `assets/animaciones/`.

## Tipos de lámina

`portada`, `paso`, `pasos`, `nivel`, `tabla`, `resultado`, `practica`, `codigo`,
`convocatoria`, `evento`, `texto`, `collage`, `cierre`, `vacante`, `escena`. Qué lleva cada uno y cómo se ve está
en `references/encargos.md`; un ejemplo de cada uno en `ejemplos/carruseles/`.

**Prompt o código (`codigo`)**: diez diseños con `diseno` (`conversacion`, `editor`, `terminal`,
`contraste`, `foco`, `diagonal`, `anotado`, `foto`, `antes_despues`, `plantilla`). Úsalos en vez de
un `paso` con una sola tarjeta de prompt: una lámina de una tarjeta y una flecha se ve vacía.
**Convocatorias de puestos (`vacante`)**: diseños `foto`, `chat`, `antes_despues`, `anotado`,
`expediente`, `collage`, `sangre`, `revista`, `web` y `ficha`, con `parte` `portada`, `puesto`,
`postula` y `cierre`; se mezclan por lámina. Úsalos en vez de `convocatoria` + `pasos` cuando hay
varios puestos que explicar. Le gustan el editorial (`foto`, `collage`, `sangre`, `revista`) y la
portada y el cierre del `expediente` con otros diseños dentro; `chat`, `antes_despues` y `anotado`
solo como acento (ver `pruebas/convocatoria-v4/encargos/`).
**Diseños elegidos por Ramses = referencia, no formato fijo.** Sus palabras (23 dic 2026): "lo que
quiero es que tengas autonomía de diseño y que puedas tener tu propio juicio de qué diseño usar de
acuerdo a la información de cada lámina". Antes de componer, mira las referencias que eligió y decide,
lámina por lámina, qué recurso cuenta mejor ese contenido; puedes usar un diseño tal cual, mezclarlo o
crear uno nuevo cercano a ellos. Referencias: listas `demo_anotado` y `demo_pila` (y `demo_antes_despues`
para explicar una transformación, no para listas de conceptos); en `codigo`, `editor`, `foco`,
`diagonal`, `anotado`, `foto`, `antes_despues` y `terminal` (ventana actual de Claude Code); en
convocatorias, el editorial (`foto`) y la portada y el cierre del `expediente`. Lo que no le gustó
(`demo`, `nodos`, `diagonal` y `tareas` como listas, `conversacion`, `contraste`, `plantilla`, y `chat`,
`antes_despues` y `anotado` como convocatoria completa) solo como acento o si se pide. El color cambia según la
temática de cada post y es lo menos importante de una referencia: va en acentos y recursos visuales
(iconos ilustrados, etiquetas, marcatexto, sellos), no en fondos completos. Para acomodar información
por bloques, inspírate en las convocatorias A3, B1, B2 y B3 (ver «Cómo inspirarse en A3, B1, B2 y B3»
en `references/encargos.md`): sirven por el acomodo y los recursos gráficos, no por su color. Iconos ilustrados propios, nunca genéricos de línea, en piezas de comunidad. Si la lámina es de una función de la app, usa una captura real (`captura`), no un
panel con interruptores inventado.

**Posts serios** (ciencia, datos, investigación, como el Science Blog y el Índice Económico de
Anthropic): `grafica` (líneas, barras, puntos, con marco greige, tarjeta marfil y pie
«FIGURA 1» + hallazgo), `hallazgos` (índice 01 02 en mono, entradilla o ranking; nunca
«1. 2. 3.», tampoco en `pasos`, que ya sale como índice), `paper`, `cifra_contexto`, `diagrama` (regiones o apilado) y `titulo_partido`
(portada sans + serif con un collage de archivo y un solo punto resaltado). Un color de dato
por lámina: naranja de datos para lo protagonista, azul para comparar, grises para lo demás.
**Temporada:** `"tema": "navidad"` con `"variante": "tarjeta"` o `"terminal"` y el tipo
`postal` (regalo a mano, regalo braille o Clawd con gorro). Campos en `references/encargos.md`;
ejemplos en `pruebas/serios/encargos/`.

El motor viejo (`scripts/componer.py`, seis plantillas oscuras con foto a sangre)
sigue para stories 9:16 y piezas de una foto grande: ver `ejemplos/*.json`.

## Lo que no se negocia

- **Un fondo base por carrusel**, plano y según el tema: greige, arcilla, lavanda, salvia,
  marfil, azul o crema. En los serios, las láminas de figura cambian a `#e8e5dc`. Nada de
  degradados decorativos; dentro de una gráfica, solo si codifican un dato (el rango de
  Entrenamiento 9).
- **Naranja casi nunca.** Vive en el logo, en una línea a mano o en un punto. En
  Claude ocupa como mucho 4 % del área; el revisor corta en 5 %.
- **Serif en titulares, con la palabra clave en negrita** ("Usa **Claude Code**
  para..."). Sans en todo lo demás; mono solo en prompts, código y agendas.
  Sentence case.
- **Una idea por lámina.** El titular alterna arriba y abajo; el objeto (tarjeta,
  app, prompt, foto) ocupa el otro lado y se sale por un borde.
- **El titular dice la conclusión** y la cifra la acompaña, también en la imagen cuando es
  parte de la gráfica (así van los serios aprobados). Datos inventados: se dice en `fuente`.
- **El logo de ClaudeTec es siempre el SVG** de `assets/logos/`.
- **Bloque LiFE** en toda publicación pública del grupo: pásalo como
  `"life": "ruta/al/png"` (el archivo no viene en este repo). Va en la primera
  lámina y en el cierre; el logo del grupo sube arriba y queda más grande; el
  bloque va en una esquina de abajo, sin tapar fotos. Validar con el Líder de
  Portafolio antes de publicar. Primera y última lámina es regla de Ramses (24 dic 2026).
- **Cierre con el aviso:** "Grupo estudiantil independiente. No es una
  organización oficial de Anthropic ni del Tec de Monterrey."
- **Nunca una cita inventada a nombre de alguien real.**

## Post que puede volverse reel

Algunos posts 4:5 se vuelven reels 9:16 (pedido de Ramses, 23 dic 2026: "hay que considerar siempre
esos márgenes"). Al diseñar un carrusel que puede pasar a reel:

- Arma cada lámina en bloques sueltos (foto, tarjeta, titular, pie) para poder reacomodarlos en 9:16
  con más tamaño y aire; no la diseñes como una sola imagen.
- Usa fotos originales con alto de sobra, para recortarlas después a 9:16 sin perder lo importante.
- No pegues información a los bordes de arriba y de abajo: en el reel esas zonas las tapa Instagram.
- El paso a reel lo hace `claudetec-reels` (ver su sección «Pantalla completa, sin espacios vacíos»):
  pantalla completa, información entre y = 250 y y = 1540, sin bandas vacías.

## Flechas

Una flecha siempre une dos cajas invisibles: la del texto que explica y la de lo importante. Usa
`conecta` de `scripts/flechas.py`; no pongas coordenadas a ojo ni uses `flecha_curva` para señalar.

- Antes de dibujar, decide qué es lo importante de la lámina y mide su caja con el texto real.
- La flecha nace pegada al borde del cuadro (tip, nota, tarjeta) y termina de frente a lo señalado,
  sin tocarlo y sin pisar otros textos: pásalos en `evita`.
- El lado de salida y de llegada sale de la composición. Si queda mejor en espejo, fíjalo con `desde` y `hacia`.
- Grosor y punta se calculan con el largo. El color debe verse sobre todos los `fondos` que cruza.
- Si lanza `SinCamino`, mueve la nota; no fuerces la flecha.
- Revisa con `CLAUDETEC_CAJAS=1`, que dibuja las cajas. La pieza final nunca las lleva.

## Qué abrir

| Necesitas | Abre |
|---|---|
| Escribir el encargo | `references/encargos.md` |
| Saber qué aprobó y qué rechazó Ramses, con antes y después | `references/carruseles-aprobados.md` de la skill anthro-pic-brand |
| Escribir el texto | `references/vicios.md` |
| Saber de dónde salen las reglas | `references/patrones-claude.md` |
| Cambiar una meta de la revisión | `references/rangos.json` |
| Ejemplos de cada tipo | `ejemplos/carruseles/` (texto y cifras inventados) |
| Fotos libres con créditos | `assets/fotos/libres/FUENTES.md` |
| Cómo salieron las rondas de prueba | `pruebas/LEEME.md` |
| Reels y videos | skill `claudetec-reels` |
