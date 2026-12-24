# Clawd para ClaudeTec

Clawd es la mascota de Claude, de **Anthropic**. Aquí lo usa una comunidad
estudiantil (ClaudeTec, grupo independiente del Tec de Monterrey) en sus propias
publicaciones; no es material oficial de Anthropic ni insinúa una relación con
la empresa. Clawd no es el logo: nunca sustituye al glifo de Claude ni al logo
de ClaudeTec.

Este juego curado se comparte entre `claudetec-posts` (láminas) y
`claudetec-reels` (video); hay una copia idéntica en
`claudetec-reels/assets/clawd/` para que la skill de reels funcione sola.
Se regenera con:

```
python3 claudetec-reels/scripts/preparar_clawd.py <clawd-biblioteca> assets/clawd/clawd-headphones.svg
```

## Poses

| Pose | Tipo | Medida | De dónde sale | Para qué |
|---|---|---|---|---|
| `base/` | fija | 504×336, celda 21 | `clawd-biblioteca/caminando`, cuadro 0 (quieto, de frente) | Bienvenidas, comunidad, cierre informal |
| `bandera/` | animada, 9 cuadros, 14.3 fps, bucle | 459×510, celda 17 | `clawd-biblioteca/bandera` (bucle sin subida) | Hackathons, eventos, fechas límite, arranques |
| `caminando/` | animada, 33 cuadros, 12.5 fps, bucle | 504×357, celda 21 | `clawd-biblioteca/caminando` | Bienvenidas, inicio de semestre, "ven a" |
| `saltando/` | animada, 21 cuadros, 12 fps, bucle | 408×510, celda 17 | `clawd-biblioteca/saltando` | Celebraciones, anuncios alegres |
| `confeti/` | animada, 8 cuadros, 8 fps, bucle | 494×455, celda 13 | `clawd-biblioteca/confeti` | Ganadores, resultados de un reto, aniversarios |
| `audifonos/` | fija | 504×441, celda 21 | `anthro-pic-brand/assets/clawd/clawd-headphones.svg` | Sesiones de estudio, coworking |
| `durmiendo/` | animada, 47 cuadros, 12.5 fps, bucle | 494×437, celda 19 | jin3107/pixel-pet `sleep` (MIT) | Vacaciones, descanso, «nos vemos en enero» |
| `saludando/` | animada, 28 cuadros, 12.5 fps, bucle | 504×441, celda 21 | jin3107/pixel-pet `wave` (MIT) | Bienvenidas, hola y adiós, cierres |
| `programando/` | animada, 20 cuadros, 12.5 fps, bucle | 504×252, celda 18 | jin3107/pixel-pet `code` (MIT), solo el tecleo | Proyectos, finales, hackathon |
| `pensando/` | animada, 45 cuadros, 12.5 fps, bucle | 320×496, celda 16 | jin3107/pixel-pet `think` (MIT) | Glosarios, skills, «¿sabías que…?» en portada o cierre |
| `cafe/` | animada, 18 cuadros, 6 fps, bucle | 486×414, celda 18 | dibujada en `scripts/clawd_poses.py` | Desvelos, semana de finales, coworking. Solo fondo claro |
| `navidad/` | animada, 42 cuadros, 12.5 fps, bucle | 504×504, celda 21 | jin3107/pixel-pet `noel` (MIT) | Diciembre, vacaciones |
| `computadora/` | animada, 61 cuadros, 12.5 fps, bucle | 512×240, celda 16 | jin3107/pixel-pet `desktop` (MIT), solo el tecleo frente a la computadora | Convocatorias, «súmate al equipo», cierres de comunidad y tecnología |

Licencias, autores y qué se tomó de cada repositorio: `FUENTES.md`. Las siete poses nuevas
(dic 2026) están solo en `claudetec-posts`; aún no se copian a `claudetec-reels/assets/clawd/`.
Se regeneran con `scripts/clawd_poses.py` (`importar <gif> <pose>` o `dibujar cafe`). El Clawd
de pixel-pet es la misma figura de 12 × 8 celdas que el de `clawd-biblioteca`, así que las poses
conviven en un mismo carrusel (una por lámina).

Cada carpeta trae `estatico.png` (transparente, pixel art subido con vecino más
cercano a unos 512 px de lado largo) y `pose.json`
(`fps`, `cuadros`, `bucle`, `ancho`, `alto`, `celda` y la fuente). Las animadas
traen además `cuadros/0000.png…` ya expandidos a ritmo constante: el cuadro *n*
dura `1/fps` s.

`celda` es lo que mide un "pixel" del dibujo en esos PNG. Para cambiar de
tamaño, baja a 1 px por celda (toma un px de cada celda) y sube por un entero
con vecino más cercano. Escalar por un factor no entero, o con bilineal, emborrona
el pixel art.

Fuera del juego a propósito: `clawd-coffee`, `clawd-search` y `clawd-skateboard`
de la skill de marca no son pixel art recuperable (los reescaló un quitafondos)
y se ven borrosos; `pesas` y los paseos usan otro dibujo o duran demasiado para
una lámina.

## Cuándo va Clawd (sacado del análisis de las publicaciones de Claude)

En el feed de Claude, Clawd aparece en **eventos, hackathons, comunidad y
fechas de temporada**: la tarjeta de un hackathon con Clawd sosteniendo una
bandera, Clawd disfrazado para un hackathon de ciencias de la vida, Clawd con
un trofeo para los ganadores, un Santa Clawd dentro de una terminal en
diciembre. **No aparece** en lanzamientos de modelos, guías, publicaciones de
datos o benchmarks, ni en carruseles de buenas prácticas.

Así que en ClaudeTec:

- **Sí:** eventos, hackathons, convocatorias de comunidad, celebraciones y
  ganadores, bienvenidas, y el cierre de reels informales.
- **No:** piezas de datos, comparativas, pasos de cómo hacer algo, tips
  técnicos, material para patrocinadores o institucional.

## Cómo va

1. **Uno por pieza o escena.** Nunca dos Clawd, ni Clawd junto a otro
   elemento ilustrado (icono, line art). No se mezclan dibujos: `audifonos` es
   el dibujo de la skill de marca y no convive con los otros en una misma pieza.
2. **Chico:** entre 15 y 25 % del ancho del lienzo, y nunca menos de ~170 px
   de alto en un lienzo de 1080 (más chico se lee como silueta recortada).
3. **En una esquina o interactuando con un objeto:** parado sobre el canto de
   una tarjeta o de una terminal, con la bandera junto a la fecha. Siempre se
   subordina al titular.
4. **Nunca sobre texto**, ni encima del logo de ClaudeTec, ni pegado a él.
5. **Nunca estirado, girado, reflejado ni recoloreado.** Solo el coral oficial
   `#d97757` (con su sombra `#b8654a`). Siempre con vecino más cercano.
6. **Nunca sobre fondo naranja o coral:** desaparece. La `bandera` tiene asta y
   damero negros: en fondo tinta `#141413` se pierden, úsala en fondos claros.
7. **En video**, Clawd se mueve con su propia animación por cuadros y entra con
   la misma curva que el resto (`cubic-bezier(0.2, 0.8, 0.2, 1)`, 0.4–0.7 s,
   opacidad y una subida corta), sin rebote y sin desenfoque.
8. **En láminas fijas** una animación congelada pierde lo que aportaba: usa
   `base` o `audifonos`, o el `estatico.png` de la animada solo si la pose se
   entiende quieta (bandera, confeti).
