# Ronda 7 · posts serios, navidad y publicables

Contenido nuevo: 12 encargos, 41 láminas (3 carruseles serios con figuras de datos, 2 navideños, 2 publicables con datos verificados, 5 sueltas). Todas animadas con `--animar` y con el bloque LiFE.
Comando: `python3 scripts/ronda_laminas.py pruebas/ronda-7/encargos /tmp/r7 --life <life.png> --animar`

| Encargo | Qué es | Láminas |
|---|---|---|
| 90-medir-sesion-estudio | Serio: cómo medir una sesión de estudio (titulo_partido, diagrama regiones, gráfica de líneas, puntos, hallazgos índice, cierre). Datos de ejemplo | 6 |
| 91-leer-grafica-paper | Serio: cómo leer una gráfica de un paper (eje recortado, barras de error, la n, cuatro preguntas) | 6 |
| 92-revisar-metodologia | Serio: qué preguntarle a Claude para revisar tu metodología (índice de 5, práctica, diagrama apilado) | 5 |
| 93-navidad-gracias | Navidad, variante tarjeta: gracias, lo que nos llevamos | 4 |
| 94-navidad-terminal-enero | Navidad, variante terminal: Santa Clawd, ideas para enero, regalo braille | 4 |
| 95-constitucion-claude | Publicable (datos 10.1 y 10.2): la constitución de Claude, cuatro valores en orden | 5 |
| 96-aprender-con-preguntas | Publicable (datos 7.1, 7.2, 7.3, 7.5): que Claude te pregunte en vez de resolver | 6 |
| 97 a 101 | Convocatoria con video, evento con Clawd (bandera junto a la fecha), collage mosaico con dos videos, gráfica suelta de barras, texto | 5 |

## Primer pase

**34 de 41.** El encargo 91 no se compuso (6 láminas): `hallazgos` `entradilla` no aceptaba 4 párrafos sin grupos, y el error tumbaba la ronda entera. 94-2 (índice de 3 ideas) falló por `densidad_tinta` y `aire_max`.

Lo que se veía mal aunque pasara:
- Texto de las gráficas a 20 px (~7 pt en el teléfono): números de eje, categorías, rótulos.
- Eje x de líneas con etiquetas irregulares (Día 1, 3, 5, 7, 9 y 10 pegadas).
- En `barras_h` con una barra resaltada, «Otras» quedaba más oscura que las barras de datos.
- `barras_v` con 2 categorías: dos bloques naranjas de 300 px.
- `hallazgos` índice con 3 o 4 ítems: letra chica y media lámina vacía (90-5, 94-2, 95-3).
- Portadas `titulo_partido` y `paper` con palabra sola en un renglón («estudio:», «Claude»).
- Diagramas chicos en media tarjeta vacía.
- `cifra_contexto` con `antes`: un tercio vacío abajo.
- Postal tarjeta: regalo de 170 px y titular chico en una tarjeta casi vacía.
- Santa Clawd con `saltando`: el gorro quedaba sobre los brazos levantados, no en la cabeza.
- `pasos` seguía numerando «1. 2. 3.» (lo que Ramses pidió cambiar).
- Collage 99: `sala.mp4` junto a la foto de la que sale, la misma toma dos veces.

## Qué se corrigió en la skill

- `ronda_laminas.py`: un encargo roto ya no tumba la ronda; sale como fila «NO SE COMPUSO» y cuenta como fallo.
- Gráficas (`laminas_serios.py`): texto a 24 px y títulos de eje a 25 (constantes `FX_*`); etiquetas del eje x con paso regular contado desde la última; «otros» tenue cuando hay barra resaltada; barra vertical de 150 px como máximo.
- `hallazgos`: `entradilla` acepta 4 párrafos sin grupos y sube hasta 46 px; `indice` crece hasta 44/36 px con pocos ítems.
- `titulo_partido` y `paper`: titular sin palabra sola (prueba un punto menos y empareja renglones). Arreglado de paso un fallo de redondeo en el recorte del collage que tiraba «box offset can't be negative».
- `diagrama`: el texto de los nodos crece de 26 a 32 px si hay lugar; bajadas de región a 21 px.
- `cifra_contexto`: cifras y frase un escalón más grandes.
- `postal` tarjeta: regalo hasta 300 px con trazo fino, titular 60 a 92 px.
- Santa Clawd: la cabeza se busca como la primera fila ancha del dibujo, no la primera con coral.
- `pasos` (`laminas.py`): lista como índice 01 02 03 en mono con filete, 44 px si cabe.
- `revisar.py`: vicio nuevo «collage con la misma toma dos veces».
- Docs: `references/encargos.md`.

En los briefs solo se cambió el video del collage 99 (lo marcó el vicio nuevo) y se quitó un comentario propio del publicable 95 para que quede solo el dato verificado.

## Después de corregir

**41 de 41.** Quedan 11 con 8 de 9 métricas: cierres y láminas de `texto` por `aire_max` (como en las rondas 5 y 6), el diagrama apilado por `sangra` y 91-3 por `naranja_area` (dos barras de la serie resaltada).

Rondas anteriores con los cambios: ronda 5 31/31, ronda 6 31/31 y publicables 56/56 (`--life`). No salen idénticas byte a byte porque se cambiaron a propósito `pasos`, las gráficas y los índices.

## Tabla después de corregir

| Lámina | Tipo | Familia | Métricas | Falla en | Vicios | Pasa |
|---|---|---|---|---|---|---|
| 100-grafica-dudas-materia.png | grafica | figura | 9/9 | - | 0 | sí |
| 101-texto-una-figura.png | texto | plano | 9/9 | - | 0 | sí |
| 90-medir-sesion-estudio-1.png | titulo_partido | figura | 9/9 | - | 0 | sí |
| 90-medir-sesion-estudio-2.png | diagrama | figura | 9/9 | - | 0 | sí |
| 90-medir-sesion-estudio-3.png | grafica | figura | 9/9 | - | 0 | sí |
| 90-medir-sesion-estudio-4.png | grafica | figura | 9/9 | - | 0 | sí |
| 90-medir-sesion-estudio-5.png | hallazgos | figura | 9/9 | - | 0 | sí |
| 90-medir-sesion-estudio-6.png | cierre | plano | 8/9 | aire_max | 0 | sí |
| 91-leer-grafica-paper-1.png | titulo_partido | figura | 9/9 | - | 0 | sí |
| 91-leer-grafica-paper-2.png | grafica | figura | 9/9 | - | 0 | sí |
| 91-leer-grafica-paper-3.png | grafica | figura | 8/9 | naranja_area | 0 | sí |
| 91-leer-grafica-paper-4.png | cifra_contexto | figura | 9/9 | - | 0 | sí |
| 91-leer-grafica-paper-5.png | hallazgos | figura | 9/9 | - | 0 | sí |
| 91-leer-grafica-paper-6.png | cierre | plano | 8/9 | aire_max | 0 | sí |
| 92-revisar-metodologia-1.png | titulo_partido | figura | 9/9 | - | 0 | sí |
| 92-revisar-metodologia-2.png | hallazgos | figura | 9/9 | - | 0 | sí |
| 92-revisar-metodologia-3.png | practica | plano | 9/9 | - | 0 | sí |
| 92-revisar-metodologia-4.png | diagrama | figura | 8/9 | sangra | 0 | sí |
| 92-revisar-metodologia-5.png | cierre | plano | 8/9 | aire_max | 0 | sí |
| 93-navidad-gracias-1.png | postal | navidad | 9/9 | - | 0 | sí |
| 93-navidad-gracias-2.png | hallazgos | navidad | 9/9 | - | 0 | sí |
| 93-navidad-gracias-3.png | texto | navidad | 9/9 | - | 0 | sí |
| 93-navidad-gracias-4.png | cierre | navidad | 9/9 | - | 0 | sí |
| 94-navidad-terminal-enero-1.png | postal | navidad | 9/9 | - | 0 | sí |
| 94-navidad-terminal-enero-2.png | hallazgos | navidad | 9/9 | - | 0 | sí |
| 94-navidad-terminal-enero-3.png | postal | navidad | 9/9 | - | 0 | sí |
| 94-navidad-terminal-enero-4.png | cierre | navidad | 8/9 | aire_max | 0 | sí |
| 95-constitucion-claude-1.png | paper | figura | 9/9 | - | 0 | sí |
| 95-constitucion-claude-2.png | texto | plano | 8/9 | aire_max | 0 | sí |
| 95-constitucion-claude-3.png | hallazgos | figura | 9/9 | - | 0 | sí |
| 95-constitucion-claude-4.png | texto | plano | 8/9 | aire_max | 0 | sí |
| 95-constitucion-claude-5.png | cierre | plano | 8/9 | aire_max | 0 | sí |
| 96-aprender-con-preguntas-1.png | portada | plano | 9/9 | - | 0 | sí |
| 96-aprender-con-preguntas-2.png | texto | plano | 8/9 | aire_max | 0 | sí |
| 96-aprender-con-preguntas-3.png | paso | plano | 9/9 | - | 0 | sí |
| 96-aprender-con-preguntas-4.png | pasos | plano | 9/9 | - | 0 | sí |
| 96-aprender-con-preguntas-5.png | texto | plano | 8/9 | aire_max | 0 | sí |
| 96-aprender-con-preguntas-6.png | cierre | plano | 9/9 | - | 0 | sí |
| 97-convocatoria-mentores.png | convocatoria | plano | 9/9 | - | 0 | sí |
| 98-evento-taller-papers.png | evento | plano | 9/9 | - | 0 | sí |
| 99-collage-semestre.png | collage | plano | 9/9 | - | 0 | sí |

41 de 41 láminas pasan.
