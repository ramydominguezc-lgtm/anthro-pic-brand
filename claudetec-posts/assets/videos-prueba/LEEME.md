# Videos de prueba

Clips de relleno para probar video dentro de las láminas (`foto`, `foto_fondo`,
`captura` y `medios` aceptan .mp4, .mov o .webm). **No son material del grupo:**
salen de fotos libres de Unsplash (ver `assets/fotos/libres/FUENTES.md`) con un
paneo lento, y de cuadros propios hechos con nuestros scripts. Desde este entorno
no se puede entrar a ningún sitio de video de stock, así que no hay clips reales.

Reemplázalos con clips de eventos reales de ClaudeTec (talleres, hackathons,
gente trabajando, pantallas con Claude) en cuanto los haya. Lo que conviene: 5 a
7 s, 1080 px o menos de lado largo, H.264, sin audio, menos de 1.5 MB, y una toma
que se entienda quieta en su segundo 1 (es el póster de la lámina fija; se mueve
con `inicio_video`).

| Archivo | Medida | Qué es | De dónde sale |
|---|---|---|---|
| `terminal.mp4` | 960×640 (3:2) | Terminal oscura que escribe una sesión corta de Claude Code | Cuadros propios (`scripts/videos_prueba.py`) |
| `campus.mp4` | 1080×720 | Paneo y acercamiento lento sobre el campus | `04-campus-estudiantes-arco.jpg` |
| `sala.mp4` | 1080×720 | Paneo lento sobre una sala con equipos trabajando | `07-hackathon-sala-equipos-laptops.jpg` |
| `notificaciones.mp4` | 864×1080 (4:5) | Notificaciones blancas que se apilan sobre crema | Cuadros propios con el motor de láminas |
| `monterrey.mp4` | 864×1080 (vertical) | Paneo vertical lento sobre Monterrey | `13-monterrey-vista-cerro-de-la-silla-nubes.jpg` |

Todos duran 6 s a 30 fps. Se regeneran con `python3 scripts/videos_prueba.py`
(o uno solo: `python3 scripts/videos_prueba.py terminal`).
