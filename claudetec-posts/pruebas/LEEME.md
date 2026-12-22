# Rondas de prueba

Cada ronda compone y revisa una tanda de piezas. Desde la ronda 4, **cada ronda
usa contenido totalmente nuevo** (temas, eventos, cifras y textos distintos) para
probar que la skill sirve para cualquier encargo y no solo para sus ejemplos.
Cada carpeta trae la hoja de contactos y `resultado.md`; desde la ronda 4 también
los encargos (`encargos/`). Los PNG no se suben para no inflar el repo.

| Ronda | Motor | Piezas | Pasan | Qué se corrigió después |
|---|---|---|---|---|
| 1 | `componer.py` | 7 | 4 | Foto del evento sin tocar el borde, franja vacía en la story, FEMSA marcado como mayúsculas |
| 2 | `componer.py` | 7 | 7 | — |
| 3 | `laminas.py` | 31 (6 carruseles, 5 sueltas) | 25, luego 31 | Láminas con media hoja vacía (texto, cierre, pasos, tablas), contraste mal medido sobre texto fino, límite de palabras para láminas interiores |
| 4 | `laminas.py`, contenido nuevo | 31 (7 carruseles, 3 sueltas) | 27 | Prácticas con la mitad de abajo vacía, notificaciones chicas, el campo `etiqueta` chocaba con un vicio (ahora `rotulo`), falso cliché "lleva tu", fotos recortadas al techo |
| 5 | `laminas.py`, contenido nuevo | 31 (6 carruseles, 5 sueltas) | 31 | A ojo: el trazo naranja cruzaba listas y titulares (ahora solo pasa por portada, media foto y texto) y el bloque LiFE tapaba la foto de la esquina |
| 6 | `laminas.py`, contenido nuevo, video y Clawd | 31 (8 carruseles, 4 sueltas) | 31 | Ver `ronda-6/resultado.md` |
| 7 | `laminas.py` + tipos serios, navidad y publicables | 41 (7 carruseles, 5 sueltas), todas animadas | 34, luego 41 | Texto de gráficas a 24 px, índices y entradillas que crecen con pocos ítems, `pasos` como índice 01 02 03, titulares sin palabra sola, gorro de Santa Clawd en la cabeza, postal más grande, un encargo roto ya no tumba la ronda, vicio de collage con la misma toma |
| 8 | `laminas.py`, contenido nuevo (serios, navidad tarjeta, publicables) | 37 (6 carruseles, 5 sueltas), todas animadas | 36, luego 37 | Tablas de 2 a 4 filas que crecen y llenan la lámina, diagramas con texto hasta 40 px y regiones legibles (22 px mínimo), `pila` en abanico con tarjetas más grandes |

Las rondas 4 y 5 se corrieron con el bloque LiFE real (`--life`), que no está en
este repo.

Límite honesto: las metas salen de 18 publicaciones de Claude y las mide el mismo
script que hizo la skill. Que pase no garantiza que se vea bien; por eso el paso 5
del flujo es mirarla.
