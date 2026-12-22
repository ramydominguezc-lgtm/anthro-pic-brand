# Ronda 8 · más serios, navidad tarjeta y publicables nuevos

Contenido nuevo: 11 encargos, 37 láminas (3 carruseles serios con figuras de datos, 1 navideño, 2 publicables con datos verificados que no se habían usado, 5 sueltas). Todas animadas con `--animar` y con el bloque LiFE.
Comando: `python3 scripts/ronda_laminas.py pruebas/ronda-8/encargos /tmp/r8 --life <life.png> --animar`

| Encargo | Qué es | Láminas |
|---|---|---|
| 110-correlacion-campus | Serio: correlación no es causalidad con café y calificaciones (puntos con tendencia, diagrama con la variable escondida, barras a igual estudio, entradilla, cierre). Datos de ejemplo | 6 |
| 111-experimento-clase | Serio: planear un experimento pequeño (práctica de pregunta medible, diagrama apilado, puntos con diagonal de referencia, índice, cierre). Datos de ejemplo | 6 |
| 112-modelo-razona | Serio: qué significa que un modelo «razone», sin exagerar (texto, diagrama regiones, entradilla en dos grupos «sí / conviene no decir») | 5 |
| 113-navidad-desconectar | Navidad, variante tarjeta (la menos usada en la ronda 7 por número de láminas): desconectarte y volver con ganas; regreso «[fecha por confirmar]» | 5 |
| 114-que-es-claude | Publicable (datos 1.1, 1.3, 1.5, 1.7): qué es Claude y dónde lo abres | 5 |
| 115-skills-claude-code | Publicable (datos 5.6, 5.7): dónde viven las Skills en Claude Code, cómo llamarlas, estándar abierto | 5 |
| 116 a 120 | Collage `pila` con video atrás, convocatoria con video, evento con Clawd caminando en la repisa, gráfica suelta de líneas con bandas, texto | 5 |

## Primer pase

**36 de 37.** 115-2 (tabla de 2 filas) falló por `densidad_tinta` y `aire_max`.

Lo que se veía mal aunque pasara:
- Tablas de pocas filas (115-2 y, más leve, 114-3): letra de 31 px en filas de 230 px casi vacías y un cuarto de lámina sin nada abajo.
- Diagramas de 4 nodos (110-3, 112-3): nodos a 32 px en una tarjeta con un tercio vacío; el nombre de la región se achicaba hasta 18 px y la bajada iba a 21, ilegibles en el teléfono.
- Collage `pila` (116): las tarjetas de atrás eran una rebaba de 40 px, la de enfrente medía 0.72 de su ancho y quedaba un cuarto de lámina vacío abajo; además el video iba enfrente y su póster era un prompt a medio escribir.
- Evento 118: con `foco` al centro, la foto mostraba el canto de la laptop y el fondo, no el café.

## Qué se corrigió en la skill

- `laminas.py`, `tabla`: con 2 a 4 filas de datos el encabezado baja a 110 px, la letra sube un escalón (×1.3 con 3 filas o menos, ×1.12 con 4; nunca más de dos renglones por celda) y las filas reparten el alto hasta 320 px. Las tablas de 5 filas o más quedan igual.
- `laminas_serios.py`, `diagrama`: el texto de los nodos prueba de 40 a 28 px (antes 32 a 28) y el hueco entre filas sube hasta 200 px; el nombre de la región no baja de 22 px y se parte en dos renglones si no cabe; la bajada va a 22.
- `laminas.py`, `collage` `pila`: la tarjeta de enfrente crece hasta 0.84 de su ancho para llenar el hueco y las de atrás se abren en abanico (5 a 6°, ~90 px de lado) para que se vean.
- Docs: `references/encargos.md` (tabla, diagrama y pila; en la pila, la última de `medios` va enfrente).

En los briefs: el collage 116 pasó el video atrás (corre asomado) y las notas adelante; el evento 118 usa `foco` `xMidYMax`.

## Después de corregir

**37 de 37.** Todas con 9 de 9 o 8 de 9.

Rondas anteriores con los cambios (estáticas, `--life`): ronda 7 41/41 y publicables 56/56. Las tablas de los publicables 02, 05 y 07 cambiaron a propósito; se volvieron a componer animadas (21/21) en la carpeta de publicables.

Queda flojo a ojo: 115-3 (`paso` con un prompt de una sola línea) deja mucho aire entre la tarjeta y el titular; la flecha lo llena, pero se siente vacía. Candidato para la ronda 9: que la tarjeta de prompt corto baje o crezca.

## Tabla después de corregir

| Lámina | Tipo | Familia | Métricas | Falla en | Vicios | Pasa |
|---|---|---|---|---|---|---|
| 110-correlacion-campus-1.png | titulo_partido | figura | 9/9 | - | 0 | sí |
| 110-correlacion-campus-2.png | grafica | figura | 9/9 | - | 0 | sí |
| 110-correlacion-campus-3.png | diagrama | figura | 9/9 | - | 0 | sí |
| 110-correlacion-campus-4.png | grafica | figura | 8/9 | naranja_area | 0 | sí |
| 110-correlacion-campus-5.png | hallazgos | figura | 9/9 | - | 0 | sí |
| 110-correlacion-campus-6.png | cierre | plano | 8/9 | aire_max | 0 | sí |
| 111-experimento-clase-1.png | titulo_partido | figura | 9/9 | - | 0 | sí |
| 111-experimento-clase-2.png | practica | plano | 9/9 | - | 0 | sí |
| 111-experimento-clase-3.png | diagrama | figura | 8/9 | sangra | 0 | sí |
| 111-experimento-clase-4.png | grafica | figura | 9/9 | - | 0 | sí |
| 111-experimento-clase-5.png | hallazgos | figura | 9/9 | - | 0 | sí |
| 111-experimento-clase-6.png | cierre | plano | 8/9 | aire_max | 0 | sí |
| 112-modelo-razona-1.png | titulo_partido | figura | 9/9 | - | 0 | sí |
| 112-modelo-razona-2.png | texto | plano | 8/9 | aire_max | 0 | sí |
| 112-modelo-razona-3.png | diagrama | figura | 9/9 | - | 0 | sí |
| 112-modelo-razona-4.png | hallazgos | figura | 9/9 | - | 0 | sí |
| 112-modelo-razona-5.png | cierre | plano | 8/9 | aire_max | 0 | sí |
| 113-navidad-desconectar-1.png | postal | navidad | 9/9 | - | 0 | sí |
| 113-navidad-desconectar-2.png | hallazgos | navidad | 9/9 | - | 0 | sí |
| 113-navidad-desconectar-3.png | texto | navidad | 9/9 | - | 0 | sí |
| 113-navidad-desconectar-4.png | hallazgos | navidad | 9/9 | - | 0 | sí |
| 113-navidad-desconectar-5.png | cierre | navidad | 9/9 | - | 0 | sí |
| 114-que-es-claude-1.png | portada | plano | 9/9 | - | 0 | sí |
| 114-que-es-claude-2.png | texto | plano | 8/9 | aire_max | 0 | sí |
| 114-que-es-claude-3.png | tabla | plano | 8/9 | densidad_tinta | 0 | sí |
| 114-que-es-claude-4.png | texto | plano | 8/9 | aire_max | 0 | sí |
| 114-que-es-claude-5.png | cierre | plano | 8/9 | aire_max | 0 | sí |
| 115-skills-claude-code-1.png | portada | plano | 9/9 | - | 0 | sí |
| 115-skills-claude-code-2.png | tabla | plano | 8/9 | densidad_tinta | 0 | sí |
| 115-skills-claude-code-3.png | paso | plano | 8/9 | aire_max | 0 | sí |
| 115-skills-claude-code-4.png | texto | plano | 8/9 | aire_max | 0 | sí |
| 115-skills-claude-code-5.png | cierre | plano | 8/9 | aire_max | 0 | sí |
| 116-collage-pizarron.png | collage | plano | 9/9 | - | 0 | sí |
| 117-convocatoria-revisores.png | convocatoria | plano | 9/9 | - | 0 | sí |
| 118-evento-cafe-metodos.png | evento | plano | 9/9 | - | 0 | sí |
| 119-grafica-salas.png | grafica | figura | 9/9 | - | 0 | sí |
| 120-texto-anecdota.png | texto | plano | 8/9 | aire_max | 0 | sí |

37 de 37 láminas pasan.
