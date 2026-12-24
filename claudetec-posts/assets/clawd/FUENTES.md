# De dónde sale cada pose de Clawd

Clawd es el personaje de **Anthropic**. Ninguna licencia de abajo cambia eso: cubre solo el
trabajo de quien hizo cada animación. ClaudeTec lo usa como comunidad estudiantil
independiente, sin insinuar relación con Anthropic (ver `LEEME.md`).

| Pose | Fuente | Licencia | Qué se tomó |
|---|---|---|---|
| `base`, `caminando`, `bandera`, `saltando`, `confeti` | skill `clawd-biblioteca` | (propia de la comunidad) | Cuadros, ver `LEEME.md` |
| `audifonos` | `anthro-pic-brand/assets/clawd/clawd-headphones.svg` | (propia del repo) | Dibujo completo |
| `durmiendo` | [jin3107/pixel-pet](https://github.com/jin3107/pixel-pet) `docs/media/sleep.gif`, cuadros 3–16 | MIT, © 2026 Jinn | Cuadros, bajados a 1 px por celda |
| `saludando` | jin3107/pixel-pet `docs/media/wave.gif` | MIT, © 2026 Jinn | Cuadros |
| `programando` | jin3107/pixel-pet `docs/media/code.gif`, cuadros 11–30 (solo el tecleo) | MIT, © 2026 Jinn | Cuadros |
| `pensando` | jin3107/pixel-pet `docs/media/think.gif`, cuadros 3–12 | MIT, © 2026 Jinn | Cuadros |
| `navidad` | jin3107/pixel-pet `docs/media/noel.gif` | MIT, © 2026 Jinn | Cuadros |
| `computadora` | jin3107/pixel-pet `docs/media/desktop.gif`, cuadros 13–41 (Clawd tecleando frente a la computadora; fijo: cuadro 21) | MIT, © 2026 Jinn | Cuadros, bajados a 1 px por celda; la computadora verde y el texto amarillo de la pantalla se quedan como vienen |
| `cafe` | Dibujada en `scripts/clawd_poses.py` sobre `base` | (propia) | Nada copiado. La idea de un descanso con café viene de ver la escena `break` de ItzSkyeYT/clawd-pet |

## Cómo se tomó cada repositorio

**jin3107/pixel-pet** (MIT). La licencia MIT permite copiar, modificar y redistribuir con el
aviso de copyright. Su README dice que su Clawd está «inspirado en la mascota pixel de Claude»
y que es un proyecto de fans no afiliado a Anthropic. Se copiaron los cuadros de seis GIF de
`docs/media/` con `scripts/clawd_poses.py importar`, que solo los lee con Pillow: la rejilla de
8 px del GIF es la media celda de Clawd que usan las demás poses, así que se bajan sin perder
nada; el coral `#d87656`, la sombra `#be684d` y el negro de los ojos se normalizan a
`#d97757`, `#b8654a` y `#141413`. Los grises (zetas, laptop), el foco amarillo y el gorro rojo
se quedan como vienen.

Aviso que exige la licencia:

```
MIT License

Copyright (c) 2026 Jinn

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

**ItzSkyeYT/clawd-pet** (código MIT; **arte con todos los derechos reservados**, ver su
`LICENSE-ASSETS.md`). Su arte no se puede usar en otro proyecto sin permiso escrito del autor,
y sus cuadros de Clawd están calcados de las animaciones oficiales de Anthropic. **No se copió
ningún cuadro, GIF ni sprite.** Solo se miró como referencia de ideas de escena (descanso con
café, dormir, saludar) y de ritmo (cuadros de 320 a 720 ms en las poses tranquilas). Para usar
algo de su arte haría falta pedirlo en un issue de ese repositorio.
