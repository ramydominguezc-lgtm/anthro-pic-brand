#!/usr/bin/env python3
"""Animaciones de pixel art por cuadros como medio (las usan laminas.py y, en copia, reel.py).

Una animación puede venir de tres lados:

- Una carpeta de la skill, `assets/animaciones/<nombre>/`, con `animacion.json` y
  `cuadros/0000.png…` ya a 1 px por celda (lo que deja `preparar_animacion.py`).
- Una carpeta de fotogramas de la skill clawd-animaciones (`pedidos/<n>/fotogramas/`):
  el ritmo sale de la hoja CSS que está junto a ella (`../<n>.css`); sin CSS, 160 ms
  por cuadro.
- Un GIF: el ritmo sale de la duración de cada cuadro.

Siempre se baja a 1 px por celda (comprobando que no se pierde nada) y se sube por un
entero con vecino más cercano: escalar por un factor no entero, o con bilineal, emborrona
el pixel art. Quien pinta la imagen la pone en píxeles enteros y con
image-rendering="optimizeSpeed".
"""
import base64, glob, io, json, math, os, re
from functools import lru_cache

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ_SKILL = os.path.dirname(AQUI)
MS_DEFECTO = 160


def ruta_abs(ruta):
    if os.path.isabs(ruta):
        return ruta
    for base in (RAIZ_SKILL, os.path.dirname(RAIZ_SKILL), os.getcwd()):
        p = os.path.join(base, ruta)
        if os.path.exists(p):
            return p
    return os.path.join(RAIZ_SKILL, ruta)


def es_animacion(ruta):
    """True si la ruta es una animación de pixel art: un .gif o una carpeta con cuadros."""
    if not ruta or not isinstance(ruta, str):
        return False
    if ruta.lower().endswith(".gif"):
        return True
    p = ruta_abs(ruta)
    return os.path.isdir(p) and (os.path.isfile(os.path.join(p, "animacion.json"))
                                 or bool(glob.glob(os.path.join(p, "*.png"))))


def _celda(arrs):
    """Tamaño de la celda del pixel art: el mcd de los largos de las rachas de color, en filas y columnas."""
    import numpy as np
    g = 0
    for a in arrs[:6]:
        flat = a.reshape(a.shape[0], -1)
        for eje in (a, a.transpose(1, 0, 2)):
            for y in range(0, eje.shape[0], max(1, eje.shape[0] // 40)):
                fila = eje[y]
                cambio = np.nonzero((fila[1:] != fila[:-1]).any(-1))[0] + 1
                bordes = np.concatenate([[0], cambio, [len(fila)]])
                for r in np.diff(bordes):
                    g = math.gcd(g, int(r))
                if g == 1:
                    return 1
        del flat
    return max(1, g)


def _baja(arrs, k):
    """Baja cada cuadro a 1 px por celda y comprueba que al volver a subir queda idéntico."""
    import numpy as np
    out = []
    for a in arrs:
        b = a[k // 2::k, k // 2::k]
        if not np.array_equal(np.repeat(np.repeat(b, k, 0), k, 1), a[:b.shape[0] * k, :b.shape[1] * k]):
            raise SystemExit("La animación no es pixel art en retícula (no se puede bajar a 1 px por celda sin perder).")
        out.append(b)
    return out


def _secuencia_css(css, n, ancho_cuadro, alto_cuadro, ancho_hoja):
    """[(cuadro, ms)] desde los @keyframes de la hoja CSS de clawd-animaciones."""
    txt = open(css, encoding="utf-8").read()
    total = re.search(r"animation:\s*\S+\s+([\d.]+)s", txt)
    if not total:
        return None
    total_ms = float(total.group(1)) * 1000
    cols = max(1, ancho_hoja // ancho_cuadro)
    pasos = []
    for pct, x, y in re.findall(r"([\d.]+)%\s*\{\s*background-position:\s*-?(\d+)px\s+-?(\d+)(?:px)?", txt):
        idx = (int(y) // alto_cuadro) * cols + int(x) // ancho_cuadro
        pasos.append((float(pct) / 100 * total_ms, min(idx, n - 1)))
    if not pasos:
        return None
    pasos.sort()
    sec = []
    for j, (t, idx) in enumerate(pasos):
        fin = pasos[j + 1][0] if j + 1 < len(pasos) else total_ms
        ms = round(fin - t)
        if ms > 0:
            sec.append((idx, ms))
    return sec


class Animacion:
    """Cuadros a 1 px por celda (arreglos RGBA), la secuencia [(cuadro, ms)] y el cuadro representativo."""

    def __init__(self, cuadros, secuencia, celda, representativo=None, nombre=""):
        self.cuadros, self.secuencia, self.celda, self.nombre = cuadros, secuencia, celda, nombre
        self.alto, self.ancho = cuadros[0].shape[:2]
        self.ciclo = sum(ms for _, ms in secuencia) / 1000.0
        if representativo is None:
            representativo = self._mas_lleno()
        self.representativo = int(representativo)
        acc, self._t = 0, []
        for idx, ms in secuencia:
            self._t.append((acc / 1000.0, idx))
            acc += ms

    def _mas_lleno(self):
        """El cuadro con más pixeles pintados (la escena completa: el pizarrón escrito, el foco prendido)."""
        import numpy as np
        return int(max(range(len(self.cuadros)), key=lambda i: int((self.cuadros[i][..., 3] > 0).sum())))

    def cuadro_en(self, t, desde=None, hasta=None):
        """Índice del cuadro que se ve t segundos después de que arranca; `desde` (índice de cuadro)
        hace que el bucle empiece en el primer paso de la secuencia que muestra ese cuadro; `hasta`
        (índice de cuadro) lo detiene en el primer paso que muestra ese cuadro después de `desde` (para
        que un clip corto no llegue a la parte en que la escena se borra)."""
        if t is None:
            return self.representativo
        t0 = 0.0
        if desde is not None:
            t0 = next((ts for ts, idx in self._t if idx == int(desde)), 0.0)
        if hasta is not None:
            fin = next((ts for ts, idx in self._t if idx == int(hasta) and ts >= t0), None)
            if fin is not None and t0 + max(0.0, t) >= fin:
                return int(hasta)
        tt = (t0 + max(0.0, t)) % self.ciclo if self.ciclo > 0 else 0.0
        cur = self._t[0][1]
        for ts, idx in self._t:
            if ts <= tt + 1e-9:
                cur = idx
            else:
                break
        return cur

    def silueta(self, recorte=None):
        """Unión del alfa de todos los cuadros: lo que la animación llega a ocupar."""
        import numpy as np
        m = np.zeros(self.cuadros[0].shape[:2], bool)
        for c in self.cuadros:
            m |= c[..., 3] > 0
        if recorte:
            x, y, w, h = recorte
            m = m[y:y + h, x:x + w]
        return m


@lru_cache(maxsize=None)
def cargar(ruta):
    import numpy as np
    from PIL import Image, ImageSequence
    p = ruta_abs(ruta)
    nombre = os.path.basename(p.rstrip("/"))
    if os.path.isdir(p) and os.path.isfile(os.path.join(p, "animacion.json")):
        info = json.load(open(os.path.join(p, "animacion.json"), encoding="utf-8"))
        cuadros = [np.array(Image.open(f).convert("RGBA"))
                   for f in sorted(glob.glob(os.path.join(p, "cuadros", "*.png")))]
        sec = [tuple(x) for x in info["secuencia"]]
        return Animacion(cuadros, sec, int(info.get("celda", 1)), info.get("representativo"), nombre)
    if p.lower().endswith(".gif"):
        g = Image.open(p)
        arrs, sec = [], []
        for fr in ImageSequence.Iterator(g):
            a = np.array(fr.convert("RGBA"))
            ms = int(fr.info.get("duration") or MS_DEFECTO)
            if arrs and np.array_equal(a, arrs[-1]):
                sec[-1] = (sec[-1][0], sec[-1][1] + ms)
                continue
            arrs.append(a)
            sec.append((len(arrs) - 1, ms))
        k = _celda(arrs)
        return Animacion(_baja(arrs, k), sec, k, None, os.path.splitext(nombre)[0])
    fs = sorted(glob.glob(os.path.join(p, "*.png")))
    if not fs:
        raise SystemExit(f"No encuentro la animación «{ruta}» (carpeta de cuadros PNG o un .gif).")
    arrs = [np.array(Image.open(f).convert("RGBA")) for f in fs]
    k = _celda(arrs)
    sec = None
    padre = os.path.dirname(p.rstrip("/"))
    css = sorted(glob.glob(os.path.join(padre, "*.css")) + glob.glob(os.path.join(p, "*.css")))
    hojas = sorted(glob.glob(os.path.join(padre, "*-hoja.png")))
    if css and hojas:
        hw = Image.open(hojas[0]).size[0]
        sec = _secuencia_css(css[0], len(arrs), arrs[0].shape[1], arrs[0].shape[0], hw)
    if not sec:
        sec = [(i, MS_DEFECTO) for i in range(len(arrs))]
    return Animacion(_baja(arrs, k), sec, k, None, os.path.basename(padre) if nombre == "fotogramas" else nombre)


def _recorte(an, recorte):
    """Recorte en celdas (x, y, w, h); acepta fracciones (todas ≤ 1) de la animación."""
    if not recorte:
        return (0, 0, an.ancho, an.alto)
    x, y, w, h = recorte
    if all(isinstance(v, float) and v <= 1 for v in (x, y, w, h)):
        x, w = round(x * an.ancho), round(w * an.ancho)
        y, h = round(y * an.alto), round(h * an.alto)
    x, y = max(0, int(x)), max(0, int(y))
    return (x, y, min(int(w), an.ancho - x), min(int(h), an.alto - y))


def medidas(ruta, recorte=None):
    """(ancho, alto) en celdas de lo que se ve (con el recorte)."""
    an = cargar(ruta)
    return _recorte(an, tuple(recorte) if recorte else None)[2:]


def escala_que_cabe(ruta, w, h, recorte=None, cubrir=False):
    """El entero más grande que cabe en w x h (o el más chico que lo cubre, con `cubrir`)."""
    cw, ch = medidas(ruta, recorte)
    if cubrir:
        return max(1, math.ceil(max(w / cw, h / ch)))
    return max(1, int(min(w / cw, h / ch)))


@lru_cache(maxsize=4096)
def png_b64(ruta, idx, escala, recorte=None, fondo=None, ventana=None):
    """Cuadro idx subido a `escala` px por celda, como PNG en base64. `recorte` (celdas) corta antes de
    subir; `fondo` (hex) lo pinta detrás (la animación trae fondo transparente); `ventana` (x, y, w, h en
    px ya escalados) recorta después, para cubrir un hueco sin salirse."""
    import numpy as np
    from PIL import Image
    an = cargar(ruta)
    x, y, w, h = _recorte(an, recorte)
    c = an.cuadros[idx][y:y + h, x:x + w]
    a = np.repeat(np.repeat(c, escala, 0), escala, 1)
    im = Image.fromarray(a, "RGBA")
    if ventana:
        vx, vy, vw, vh = (int(v) for v in ventana)
        im = im.crop((vx, vy, vx + vw, vy + vh))
    if fondo:
        bg = Image.new("RGBA", im.size, fondo)
        bg.alpha_composite(im)
        im = bg
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=False, compress_level=3)
    return base64.b64encode(buf.getvalue()).decode()
