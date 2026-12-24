"""Flechas conectadas: cada flecha une dos cajas invisibles, la de quien explica y la de lo importante.

    caja      (x, y, ancho, alto) en píxeles de la lámina.
    origen    caja del texto que explica (tip, etiqueta, nota). La flecha nace pegada a su borde.
    objetivo  caja de lo que se señala, medida con ancho() sobre el texto real, no a ojo.
    evita     cajas que la flecha no puede pisar (otras líneas, tarjetas, logos).

`traza` prueba las salidas y llegadas de los cuatro lados y elige la curva más corta que no pisa nada y que
llega de frente al objetivo. Si ninguna sirve, lanza SinCamino: hay que mover la nota, no forzar la flecha.
Grosor y punta salen del largo; el color se elige por contraste con el fondo (mínimo 3:1).
Con CLAUDETEC_CAJAS=1 las cajas se dibujan, para revisarlas; la pieza final nunca las lleva."""
import math
import os

CONTRASTE_MIN = 3.0
_NORMAL = {"arriba": (0, -1), "abajo": (0, 1), "izquierda": (-1, 0), "derecha": (1, 0)}


class SinCamino(ValueError):
    pass


def _lum(c):
    c = c.lstrip("#")
    v = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def contraste(a, b):
    a, b = sorted((_lum(a), _lum(b)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def color_visible(fondos, preferido=None, opciones=("#141413", "#ffffff")):
    """El preferido si se ve sobre todos los fondos; si no, la opción con más contraste."""
    peor = lambda c: min(contraste(c, f) for f in fondos)
    if preferido and peor(preferido) >= CONTRASTE_MIN:
        return preferido
    c = max(opciones, key=peor)
    if peor(c) < CONTRASTE_MIN:
        raise SinCamino(f"ningún color se distingue sobre {fondos}")
    return c


def _dentro(p, c, margen=0):
    return c[0] - margen < p[0] < c[0] + c[2] + margen and c[1] - margen < p[1] < c[1] + c[3] + margen


def _puntos(c, lado, holgura=0):
    x, y, w, h = c
    nx, ny = _NORMAL[lado]
    for f in (0.12, 0.25, 0.38, 0.5, 0.62, 0.75, 0.88):
        if nx:
            yield (x + (w if nx > 0 else 0) + nx * holgura, y + h * f), f
        else:
            yield (x + w * f, y + (h if ny > 0 else 0) + ny * holgura), f


def _curva(a, b, c, d, n=48):
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        yield tuple(u**3 * a[k] + 3 * u * u * t * b[k] + 3 * u * t * t * c[k] + t**3 * d[k] for k in (0, 1))


def traza(origen, objetivo, evita=(), lienzo=None, holgura=12, largo_min=70, desde=None, hacia=None):
    """Devuelve (p0, c1, c2, p3, largo). `desde` y `hacia` fijan un lado si la composición lo pide."""
    mejor = None
    for lo in ([desde] if desde else _NORMAL):
        for lt in ([hacia] if hacia else _NORMAL):
            no, nt = _NORMAL[lo], _NORMAL[lt]
            for p0, f0 in _puntos(origen, lo):
                for p3, f3 in _puntos(objetivo, lt, holgura):
                    d = math.dist(p0, p3)
                    if d < largo_min:
                        continue
                    k = d * 0.5
                    c1 = (p0[0] + no[0] * k, p0[1] + no[1] * k)
                    c2 = (p3[0] + nt[0] * k, p3[1] + nt[1] * k)
                    pts = list(_curva(p0, c1, c2, p3))
                    if any(_dentro(p, origen, -1) or _dentro(p, objetivo, holgura - 2) for p in pts[1:-1]):
                        continue
                    if any(_dentro(p, c, 8) for p in pts for c in evita):
                        continue
                    if lienzo and any(not (16 < x < lienzo[0] - 16 and 16 < y < lienzo[1] - 16) for x, y in pts):
                        continue
                    largo = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
                    costo = largo + 60 * abs(f3 - 0.5) + 25 * abs(f0 - 0.5)
                    if mejor is None or costo < mejor[0]:
                        mejor = (costo, p0, c1, c2, p3, largo)
    if mejor is None:
        raise SinCamino(f"sin camino limpio de {origen} a {objetivo}: mueve la nota")
    return mejor[1:]


def conecta(L, origen, objetivo, fondos, evita=(), color=None, lienzo=None, **kw):
    """Dibuja la flecha de `origen` a `objetivo`. `fondos` son los colores que cruza."""
    p0, c1, c2, p3, largo = traza(origen, objetivo, evita, lienzo, **kw)
    color = color_visible(fondos, color)
    sw = round(min(5.0, max(3.4, largo / 60)), 1)
    punta = min(26, max(15, largo * 0.16))
    P = lambda p: f"{p[0]:.1f} {p[1]:.1f}"
    L.camino(f"M{P(p0)} C{P(c1)} {P(c2)} {P(p3)}", color, sw)
    ang = math.atan2(p3[1] - c2[1], p3[0] - c2[0])
    alas = [(p3[0] + punta * math.cos(ang + s * 2.55), p3[1] + punta * math.sin(ang + s * 2.55)) for s in (1, -1)]
    L.camino(f"M{P(alas[0])} L{P(p3)} L{P(alas[1])}", color, sw)
    if os.environ.get("CLAUDETEC_CAJAS"):
        for c, col in [(origen, "#2a7de1"), (objetivo, "#e1452a")] + [(e, "#999999") for e in evita]:
            L.capas.append(f'<rect x="{c[0]:.1f}" y="{c[1]:.1f}" width="{c[2]:.1f}" height="{c[3]:.1f}" '
                           f'fill="none" stroke="{col}" stroke-width="2"/>')
    return p0, p3
