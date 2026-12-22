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

## Tipos

| Tipo | Para qué | Campos |
|---|---|---|
| `portada` | Primera lámina de un carrusel | `titulo` (≤10 palabras, con `**clave**`), `bajada`, `serie` (píldora "Nombre · Ep. 2"), y una demostración: `prompt` (+ `pasos` o `respuesta`), `notificaciones` [[título, texto]×2–3] o `carpetas` [[nombre, color]×3–4]. `flecha` (true), `logo` (true) |
| `paso` | Una idea por lámina; el titular alterna arriba y abajo | `titulo` (≤14), `texto`, y un objeto: `ui` {encabezado, sub, filas [[nombre, desc]]} (se sale por abajo; `flecha` señala la primera fila), `prompt` (+ `respuesta`), `notificaciones`, o `foto` (media lámina) con `pildora`, `notificacion` [título, texto], `hora`. `texto_arriba` fuerza el lado |
| `pasos` | "Empieza en 3 pasos" | `titulo`, `enlace`, `pasos` [3] |
| `nivel` | Una opción dentro de una carpeta con puntos de nivel | `pestana`, `color` (marfil, salvia, lavanda, arcilla, azul, greige), `para`, `nivel` (1–4), `nombre`, `texto`, `lista` [3], `etiqueta_lista` |
| `tabla` | Resumen o comparación | `titulo`, `filas` (la primera es encabezado), `anchos`, `resaltar_columna` o `resaltar_fila` (índice; se tiñe de salvia), `carpeta` (nombre de la pestaña, opcional), `fuente` |
| `resultado` | Datos como resultado tangible | `titulo` (dice la conclusión), `texto`, `opciones` [{nombre, valor, de, propia, nota}], `fuente` |
| `practica` | Buena práctica: así no y mejor así | `titulo`, `mal`, `bien` (prompt), `por_que`, `rotulo` (lo que dice arriba de la tarjeta de prompt; por defecto "Prompt") |
| `convocatoria` | Llamado abierto | `estado` ("Abierta · cierra el 30 de enero"), `pregunta` (elegibilidad), `titulo`, `texto`, `datos` [[icono, texto]], `foto`, `pie` |
| `evento` | Taller, charla, hackathon | `titulo`, `subtitulo`, `datos` [[icono, texto]], `agenda` [[lugar o tema, cuándo]], `foto`, `foco` (`xMidYMax` por defecto: muestra la parte de abajo de la foto, donde suele estar la gente; `xMidYMid` o `xMidYMin` si lo importante está arriba) |
| `texto` | Solo información, sin imagen | `texto` (1–3 frases), `marcar` (2–4 palabras exactas del texto), `pie`, `logo` |
| `cierre` | Última lámina | `frase` (≤10), `enlace`, `aviso` (obligatorio: "Grupo estudiantil independiente. No es una organización oficial de Anthropic ni del Tec de Monterrey.") |

## Reglas de contenido

- La cifra que importa va en el texto del post; en la imagen, el dato como resultado ("31 de 40") y el titular dice la conclusión.
- Datos inventados: dilo en `fuente` ("Datos de ejemplo").
- Nada de emoji, guion largo, mayúsculas sostenidas, más de un "!", ni frases de plantilla (ver `vicios.md`).
- Personas: nunca una cita inventada a nombre de alguien real.
- Un carrusel tiene 3 a 6 láminas: portada, el desarrollo (una idea por lámina) y un cierre o "pasos".
