# Vicios que hacen ver una pieza robótica

Cada vicio trae su alternativa. `scripts/revisar.py` detecta los marcados con
(auto); los demás se revisan mirando la pieza. Salen de comparar las
publicaciones de @claudeai con las de @claude.tec (dic 2026) y de la skill
pública design-without-ai-look.

## Color

- **Fondo naranja completo.** En @claude.tec tres de seis piezas medidas tienen
  47–67 % de naranja; en Claude, 0–4 %. → Crema, tinta o foto. El naranja se
  queda en el logo. (auto: `naranja_area`)
- **Palabras de otro color dentro del titular** («Del arranque al *premio*»).
  → Un solo color por titular; el énfasis lo da el orden de las palabras.
- **Más de un acento en la misma pieza.** → Uno, y en datos: salvia o cielo.
  (auto: `colores_presentes`)

## Texto

- **Etiqueta chiquita en mayúsculas sobre el titular** («CLAUDE TEC HACKATHON ·
  24·10·2026», «SIN COSTO · ABIERTO A TODOS»). → El titular solo. El dato va en
  la bajada o en los filetes de datos. (auto: campo `etiqueta`)
- **Mayúsculas sostenidas.** → Sentence case. Siglas reales sí (FEMSA). (auto)
- **Titular de párrafo.** → 10 palabras o menos. (auto)
- **Frases de plantilla** («no te lo pierdas», «lleva tu… al siguiente nivel»).
  → Lo concreto: quién, qué hace, cuándo. (auto)
- **Emojis, guiones largos, diagonales como separador, «01–05» decorativo.**
  → Nada, coma o punto medio. Números solo si son datos. (auto)
- **Más de un signo de exclamación.** (auto)

## Composición

- **Fotos inclinadas, polaroids, stickers, «Pondering…» en la esquina.** → Foto
  a sangre, recta. El label de carga es para piezas de terminal, no para todo.
- **Muchos elementos chicos compitiendo** (la pieza de Talleres: tablas,
  íconos, cintillas y logos de patrocinadores juntos). → Una pieza, una idea. Si
  hay cuatro talleres, es un carrusel de cuatro fichas.
- **Una sola tarjeta y una flecha** (un prompt o 3 líneas de código y medio lienzo vacío).
  → Una escena completa: `codigo` con un `diseno` (conversación con notas, editor con el
  comentario de Claude, terminal con diff, antes y después…).
- **Panel con interruptores inventado** para una función de la app. → La captura real de
  Claude (`captura` en `paso`); para lo que no es de la app, `pasos` con `estilo`.
- **Lista 01 02 03 con filetes y numeral gris** que deja la lámina vacía. → `pasos` con
  `estilo` (`nodos`, `diagonal`, `tareas`, `tarjetas`, `demo`).
- **Franja vacía grande.** → La plantilla hace crecer el texto o la foto.
  (auto: `aire_max` ≤ 13 % del alto). El cierre y las láminas de texto o cita pueden pasar:
  15 de 83 láminas aprobadas pasan, y todas son de esas.
- **La foto en un recuadro con margen**, en una pieza de una sola foto. → A sangre, tocando
  el borde. (auto: `sangra` en plantillas con foto). En la portada de un carrusel sí va en
  tarjeta con margen: así pasaron los seis serios y Claude Code.

## Lo que sí funcionaba en @claude.tec y se queda

Titular serif, fondos crema y tinta, personas reales en video hablando a
cámara (Claude hace lo mismo en sus videos de novedades) y la franja de logos
abajo en crema.
