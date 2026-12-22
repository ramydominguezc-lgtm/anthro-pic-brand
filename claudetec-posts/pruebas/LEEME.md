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

Las rondas 4 y 5 se corrieron con el bloque LiFE real (`--life`), que no está en
este repo.

Límite honesto: las metas salen de 18 publicaciones de Claude y las mide el mismo
script que hizo la skill. Que pase no garantiza que se vea bien; por eso el paso 5
del flujo es mirarla.
