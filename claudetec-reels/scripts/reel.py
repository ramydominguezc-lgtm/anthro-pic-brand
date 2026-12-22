#!/usr/bin/env python3
"""Convierte un brief JSON en un reel vertical de ClaudeTec (MP4 1080x1920, 30 fps, sin audio).

    python3 scripts/reel.py brief.json salida.mp4            # render final
    python3 scripts/reel.py brief.json salida.mp4 --preview  # mitad de tamaño, 15 fps
    python3 scripts/reel.py brief.json cuadro.png --fotograma 2.4   # un solo cuadro

Cada cuadro se arma como SVG en Python y se rasteriza con resvg (resvg-py); los
cuadros se juntan con ffmpeg (H.264, yuv420p). Junto al MP4 se guarda una hoja
de cuadros (<salida>-cuadros.png) para revisar el reel de un vistazo.

Tipos de escena: titular, foto, notificaciones, codigo, trazo, cierre.
Cualquier escena acepta "clawd" (la mascota en pixel art, con su animación por
cuadros) y el brief acepta "life" (el bloque LiFE, fijo en el cierre).
Las reglas de movimiento (palabra por palabra, curva sin rebote, trazo que se
dibuja, zoom lento, empuje de 0.4 s, cierre en dos tiempos) viven aquí y no se
cambian desde el brief: el brief solo trae texto, fondo, fotos y duraciones.
"""
import argparse, base64, io, json, math, os, shutil, subprocess, sys
from functools import lru_cache
from xml.sax.saxutils import escape

RAIZ_SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAIZ_REPO = os.path.dirname(RAIZ_SKILL)
FUENTES = os.path.join(RAIZ_SKILL, "assets", "fonts")
LOGOS = os.path.join(RAIZ_SKILL, "assets", "logos")
CLAWD = os.path.join(RAIZ_SKILL, "assets", "clawd")
MASCARA = False           # True: sin fondo ni fotos, solo lo que se dibuja encima (para revisar zonas seguras)

# ---------------------------------------------------------------- lienzo
W, H = 1080, 1920
FPS = 30
ZONA_SUP = 250            # Reels tapa arriba (cuenta, audio)
ZONA_INF = H - 380        # y abajo (texto del post, botones)
CENTRO_Y = (ZONA_SUP + ZONA_INF) / 2
MARGEN = 90
TRANS = 0.4               # duración del empuje / fundido entre escenas

# ---------------------------------------------------------------- tokens
CREMA, TINTA, MUTED, LINEA = "#faf9f5", "#141413", "#6f6d66", "#dcd9cf"
SALVIA, NARANJA, BLANCO = "#cdd4c1", "#d97757", "#ffffff"
FONDOS = {
    "greige": "#e3dad0", "arcilla": "#ebc9b9", "lavanda": "#cdcada", "salvia": "#bcd3cb",
    "marfil": "#f8f6f1", "azul": "#c5d3de", "crema": CREMA, "tinta": TINTA,
}
LEGAL = "Grupo estudiantil independiente. No es una organización oficial de Anthropic ni del Tec de Monterrey."

FAMILIA = {"serif": "Claudetec Serif", "sans": "Claudetec Sans", "mono": "Claudetec Mono"}
ARCHIVO = {
    ("serif", 400): "newsreader-latin-400-normal.ttf", ("serif", 500): "newsreader-latin-500-normal.ttf",
    ("serif", 600): "newsreader-latin-600-normal.ttf",
    ("sans", 400): "dm-sans-latin-400-normal.ttf", ("sans", 500): "dm-sans-latin-500-normal.ttf",
    ("sans", 600): "dm-sans-latin-600-normal.ttf",
    ("mono", 400): "dm-mono-latin-400-normal.ttf", ("mono", 500): "dm-mono-latin-500-normal.ttf",
}

DURACION_DEF = {"titular": 3.0, "foto": 3.0, "notificaciones": 4.0, "codigo": 4.0, "trazo": 3.0, "cierre": 4.5}


# ---------------------------------------------------------------- curva
def _bezier(x1, y1, x2, y2, n=2000):
    """cubic-bezier como en CSS: tabla precalculada de x -> y."""
    def bx(s): return 3 * (1 - s) ** 2 * s * x1 + 3 * (1 - s) * s * s * x2 + s ** 3
    def by(s): return 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s * s * y2 + s ** 3
    tabla = []
    for i in range(n + 1):
        x = i / n
        lo, hi = 0.0, 1.0
        for _ in range(40):
            mid = (lo + hi) / 2
            if bx(mid) < x:
                lo = mid
            else:
                hi = mid
        tabla.append(by((lo + hi) / 2))

    def f(t):
        if t <= 0:
            return 0.0
        if t >= 1:
            return 1.0
        k = t * n
        i = int(k)
        return tabla[i] + (tabla[min(i + 1, n)] - tabla[i]) * (k - i)
    return f


EASE = _bezier(0.2, 0.8, 0.2, 1)          # sale rápido, llega lento, sin rebote
SUAVE = _bezier(0.45, 0, 0.25, 1)          # para el trazo: arranca y frena como una mano


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def prog(t, inicio, dur, curva=EASE):
    return curva(clamp((t - inicio) / dur)) if dur > 0 else float(t >= inicio)


# ---------------------------------------------------------------- texto
@lru_cache(maxsize=None)
def fuente_pil(fam, peso, px):
    from PIL import ImageFont
    return ImageFont.truetype(os.path.join(FUENTES, ARCHIVO[(fam, peso)]), px)


@lru_cache(maxsize=None)
def medir(texto, fam, peso, px):
    return fuente_pil(fam, peso, px).getlength(texto)


def rico(texto):
    """'Buscamos **staff** ya' -> [('Buscamos', False), ('staff', True), ('ya', False)]"""
    out = []
    for i, trozo in enumerate(texto.split("**")):
        neg = i % 2 == 1
        palabras = trozo.split()
        if neg and 1 < len(palabras) <= 3:
            # una marca corta en negrita («Claude Code») no se parte entre líneas
            out.append((" ".join(palabras), True))
        else:
            out.extend((p, neg) for p in palabras)
    return out


def _partir(anchos, espacio, ancho_max):
    """Corte equilibrado: el mínimo de líneas posible y, con ese número, la línea más larga lo más corta posible."""
    n = len(anchos)
    def largo(i, j):
        return sum(anchos[i:j]) + espacio * (j - i - 1)
    # mínimo de líneas (voraz)
    lineas, ini = 1, 0
    for k in range(1, n):
        if largo(ini, k + 1) > ancho_max:
            lineas += 1
            ini = k
    mejor = None
    from itertools import combinations
    if n > 18:
        combos = []
    else:
        combos = combinations(range(1, n), lineas - 1)
    for cortes in combos:
        bordes = (0,) + cortes + (n,)
        ls = [largo(bordes[i], bordes[i + 1]) for i in range(lineas)]
        if max(ls) > ancho_max:
            continue
        # castiga la viuda: última línea muy corta
        costo = max(ls) + (200 if len(ls) > 1 and (bordes[-1] - bordes[-2]) == 1 else 0)
        if mejor is None or costo < mejor[0]:
            mejor = (costo, bordes)
    if mejor is None:   # voraz
        bordes, ini = [0], 0
        for k in range(1, n):
            if largo(ini, k + 1) > ancho_max:
                bordes.append(k)
                ini = k
        bordes.append(n)
        return bordes
    return list(mejor[1])


class Bloque:
    """Texto ya maquetado: una lista de palabras con su x y su línea de base."""

    def __init__(self, texto, fam, px, ancho, peso=400, peso_neg=600, interlinea=1.12,
                 alinear="centro", x0=None, max_lineas=4, px_min=56):
        parrafos = [rico(p) for p in texto.split("\n") if p.strip()]   # "\n" fuerza un salto de línea
        tokens = [tk for p in parrafos for tk in p]
        while True:
            anchos = [medir(w, fam, peso_neg if b else peso, px) for w, b in tokens]
            esp = medir(" ", fam, peso, px)
            bordes, base = [0], 0
            for p in parrafos:
                bp = _partir(anchos[base:base + len(p)], esp, ancho)
                bordes += [base + k for k in bp[1:]]
                base += len(p)
            if len(bordes) - 1 <= max_lineas or px <= px_min:
                break
            px -= 4
        self.fam, self.px, self.peso, self.peso_neg = fam, px, peso, peso_neg
        self.alto_linea = px * interlinea
        self.n_lineas = len(bordes) - 1
        self.palabras = []          # (texto, negrita, x, linea, ancho)
        x0 = MARGEN if x0 is None else x0
        self.ancho_lineas = []
        for li in range(self.n_lineas):
            a, b = bordes[li], bordes[li + 1]
            total = sum(anchos[a:b]) + esp * (b - a - 1)
            self.ancho_lineas.append(total)
            x = (W - total) / 2 if alinear == "centro" else x0
            for k in range(a, b):
                self.palabras.append((tokens[k][0], tokens[k][1], x, li, anchos[k]))
                x += anchos[k] + esp
        self.alto = self.px * 0.92 + self.alto_linea * (self.n_lineas - 1) + self.px * 0.26
        self.top = 0.0

    # posición
    def colocar_centro(self, cy):
        self.top = cy - self.alto / 2
        return self

    def colocar_arriba(self, top):
        self.top = top
        return self

    def colocar_abajo(self, bottom):
        self.top = bottom - self.alto
        return self

    @property
    def bottom(self):
        return self.top + self.alto

    def base(self, linea):
        return self.top + self.px * 0.92 + linea * self.alto_linea

    def caja(self):
        x = min(p[2] for p in self.palabras)
        x2 = max(p[2] + p[4] for p in self.palabras)
        return (x, self.top, x2 - x, self.alto)

    def caja_palabra(self, i):
        w, b, x, li, an = self.palabras[i]
        return (x, self.base(li) - self.px * 0.78, an, self.px * 1.0)

    def svg(self, t, inicio, ritmo, color, ctx, dur=0.45, desenfoque=8.0, subir=12.0, opacidad=1.0):
        """Palabra por palabra: opacidad 0->1, desenfoque 8 px -> 0 y una subida corta, con desfase `ritmo`."""
        partes = []
        for i, (w, b, x, li, an) in enumerate(self.palabras):
            p = prog(t, inicio + i * ritmo, dur)
            if p <= 0.001:
                continue
            op = p * opacidad
            fil = ""
            bl = desenfoque * (1 - p)
            if bl >= 0.25:
                fil = f' filter="url(#{ctx.blur(bl)})"'
            dy = subir * (1 - p)
            peso = self.peso_neg if b else self.peso
            partes.append(
                f'<text x="{x:.1f}" y="{self.base(li) + dy:.1f}" font-family="{FAMILIA[self.fam]}" '
                f'font-weight="{peso}" font-size="{self.px}" fill="{color}" opacity="{op:.3f}"{fil}>{escape(w)}</text>')
        return "".join(partes)

    def fin(self, inicio, ritmo, dur=0.45):
        return inicio + (len(self.palabras) - 1) * ritmo + dur


class Ctx:
    """Recolecta los filtros que pide cada cuadro."""

    def __init__(self):
        self.defs = {}

    def blur(self, v, horizontal=False):
        q = max(1, round(v * 2))
        fid = f"bh{q}" if horizontal else f"b{q}"
        if fid not in self.defs:
            sd = f"{q / 2} 0" if horizontal else f"{q / 2}"
            reg = 'x="-5%" y="0%" width="110%" height="100%"' if horizontal else 'x="-50%" y="-50%" width="200%" height="200%"'
            self.defs[fid] = f'<filter id="{fid}" {reg}><feGaussianBlur stdDeviation="{sd}"/></filter>'
        return fid

    def sombra(self):
        if "sombra" not in self.defs:
            self.defs["sombra"] = ('<filter id="sombra" x="-30%" y="-30%" width="160%" height="180%">'
                                   '<feGaussianBlur stdDeviation="18"/></filter>')
        return "sombra"

    def extra(self, fid, contenido):
        self.defs.setdefault(fid, contenido)


# ---------------------------------------------------------------- recursos
@lru_cache(maxsize=None)
def logo_b64(nombre):
    with open(os.path.join(LOGOS, nombre), "rb") as fh:
        return base64.b64encode(fh.read()).decode()


def logo(nombre, x, y, ancho, opacidad=1.0, filtro=""):
    vb = {"claudetec.svg": (5603.38, 845.89), "claudetec--claro.svg": (5603.38, 845.89),
          "claude-glyph.svg": (1998, 2000)}[nombre]
    alto = ancho * vb[1] / vb[0]
    f = f' filter="url(#{filtro})"' if filtro else ""
    return (f'<image x="{x:.1f}" y="{y:.1f}" width="{ancho:.1f}" height="{alto:.1f}" opacity="{opacidad:.3f}"{f} '
            f'href="data:image/svg+xml;base64,{logo_b64(nombre)}"/>')


def ruta_foto(r):
    if os.path.isabs(r):
        return r
    for base in (RAIZ_REPO, RAIZ_SKILL, os.getcwd()):
        p = os.path.join(base, r)
        if os.path.exists(p):
            return p
    raise SystemExit(f"No encuentro la foto «{r}». Las rutas son relativas a la raíz del repo.")


@lru_cache(maxsize=None)
def foto_b64(ruta, foco_x=0.5, foco_y=0.5):
    """Recorta la foto a 9:16 (cubrir) y la deja en 1080x1920 como JPEG."""
    from PIL import Image
    im = Image.open(ruta_foto(ruta)).convert("RGB")
    w, h = im.size
    obj = W / H
    if w / h > obj:
        nw = h * obj
        x = clamp(foco_x * w - nw / 2, 0, w - nw)
        im = im.crop((int(x), 0, int(x + nw), h))
    else:
        nh = w / obj
        y = clamp(foco_y * h - nh / 2, 0, h - nh)
        im = im.crop((0, int(y), w, int(y + nh)))
    im = im.resize((W, H), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=88)
    return base64.b64encode(buf.getvalue()).decode()


# ---------------------------------------------------------------- Clawd
POSES_FONDO_CLARO = {"bandera"}     # asta y damero negros: se pierden sobre tinta


@lru_cache(maxsize=None)
def pose_clawd(pose):
    """Carga una pose de assets/clawd/: pose.json y sus cuadros a 1 px por celda (arreglos RGBA)."""
    import numpy as np
    from PIL import Image
    carpeta = os.path.join(CLAWD, pose)
    if not os.path.isfile(os.path.join(carpeta, "pose.json")):
        hay = sorted(x for x in os.listdir(CLAWD) if os.path.isfile(os.path.join(CLAWD, x, "pose.json")))
        raise SystemExit(f"Pose de Clawd «{pose}» desconocida. Hay: {', '.join(hay)}.")
    info = json.load(open(os.path.join(carpeta, "pose.json"), encoding="utf-8"))
    k = int(info["celda"])
    if info.get("cuadros"):
        archivos = [os.path.join(carpeta, "cuadros", f"{i:04d}.png") for i in range(info["cuadros"])]
    else:
        archivos = [os.path.join(carpeta, "estatico.png")]
    cuadros = [np.array(Image.open(a).convert("RGBA"))[k // 2::k, k // 2::k] for a in archivos]
    return info, cuadros


@lru_cache(maxsize=None)
def cuadro_clawd_b64(pose, i, factor):
    """Cuadro i de la pose subido a `factor` px por celda con vecino más cercano, como PNG en base64."""
    import numpy as np
    from PIL import Image
    c = pose_clawd(pose)[1][i]
    im = Image.fromarray(np.repeat(np.repeat(c, factor, 0), factor, 1), "RGBA")
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode()


def alto_clawd(d):
    """Alto en px que tendrá Clawd con esa configuración (para reservarle sitio al maquetar)."""
    if not d:
        return 0
    if isinstance(d, str):
        d = {"pose": d}
    info, cuadros = pose_clawd(d.get("pose", "base"))
    return cuadros[0].shape[0] * factor_clawd(info, float(d.get("ancho", 0.2)))


def factor_clawd(info, frac):
    """Px por celda: el cuerpo (sin confeti ni bandera) mide `frac` del ancho, y nunca menos de 170 px de alto."""
    _, _, cw, ch = info["cuerpo"]
    f = max(1, round(W * frac / cw))
    while ch * f < Clawd.ALTO_MIN:
        f += 1
    return f


class Clawd:
    """Clawd sobre una escena («ancho» es la fracción del lienzo que mide su cuerpo, 0.15–0.25): chico, en una esquina o parado en el canto de un objeto, con su animación en bucle.

    Entra con la misma curva que el texto (opacidad y subida corta, sin rebote ni desenfoque).
    Siempre en píxeles enteros y a un múltiplo entero de su celda: nunca sale borroso.
    """
    ALTO_MIN = 170
    ESQUINAS = ("arriba-izquierda", "arriba-derecha", "abajo-izquierda", "abajo-derecha")

    def __init__(self, d, escena):
        if isinstance(d, str):
            d = {"pose": d}
        self.d, self.e = d, escena
        self.pose = d.get("pose", "base")
        self.info, cuadros = pose_clawd(self.pose)
        self.n = len(cuadros)
        hc, wc = cuadros[0].shape[:2]
        self.frac = float(d.get("ancho", 0.2))
        f = factor_clawd(self.info, self.frac)
        self.factor, self.w, self.h = f, wc * f, hc * f
        self.cuerpo_w, self.cuerpo_h = self.info["cuerpo"][2] * f, self.info["cuerpo"][3] * f
        self.posicion = d.get("posicion", escena.posicion_clawd())
        self.entra = float(d.get("entra", escena.entrada_clawd()))
        self.sale = d.get("sale", escena.salida_clawd())
        self.anclado = False
        if "x" in d and "y" in d:                     # esquina superior izquierda, en px del lienzo
            self.x, self.y = float(d["x"]), float(d["y"])
        elif self.posicion == "repisa":
            rep = escena.repisa()
            if rep is None:
                raise SystemExit(f"Escena {escena.tipo}: no tiene un objeto con canto para «repisa». Usa una esquina.")
            x1, x2, ytop = rep
            lado = d.get("lado", "derecha")
            self.x = x2 - self.w - 70 if lado == "derecha" else x1 + 70
            self.y = ytop - self.h
            self.anclado = True                       # sigue al objeto cuando la escena hace su zoom lento
        elif self.posicion == "bajo-titulo":
            self.x, self.y = (W - self.w) / 2, escena.bajo_titulo() + 70
        elif self.posicion in self.ESQUINAS:
            v, hz = self.posicion.split("-")
            self.y = ZONA_SUP + 50 if v == "arriba" else ZONA_INF - 50 - self.h
            self.x = MARGEN if hz == "izquierda" else W - MARGEN - self.w
        else:
            raise SystemExit(f"Posición de Clawd «{self.posicion}» desconocida: usa {', '.join(self.ESQUINAS)}, "
                             "repisa, bajo-titulo o x/y.")

    def caja(self):
        """Caja en el lienzo con el máximo desplazamiento que tendrá (zoom si va anclado, subida de entrada)."""
        x, y = self.x, self.y
        if self.anclado:
            z = self.e.zoom(self.e.dur + TRANS)
            bx, by = x + self.w / 2, y + self.h
            bx, by = W / 2 + (bx - W / 2) * z, CENTRO_Y + (by - CENTRO_Y) * z
            x, y = bx - self.w / 2, by - self.h
            # en la repisa baja 24 px hasta posarse en el canto (no se hunde en el objeto); se quitan 4 px
            # de abajo para que tocar el canto no cuente como pisar la tarjeta
            return (x, y - 24, self.w, self.h + 20)
        return (x, y, self.w, self.h + 24)

    def svg(self, t):
        p = prog(t, self.entra, 0.6)
        if p <= 0.001:
            return ""
        op, dy = p, 24 * (1 - p)
        if self.anclado:
            dy = -dy                                  # se posa desde arriba, sin hundirse en el canto
        if self.sale is not None:
            q = prog(t, float(self.sale), 0.4)
            if q >= 0.999:
                return ""
            op *= 1 - q
            dy += 16 * q
        x, y = self.x, self.y
        if self.anclado:
            z = self.e.zoom(t)
            bx, by = x + self.w / 2, y + self.h
            bx, by = W / 2 + (bx - W / 2) * z, CENTRO_Y + (by - CENTRO_Y) * z
            x, y = bx - self.w / 2, by - self.h
        i = 0
        if self.n > 1:
            fps = float(self.info["fps"])
            k = int(max(0.0, t - self.entra) * fps)
            i = k % self.n if self.info.get("bucle", True) else min(k, self.n - 1)
        return (f'<image x="{round(x)}" y="{round(y + dy)}" width="{self.w}" height="{self.h}" opacity="{op:.3f}" '
                f'image-rendering="optimizeSpeed" href="data:image/png;base64,{cuadro_clawd_b64(self.pose, i, self.factor)}"/>')


# ---------------------------------------------------------------- LiFE
@lru_cache(maxsize=None)
def life_b64(ruta, ancho):
    from PIL import Image
    im = Image.open(ruta).convert("RGBA")
    alto = round(ancho * im.height / im.width)
    im = im.resize((ancho, alto), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode(), alto


def ruta_life(ruta, oscuro):
    """Versión negra sobre fondo claro, blanca sobre oscuro (mismo nombre con «blanco» en lugar de «negro»)."""
    if oscuro and "negro" in os.path.basename(ruta):
        alt = os.path.join(os.path.dirname(ruta), os.path.basename(ruta).replace("negro", "blanco"))
        if os.path.exists(alt):
            return alt
    if not os.path.exists(ruta):
        raise SystemExit(f"No encuentro el bloque LiFE «{ruta}».")
    return ruta


# ---------------------------------------------------------------- escenas
class Escena:
    zoom_total = 0.03       # zoom lento del contenido a lo largo de la escena (casi imperceptible)

    def __init__(self, d, fondo, t0):
        self.d = d
        self.tipo = d["tipo"]
        self.dur = float(d.get("duracion", DURACION_DEF[self.tipo]))
        self.fondo = FONDOS.get(d.get("fondo", fondo), FONDOS["greige"])
        self.oscuro = self.fondo == TINTA
        self.tinta = CREMA if self.oscuro else TINTA
        self.muted = "#a8a59c" if self.oscuro else MUTED
        self.t0 = t0
        self.cajas = []     # cajas de texto en coordenadas del lienzo, sin zoom: (x, y, w, h, texto, con_zoom)
        self.otros = []     # lo demás que no puede caer en zona tapada: (clase, x, y, w, h, etiqueta, con_zoom)
        self.armar()
        self.clawd = Clawd(d["clawd"], self) if d.get("clawd") else None
        if self.clawd:
            self.otros.append(("clawd", *self.clawd.caja(), f"Clawd {self.clawd.pose}", False))

    # dónde va Clawd si el brief no lo dice
    def posicion_clawd(self):
        return "abajo-derecha"

    def entrada_clawd(self):
        return self.t0 + 0.5

    def salida_clawd(self):
        return None

    def repisa(self):
        """(x1, x2, y del canto superior) del objeto sobre el que Clawd se puede parar, o None."""
        return None

    def bajo_titulo(self):
        return CENTRO_Y

    def encima(self, t, ctx):
        """Capa fija encima de todo: Clawd (y el bloque LiFE en el cierre)."""
        return self.clawd.svg(t) if self.clawd else ""

    def dibujar_todo(self, t, ctx):
        return self.dibujar(t, ctx) + self.encima(t, ctx)

    def armar(self):
        pass

    def zoom(self, t):
        return 1 + self.zoom_total * max(t, 0) / self.dur

    def contenido(self, t, ctx):
        return ""

    def fijo(self, t, ctx):
        """Capa que no lleva el zoom lento (texto sobre foto, por ejemplo)."""
        return ""

    def dibujar(self, t, ctx):
        z = self.zoom(t)
        tr = f"translate({W / 2:.1f} {CENTRO_Y:.1f}) scale({z:.5f}) translate({-W / 2:.1f} {-CENTRO_Y:.1f})"
        fondo = "" if MASCARA else f'<rect width="{W}" height="{H}" fill="{self.fondo}"/>'
        return fondo + f'<g transform="{tr}">{self.contenido(t, ctx)}</g>{self.fijo(t, ctx)}'

    def caja(self, x, y, w, h, texto, con_zoom=True):
        self.cajas.append((x, y, w, h, texto, con_zoom))


class Titular(Escena):
    """Titular serif que entra palabra por palabra; subtítulo sans después."""

    def armar(self):
        d = self.d
        izq = d.get("alineacion", "centro") == "izquierda"
        self.tit = Bloque(d["titulo"], "serif", int(d.get("tamano", 116)), 880 if izq else 900,
                          alinear="izquierda" if izq else "centro", x0=100)
        self.sub = None
        alto = self.tit.alto
        if d.get("subtitulo"):
            self.sub = Bloque(d["subtitulo"], "sans", 44, 820 if izq else 860, interlinea=1.3,
                              alinear="izquierda" if izq else "centro", x0=102, max_lineas=3, px_min=34)
            alto += 56 + self.sub.alto
        cd = d.get("clawd")
        if cd and isinstance(cd, dict) and cd.get("posicion") == "bajo-titulo":
            alto += 70 + alto_clawd(cd)          # titular y Clawd forman un grupo centrado
        top = CENTRO_Y - alto / 2 - 20
        self.tit.colocar_arriba(top)
        self.caja(*self.tit.caja(), d["titulo"])
        if self.sub:
            self.sub.colocar_arriba(self.tit.bottom + 56)
            self.caja(*self.sub.caja(), d["subtitulo"])
        self.ritmo = clamp(float(d.get("ritmo", 0.14)), 0.08, 0.3)

    def entrada_clawd(self):
        return self.tit.fin(self.t0, self.ritmo) - 0.1

    def bajo_titulo(self):
        return (self.sub or self.tit).bottom

    def contenido(self, t, ctx):
        s = self.tit.svg(t, self.t0, self.ritmo, self.tinta, ctx)
        if self.sub:
            ini = self.tit.fin(self.t0, self.ritmo) + 0.1
            s += self.sub.svg(t, ini, 0.06, self.muted, ctx, dur=0.4, desenfoque=4, subir=8)
        return s


class Trazo(Escena):
    """Línea naranja a mano que se dibuja sola (~1 s) y una frase serif corta."""

    def armar(self):
        d = self.d
        self.forma = d.get("forma", "lazo")
        titulo = d["titulo"]
        if self.forma == "circulo" and "\n" not in titulo and "**" in titulo:
            # la palabra clave va sola en su línea para que el círculo no pise a sus vecinas
            a = titulo.index("**")
            b = titulo.index("**", a + 2) + 2
            titulo = "\n".join(p for p in (titulo[:a].strip(), titulo[a:b], titulo[b:].strip()) if p)
        self.tit = Bloque(titulo, "serif", int(d.get("tamano", 112)), 880, max_lineas=4,
                          interlinea=1.3 if self.forma == "circulo" else 1.12)
        self.sub = Bloque(d["subtitulo"], "sans", 40, 840, interlinea=1.3, max_lineas=2) if d.get("subtitulo") else None
        if self.forma == "circulo":
            alto = self.tit.alto + (48 + self.sub.alto if self.sub else 0)
            self.tit.colocar_arriba(CENTRO_Y - alto / 2 - 30)
        else:
            self.tit.colocar_abajo(930)
        self.caja(*self.tit.caja(), d["titulo"])
        if self.sub:
            y = self.tit.bottom + 48 if self.forma == "circulo" else 1230
            self.sub.colocar_arriba(y)
            self.caja(*self.sub.caja(), d["subtitulo"])
        self.puntos = self._lazo() if self.forma == "lazo" else self._circulo()
        self.largo = sum(math.dist(self.puntos[i], self.puntos[i + 1]) for i in range(len(self.puntos) - 1))
        self.d_path = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in self.puntos)

    @staticmethod
    def _catmull(pts, pasos=24):
        out = []
        P = [pts[0]] + pts + [pts[-1]]
        for i in range(1, len(P) - 2):
            p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
            for k in range(pasos):
                s = k / pasos
                s2, s3 = s * s, s * s * s
                out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * s + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * s2
                                        + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * s3) for j in (0, 1)))
        out.append(pts[-1])
        return out

    def _lazo(self):
        # entra por la izquierda bajo la frase, hace un rizo y sale por la derecha
        y = self.tit.bottom + 120
        pts = [(-60, y + 40), (150, y + 10), (330, y + 40), (500, y + 30), (640, y - 20), (700, y - 95),
               (650, y - 140), (585, y - 95), (600, y - 10), (700, y + 45), (860, y + 40), (1000, y - 5), (1150, y - 60)]
        return self._catmull(pts)

    def _circulo(self):
        idx = next((i for i, p in enumerate(self.tit.palabras) if p[1]), len(self.tit.palabras) - 1)
        # abarca todas las palabras en negrita seguidas
        fin = idx
        while fin + 1 < len(self.tit.palabras) and self.tit.palabras[fin + 1][1] and self.tit.palabras[fin + 1][3] == self.tit.palabras[idx][3]:
            fin += 1
        x1, y1, _, h1 = self.tit.caja_palabra(idx)
        x2, _, w2, _ = self.tit.caja_palabra(fin)
        cx, cy = (x1 + x2 + w2) / 2, y1 + h1 * 0.52
        rx, ry = (x2 + w2 - x1) / 2 + 40, h1 / 2 + 30
        pts = []
        n = 160
        e = 2 / 3.0                                        # superelipse: rodea mejor una palabra larga
        for k in range(n + 1):
            a = math.radians(-200 + 400 * k / n)          # algo más de una vuelta, como a mano
            r = 1 + 0.05 * (k / n) + 0.012 * math.sin(5 * a)
            c, si = math.cos(a), math.sin(a)
            pts.append((cx + rx * r * math.copysign(abs(c) ** e, c),
                        cy + ry * r * math.copysign(abs(si) ** e, si) - 12 * (k / n)))
        return pts

    def contenido(self, t, ctx):
        p = prog(t, self.t0, 1.0, SUAVE)
        trazo = ""
        if p > 0:
            off = self.largo * (1 - p)
            trazo = (f'<path d="{self.d_path}" fill="none" stroke="{NARANJA}" stroke-width="10" stroke-linecap="round" '
                     f'stroke-linejoin="round" stroke-dasharray="{self.largo:.1f} {self.largo + 10:.1f}" '
                     f'stroke-dashoffset="{off:.1f}"/>')
        ini_txt = self.t0 + (0.55 if self.forma == "lazo" else -0.1)
        if self.forma == "circulo":
            # primero la frase y luego el círculo alrededor de la palabra clave
            ini_txt = self.t0
            p = prog(t, self.tit.fin(self.t0, 0.14) + 0.05, 0.9, SUAVE)
            off = self.largo * (1 - p)
            trazo = "" if p <= 0 else (
                f'<path d="{self.d_path}" fill="none" stroke="{NARANJA}" stroke-width="8" stroke-linecap="round" '
                f'stroke-linejoin="round" stroke-dasharray="{self.largo:.1f} {self.largo + 10:.1f}" stroke-dashoffset="{off:.1f}"/>')
        s = trazo + self.tit.svg(t, ini_txt, 0.14, self.tinta, ctx)
        if self.sub:
            s += self.sub.svg(t, self.tit.fin(ini_txt, 0.14) + 0.15, 0.06, self.muted, ctx, dur=0.4, desenfoque=4, subir=8)
        return s


class Foto(Escena):
    """Foto a sangre con zoom lento (~5 % en 3 s), pie serif y píldora blanca opcional."""
    zoom_total = 0.0

    def armar(self):
        d = self.d
        self.b64 = foto_b64(d["foto"], float(d.get("foco_x", 0.5)), float(d.get("foco_y", 0.5)))
        self.pie = None
        if d.get("texto"):
            self.pie = Bloque(d["texto"], "serif", int(d.get("tamano", 80)), 880, max_lineas=3)
            self.pie.colocar_abajo(ZONA_INF - 70)
            self.caja(*self.pie.caja(), d["texto"], False)
        self.pildora = d.get("pildora")
        if self.pildora:
            self.pw = medir(self.pildora, "sans", 500, 34) + 64
            self.ph = 76
            self.px_ = (W - self.pw) / 2
            self.py_ = ZONA_SUP + 90        # con aire bajo la franja que tapa Reels
            # la píldora sube 10 px al entrar: la caja cuenta desde donde empieza
            self.otros.append(("pildora", self.px_, self.py_ - 10, self.pw, self.ph + 10, self.pildora, False))

    def posicion_clawd(self):
        return "repisa" if self.pie else "abajo-derecha"

    def repisa(self):
        # parado sobre el pie de foto, a la derecha
        return (MARGEN, W - MARGEN, self.pie.top - 36) if self.pie else None

    def entrada_clawd(self):
        return (self.pie.fin(self.t0, 0.14) if self.pie else self.t0) + 0.15

    def dibujar(self, t, ctx):
        z = 1 + 0.05 * max(t, 0) / 3.0
        tr = f"translate({W / 2} {H / 2}) scale({z:.5f}) translate({-W / 2} {-H / 2})"
        ctx.extra("velo", '<linearGradient id="velo" x1="0" y1="0" x2="0" y2="1">'
                          f'<stop offset="0" stop-color="{TINTA}" stop-opacity="0"/>'
                          f'<stop offset="0.45" stop-color="{TINTA}" stop-opacity="0.42"/>'
                          f'<stop offset="1" stop-color="{TINTA}" stop-opacity="0.7"/></linearGradient>')
        s = "" if MASCARA else (f'<rect width="{W}" height="{H}" fill="{TINTA}"/>'
                                f'<g transform="{tr}"><image width="{W}" height="{H}" preserveAspectRatio="xMidYMid slice" '
                                f'href="data:image/jpeg;base64,{self.b64}"/></g>')
        if self.pie and not MASCARA:
            s += f'<rect y="{self.pie.top - 320:.0f}" width="{W}" height="{H - self.pie.top + 320:.0f}" fill="url(#velo)"/>'
            s += self.pie.svg(t, self.t0, 0.14, CREMA, ctx)
        if self.pildora:
            ini = (self.pie.fin(self.t0, 0.14) if self.pie else self.t0) + 0.05
            p = prog(t, ini, 0.5)
            if p > 0:
                y = self.py_ - 10 * (1 - p)
                s += (f'<g opacity="{p:.3f}"><rect x="{self.px_:.1f}" y="{y:.1f}" width="{self.pw:.1f}" height="{self.ph}" '
                      f'rx="{self.ph / 2}" fill="{BLANCO}"/>'
                      f'<text x="{self.px_ + 32:.1f}" y="{y + 50:.1f}" font-family="{FAMILIA["sans"]}" font-weight="500" '
                      f'font-size="34" fill="{TINTA}">{escape(self.pildora)}</text></g>')
        return s


class Notificaciones(Escena):
    """2 o 3 tarjetas blancas tipo notificación que suben y aparecen escalonadas."""

    def armar(self):
        d = self.d
        tarjetas = d["tarjetas"][:3]
        self.tit = None
        if d.get("titulo"):
            self.tit = Bloque(d["titulo"], "serif", int(d.get("tamano", 88)), 880, max_lineas=3)
        self.cards = []
        x, w = 80, 920
        for c in tarjetas:
            lineas = Bloque(c.get("texto", ""), "sans", 33, w - 200, interlinea=1.3, alinear="izquierda", x0=0,
                            max_lineas=2, px_min=30) if c.get("texto") else None
            h = 156 + (lineas.alto_linea * (lineas.n_lineas - 1) if lineas else 0)
            self.cards.append({"titulo": c["titulo"], "lineas": lineas, "hora": c.get("hora", "ahora"), "h": h})
        gap, sep = 28, 90
        cd = d.get("clawd")
        self.repisa_clawd = bool(cd) and (isinstance(cd, dict) and cd.get("posicion") == "repisa")
        if self.repisa_clawd:
            sep = max(sep, alto_clawd(cd) + 60)     # Clawd se para en el canto de la primera tarjeta
        total = sum(c["h"] for c in self.cards) + gap * (len(self.cards) - 1)
        alto = total + ((self.tit.alto + sep) if self.tit else 0)
        if self.repisa_clawd and not self.tit:
            alto += alto_clawd(cd) + 20
        y = max(ZONA_SUP + 40, CENTRO_Y - alto / 2)
        if self.tit:
            self.tit.colocar_arriba(y)
            self.caja(*self.tit.caja(), d["titulo"])
            y = self.tit.bottom + sep
        if self.repisa_clawd and not self.tit:
            y += alto_clawd(cd) + 20
        for c in self.cards:
            c["x"], c["y"], c["w"] = x, y, w
            self.caja(x, y, w, c["h"], c["titulo"])
            y += c["h"] + gap

    def repisa(self):
        c = self.cards[0]
        return (c["x"], c["x"] + c["w"], c["y"])

    def entrada_clawd(self):
        ini = self.tit.fin(self.t0, 0.14) - 0.1 if self.tit else self.t0
        return ini + 0.15 + 0.6         # cuando la primera tarjeta ya llegó

    def contenido(self, t, ctx):
        s = ""
        ini = self.t0
        if self.tit:
            s += self.tit.svg(t, self.t0, 0.14, self.tinta, ctx)
            ini = self.tit.fin(self.t0, 0.14) - 0.1
        sid = ctx.sombra()
        for i, c in enumerate(self.cards):
            p = prog(t, ini + 0.15 + i * 0.45, 0.6)
            if p <= 0:
                continue
            dy = 60 * (1 - p)
            x, y, w, h = c["x"], c["y"] + dy, c["w"], c["h"]
            g = [f'<g opacity="{p:.3f}">',
                 f'<rect x="{x + 10}" y="{y + 16:.1f}" width="{w - 20}" height="{h}" rx="40" fill="{TINTA}" opacity="0.10" filter="url(#{sid})"/>',
                 f'<rect x="{x}" y="{y:.1f}" width="{w}" height="{h}" rx="40" fill="{BLANCO}"/>',
                 f'<rect x="{x + 32}" y="{y + 33:.1f}" width="84" height="84" rx="22" fill="#f1ede4"/>',
                 logo("claude-glyph.svg", x + 49, y + 50, 50),
                 f'<text x="{x + 148}" y="{y + 66:.1f}" font-family="{FAMILIA["sans"]}" font-weight="600" font-size="38" fill="{TINTA}">{escape(c["titulo"])}</text>',
                 f'<text x="{x + w - 36}" y="{y + 64:.1f}" text-anchor="end" font-family="{FAMILIA["sans"]}" font-weight="400" font-size="28" fill="{MUTED}">{escape(c["hora"])}</text>']
            if c["lineas"]:
                L = c["lineas"]
                for li in range(L.n_lineas):
                    pal = " ".join(p_[0] for p_ in L.palabras if p_[3] == li)
                    g.append(f'<text x="{x + 148}" y="{y + 112 + li * L.alto_linea:.1f}" font-family="{FAMILIA["sans"]}" '
                             f'font-weight="400" font-size="{L.px}" fill="{MUTED}">{escape(pal)}</text>')
            g.append("</g>")
            s += "".join(g)
        return s


class Codigo(Escena):
    """Texto monoespaciado que se escribe solo, con cursor de bloque que parpadea (0.5 s / 0.5 s)."""
    VEL = 0.05      # segundos por carácter
    PAUSA = 0.28    # entre líneas

    def armar(self):
        d = self.d
        self.estilo = d.get("estilo", "terminal")
        self.lineas = d["lineas"][:5]
        self.px = int(d.get("tamano", 44 if d.get("titulo") else (48 if self.estilo == "terminal" else 58)))
        self.cw = medir("M", "mono", 400, self.px)
        self.lh = round(self.px * 1.6)
        largo = max(len(l) for l in self.lineas)
        limite = 920 - 2 * 56 if self.estilo == "terminal" else 940
        while (largo + 1.5) * self.cw > limite and self.px > 30:
            self.px -= 2
            self.cw = medir("M", "mono", 400, self.px)
            self.lh = round(self.px * 1.6)
        self.tit = None
        if d.get("titulo"):
            self.tit = Bloque(d["titulo"], "serif", int(d.get("tamano_titulo", 88)), 880, max_lineas=3)
        alto_term = 110 + len(self.lineas) * self.lh + 36 if self.estilo == "terminal" else len(self.lineas) * self.lh
        alto = alto_term + ((self.tit.alto + 80) if self.tit else 0)
        top = CENTRO_Y - alto / 2 - 20
        if self.tit:
            self.tit.colocar_arriba(top)
            self.caja(*self.tit.caja(), d["titulo"])
            top = self.tit.bottom + 80
        self.tx, self.ty, self.tw, self.th = 80, top, 920, alto_term
        self.caja(self.tx, self.ty, self.tw, self.th, " ".join(self.lineas))
        self.x_txt = self.tx + (56 if self.estilo == "terminal" else 0)
        if self.estilo != "terminal":
            ancho_txt = largo * self.cw
            self.x_txt = (W - ancho_txt) / 2
        self.y_txt = self.ty + (110 + self.px * 0.9 if self.estilo == "terminal" else self.px * 0.9)

    def tiempos(self):
        ini = self.t0
        if self.tit:
            ini = self.tit.fin(self.t0, 0.14) - 0.05
        t_term = ini
        t = ini + 0.55
        # que termine de escribir ~1.2 s antes del final de la escena (entre 22 y 60 ms por carácter)
        chars = sum(len(l) for l in self.lineas)
        libre = self.dur - 1.2 - t - self.PAUSA * (len(self.lineas) - 1)
        self.VEL = clamp(libre / max(chars, 1), 0.022, 0.06)
        marcas = []
        for l in self.lineas:
            marcas.append(t)
            t += len(l) * self.VEL + self.PAUSA
        return t_term, marcas, t - self.PAUSA

    def contenido(self, t, ctx):
        s = ""
        if self.tit:
            s += self.tit.svg(t, self.t0, 0.14, self.tinta, ctx)
        t_term, marcas, t_fin = self.tiempos()
        p = prog(t, t_term, 0.55)
        if p <= 0:
            return s
        dy = 40 * (1 - p)
        term = self.estilo == "terminal"
        col_txt = CREMA if term else self.tinta
        col_clave = "#9c978c" if term else self.muted
        g = [f'<g opacity="{p:.3f}" transform="translate(0 {dy:.1f})">']
        if term:
            g.append(f'<rect x="{self.tx + 10}" y="{self.ty + 18:.1f}" width="{self.tw - 20}" height="{self.th}" rx="32" '
                     f'fill="{TINTA}" opacity="0.18" filter="url(#{ctx.sombra()})"/>')
            g.append(f'<rect x="{self.tx}" y="{self.ty:.1f}" width="{self.tw}" height="{self.th}" rx="32" fill="{TINTA}"/>')
            for k in range(3):
                g.append(f'<circle cx="{self.tx + 52 + k * 34}" cy="{self.ty + 52:.1f}" r="9" fill="#3a3935"/>')
        cur = None
        for i, l in enumerate(self.lineas):
            n = int(clamp((t - marcas[i]) / self.VEL, 0, len(l)))
            y = self.y_txt + i * self.lh
            if t >= marcas[i]:
                vis = l[:n]
                k = l.find(": ")
                if k > 0:
                    a, b = vis[:k + 1], vis[k + 1:]
                else:
                    a, b = "", vis
                g.append(f'<text x="{self.x_txt:.1f}" y="{y:.1f}" font-family="{FAMILIA["mono"]}" font-weight="400" '
                         f'font-size="{self.px}" xml:space="preserve">'
                         f'<tspan fill="{col_clave}">{escape(a)}</tspan><tspan fill="{col_txt}">{escape(b)}</tspan></text>')
                cur = (self.x_txt + n * self.cw, y)
        if cur is None:
            cur = (self.x_txt, self.y_txt)
        escribiendo = marcas[0] <= t < t_fin
        visible = escribiendo or ((t - (t_fin if t >= t_fin else t_term)) % 1.0) < 0.5
        if visible:
            g.append(f'<rect x="{cur[0] + 4:.1f}" y="{cur[1] - self.px * 0.8:.1f}" width="{self.cw:.1f}" '
                     f'height="{self.px * 1.0:.1f}" fill="{col_txt}"/>')
        g.append("</g>")
        return s + "".join(g)


class Cierre(Escena):
    """Dos tiempos: frase serif (~2 s) y luego el logo de ClaudeTec (~2 s), con la línea legal. Funde al final para el bucle."""
    zoom_total = 0.02

    def armar(self):
        d = self.d
        self.frase = Bloque(d["frase"], "serif", int(d.get("tamano", 100)), 880, max_lineas=3).colocar_centro(CENTRO_Y - 40)
        cd = d.get("clawd")
        if cd and (isinstance(cd, str) or cd.get("posicion", "bajo-titulo") == "bajo-titulo"):
            # frase y Clawd forman un grupo centrado
            self.frase.colocar_arriba(CENTRO_Y - 40 - (self.frase.alto + 70 + alto_clawd(cd)) / 2)
        self.caja(*self.frase.caja(), d["frase"])
        self.logo_w = 620
        self.logo_h = self.logo_w * 845.89 / 5603.38
        self.logo_y = CENTRO_Y - 40 - self.logo_h / 2
        self.legal = Bloque(d.get("legal", LEGAL), "sans", 27, 720, interlinea=1.35, max_lineas=3, px_min=24)
        self.life = None
        if d.get("life"):
            # Bloque LiFE: más chico que el logo del grupo, abajo justo sobre la zona que tapa Reels
            # (regla de reels del 28/10), fijo: sin fundido, sin escala, sin transparencia.
            ruta = ruta_life(d["life"], self.oscuro)
            self.life = ruta
            self.life_w = int(d.get("life_ancho", 360))
            self.life_b64, self.life_h = life_b64(ruta, self.life_w)
            esquina = d.get("life_posicion", "centro") == "esquina"
            self.life_x = MARGEN if esquina else round((W - self.life_w) / 2)
            self.life_y = round(ZONA_INF - 30 - self.life_h)
            self.life_placa = bool(d.get("life_placa"))
            pad = 22 if self.life_placa else 0
            self.otros.append(("life", self.life_x - pad, self.life_y - pad, self.life_w + 2 * pad,
                               self.life_h + 2 * pad, "bloque LiFE", False))
            self.legal.colocar_abajo(self.life_y - pad - 34)
        else:
            self.legal.colocar_abajo(ZONA_INF - 50)
        self.caja(*self.legal.caja(), d.get("legal", LEGAL))
        self.t_b = max(2.0, (self.dur - 0.5) / 2)

    def posicion_clawd(self):
        return "bajo-titulo"

    def bajo_titulo(self):
        return self.frase.bottom

    def entrada_clawd(self):
        return self.frase.fin(self.t0, 0.14) + 0.1

    def salida_clawd(self):
        # Clawd se va con la frase: no comparte cuadro con el logo del grupo
        return self.t_b - 0.3

    def encima(self, t, ctx):
        s = super().encima(t, ctx)
        if self.life:
            if self.life_placa:
                s += (f'<rect x="{self.life_x - 22}" y="{self.life_y - 22}" width="{self.life_w + 44}" '
                      f'height="{self.life_h + 44}" rx="18" fill="{CREMA}"/>')
            s += (f'<image x="{self.life_x}" y="{self.life_y}" width="{self.life_w}" height="{self.life_h}" '
                  f'href="data:image/png;base64,{self.life_b64}"/>')
        return s

    def contenido(self, t, ctx):
        fade_final = 1 - clamp((t - (self.dur - 0.5)) / 0.5)
        s = ""
        salida = prog(t, self.t_b - 0.25, 0.4)
        if salida < 1:
            s += (f'<g transform="translate(0 {-14 * salida:.1f})">'
                  + self.frase.svg(t, self.t0, 0.14, self.tinta, ctx, opacidad=1 - salida) + "</g>")
        p = prog(t, self.t_b + 0.1, 0.7)
        if p > 0:
            bl = 8 * (1 - p)
            fid = ctx.blur(bl) if bl >= 0.25 else ""
            sc = 0.98 + 0.02 * p
            cx, cy = W / 2, self.logo_y + self.logo_h / 2
            nombre = "claudetec--claro.svg" if self.oscuro else "claudetec.svg"
            s += (f'<g transform="translate({cx} {cy}) scale({sc:.4f}) translate({-cx} {-cy})">'
                  + logo(nombre, (W - self.logo_w) / 2, self.logo_y, self.logo_w, p, fid) + "</g>")
        q = prog(t, self.t_b + 0.5, 0.5)
        if q > 0:
            s += self.legal.svg(t, self.t_b + 0.5, 0.0, self.muted, ctx, dur=0.5, desenfoque=0, subir=6)
        return f'<g opacity="{fade_final:.3f}">{s}</g>'


TIPOS = {"titular": Titular, "trazo": Trazo, "foto": Foto, "notificaciones": Notificaciones,
         "codigo": Codigo, "cierre": Cierre}


# ---------------------------------------------------------------- reel
class Reel:
    def __init__(self, brief):
        self.brief = brief
        fondo = brief.get("fondo", "greige")
        if fondo not in FONDOS:
            raise SystemExit(f"Fondo «{fondo}» desconocido. Usa uno de: {', '.join(FONDOS)}.")
        self.escenas, self.inicios = [], []
        t = 0.0
        for i, d in enumerate(brief["escenas"]):
            if d.get("tipo") not in TIPOS:
                raise SystemExit(f"Escena {i + 1}: tipo «{d.get('tipo')}» desconocido. Tipos: {', '.join(TIPOS)}.")
            if d["tipo"] == "cierre":
                for k in ("life", "life_ancho", "life_posicion", "life_placa"):
                    if k in brief and k not in d:
                        d = dict(d, **{k: brief[k]})
            e = TIPOS[d["tipo"]](d, fondo, 0.3 if i == 0 else 0.38)
            self.escenas.append(e)
            self.inicios.append(t)
            t += e.dur
        self.total = t

    def escena_en(self, t):
        i = 0
        for k, ini in enumerate(self.inicios):
            if t >= ini:
                i = k
        return i

    def svg(self, t, escala=1.0):
        ctx = Ctx()
        i = self.escena_en(t)
        e = self.escenas[i]
        local = t - self.inicios[i]
        if i > 0 and local < TRANS and e.d.get("transicion", "empuje") != "corte":
            a = self.escenas[i - 1]
            p = EASE(local / TRANS)
            ta = a.dur + local
            if e.d.get("transicion", "empuje") == "fundido":
                cuerpo = e.dibujar_todo(local, ctx) + f'<g opacity="{1 - p:.3f}">{a.dibujar_todo(ta, ctx)}</g>'
            else:
                mb = 14 * math.sin(math.pi * p)
                f = f' filter="url(#{ctx.blur(mb, True)})"' if mb >= 0.5 else ""
                cuerpo = (f'<g transform="translate({-p * W:.1f} 0)"{f}>{a.dibujar_todo(ta, ctx)}</g>'
                          f'<g transform="translate({(1 - p) * W:.1f} 0)"{f}>{e.dibujar_todo(local, ctx)}</g>')
        else:
            cuerpo = e.dibujar_todo(local, ctx)
        defs = "".join(ctx.defs.values())
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{round(W * escala)}" height="{round(H * escala)}" '
                f'viewBox="0 0 {W} {H}"><defs>{defs}</defs>{cuerpo}</svg>')

    def cajas_texto(self):
        """Cajas de texto por escena, ya con el zoom máximo aplicado (para revisar zonas seguras)."""
        out = []
        for e, ini in zip(self.escenas, self.inicios):
            zmax = e.zoom(e.dur + TRANS)
            for x, y, w, h, txt, con_zoom in e.cajas:
                if con_zoom:
                    x = W / 2 + (x - W / 2) * zmax
                    y = CENTRO_Y + (y - CENTRO_Y) * zmax
                    w, h = w * zmax, h * zmax
                out.append((e.tipo, x, y, w, h, txt))
        return out


def elementos(reel):
    """Todo lo que se dibuja encima del fondo, con su caja final: (escena, clase, x, y, w, h, etiqueta).

    clase: texto, pildora, clawd o life. Las cajas con zoom ya traen el zoom máximo de la escena.
    """
    out = []
    for i, e in enumerate(reel.escenas):
        zmax = e.zoom(e.dur + TRANS)
        for x, y, w, h, txt, con_zoom in e.cajas:
            if con_zoom:
                x = W / 2 + (x - W / 2) * zmax
                y = CENTRO_Y + (y - CENTRO_Y) * zmax
                w, h = w * zmax, h * zmax
            out.append((i, "texto", x, y, w, h, txt))
        for clase, x, y, w, h, etq, con_zoom in e.otros:
            out.append((i, clase, x, y, w, h, etq))
    return out


def mascara(reel, t, escala=0.5):
    """Cuadro sin fondo ni fotos (RGBA): solo lo que va encima. Sirve para medir zonas seguras en píxeles."""
    global MASCARA
    antes, MASCARA = MASCARA, True
    try:
        return png(reel.svg(t, escala))
    finally:
        MASCARA = antes


def png(svg):
    import resvg_py
    # Ojo: no pasar skip_system_fonts=True; deja el texto en blanco.
    return bytes(resvg_py.svg_to_bytes(svg_string=svg, font_dirs=[FUENTES]))


def ffmpeg_bin():
    ff = shutil.which("ffmpeg")
    if ff:
        return ff
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise SystemExit("Falta ffmpeg. Instálalo o corre: python3 -m pip install imageio-ffmpeg")


_REEL = None
_ESCALA = 1.0


def _cuadro(t):
    return png(_REEL.svg(t, _ESCALA))


def tiempos_hoja(reel):
    """Momentos para la hoja de cuadros: cada escena a media entrada y ya asentada; máximo 8."""
    ts = []
    for e, ini in zip(reel.escenas, reel.inicios):
        ts.append((ini + min(0.9, e.dur * 0.3), e.tipo))
        ts.append((ini + e.dur * 0.82 if e.tipo != "cierre" else ini + e.dur - 0.7, e.tipo))
    if len(ts) > 8:
        # quita primero los de media entrada de escenas centrales
        medios = [k for k in range(2, len(ts) - 2, 2)]
        while len(ts) > 8 and medios:
            ts.pop(medios.pop())
    return ts


def hoja(cuadros, salida):
    from PIL import Image, ImageDraw
    n = len(cuadros)
    cols = 4 if n > 6 else 3
    filas = math.ceil(n / cols)
    tw, th, pad, pie = 270, 480, 16, 34
    hoja = Image.new("RGB", (cols * tw + (cols + 1) * pad, filas * (th + pie) + (filas + 1) * pad), "#f2efe8")
    dr = ImageDraw.Draw(hoja)
    f = fuente_pil("sans", 500, 18)
    for k, (t, tipo, data) in enumerate(cuadros):
        im = Image.open(io.BytesIO(data)).convert("RGB").resize((tw, th), Image.LANCZOS)
        d2 = ImageDraw.Draw(im)
        for yy in (ZONA_SUP, ZONA_INF):          # zona segura de Reels, solo como guía
            y = yy * th / H
            for x in range(0, tw, 8):
                d2.line([(x, y), (x + 4, y)], fill="#c0392b", width=1)
        c, r = k % cols, k // cols
        x, y = pad + c * (tw + pad), pad + r * (th + pie + pad)
        hoja.paste(im, (x, y))
        dr.text((x + 2, y + th + 8), f"{t:4.1f} s · {tipo}", font=f, fill="#141413")
    hoja.save(salida)


def render(brief, salida, preview=False, con_hoja=True, crf=22):
    global _REEL, _ESCALA
    from multiprocessing import get_context
    _REEL = Reel(brief)
    _ESCALA = 0.5 if preview else 1.0
    fps = 15 if preview else FPS
    n = round(_REEL.total * fps)
    tiempos = [k / fps for k in range(n)]
    marcas = {}
    if con_hoja:
        for t, tipo in tiempos_hoja(_REEL):
            k = min(n - 1, round(t * fps))
            marcas[k] = (k / fps, tipo)
    cmd = [ffmpeg_bin(), "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "png",
           "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", str(crf), "-preset", "medium",
           "-r", str(fps), "-movflags", "+faststart", "-an", salida]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    elegidos = []
    with get_context("fork").Pool(max(1, (os.cpu_count() or 2))) as pool:
        for k, data in enumerate(pool.imap(_cuadro, tiempos, chunksize=3)):
            proc.stdin.write(data)
            if k in marcas:
                elegidos.append((marcas[k][0], marcas[k][1], data))
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg falló al armar el MP4.")
    if con_hoja and elegidos:
        hoja(elegidos, os.path.splitext(salida)[0] + "-cuadros.png")
    return _REEL


def main():
    ap = argparse.ArgumentParser(description="Brief JSON -> reel vertical de ClaudeTec (MP4).")
    ap.add_argument("brief")
    ap.add_argument("salida")
    ap.add_argument("--preview", action="store_true", help="mitad de tamaño y 15 fps, para revisar rápido")
    ap.add_argument("--fotograma", type=float, metavar="SEG", help="exporta solo el cuadro de ese segundo como PNG")
    ap.add_argument("--sin-cuadros", action="store_true", help="no guardar la hoja de cuadros")
    ap.add_argument("--crf", type=int, default=22, help="calidad H.264 (más alto = archivo más chico); 20–26")
    ap.add_argument("--life", metavar="PNG", help="ruta al bloque LiFE (versión negra); gana sobre el campo «life» del brief")
    a = ap.parse_args()
    brief = json.load(open(a.brief, encoding="utf-8"))
    if a.life:
        brief["life"] = a.life
    if a.fotograma is not None:
        r = Reel(brief)
        with open(a.salida, "wb") as fh:
            fh.write(png(r.svg(a.fotograma, 0.5 if a.preview else 1.0)))
        print(f"Cuadro {a.fotograma:.2f} s de {r.total:.1f} s -> {a.salida}")
        return
    r = render(brief, a.salida, a.preview, not a.sin_cuadros, a.crf)
    mb = os.path.getsize(a.salida) / 1e6
    print(f"{a.salida}: {r.total:.1f} s, {len(r.escenas)} escenas, {mb:.2f} MB")


if __name__ == "__main__":
    main()
