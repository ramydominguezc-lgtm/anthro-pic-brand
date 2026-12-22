---
name: claudetec-posts
description: Publicaciones de Instagram para ClaudeTec con el lenguaje visual de las publicaciones de @claudeai (posts, carruseles, stories, avisos de evento, citas, cifras y cierres). Úsala para cualquier pieza de redes de ClaudeTec. Llena una de seis plantillas fijas en vez de componer desde cero, y revisa la pieza contra rangos medidos en Claude antes de entregarla.
---

# ClaudeTec · publicaciones

Esta skill no diseña cada pieza desde cero. **Elige una plantilla, escribe el
texto, elige la foto y deja que el script ponga todo lo demás.** Las piezas
robóticas salían de improvisar tamaños, colores y acomodo en cada encargo; aquí
eso está fijo y medido contra las publicaciones de Claude.

## Flujo

1. **Elige la plantilla** según lo que dice la pieza (tabla abajo). Si no sabes
   cuál, la que tenga menos texto.
2. **Escribe el encargo** en un JSON (ver `ejemplos/`). Lee antes
   `references/vicios.md`: es corto y es donde se cae la mayoría.
3. **Compón:** `python3 scripts/componer.py encargo.json pieza.png`
   (saca también `pieza.svg`, editable).
4. **Revisa:** `python3 scripts/revisar.py encargo.json pieza.png`. Pasa con
   8 de 9 métricas dentro del rango de Claude y cero vicios.
5. **Mírala tú.** Abre el PNG. Haz la prueba del logo: tapa el logo; ¿se sigue
   viendo que es de la familia de Claude? Si no, algo de la plantilla se rompió.
6. Para un carrusel o una serie: `python3 scripts/ronda.py carpeta/ salida/`
   arma todas, las revisa y saca una hoja de contactos.

Requisitos: `pip install resvg-py pillow numpy`. No necesita navegador.

## Plantillas

| Tipo | Para qué | Cómo se ve |
|---|---|---|
| `portada` | Primera lámina de un carrusel, anuncio grande | Bloque oscuro arriba con logo y titular serif centrado; foto a sangre abajo. Opcional `foto2`: tira vertical de otra foto a la izquierda |
| `ficha` | Láminas internas: un proyecto, una persona, un resultado | Foto o captura arriba (~78 %), banda oscura con descripción, «Por @autor», filete y «Tip:» |
| `evento` | Taller, hackathon, convocatoria (post o story) | Foto a sangre arriba con el logo en una pestaña crema; titular, bajada y datos con filetes |
| `cita` | Lo que dijo alguien | Crema, cita serif grande que llena, atribución sans |
| `dato` | Cifras o una tabla | Crema, titular serif, lista de cifras grandes o tabla con una columna en salvia |
| `cierre` | Última lámina | Foto arriba, oscuro abajo con logo, una frase y el contacto. Aquí va el aviso de grupo independiente |

Formatos: `post` 1080×1350 (default), `story` 1080×1920 (respeta 250 px arriba
y 320 px abajo sin texto), `cuadrado` 1080×1080.

## Lo que no se negocia

- **Naranja casi nunca.** En Claude el naranja vive en el logo y en nada más:
  en 9 publicaciones medidas ocupa como mucho 4 % del área. Nada de fondos
  naranjas ni palabras naranjas dentro del titular.
- **Dos familias, cada una en su papel.** Serif (Newsreader) en titulares y
  citas; sans (DM Sans) en todo lo demás. Sentence case.
- **Fotos reales, a sangre.** Sin marcos inclinados, sin polaroids, sin
  stickers. La foto toca el borde.
- **Crema `#faf9f5` o tinta `#141413`** como fondo. Salvia `#cdd4c1` y cielo
  `#c8d7e5` solo para resaltar una fila o columna de datos.
- **El logo de ClaudeTec es siempre el SVG** de `assets/logos/`; nunca se
  escribe con una fuente.
- **Reglas del Tec:** el logo del grupo arriba y el más grande; el bloque LiFE
  en cada pieza de grupo estudiantil (pásalo como `"life": "ruta.png"`; el
  revisor avisa si falta). Validar con el Líder de Portafolio antes de publicar.

## Qué abrir

| Necesitas | Abre |
|---|---|
| Escribir el texto | `references/vicios.md` |
| Saber de dónde salen las reglas | `references/patrones-claude.md` |
| Cambiar una meta de la revisión | `references/rangos.json` |
| Un ejemplo de cada plantilla | `ejemplos/` (texto y cifras inventados) |
| Ver cómo salieron las rondas de prueba | `pruebas/` |
| Animaciones de Clawd para piezas informales | skill `clawd-biblioteca` (Clawd no aparece en las publicaciones oficiales de Claude: úsalo solo en comunidad, nunca en portada) |
