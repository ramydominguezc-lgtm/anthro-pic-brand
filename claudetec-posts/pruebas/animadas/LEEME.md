# Láminas animadas: prueba

Seis láminas animadas con `laminas.py` (`"animar": true` por lámina), hechas con
encargos de `ejemplos/carruseles/` y `pruebas/ronda-5/encargos/` y el bloque LiFE
real (`--life`, no viene en el repo). Los encargos están en `encargos/`; el resto
de cada carrusel sale fijo. Cada MP4 trae su hoja de cuadros (6 cuadros con su
segundo) para revisarlo sin abrir el video.

    python3 scripts/ronda_laminas.py pruebas/animadas/encargos/ salida/ --life RUTA/AL/PNG

| Video | Qué prueba | Duración | Peso | Render |
|---|---|---|---|---|
| `a1-guia-cursor-y-panel-1.mp4` | Portada con prompt: se escribe, el cursor entra, hace clic en enviar y se va; pasos apilados; flecha a mano | 6.3 s | 140 KB | 24 s |
| `a1-guia-cursor-y-panel-2.mp4` | Panel de app que sube, filas en orden, interruptores que se encienden, flecha curva que se dibuja | 6.1 s | 124 KB | 43 s |
| `a2-carpetas-barajar-1.mp4` | Carpetas que caen al montón, clic del cursor y una vuelta de barajado (`"bucle": "barajar"`) | 7.0 s | 348 KB | 21 s |
| `a3-notificaciones-trazo-1.mp4` | Trazo naranja que se dibuja y notificaciones que se apilan | 5.0 s | 128 KB | 16 s |
| `a4-puntos-resultado.mp4` | Tarjetas de resultado y puntos que se rellenan uno por uno | 5.4 s | 236 KB | 14 s |
| `a5-tachado-y-tecleo.mp4` | Tachadura naranja sobre el ejemplo malo y prompt que se escribe con cursor de bloque | 6.4 s | 144 KB | 19 s |

Todos son 1080×1350, 30 fps, H.264 yuv420p, crf 22, sin audio. Render con 4
procesos; los cuadros repetidos de la espera se rasterizan una sola vez. `revision.md`
es la revisión de las 16 láminas fijas de estos encargos (16 de 16 pasan).

Además se corrieron con `--animar --vista` las 31 láminas de la ronda 5 y las 31 de
`ejemplos/carruseles/` (todas salen y se miraron sus hojas de cuadros), y se comprobó
que sin animación las 62 láminas salen idénticas byte por byte a las de antes del cambio.
