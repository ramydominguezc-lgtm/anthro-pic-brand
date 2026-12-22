#!/usr/bin/env python3
"""Convierte un brief JSON en un reel vertical de ClaudeTec (MP4 1080x1920, 30 fps, sin audio).

    python3 scripts/reel.py brief.json salida.mp4            # render final
    python3 scripts/reel.py brief.json salida.mp4 --preview  # mitad de tamaño, 15 fps
    python3 scripts/reel.py brief.json cuadro.png --fotograma 2.4   # un solo cuadro

Cada cuadro se arma como SVG en Python y se rasteriza con resvg (resvg-py); los
cuadros se juntan con ffmpeg (H.264, yuv420p). Junto al MP4 se guarda una hoja
de cuadros (<salida>-cuadros.png) para revisar el reel de un vistazo.

Tipos de escena: titular, foto, notificaciones, codigo, trazo, cierre, y las listas
y recursos de los reels largos: pasos (un paso por pantalla), carpetas (una carpeta
con pestaña por elemento), camino (línea de tiempo o lista que se palomea), pila
(hojas que se apilan en un marco) y ventana (foto o clip en una tarjeta); para piezas serias,
grafica (figura de datos con marco greige, tarjeta marfil y pie en dos niveles) y hallazgos
(resultados sin «1. 2. 3.»); y postal, la felicitación del tema navidad.
El brief acepta "tema": "navidad" con "variante" tarjeta o terminal (sin nieve).
Cualquier escena acepta "clawd" (la mascota en pixel art, con su animación por
cuadros y, en temporada, "accesorio": "gorro") y "nieve"; el brief acepta "life"
(el bloque LiFE, fijo en el cierre). foto y ventana aceptan clips de video.
Las reglas de movimiento (palabra por palabra, curva sin rebote, trazo que se
dibuja, zoom lento, empuje de 0.4 s, cierre en dos tiempos) viven aquí y no se
cambian desde el brief: el brief solo trae texto, fondo, fotos y duraciones.
"""
import argparse, base64, io, json, math, os, shutil, subprocess, sys
from functools import lru_cache
from xml.sax.saxutils import escape

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixelanim          # animaciones de pixel art por cuadros (copia idéntica de la de claudetec-posts)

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
# figuras de datos (Índice Económico y blog de Ciencia de Anthropic, 2026; investigacion/serios.md)
MARCO_FIG, TARJETA_FIG = "#e8e5dc", "#faf9f5"
EJE, TXT_EJE, REJILLA, BANDA = "#73726d", "#63625e", "#e6e4dd", "#efebe3"
DATO, DATO_2, DATO_GRIS, DATO_TENUE, ERROR = "#eb6834", "#4a8fde", "#73726d", "#cfcbc2", "#3d3d3a"
FONDOS["figura"] = MARCO_FIG
# temporada (felicitación de dic 2025 y «gift.txt» / «santa-clawd» de Claude)
NAV_SALVIA, NAV_ONDA, NAV_TARJETA = "#728a5a", "#86a06d", "#f6f6f0"
TERM_FONDO, TERM_BARRA, TERM_TITULO, TERM_TENUE = "#1e1e1c", "#3d3d3b", "#8a877f", "#a9a69d"
NAV_VERDE, NAV_VERDE_CLARO, NAV_ROSA = "#427260", "#6fa58c", "#b86a80"
ESCALA_TARJETA_MIN = 0.9    # tema tarjeta: solo si algo no cabe dentro de la tarjeta se encoge, y nunca más que esto
AIRE_TARJETA = 24           # aire mínimo entre el contenido y el canto de la tarjeta marfil
LEGAL = "Grupo estudiantil independiente. No es una organización oficial de Anthropic ni del Tec de Monterrey."

FAMILIA = {"serif": "Claudetec Serif", "sans": "Claudetec Sans", "mono": "Claudetec Mono"}
ARCHIVO = {
    ("serif", 400): "newsreader-latin-400-normal.ttf", ("serif", 500): "newsreader-latin-500-normal.ttf",
    ("serif", 600): "newsreader-latin-600-normal.ttf",
    ("sans", 400): "dm-sans-latin-400-normal.ttf", ("sans", 500): "dm-sans-latin-500-normal.ttf",
    ("sans", 600): "dm-sans-latin-600-normal.ttf",
    ("mono", 400): "dm-mono-latin-400-normal.ttf", ("mono", 500): "dm-mono-latin-500-normal.ttf",
}

DURACION_DEF = {"titular": 3.0, "foto": 3.0, "notificaciones": 4.0, "codigo": 4.0, "trazo": 3.0, "cierre": 4.5,
                "camino": 6.5, "pila": 6.5, "ventana": 4.0}
VIDEO_EXT = (".mp4", ".mov", ".webm", ".m4v")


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
            for p in palabras:
                if out and p[0] in ",.;:!?)»" and not neg:
                    # la puntuación que sigue a una palabra en negrita («**pregunte**, no») no queda suelta
                    out[-1] = (out[-1][0] + p, out[-1][1])
                else:
                    out.append((p, neg))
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


def recorte(w, h, ow, oh, foco_x, foco_y):
    """Caja (x0, y0, x1, y1) que recorta una imagen w x h a la proporción ow:oh (cubrir), centrada en el foco."""
    obj = ow / oh
    if w / h > obj:
        nw = h * obj
        x = clamp(foco_x * w - nw / 2, 0, w - nw)
        return int(x), 0, int(x + nw), h
    nh = w / obj
    y = clamp(foco_y * h - nh / 2, 0, h - nh)
    return 0, int(y), w, int(y + nh)


def es_video(r):
    return str(r).lower().endswith(VIDEO_EXT)


@lru_cache(maxsize=None)
def foto_b64(ruta, foco_x=0.5, foco_y=0.5, ow=W, oh=H):
    """Recorta la foto a ow:oh (cubrir) y la deja en ow x oh como JPEG."""
    from PIL import Image
    im = Image.open(ruta_foto(ruta)).convert("RGB")
    im = im.crop(recorte(*im.size, ow, oh, foco_x, foco_y)).resize((ow, oh), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=88)
    return base64.b64encode(buf.getvalue()).decode()


@lru_cache(maxsize=None)
def video_b64(ruta, foco_x=0.5, foco_y=0.5, ow=W, oh=H):
    """Cuadros de un clip (a 30 fps) recortados a ow:oh, como JPEG en base64. Se decodifica una vez, antes del render."""
    import numpy as np
    from PIL import Image
    r = subprocess.run([ffmpeg_bin(), "-hide_banner", "-i", ruta_foto(ruta)], capture_output=True, text=True)
    import re as _re
    m = _re.search(r"Video: .*?, (\d{2,5})x(\d{2,5})", r.stderr)
    if not m:
        raise SystemExit(f"No puedo leer el video «{ruta}».")
    vw, vh = int(m.group(1)), int(m.group(2))
    x0, y0, x1, y1 = recorte(vw, vh, ow, oh, foco_x, foco_y)
    cmd = [ffmpeg_bin(), "-v", "error", "-i", ruta_foto(ruta), "-vf",
           f"fps={FPS},crop={x1 - x0}:{y1 - y0}:{x0}:{y0},scale={ow}:{oh}:flags=lanczos",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    datos = subprocess.run(cmd, capture_output=True).stdout
    n = ow * oh * 3
    out = []
    for k in range(len(datos) // n):
        im = Image.fromarray(np.frombuffer(datos[k * n:(k + 1) * n], dtype=np.uint8).reshape(oh, ow, 3))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=84)
        out.append(base64.b64encode(buf.getvalue()).decode())
    if not out:
        raise SystemExit(f"El video «{ruta}» no trae cuadros.")
    return tuple(out)


@lru_cache(maxsize=None)
def dims_medio(ruta):
    """(ancho, alto) de una foto o de un clip."""
    if es_video(ruta):
        import re as _re
        r = subprocess.run([ffmpeg_bin(), "-hide_banner", "-i", ruta_foto(ruta)], capture_output=True, text=True)
        m = _re.search(r"Video: .*?, (\d{2,5})x(\d{2,5})", r.stderr)
        if not m:
            raise SystemExit(f"No puedo leer el video «{ruta}».")
        return int(m.group(1)), int(m.group(2))
    from PIL import Image
    with Image.open(ruta_foto(ruta)) as im:
        return im.size


def foto_a_ventana(d, tema):
    """Una «foto» a sangre se pasa sola a «ventana» cuando a sangre se vería mal: con el tema navidad (la foto
    taparía el marco) o con un clip horizontal (en 9:16 se amplía casi 3 veces y se ve blando). El pie de foto pasa a
    titular de la ventana y la píldora a su línea de abajo. «"a_sangre": true» lo impide. Devuelve (dict, motivo)."""
    if d.get("tipo") != "foto" or d.get("a_sangre"):
        return d, None
    ruta = d.get("foto") or d.get("video")
    w, h = dims_medio(ruta)
    horizontal = w > h * 1.05
    if tema:
        motivo = "tema navidad: la foto va dentro de la tarjeta"
    elif es_video(ruta) and horizontal:
        motivo = f"clip horizontal ({w}x{h}): a sangre se vería blando"
    else:
        return d, None
    n = {k: v for k, v in d.items() if k not in ("tipo", "foto", "video", "texto", "pildora", "tamano")}
    n.setdefault("duracion", d.get("duracion") or DURACION_DEF["foto"])
    n.update(tipo="ventana", medio=ruta, proporcion=d.get("proporcion", "3:2" if horizontal else "4:5"), _de_foto=True)
    if d.get("texto"):
        n["titulo"] = d["texto"]
    if d.get("pildora"):
        n["texto"] = d["pildora"]
    return n, motivo


class Medio:
    """Foto o clip de video recortado a un tamaño; cuadro(t) da el JPEG en base64 de ese momento (el clip no se repite: al acabarse se queda en su último cuadro y el zoom lento sigue)."""

    def __init__(self, ruta, foco_x=0.5, foco_y=0.5, ow=W, oh=H, inicio=0.0):
        self.video = es_video(ruta)
        self.ow, self.oh, self.inicio = ow, oh, float(inicio)
        if self.video:
            self.cuadros = video_b64(ruta, foco_x, foco_y, ow, oh)
        else:
            self.cuadros = (foto_b64(ruta, foco_x, foco_y, ow, oh),)

    def cuadro(self, t):
        if len(self.cuadros) == 1:
            return self.cuadros[0]
        k = int(max(0.0, t + self.inicio) * FPS)
        return self.cuadros[min(k, len(self.cuadros) - 1)]


# ---------------------------------------------------------------- nieve
def nieve_svg(t, oscuro, n=16, celda=7):
    """Copos de pixel art (cruz de 5 celdas o un punto de 2x2) que caen despacio, con un vaivén leve. Deterministas."""
    color = CREMA if oscuro else BLANCO
    partes = []
    for k in range(n):
        h1 = (k * 7919 + 104729) % 1000 / 1000
        h2 = (k * 3571 + 7907) % 1000 / 1000
        h3 = (k * 2711 + 6151) % 1000 / 1000
        vel = 34 + 26 * h3
        x = 40 + h1 * (W - 80) + 14 * math.sin(t * 1.4 + k)
        y = (h2 * (H + 120) + vel * t) % (H + 120) - 60
        x, y = round(x / celda) * celda, round(y / celda) * celda
        op = 0.55 + 0.35 * h3
        if k % 3 == 0:              # cruz
            c = celda
            partes.append(f'<path d="M{x} {y - c}h{c}v{c}h{c}v{c}h{-c}v{c}h{-c}v{-c}h{-c}v{-c}h{c}z" fill="{color}" opacity="{op:.2f}"/>')
        else:                       # punto
            partes.append(f'<rect x="{x}" y="{y}" width="{celda}" height="{celda}" fill="{color}" opacity="{op:.2f}"/>')
    return "".join(partes)


# ---------------------------------------------------------------- Clawd
POSES_FONDO_CLARO = {"bandera"}     # asta y damero negros: se pierden sobre tinta


GORRO = [                   # gorro de temporada (como el «santa-clawd» de Claude, dic 2025), en unidades del dibujo
    "W.........",
    ".RRR......",
    ".RRRRRR...",
    ".RRRRRRRR.",
    "WWWWWWWWWW",
]
GORRO_COLOR = {"R": (200, 55, 45, 255), "W": (251, 250, 247, 255)}
POSES_CON_GORRO = {"base", "caminando", "saltando"}


def poner_gorro(cuadros):
    """Pinta el gorro sobre la cabeza de cada cuadro (sin tocar a Clawd) y agrega arriba el margen que haga falta."""
    import numpy as np
    def cabeza(a):
        coral = (a[..., 3] > 128) & (a[..., 0] > 150) & (a[..., 1] < 150)
        filas = np.nonzero(coral.any(axis=1))[0]
        y = filas.min()
        cols = np.nonzero(coral[y])[0]
        return y, cols.min(), cols.max() + 1
    datos = [cabeza(a) for a in cuadros]
    u = max(1, round((datos[0][2] - datos[0][1]) / 8))     # una unidad del dibujo, en celdas
    alto = len(GORRO) * u
    pad = max(0, max(alto - y for y, _, _ in datos))
    out = []
    for a, (y, x1, x2) in zip(cuadros, datos):
        b = np.zeros((a.shape[0] + pad, a.shape[1], 4), dtype=np.uint8)
        b[pad:] = a
        y0, x0 = y + pad - alto, x1 - u
        for fi, fila in enumerate(GORRO):
            for ci, ch in enumerate(fila):
                if ch in GORRO_COLOR:
                    yy, xx = y0 + fi * u, x0 + ci * u
                    b[max(0, yy):yy + u, max(0, xx):min(b.shape[1], xx + u)] = GORRO_COLOR[ch]
        out.append(b)
    return out, pad


@lru_cache(maxsize=None)
def pose_clawd(pose, accesorio=None):
    """Carga una pose de assets/clawd/: pose.json y sus cuadros a 1 px por celda (arreglos RGBA).

    accesorio «gorro»: el gorro de temporada pintado sobre la cabeza (solo base, caminando y saltando)."""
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
    if accesorio:
        if accesorio != "gorro":
            raise SystemExit(f"Accesorio de Clawd «{accesorio}» desconocido. Hay: gorro.")
        if pose not in POSES_CON_GORRO:
            raise SystemExit(f"El gorro va con {', '.join(sorted(POSES_CON_GORRO))}; «{pose}» trae otra cosa en la cabeza.")
        cuadros, pad = poner_gorro(cuadros)
        info = dict(info)
        x, y, cw, ch = info["cuerpo"]
        info["cuerpo"] = [x, y + pad, cw, ch]
    return info, cuadros


@lru_cache(maxsize=None)
def cuadro_clawd_b64(pose, i, factor, accesorio=None):
    """Cuadro i de la pose subido a `factor` px por celda con vecino más cercano, como PNG en base64."""
    import numpy as np
    from PIL import Image
    c = pose_clawd(pose, accesorio)[1][i]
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
    info, cuadros = pose_clawd(d.get("pose", "base"), d.get("accesorio"))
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
        self.accesorio = d.get("accesorio")
        self.info, cuadros = pose_clawd(self.pose, self.accesorio)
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
                f'image-rendering="optimizeSpeed" href="data:image/png;base64,{cuadro_clawd_b64(self.pose, i, self.factor, self.accesorio)}"/>')


def alto_anim(d):
    """Alto en px de una animación suelta con esa configuración (para reservarle sitio bajo el titular)."""
    if not d:
        return 0
    if isinstance(d, str):
        d = {"ruta": d}
    if d.get("posicion", "bajo-titulo") != "bajo-titulo":
        return 0
    cw, ch = pixelanim.medidas(d["ruta"], tuple(d["recorte"]) if d.get("recorte") else None)
    s = int(d.get("escala") or max(1, round(W * float(d.get("ancho", 0.22)) / cw)))
    return ch * s


class AnimSuelta:
    """Animación de pixel art suelta sobre una escena (campo «animacion»): un icono que se mueve (cohete, sobre,
    reloj…) chico, en una esquina, bajo el titular o parado en el canto de un objeto, como Clawd. Corre en bucle a su
    propio ritmo desde que entra (o desde el cuadro «inicio»; «hasta» la detiene en ese cuadro). Siempre a una escala
    entera con vecino más cercano y en píxeles enteros."""

    def __init__(self, d, escena):
        if isinstance(d, str):
            d = {"ruta": d}
        self.d, self.e = d, escena
        self.ruta = d["ruta"]
        self.an = pixelanim.cargar(self.ruta)
        self.recorte = tuple(d["recorte"]) if d.get("recorte") else None
        cw, ch = pixelanim.medidas(self.ruta, self.recorte)
        self.s = int(d.get("escala") or max(1, round(W * float(d.get("ancho", 0.22)) / cw)))
        self.w, self.h = cw * self.s, ch * self.s
        self.posicion = d.get("posicion", escena.posicion_clawd())
        self.entra = float(d.get("entra", escena.entrada_clawd()))
        self.sale = d.get("sale", escena.salida_clawd())
        self.anclado = False
        if "x" in d and "y" in d:
            self.x, self.y = float(d["x"]), float(d["y"])
        elif self.posicion == "repisa":
            rep = escena.repisa()
            if rep is None:
                raise SystemExit(f"Escena {escena.tipo}: no tiene un objeto con canto para «repisa». Usa una esquina.")
            x1, x2, ytop = rep
            self.x = x2 - self.w - 70 if d.get("lado", "derecha") == "derecha" else x1 + 70
            self.y = ytop - self.h
            self.anclado = True
        elif self.posicion == "bajo-titulo":
            self.x, self.y = (W - self.w) / 2, escena.bajo_titulo() + 70
        elif self.posicion in Clawd.ESQUINAS:
            v, hz = self.posicion.split("-")
            self.y = ZONA_SUP + 50 if v == "arriba" else ZONA_INF - 50 - self.h
            self.x = MARGEN if hz == "izquierda" else W - MARGEN - self.w
        else:
            raise SystemExit(f"Posición de la animación «{self.posicion}» desconocida: usa {', '.join(Clawd.ESQUINAS)}, "
                             "repisa, bajo-titulo o x/y.")
        self.x, self.y = round(self.x), round(self.y)

    def caja(self):
        if self.anclado:
            z = self.e.zoom(self.e.dur + TRANS)
            bx, by = self.x + self.w / 2, self.y + self.h
            bx, by = W / 2 + (bx - W / 2) * z, CENTRO_Y + (by - CENTRO_Y) * z
            return (bx - self.w / 2, by - self.h - 24, self.w, self.h + 20)
        return (self.x, self.y, self.w, self.h + 24)

    def svg(self, t):
        p = prog(t, self.entra, 0.6)
        if p <= 0.001:
            return ""
        op, dy = p, 24 * (1 - p)
        if self.anclado:
            dy = -dy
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
        i = self.an.cuadro_en(t - self.entra, self.d.get("inicio"), self.d.get("hasta"))
        b64 = pixelanim.png_b64(self.ruta, i, self.s, self.recorte, None)
        return (f'<image x="{round(x)}" y="{round(y + dy)}" width="{self.w}" height="{self.h}" opacity="{op:.3f}" '
                f'image-rendering="optimizeSpeed" href="data:image/png;base64,{b64}"/>')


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
        self.dur = float(d.get("duracion") or self.duracion_def(d))
        self.nieve = bool(d.get("nieve"))
        # tema de temporada (ver «Navidad» en SKILL.md): cambia el fondo de toda escena menos «foto»
        self.variante = None
        if d.get("tema") == "navidad" and self.tipo != "foto":
            self.variante = d.get("variante", "tarjeta")
            if self.variante not in ("tarjeta", "terminal"):
                raise SystemExit(f"tema navidad: variante «{self.variante}» desconocida (tarjeta o terminal).")
        if self.variante == "tarjeta":
            self.fondo = NAV_TARJETA
        elif self.variante == "terminal":
            self.fondo = TERM_FONDO
        else:
            self.fondo = FONDOS.get(d.get("fondo", fondo), FONDOS["greige"])
        self.oscuro = self.fondo in (TINTA, TERM_FONDO)
        self.tinta = CREMA if self.oscuro else TINTA
        self.muted = "#a8a59c" if self.oscuro else MUTED
        # color de los trazos a mano y las palomitas: naranja de marca, o el acento del tema
        self.acento = {"tarjeta": NAV_SALVIA, "terminal": NAV_ROSA}.get(self.variante, NARANJA)
        # tema tarjeta: el texto va a tamaño normal (la tarjeta deja 48 px de marco a los lados); solo se encoge la
        # escena que no quepa dentro de la tarjeta, lo justo (ver escala_tarjeta)
        self.escala = 1.0
        self.t0 = t0
        self.cajas = []     # cajas de texto en coordenadas del lienzo, sin zoom: (x, y, w, h, texto, con_zoom)
        self.otros = []     # lo demás que no puede caer en zona tapada: (clase, x, y, w, h, etiqueta, con_zoom)
        self.armar()
        self.clawd = Clawd(self.d["clawd"], self) if self.d.get("clawd") else None
        if self.clawd:
            self.otros.append(("clawd", *self.clawd.caja(), f"Clawd {self.clawd.pose}", False))
        self.anim = AnimSuelta(self.d["animacion"], self) if self.d.get("animacion") else None
        if self.anim:
            self.otros.append(("animacion", *self.anim.caja(), f"animación {self.anim.an.nombre}", False))
        if self.variante == "tarjeta":
            self.escala = self.escala_tarjeta()

    def escala_tarjeta(self):
        """Escala de la escena dentro de la tarjeta marfil: 1.0 si todo cabe con AIRE_TARJETA de aire a los lados
        (casi siempre, porque el contenido va a 90 px del borde y la tarjeta a 48); si no, lo justo para que quepa."""
        zmax = self.zoom(self.dur + TRANS)
        xs = []
        for x, y, w, h, _, con_zoom in self.cajas:
            if con_zoom:
                x, w = W / 2 + (x - W / 2) * zmax, w * zmax
            xs += [x, x + w]
        for clase, x, y, w, h, _, con_zoom in self.otros:
            if clase != "life":
                xs += [x, x + w]
        if not xs:
            return 1.0
        izq, der = TARJETA_NAV[0] + AIRE_TARJETA, W - TARJETA_NAV[0] - AIRE_TARJETA
        s = 1.0
        if min(xs) < izq:
            s = min(s, (W / 2 - izq) / (W / 2 - min(xs)))
        if max(xs) > der:
            s = min(s, (der - W / 2) / (max(xs) - W / 2))
        return max(ESCALA_TARJETA_MIN, round(s, 4))

    def duracion_def(self, d):
        return DURACION_DEF[d["tipo"]]

    def momentos(self):
        """Momentos (locales) para la hoja de cuadros: (segundo, prioridad); 0 = asentado, 1 = a media entrada."""
        return [(min(0.9, self.dur * 0.3), 1), (self.dur * 0.82, 0)]

    def fondo_svg(self, t):
        """Fondo plano; con «nieve», unos copos de pixel art que caen despacio (detrás de todo). Con el tema
        navidad, el marco de la variante (tarjeta marfil sobre salvia con ondas, o terminal con borde punteado)."""
        if MASCARA:
            return ""
        if self.variante:
            return fondo_navidad(self.variante, t, self.dur)
        return f'<rect width="{W}" height="{H}" fill="{self.fondo}"/>' + (nieve_svg(t, self.oscuro) if self.nieve else "")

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
        """Capa fija encima de todo: Clawd y la animación suelta (fuera del zoom lento: el pixel art no se escala)."""
        return (self.clawd.svg(t) if self.clawd else "") + (self.anim.svg(t) if self.anim else "")

    def encima_fijo(self, t, ctx):
        """Lo que no se encoge con el tema (el bloque LiFE del cierre)."""
        return ""

    def dibujar_todo(self, t, ctx):
        if self.variante == "tarjeta":
            # lo que cruza el cuadro (el lazo del trazo) se recorta en el canto de la tarjeta, como en la felicitación
            mx, my = TARJETA_NAV
            ctx.extra("cnav", f'<clipPath id="cnav"><rect x="{mx}" y="{my}" width="{W - 2 * mx}" height="{H - 2 * my}" '
                              f'rx="18"/></clipPath>')
            s = self.escala
            tr = f"translate({W / 2:.1f} {CENTRO_Y:.1f}) scale({s:.4f}) translate({-W / 2:.1f} {-CENTRO_Y:.1f})"
            return (self.fondo_svg(t) + f'<g clip-path="url(#cnav)"><g transform="{tr}">{self.capa(t, ctx)}'
                    f'{self.encima(t, ctx)}</g></g>' + self.encima_fijo(t, ctx))
        return self.dibujar(t, ctx) + self.encima(t, ctx) + self.encima_fijo(t, ctx)

    def armar(self):
        pass

    def zoom(self, t):
        # en escenas de más de 5 s el zoom lento sigue el mismo ritmo en vez de diluirse (nada se queda quieto)
        total = self.zoom_total * max(1.0, self.dur / 5.0)
        return 1 + total * max(t, 0) / self.dur

    def contenido(self, t, ctx):
        return ""

    def fijo(self, t, ctx):
        """Capa que no lleva el zoom lento (texto sobre foto, por ejemplo)."""
        return ""

    def capa(self, t, ctx):
        """Todo lo que va sobre el fondo: el contenido con su zoom lento y la capa fija."""
        z = self.zoom(t)
        tr = f"translate({W / 2:.1f} {CENTRO_Y:.1f}) scale({z:.5f}) translate({-W / 2:.1f} {-CENTRO_Y:.1f})"
        return f'<g transform="{tr}">{self.contenido(t, ctx)}</g>{self.fijo(t, ctx)}'

    def dibujar(self, t, ctx):
        return self.fondo_svg(t) + self.capa(t, ctx)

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
        an = d.get("animacion")
        if an and isinstance(an, dict) and an.get("posicion") == "bajo-titulo":
            alto += 70 + alto_anim(an)           # titular y animación forman un grupo centrado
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
            while b < len(titulo) and titulo[b] in ",.;:!?)»":    # «**engaña**?»: el signo va con la palabra
                b += 1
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
        y = self.tit.bottom + 170          # el rizo sube ~140 px: así no toca la última línea de la frase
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
            trazo = (f'<path d="{self.d_path}" fill="none" stroke="{self.acento}" stroke-width="10" stroke-linecap="round" '
                     f'stroke-linejoin="round" stroke-dasharray="{self.largo:.1f} {self.largo + 10:.1f}" '
                     f'stroke-dashoffset="{off:.1f}"/>')
        ini_txt = self.t0 + (0.55 if self.forma == "lazo" else -0.1)
        if self.forma == "circulo":
            # primero la frase y luego el círculo alrededor de la palabra clave
            ini_txt = self.t0
            p = prog(t, self.tit.fin(self.t0, 0.14) + 0.05, 0.9, SUAVE)
            off = self.largo * (1 - p)
            trazo = "" if p <= 0 else (
                f'<path d="{self.d_path}" fill="none" stroke="{self.acento}" stroke-width="8" stroke-linecap="round" '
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
        self.medio = Medio(d.get("foto") or d["video"], float(d.get("foco_x", 0.5)), float(d.get("foco_y", 0.5)),
                           inicio=float(d.get("inicio_video", 0)))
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
                                f'href="data:image/jpeg;base64,{self.medio.cuadro(t)}"/></g>')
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
    PX_COMODO = 42  # hasta aquí se achica la letra antes de partir líneas
    PX_MIN = 34     # nunca más chico (a 1080 de ancho)
    MAX_LINEAS = 6  # renglones, contando las continuaciones

    def _partir(self, originales, limite):
        """Ajusta self.px y devuelve (renglones, índices de continuación) para que todo quepa en «limite» px."""
        largo = max(len(l) for l in originales)
        while (largo + 1.5) * medir("M", "mono", 400, self.px) > limite and self.px > self.PX_COMODO:
            self.px -= 2
        cab = int(limite / medir("M", "mono", 400, self.px) - 1.5)
        out, cont = [], set()
        for l in originales:
            if len(l) <= cab:
                out.append(l)
                continue
            primera, resto = True, l
            while resto:
                ancho = cab if primera else cab - 2
                if len(resto) <= ancho:
                    corte = len(resto)
                else:
                    corte = resto.rfind(" ", 0, ancho + 1)
                    barra = resto.rfind("/", 0, ancho) + 1      # una ruta o URL se parte después de una «/»
                    if barra > corte and barra > ancho // 2 and resto[barra - 2].isalnum():
                        corte = barra
                    if 0 < len(resto) - corte <= 6:      # sin huérfanas: «Termodinámica / I» se parte antes
                        antes = resto.rfind(" ", 0, corte)
                        if antes > ancho // 3:
                            corte = antes
                    if corte <= ancho // 3:
                        corte = ancho          # palabra muy larga: se corta seco
                trozo, resto = resto[:corte].rstrip(), resto[corte:].lstrip()
                if not primera:
                    cont.add(len(out))
                    trozo = "  " + trozo
                out.append(trozo)
                primera = False
        return out, cont

    def armar(self):
        d = self.d
        self.estilo = d.get("estilo", "terminal")
        originales = d["lineas"][:5]
        self.px = int(d.get("tamano", 44 if d.get("titulo") else (48 if self.estilo == "terminal" else 58)))
        limite = 920 - 2 * 56 if self.estilo == "terminal" else 940
        # Líneas largas: primero se achica la letra hasta PX_COMODO; si aún no cabe, la línea se parte en palabras
        # (la continuación va con sangría de 2 espacios) y, solo si así pasan de MAX_LINEAS, se baja hasta PX_MIN.
        # Nunca queda por debajo de PX_MIN (34 px a 1080 de ancho, lo mínimo que se lee en un teléfono).
        self.lineas, self.cont = self._partir(originales, limite)
        while len(self.lineas) > self.MAX_LINEAS and self.px > self.PX_MIN:
            self.px -= 2
            self.lineas, self.cont = self._partir(originales, limite)
        if len(self.lineas) > self.MAX_LINEAS:
            raise SystemExit(f"Escena codigo: las líneas no caben a {self.PX_MIN} px ni partidas en "
                             f"{self.MAX_LINEAS} renglones; acórtalas o pártelas en dos escenas de código.")
        self.cw = medir("M", "mono", 400, self.px)
        self.lh = round(self.px * 1.6)
        largo = max(len(l) for l in self.lineas)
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
        for i, l in enumerate(self.lineas):
            marcas.append(t)
            sigue = (i + 1) in self.cont
            t += len(l) * self.VEL + (0.0 if sigue else self.PAUSA)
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
        if self.variante == "terminal":
            col_clave = NAV_VERDE_CLARO      # tema navidad, terminal: la clave en verde apagado, como «gift.txt»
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
                k = -1 if i in self.cont else l.find(": ")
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
        elif d.get("animacion") and alto_anim(d["animacion"]):
            self.frase.colocar_arriba(CENTRO_Y - 40 - (self.frase.alto + 70 + alto_anim(d["animacion"])) / 2)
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

    def encima_fijo(self, t, ctx):
        s = ""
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


# ---------------------------------------------------------------- listas y recursos nuevos
PASTELES = ["#ebc9b9", "#cdcada", "#bcd3cb", "#c5d3de", "#e3dad0"]     # arcilla, lavanda, salvia, azul, greige


def mezcla(c1, c2, a):
    """Color c1 al `a` sobre c2 (para tonos claros del mismo fondo)."""
    x = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    y = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x[k] * a + y[k] * (1 - a)):02x}" for k in range(3))


def texto_svg(x, y, txt, fam, peso, px, color, opacidad=1.0, ancla="start", extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FAMILIA[fam]}" font-weight="{peso}" font-size="{px}" '
            f'fill="{color}" opacity="{opacidad:.3f}" text-anchor="{ancla}"{extra}>{escape(txt)}</text>')


def trazo_parcial(d_path, largo, p, color, grosor, curva_extra=""):
    """Path que se dibuja solo (stroke-dashoffset), p de 0 a 1."""
    if p <= 0:
        return ""
    off = largo * (1 - p)
    return (f'<path d="{d_path}" fill="none" stroke="{color}" stroke-width="{grosor}" stroke-linecap="round" '
            f'stroke-linejoin="round" stroke-dasharray="{largo:.1f} {largo + 10:.1f}" stroke-dashoffset="{off:.1f}"{curva_extra}/>')


def palomita(cx, cy, r, p, color, grosor):
    """Palomita a mano dentro de un círculo o cuadro de radio r, que se dibuja sola (p de 0 a 1)."""
    pts = [(cx - 0.45 * r, cy + 0.02 * r), (cx - 0.12 * r, cy + 0.36 * r), (cx + 0.5 * r, cy - 0.38 * r)]
    d = f"M{pts[0][0]:.1f} {pts[0][1]:.1f} L{pts[1][0]:.1f} {pts[1][1]:.1f} L{pts[2][0]:.1f} {pts[2][1]:.1f}"
    largo = math.dist(pts[0], pts[1]) + math.dist(pts[1], pts[2])
    return trazo_parcial(d, largo, p, color, grosor)


class Pasos(Escena):
    """Un paso por pantalla. Arriba, la etiqueta de la guía y «Paso 2 de 4» con un riel de segmentos que se llena;
    al centro, un numeral serif enorme en un tono claro del fondo, el título del paso en serif (palabra por palabra)
    y una línea sans. Los pasos se reemplazan con un empuje de 0.45 s; el riel y la etiqueta no se mueven."""
    zoom_total = 0.0
    EMPUJE = 0.45
    NUM_PX = 420

    def duracion_def(self, d):
        return 0.4 + 3.6 * len(d["pasos"][:6])

    def armar(self):
        d = self.d
        self.items = d["pasos"][:6]
        n = self.n = len(self.items)
        if n < 2:
            raise SystemExit("Escena pasos: hacen falta al menos 2 pasos.")
        self.S = (self.dur - self.t0) / n
        self.ts = [self.t0 + i * self.S for i in range(n)]
        self.numeral = d.get("numeral", True)
        self.etq = d.get("titulo", "")
        self.y_etq = ZONA_SUP + 84
        self.y_riel = ZONA_SUP + 116
        self.caja(MARGEN, ZONA_SUP + 50, W - 2 * MARGEN, 76, self.etq or "riel de pasos")
        self.bloques = []
        for it in self.items:
            tit = Bloque(it["titulo"], "serif", int(d.get("tamano", 100)), 880, alinear="izquierda", x0=MARGEN,
                         max_lineas=3, px_min=64)
            txt = (Bloque(it["texto"], "sans", 42, 860, interlinea=1.35, alinear="izquierda", x0=MARGEN + 2,
                          max_lineas=3, px_min=32) if it.get("texto") else None)
            self.bloques.append((tit, txt))
        num_h = -fuente_pil("serif", 400, self.NUM_PX).getbbox("0123456789", anchor="ls")[1] if self.numeral else 0
        sep = 70 if self.numeral else 0
        alto = max(num_h + sep + tit.alto + ((34 + txt.alto) if txt else 0) for tit, txt in self.bloques)
        arriba, abajo = self.y_riel + 50, ZONA_INF - 30
        top = max(arriba, (arriba + abajo) / 2 - alto / 2 - 10)
        self.num_base = top + num_h
        if self.numeral:
            self.caja(MARGEN - 6, top, 320, num_h + 12, "numeral")
        for tit, txt in self.bloques:
            tit.colocar_arriba(top + num_h + sep)
            self.caja(*tit.caja(), " ".join(p[0] for p in tit.palabras))
            if txt:
                txt.colocar_arriba(tit.bottom + 34)
                self.caja(*txt.caja(), " ".join(p[0] for p in txt.palabras))
        self.c_num = mezcla(self.tinta, self.fondo, 0.2)
        self.c_riel = mezcla(self.tinta, self.fondo, 0.16)

    def momentos(self):
        return [(self.ts[0] + 0.6, 1)] + [(ti + self.S * 0.78, 0) for ti in self.ts]

    def paso(self, i, t, ctx):
        tit, txt = self.bloques[i]
        ti = self.ts[i]
        s = ""
        if self.numeral:
            op, dy = 1.0, 0.0
            if i == 0:
                op = prog(t, ti, 0.6)
                dy = 24 * (1 - op)
            dy -= 14 * clamp((t - ti) / self.S)               # deriva lenta mientras dura el paso
            if op > 0.001:
                s += texto_svg(MARGEN - 8, self.num_base + dy, str(i + 1), "serif", 400, self.NUM_PX, self.c_num, op)
        ini = ti + (0.2 if i == 0 else 0.3)
        s += tit.svg(t, ini, 0.1, self.tinta, ctx)
        if txt:
            s += txt.svg(t, tit.fin(ini, 0.1) + 0.05, 0.04, self.muted, ctx, dur=0.4, desenfoque=4, subir=8)
        return s

    def contenido(self, t, ctx):
        k = max(i for i in range(self.n) if t >= self.ts[i]) if t >= self.ts[0] else 0
        # cabecera: etiqueta, contador y riel
        op = prog(t, self.t0, 0.5)
        s = f'<g opacity="{op:.3f}">'
        if self.etq:
            s += texto_svg(MARGEN, self.y_etq, self.etq, "sans", 500, 34, self.tinta)
        cont_x, ancla = (W - MARGEN, "end") if self.etq else (MARGEN, "start")
        for j in range(self.n):
            a = prog(t, self.ts[j] - 0.05, 0.35) if j > 0 else 1.0
            b = prog(t, self.ts[j + 1] - 0.05, 0.35) if j + 1 < self.n else 0.0
            vis = a * (1 - b)
            if vis > 0.001:
                dy = 12 * (1 - a) - 12 * b
                s += texto_svg(cont_x, self.y_etq + dy, f"Paso {j + 1} de {self.n}", "sans", 400, 34, self.muted, vis,
                               ancla)
        gap = 14
        sw = (W - 2 * MARGEN - gap * (self.n - 1)) / self.n
        for j in range(self.n):
            x = MARGEN + j * (sw + gap)
            s += f'<rect x="{x:.1f}" y="{self.y_riel}" width="{sw:.1f}" height="6" rx="3" fill="{self.c_riel}"/>'
            f = prog(t, self.ts[j] + (0.1 if j else 0.3), 0.7)
            if f > 0.001:
                s += f'<rect x="{x:.1f}" y="{self.y_riel}" width="{sw * f:.1f}" height="6" rx="3" fill="{self.tinta}"/>'
        s += "</g>"
        # pasos con empuje
        if k > 0 and t < self.ts[k] + self.EMPUJE:
            p = EASE((t - self.ts[k]) / self.EMPUJE)
            mb = 12 * math.sin(math.pi * p)
            f = f' filter="url(#{ctx.blur(mb, True)})"' if mb >= 0.5 else ""
            s += f'<g transform="translate({-p * W:.1f} 0)"{f}>{self.paso(k - 1, t, ctx)}</g>'
            s += f'<g transform="translate({(1 - p) * W:.1f} 0)"{f}>{self.paso(k, t, ctx)}</g>'
        else:
            s += self.paso(k, t, ctx)
        return s


class Carpetas(Escena):
    """Cada elemento es una carpeta con pestaña (como el carrusel «Elegir modelo» de Claude): las pestañas de las de
    atrás asoman y sirven de índice; la de enfrente sale a la derecha y se mete detrás del montón, y la siguiente
    queda al frente con su título serif, una línea sans y, si se pide, puntos de nivel (rellenos = nivel)."""
    zoom_total = 0.0
    TW, TH, DY = 250, 74, 30
    ROT = [0.0, -1.8, 1.4, -1.0, 1.2, -0.7]
    BARAJA = 1.0

    def duracion_def(self, d):
        return 1.2 + 3.6 * len(d["carpetas"][:5])

    def armar(self):
        d = self.d
        self.items = d["carpetas"][:5]
        n = self.n = len(self.items)
        if n < 2:
            raise SystemExit("Escena carpetas: hacen falta al menos 2 carpetas.")
        colores = [c for c in PASTELES if c != self.fondo]
        self.colores = [colores[i % len(colores)] for i in range(n)]
        self.tit = None
        arriba, abajo = ZONA_SUP + 40, ZONA_INF - 40
        alto_tit = 0
        if d.get("titulo"):
            self.tit = Bloque(d["titulo"], "serif", int(d.get("tamano", 84)), 880, max_lineas=2)
            alto_tit = self.tit.alto + 60
        self.BX, self.BW = MARGEN, W - 2 * MARGEN
        pila = self.TH + (n - 1) * self.DY
        self.BH = min(760, abajo - arriba - alto_tit - pila)
        top = arriba + (abajo - arriba - alto_tit - pila - self.BH) / 2
        if self.tit:
            self.tit.colocar_arriba(top)
            self.caja(*self.tit.caja(), d["titulo"])
            top = self.tit.bottom + 60
        self.BT = top + pila
        # pestañas sin encimarse: el ancho se reparte y la etiqueta se ajusta a su pestaña
        self.TW = min(260, (self.BW - 48 - 12 * (n - 1)) / n)
        paso_tab = (self.BW - 48 - self.TW) / (n - 1)
        self.tabs = [self.BX + 24 + i * paso_tab for i in range(n)]
        self.caja(self.BX, top, self.BW, self.BT + self.BH - top, "montón de carpetas")
        self.cont = []
        etq_nivel = d.get("etiqueta_nivel", "")
        for i, it in enumerate(self.items):
            tit = Bloque(it["titulo"], "serif", int(d.get("tamano_carpeta", 76)), self.BW - 130, alinear="izquierda",
                         x0=self.BX + 60, max_lineas=3, px_min=56).colocar_arriba(self.BT + 64)
            txt = None
            if it.get("texto"):
                txt = Bloque(it["texto"], "sans", 38, self.BW - 130, interlinea=1.35, alinear="izquierda",
                             x0=self.BX + 62, max_lineas=3, px_min=30).colocar_arriba(tit.bottom + 30)
            nivel = it.get("nivel")
            etq = it.get("pestana") or f"{i + 1:02d}"
            px_tab = 30
            while medir(etq, "sans", 500, px_tab) > self.TW - 44 and px_tab > 22:
                px_tab -= 1
            if medir(etq, "sans", 500, px_tab) > self.TW - 44:
                raise SystemExit(f"Escena carpetas: la pestaña «{etq}» no cabe; usa una palabra más corta.")
            self.cont.append({"tit": tit, "txt": txt, "pestana": etq, "px_tab": px_tab,
                              "nivel": None if nivel is None else int(clamp(nivel, 0, 4)),
                              "etq_nivel": it.get("etiqueta_nivel", etq_nivel)})
            fondo_txt = (txt or tit).bottom
            if fondo_txt > self.BT + self.BH - (110 if nivel is not None else 40):
                raise SystemExit(f"Escena carpetas: el texto de «{it['titulo']}» no cabe en la carpeta; acórtalo.")
        self.t1 = (self.tit.fin(self.t0, 0.12) - 0.25) if self.tit else self.t0
        self.S = (self.dur - self.t1 - 0.2) / n
        self.tc = [self.t1 + i * self.S for i in range(n)]
        self.c_txt = "#4a4842"

    def momentos(self):
        return [(self.t1 + 0.5, 1)] + [(tc + self.S * 0.8, 0) for tc in self.tc]

    def estado(self, j, t):
        """(profundidad, x extra, z) de la carpeta j en el momento t."""
        n = self.n
        k = 0
        for i in range(1, n):
            if t >= self.tc[i]:
                k = i
        if k == 0 or t >= self.tc[k] + self.BARAJA:
            return float((j - k) % n), 0.0, float((j - k) % n)
        p = (t - self.tc[k]) / self.BARAJA
        if j == k - 1:                                           # la que se va
            if p < 0.5:
                return 0.0, 780 * SUAVE(p / 0.5), -1.0
            return float(n - 1), 780 * (1 - SUAVE((p - 0.5) / 0.5)), float(n)
        q = SUAVE(clamp((p - 0.1) / 0.55))
        d0, d1 = (j - k + 1) % n, (j - k) % n
        dd = d0 + (d1 - d0) * q
        return dd, 0.0, dd

    def carpeta(self, j, prof, dx, t, ctx, con_contenido):
        c = self.cont[j]
        col = self.colores[j]
        lo = int(prof)
        fr = prof - lo
        rot = self.ROT[min(lo, 5)] * (1 - fr) + self.ROT[min(lo + 1, 5)] * fr
        dy = -prof * self.DY
        cx, cy = self.BX + self.BW / 2, self.BT + self.BH / 2
        rot += 4 * clamp(dx / 780)                               # se ladea un poco al salir
        tx = self.tabs[j]
        g = [f'<g transform="translate({dx:.1f} {dy:.1f}) rotate({rot:.2f} {cx:.1f} {cy:.1f})">',
             f'<rect x="{tx:.1f}" y="{self.BT - self.TH}" width="{self.TW}" height="{self.TH + 40}" rx="22" fill="{col}" '
             f'stroke="{TINTA}" stroke-width="3"/>',
             f'<rect x="{self.BX}" y="{self.BT}" width="{self.BW}" height="{self.BH}" rx="34" fill="{col}" '
             f'stroke="{TINTA}" stroke-width="3"/>',
             f'<rect x="{tx + 1.5:.1f}" y="{self.BT - 3}" width="{self.TW - 3}" height="9" fill="{col}"/>',
             texto_svg(tx + 22, self.BT - self.TH + 48, c["pestana"], "sans", 500, c["px_tab"], TINTA)]
        if con_contenido:
            # numeral grande y claro en la esquina inferior derecha: la lista sigue numerada sin «1. 2. 3.»
            g.append(texto_svg(self.BX + self.BW - 50, self.BT + self.BH - 44, str(j + 1), "serif", 400, 300,
                               mezcla(TINTA, col, 0.14), ancla="end"))
            ini = self.tc[j] + (0.35 if j == 0 else 0.55)
            g.append(c["tit"].svg(t, ini, 0.1, TINTA, ctx))
            fin = c["tit"].fin(ini, 0.1)
            if c["txt"]:
                g.append(c["txt"].svg(t, fin + 0.05, 0.04, self.c_txt, ctx, dur=0.4, desenfoque=4, subir=8))
                fin = c["txt"].fin(fin + 0.05, 0.04, 0.4)
            if c["nivel"] is not None:
                y = self.BT + self.BH - 70
                x = self.BX + 62
                q = prog(t, fin + 0.05, 0.4)
                if q > 0.001:
                    if c["etq_nivel"]:
                        g.append(texto_svg(x, y + 11, c["etq_nivel"], "sans", 500, 30, self.c_txt, q))
                        x += medir(c["etq_nivel"], "sans", 500, 30) + 34
                    for k in range(4):
                        r = prog(t, fin + 0.15 + k * 0.12, 0.3)
                        relleno = TINTA if k < c["nivel"] and r > 0.5 else "none"
                        g.append(f'<circle cx="{x + 16 + k * 46:.1f}" cy="{y:.1f}" r="15" fill="{relleno}" '
                                 f'stroke="{TINTA}" stroke-width="3" opacity="{q:.3f}"/>')
        g.append("</g>")
        return "".join(g)

    def contenido(self, t, ctx):
        s = self.tit.svg(t, self.t0, 0.12, self.tinta, ctx) if self.tit else ""
        e = prog(t, self.tc[0], 0.7)
        if e <= 0.001:
            return s
        orden = []
        for j in range(self.n):
            prof, dx, z = self.estado(j, t)
            visible = z < 0.5 or z == -1
            orden.append((z, j, prof, dx, visible))
        cuerpo = "".join(self.carpeta(j, prof, dx, t, ctx, vis)
                         for z, j, prof, dx, vis in sorted(orden, key=lambda o: -o[0]))
        return s + f'<g opacity="{e:.3f}" transform="translate(0 {70 * (1 - e):.1f})">{cuerpo}</g>'


class Camino(Escena):
    """Lista con recorrido. modo «camino»: una línea naranja a mano baja por estaciones; al llegar a cada una, la
    estación se rellena, se dibuja su palomita y aparece el elemento (los anteriores se atenúan y al final vuelven).
    modo «lista»: casillas; se marcan una por una con una palomita naranja y lo ya marcado pasa a gris."""
    zoom_total = 0.015

    def armar(self):
        d = self.d
        self.modo = d.get("modo", "camino")
        if self.modo not in ("camino", "lista"):
            raise SystemExit(f"Escena camino: modo «{self.modo}» desconocido (camino o lista).")
        self.items = d["items"][:6]
        n = self.n = len(self.items)
        self.tit = (Bloque(d["titulo"], "serif", int(d.get("tamano", 84)), 880, alinear="izquierda", x0=MARGEN,
                           max_lineas=3) if d.get("titulo") else None)
        self.x_est = MARGEN + 36
        x_txt = MARGEN + 120
        ancho = W - MARGEN - x_txt
        px_t = int(d.get("tamano_item", 64 if self.modo == "lista" else 60))
        self.els = []
        for it in self.items:
            dato = it.get("dato")
            tit = Bloque(it["titulo"], "serif", px_t, ancho, alinear="izquierda", x0=x_txt, max_lineas=2, px_min=44)
            txt = (Bloque(it["texto"], "sans", 34, ancho, interlinea=1.3, alinear="izquierda", x0=x_txt + 2,
                          max_lineas=2, px_min=28) if it.get("texto") else None)
            h = (48 if dato else 0) + tit.alto + ((10 + txt.alto) if txt else 0)
            self.els.append({"dato": dato, "tit": tit, "txt": txt, "h": h})
        sep_tit = 90
        arriba, abajo = ZONA_SUP + 40, ZONA_INF - 40
        total_items = sum(e["h"] for e in self.els)
        alto_tit = (self.tit.alto + sep_tit) if self.tit else 0
        gap = clamp((abajo - arriba - alto_tit - total_items) / max(n - 1, 1), 34, 84)
        alto = alto_tit + total_items + gap * (n - 1)
        if alto > abajo - arriba + 1:
            raise SystemExit("Escena camino: los elementos no caben; usa menos o textos más cortos.")
        y = arriba + (abajo - arriba - alto) / 2
        if self.tit:
            self.tit.colocar_arriba(y)
            self.caja(*self.tit.caja(), d["titulo"])
            y = self.tit.bottom + sep_tit
        for e in self.els:
            if e["dato"]:
                e["y_dato"] = y + 30
                self.caja(x_txt, y, medir(e["dato"], "mono", 400, 30), 40, e["dato"])
                y += 48
            e["tit"].colocar_arriba(y)
            self.caja(*e["tit"].caja(), " ".join(p[0] for p in e["tit"].palabras))
            y = e["tit"].bottom
            if e["txt"]:
                e["txt"].colocar_arriba(y + 10)
                self.caja(*e["txt"].caja(), " ".join(p[0] for p in e["txt"].palabras))
                y = e["txt"].bottom
            e["y_est"] = e["tit"].base(0) - e["tit"].px * 0.32
            self.caja(self.x_est - 30, e["y_est"] - 30, 60, 60, "estación")
            y += gap
        ini = (self.tit.fin(self.t0, 0.12) + 0.2) if self.tit else self.t0 + 0.2
        if self.modo == "camino":
            self.S = clamp((self.dur - ini - 1.8) / max(n - 1, 1), 0.7, 2.4)
            self.ti = [ini + 0.6 + i * self.S for i in range(n)]
            pts = []
            for i, e in enumerate(self.els):
                pts.append((self.x_est, e["y_est"]))
                if i + 1 < n:
                    ym = (e["y_est"] + self.els[i + 1]["y_est"]) / 2
                    pts.append((self.x_est + (10 if i % 2 == 0 else -10), ym))
            self.puntos = Trazo._catmull(pts, 18)
            self.d_path = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in self.puntos)
            acum, self.L = [0.0], {}
            for a, b in zip(self.puntos, self.puntos[1:]):
                acum.append(acum[-1] + math.dist(a, b))
            self.largo = acum[-1]
            self.Ls = []
            for i, e in enumerate(self.els):
                k = min(range(len(self.puntos)), key=lambda q: abs(self.puntos[q][1] - e["y_est"])
                        + (0 if abs(self.puntos[q][0] - self.x_est) < 0.5 else 0.01))
                self.Ls.append(acum[k])
        else:
            self.ta = [ini + i * 0.16 for i in range(n)]
            self.S = clamp((self.dur - ini - 1.0 - 1.4) / max(n - 1, 1), 0.6, 2.0)
            self.tk = [ini + 1.0 + i * self.S for i in range(n)]

    def momentos(self):
        if self.modo == "camino":
            return [(self.ti[min(1, self.n - 1)] + 0.5, 1), (self.dur * 0.86, 0)]
        return [(self.tk[0] + 0.5, 1), (self.dur * 0.86, 0)]

    def item(self, e, t, inicio, opac, color_tit):
        s = ""
        if e["dato"]:
            q = prog(t, inicio, 0.4)
            if q > 0.001:
                s += texto_svg(e["tit"].palabras[0][2], e["y_dato"] + 8 * (1 - q), e["dato"], "mono", 400, 32,
                               self.muted, q * opac)
        s += e["tit"].svg(t, inicio + 0.05, 0.08, color_tit, self._ctx, opacidad=opac)
        if e["txt"]:
            s += e["txt"].svg(t, e["tit"].fin(inicio + 0.05, 0.08), 0.03, self.muted, self._ctx, dur=0.4,
                              desenfoque=4, subir=8, opacidad=opac)
        return s

    def contenido(self, t, ctx):
        self._ctx = ctx
        s = self.tit.svg(t, self.t0, 0.12, self.tinta, ctx) if self.tit else ""
        if self.modo == "camino":
            return s + self._camino(t, ctx)
        return s + self._lista(t, ctx)

    def _camino(self, t, ctx):
        n = self.n
        # largo dibujado: de una estación a la siguiente en los 0.75 s antes de llegar
        L = 0.0
        for i in range(1, n):
            L = max(L, self.Ls[i - 1] + (self.Ls[i] - self.Ls[i - 1]) * prog(t, self.ti[i] - 0.8, 0.75, SUAVE))
        s = ""
        if L > 0:
            s += trazo_parcial(self.d_path, self.largo, L / self.largo, self.acento, 8)
        aparece = prog(t, self.t0 + 0.2, 0.5)
        final = prog(t, self.dur - 1.2, 0.6) if n >= 3 else 0.0
        for i, e in enumerate(self.els):
            cx, cy = self.x_est, e["y_est"]
            lleno = prog(t, self.ti[i] - 0.05, 0.3)
            s += (f'<circle cx="{cx}" cy="{cy:.1f}" r="24" fill="{self.fondo}" stroke="{self.tinta}" stroke-width="3" '
                  f'opacity="{(0.35 + 0.65 * lleno) * aparece:.3f}"/>')
            if lleno > 0.001:
                s += f'<circle cx="{cx}" cy="{cy:.1f}" r="{24 * lleno:.1f}" fill="{self.tinta}"/>'
                s += palomita(cx, cy, 20, prog(t, self.ti[i] + 0.12, 0.35, SUAVE), self.fondo, 4.5)
            sig = prog(t, self.ti[i + 1], 0.5) if i + 1 < n else 0.0
            op = 1 - 0.55 * sig * (1 - final)
            s += self.item(e, t, self.ti[i], op, self.tinta)
        return s

    def _lista(self, t, ctx):
        s = ""
        for i, e in enumerate(self.els):
            a = prog(t, self.ta[i], 0.5)
            if a <= 0.001:
                continue
            hecho = prog(t, self.tk[i] + 0.25, 0.5)
            op = 1 - 0.55 * hecho
            dy = 18 * (1 - a)
            cx, cy = self.x_est, e["y_est"] + dy
            s += (f'<rect x="{cx - 23}" y="{cy - 23:.1f}" width="46" height="46" rx="10" fill="none" '
                  f'stroke="{self.tinta}" stroke-width="3" opacity="{a * (1 - 0.4 * hecho):.3f}"/>')
            s += palomita(cx + 4, cy - 4, 30, prog(t, self.tk[i], 0.4, SUAVE), self.acento, 7)
            g = self.item(e, t, self.ta[i], op, self.tinta)
            s += f'<g transform="translate(0 {dy:.1f})">{g}</g>' if dy > 0.05 else g
        return s


class Pila(Escena):
    """Hojas que caen y se apilan dentro de un marco punteado (la idea de «apilar documentos»). Con «desborde», cuando
    ya no cabe una más, la de abajo (la más vieja) sale por la izquierda y las demás bajan un lugar."""
    zoom_total = 0.02
    SW, SH, GAP = 600, 132, 22
    JX = [-18, 16, -8, 22, -14, 10, -20]
    ROT = [-1.2, 0.9, -0.6, 1.1, -0.9, 0.7, -1.0]

    def armar(self):
        d = self.d
        self.hojas = d["hojas"][:7]
        n = self.n = len(self.hojas)
        self.tit = None
        if d.get("titulo"):
            self.tit = Bloque(d["titulo"], "serif", int(d.get("tamano", 84)), 880, max_lineas=3)
        self.marco = d.get("marco")
        self.FX, self.FW = 150, W - 300
        # capacidad: con «desborde», la que diga el brief (por defecto dos menos que las hojas); si no, todas
        self.cap = int(d.get("capacidad", n - 2 if d.get("desborde") else n))
        if n > self.cap and not d.get("desborde"):
            raise SystemExit(f"Escena pila: caben {self.cap} hojas; usa menos o «desborde»: true.")
        alto_marco = 70 + self.cap * self.SH + (self.cap - 1) * self.GAP + 36
        arriba, abajo = ZONA_SUP + 40, ZONA_INF - 50
        alto = alto_marco + ((self.tit.alto + 100) if self.tit else 0)
        if alto > abajo - arriba:
            raise SystemExit(f"Escena pila: {self.cap} hojas no caben en el marco; baja «capacidad».")
        y = arriba + (abajo - arriba - alto) / 2
        if self.tit:
            self.tit.colocar_arriba(y)
            self.caja(*self.tit.caja(), d["titulo"])
            y = self.tit.bottom + 100
        self.FT, self.FB = y, y + alto_marco
        self.caja(self.FX, self.FT - 24, self.FW, self.FB - self.FT + 24, self.marco or "pila")
        ini = (self.tit.fin(self.t0, 0.12) + 0.1) if self.tit else self.t0 + 0.2
        self.S = clamp((self.dur - ini - 1.4) / max(n - 1, 1), 0.5, 1.8)
        self.ta = [ini + 0.3 + i * self.S for i in range(n)]
        # salidas: al llegar la hoja m >= cap sale la hoja m - cap
        self.sale = {m - self.cap: self.ta[m] - 0.15 for m in range(self.cap, n)}
        self.c_barra = mezcla(TINTA, BLANCO, 0.1)

    def momentos(self):
        return [(self.ta[min(1, self.n - 1)] + 0.3, 1), (self.dur * 0.86, 0)]

    def y_slot(self, k):
        return self.FB - 36 - (k + 1) * self.SH - k * self.GAP

    def slot(self, i, t):
        """Lugar (fraccional) de la hoja i: baja uno cada vez que sale una de las de abajo."""
        k = float(i)
        for j, ts in self.sale.items():
            if j < i:
                k -= prog(t, ts + 0.1, 0.55)
        return k

    def hoja(self, i, x, y, rot, op, ctx):
        h = self.hojas[i]
        cx, cy = x + self.SW / 2, y + self.SH / 2
        anchos = [0.78, 0.62, 0.7, 0.55, 0.82][i % 5], [0.5, 0.66, 0.42, 0.6, 0.48][i % 5]
        g = [f'<g opacity="{op:.3f}" transform="rotate({rot:.2f} {cx:.1f} {cy:.1f})">',
             f'<rect x="{x + 8:.1f}" y="{y + 14:.1f}" width="{self.SW - 16}" height="{self.SH}" rx="18" fill="{TINTA}" '
             f'opacity="0.10" filter="url(#{ctx.sombra()})"/>',
             f'<rect x="{x:.1f}" y="{y:.1f}" width="{self.SW}" height="{self.SH}" rx="18" fill="{BLANCO}"/>',
             texto_svg(x + 34, y + 50, h["etiqueta"], "sans", 600, 32, TINTA)]
        for k, a in enumerate(anchos[:int(h.get("lineas", 2))]):
            g.append(f'<rect x="{x + 34:.1f}" y="{y + 74 + k * 24:.1f}" width="{(self.SW - 68) * a:.1f}" height="12" '
                     f'rx="6" fill="{self.c_barra}"/>')
        g.append("</g>")
        return "".join(g)

    def contenido(self, t, ctx):
        s = self.tit.svg(t, self.t0, 0.12, self.tinta, ctx) if self.tit else ""
        a = prog(t, self.t0 + 0.15, 0.6)
        if a > 0.001:
            s += (f'<rect x="{self.FX}" y="{self.FT}" width="{self.FW}" height="{self.FB - self.FT}" rx="30" fill="none" '
                  f'stroke="{self.tinta}" stroke-width="3" stroke-dasharray="16 12" opacity="{a:.3f}"/>')
            if self.marco:
                ancho = medir(self.marco, "mono", 400, 30)
                s += (f'<rect x="{self.FX + 30}" y="{self.FT - 22}" width="{ancho + 36:.1f}" height="44" '
                      f'fill="{self.fondo}" opacity="{a:.3f}"/>')
                s += texto_svg(self.FX + 48, self.FT + 10, self.marco, "mono", 400, 30, self.tinta, a)
        for i in range(self.n):
            p = prog(t, self.ta[i], 0.6)
            if p <= 0.001:
                continue
            q = prog(t, self.sale[i], 0.6, SUAVE) if i in self.sale else 0.0
            if q >= 0.999:
                continue
            k = self.slot(i, t)
            x = (W - self.SW) / 2 + self.JX[i % 7] - 760 * q
            y = self.y_slot(k) - 260 * (1 - p)
            rot = self.ROT[i % 7] * (1 + 3 * (1 - p)) - 6 * q
            s += self.hoja(i, x, y, rot, p * (1 - q), ctx)
        return s


class Ventana(Escena):
    """Una foto o un clip dentro de una tarjeta redondeada con sombra suave que sube y se asienta; adentro, zoom lento.
    Arriba un titular serif opcional y abajo un pie sans opcional."""
    zoom_total = 0.0
    PROP = {"4:5": 4 / 5, "1:1": 1.0, "3:4": 3 / 4, "16:9": 16 / 9, "3:2": 3 / 2, "9:16": 9 / 16}

    def armar(self):
        d = self.d
        top = ZONA_SUP + 40
        self.tit = None
        if d.get("titulo"):
            self.tit = Bloque(d["titulo"], "serif", int(d.get("tamano", 84)), 880, max_lineas=3)
        self.pie = (Bloque(d["texto"], "sans", 38, 860, interlinea=1.35, max_lineas=2, px_min=30)
                    if d.get("texto") else None)
        prop = self.PROP.get(d.get("proporcion", "4:5"), 4 / 5)
        self.cw = 900
        self.ch = round(self.cw / prop)
        alto_tit = (self.tit.alto + 70) if self.tit else 0
        alto_pie = (40 + self.pie.alto) if self.pie else 0
        disp = ZONA_INF - 40 - top - alto_tit - alto_pie
        ruta_m = d.get("medio") or d.get("foto") or d.get("video")
        self.pixel = pixelanim.es_animacion(ruta_m)
        if self.pixel:
            # animación de pixel art: la ventana mide lo que la animación a una escala entera (nunca se estira
            # ni se acerca), con barra de ventana blanca arriba (`"marco": "ninguno"` la quita)
            self.recorte = tuple(d["recorte"]) if d.get("recorte") else None
            self.barra = 0 if d.get("marco") == "ninguno" else 58
            self.borde = 0 if d.get("marco") == "ninguno" else 14
            cw_, ch_ = pixelanim.medidas(ruta_m, self.recorte)
            self.esc = int(d.get("escala") or pixelanim.escala_que_cabe(
                ruta_m, 960 - 2 * self.borde, disp - self.barra - self.borde, self.recorte))
            self.cw = cw_ * self.esc + 2 * self.borde
            self.ch = ch_ * self.esc + self.barra + self.borde
            self.an = pixelanim.cargar(ruta_m)
            self.ruta_m = ruta_m
        if self.ch > disp:
            self.ch = int(disp)
        y = top + max(0, (ZONA_INF - 40 - top - alto_tit - alto_pie - self.ch) / 2)
        if self.tit:
            self.tit.colocar_arriba(y)
            self.caja(*self.tit.caja(), d["titulo"])
            y = self.tit.bottom + 70
        self.cx_, self.cy_ = (W - self.cw) / 2, y
        if self.pixel:
            self.cx_, self.cy_ = round(self.cx_), round(self.cy_)
        self.otros.append(("tarjeta", self.cx_, self.cy_, self.cw, self.ch + 70, "ventana", False))
        if self.pie:
            self.pie.colocar_arriba(y + self.ch + 40)
            self.caja(*self.pie.caja(), d["texto"], False)
        self.ta = (self.tit.fin(self.t0, 0.12) - 0.2) if self.tit else self.t0
        if self.pixel:
            return
        self.medio = Medio(d.get("medio") or d.get("foto") or d["video"], float(d.get("foco_x", 0.5)),
                           float(d.get("foco_y", 0.5)), self.cw, int(self.ch), float(d.get("inicio_video", 0)))
        self.ta = (self.tit.fin(self.t0, 0.12) - 0.2) if self.tit else self.t0

    def repisa(self):
        return (self.cx_, self.cx_ + self.cw, self.cy_)

    def entrada_clawd(self):
        return self.ta + 0.7

    def _pixel(self, t, ctx):
        """La ventana con la animación de pixel art: sube y se asienta (en píxeles enteros) y la animación corre."""
        p = prog(t, self.ta, 0.65)
        if p <= 0.001:
            return ""
        dy = round(70 * (1 - p))
        x, y, w, h = self.cx_, self.cy_ + dy, self.cw, self.ch
        d = self.d
        i = self.an.cuadro_en(t - self.ta, d.get("inicio"), d.get("hasta"))
        ax, ay = x + self.borde, y + self.barra
        aw, ah = w - 2 * self.borde, h - self.barra - self.borde
        fondo = d.get("fondo", "#faf9f5")
        fondo = None if fondo in (None, "none", "transparente") else fondo
        cid = f"vpx{id(self) % 100000}_{dy}"
        rx_a = 12 if self.barra else 36
        ctx.extra(cid, f'<clipPath id="{cid}"><rect x="{ax}" y="{ay}" width="{aw}" height="{ah}" rx="{rx_a}"/></clipPath>')
        img = (f'<rect x="{ax}" y="{ay}" width="{aw}" height="{ah}" fill="{TINTA}"/>' if MASCARA else
               f'<g clip-path="url(#{cid})"><image x="{ax}" y="{ay}" width="{aw}" height="{ah}" '
               f'image-rendering="optimizeSpeed" href="data:image/png;base64,'
               f'{pixelanim.png_b64(self.ruta_m, i, self.esc, self.recorte, fondo)}"/></g>')
        cromo = ""
        if self.barra:
            cromo = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="30" fill="{BLANCO}"/>'
            for k in range(3):
                cromo += f'<circle cx="{x + 36 + k * 26}" cy="{y + 30}" r="8" fill="#d9d5cc"/>'
            if d.get("archivo"):
                cromo += texto_svg(x + w / 2, y + 38, d["archivo"], "sans", 500, 22, "#8a877f", ancla="middle")
        return (f'<g opacity="{min(1.0, p * 2.5):.3f}">'
                f'<rect x="{x + 12}" y="{y + 22}" width="{w - 24}" height="{h}" rx="36" fill="{TINTA}" '
                f'opacity="0.16" filter="url(#{ctx.sombra()})"/>{cromo}{img}</g>')

    def contenido(self, t, ctx):
        s = self.tit.svg(t, self.t0, 0.12, self.tinta, ctx) if self.tit else ""
        if self.pixel:
            s += self._pixel(t, ctx)
            if self.pie:
                s += self.pie.svg(t, self.ta + 0.5, 0.04, self.muted, ctx, dur=0.4, desenfoque=4, subir=8)
            return s
        p = prog(t, self.ta, 0.65)
        if p > 0.001:
            dy = 70 * (1 - p)
            x, y, w, h = self.cx_, self.cy_ + dy, self.cw, self.ch
            cid = f"vent{id(self) % 100000}"
            ctx.extra(cid, f'<clipPath id="{cid}"><rect x="{x:.1f}" y="{self.cy_:.1f}" width="{w}" height="{h}" rx="36"/></clipPath>')
            z = 1 + 0.06 * max(0.0, t - self.ta) / max(self.dur, 3)
            mx, my = x + w / 2, self.cy_ + h / 2
            img = "" if MASCARA else (
                f'<g clip-path="url(#{cid})"><g transform="translate({mx:.1f} {my:.1f}) scale({z:.5f}) translate({-mx:.1f} {-my:.1f})">'
                f'<image x="{x:.1f}" y="{self.cy_:.1f}" width="{w}" height="{h}" preserveAspectRatio="xMidYMid slice" '
                f'href="data:image/jpeg;base64,{self.medio.cuadro(t - self.ta)}"/></g></g>')
            s += (f'<g opacity="{p:.3f}" transform="translate(0 {dy:.1f})">'
                  f'<rect x="{x + 12:.1f}" y="{self.cy_ + 22:.1f}" width="{w - 24}" height="{h}" rx="36" fill="{TINTA}" '
                  f'opacity="0.16" filter="url(#{ctx.sombra()})"/>'
                  + (f'<rect x="{x:.1f}" y="{self.cy_:.1f}" width="{w}" height="{h}" rx="36" fill="{TINTA}"/>' if MASCARA else "")
                  + img + '</g>')
        if self.pie:
            s += self.pie.svg(t, self.ta + 0.5, 0.04, self.muted, ctx, dur=0.4, desenfoque=4, subir=8)
        return s


# ---------------------------------------------------------------- tema navidad
def _ondas(semilla=11):
    """Líneas onduladas tenues del marco salvia (felicitación de dic 2025). Deterministas."""
    import random
    rnd = random.Random(semilla)
    out = []
    for k in range(7):
        y = H * (0.05 + 0.15 * k) + rnd.uniform(-40, 40)
        d = f"M-200 {y:.0f}"
        x = -200
        while x < W + 200:
            dx = rnd.uniform(240, 360)
            amp = rnd.uniform(50, 120) * (1 if (x // 300) % 2 else -1)
            d += f" C{x + dx * 0.3:.0f} {y - amp:.0f} {x + dx * 0.7:.0f} {y + amp:.0f} {x + dx:.0f} {y + rnd.uniform(-20, 20):.0f}"
            x += dx
        out.append(d)
    return out


ONDAS = _ondas()
TARJETA_NAV = (48, 150)           # márgenes de la tarjeta marfil sobre el marco salvia (x, y)


def fondo_navidad(variante, t, dur, borde=True):
    """Fondo del tema navidad. tarjeta: marco salvia con ondas que se desplazan despacio y tarjeta marfil casi a
    sangre. terminal: fondo de terminal con borde punteado rosa viejo. Nada de nieve, pinos ni dorado."""
    if variante == "tarjeta":
        mx, my = TARJETA_NAV
        dx = -6 * t
        s = [f'<rect width="{W}" height="{H}" fill="{NAV_SALVIA}"/>', f'<g transform="translate({dx:.2f} 0)">']
        s += [f'<path d="{d}" fill="none" stroke="{NAV_ONDA}" stroke-opacity="0.6" stroke-width="5" '
              f'stroke-linecap="round"/>' for d in ONDAS]
        s.append("</g>")
        s.append(f'<rect x="{mx}" y="{my}" width="{W - 2 * mx}" height="{H - 2 * my}" rx="18" fill="{NAV_TARJETA}"/>')
        return "".join(s)
    s = f'<rect width="{W}" height="{H}" fill="{TERM_FONDO}"/>'
    if borde:
        s += (f'<rect x="40" y="40" width="{W - 80}" height="{H - 80}" rx="22" fill="none" stroke="{NAV_ROSA}" '
              f'stroke-width="3" stroke-dasharray="10 10" opacity="0.85"/>')
    return s


def _tiembla(pts, semilla, amp=1.6):
    import random
    rnd = random.Random(semilla)
    return [(x + rnd.uniform(-amp, amp), y + rnd.uniform(-amp, amp)) for x, y in pts]


def _bez(p, n=24):
    """Puntos de una cúbica (para medirla y dibujarla con stroke-dashoffset)."""
    out = []
    for k in range(n + 1):
        s = k / n
        out.append(tuple((1 - s) ** 3 * p[0][j] + 3 * (1 - s) ** 2 * s * p[1][j] + 3 * (1 - s) * s * s * p[2][j]
                         + s ** 3 * p[3][j] for j in (0, 1)))
    return out


def _poli(pts):
    d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
    return d, sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))


class Postal(Escena):
    """Felicitación del tema navidad. tarjeta: un regalo dibujado a mano que se traza solo (~1.4 s), su tapa se
    levanta una vez y salen tres rayitas; debajo, titular y bajada serif centrados. terminal: ventana de terminal
    (barra con semáforo y nombre de archivo, borde punteado rosa) con un regalo en puntos braille que se imprime
    por filas, o Clawd con gorro; el texto en mono con cursor de bloque."""

    def duracion_def(self, d):
        return 6.0

    def fondo_svg(self, t):
        if MASCARA:
            return ""
        if self.variante == "terminal":
            return fondo_navidad("terminal", t, self.dur, borde=False)
        return super().fondo_svg(t)

    def posicion_clawd(self):
        return "abajo-derecha"

    def armar(self):
        d = self.d
        if not self.variante:
            raise SystemExit("Escena postal: va con «tema»: «navidad» (en el brief o en la escena).")
        self.motivo = d.get("motivo", "regalo")
        if self.motivo not in ("regalo", "clawd"):
            raise SystemExit(f"Escena postal: motivo «{self.motivo}» desconocido (regalo o clawd).")
        if self.motivo == "clawd" and self.variante != "terminal":
            raise SystemExit("Escena postal: Clawd con gorro va solo en la variante terminal (como «santa-clawd»).")
        if self.variante == "tarjeta":
            self.tit = Bloque(d["titulo"], "serif", int(d.get("tamano", 116)), 880, max_lineas=3)
            self.baj = (Bloque(d["bajada"], "serif", 52, 820, interlinea=1.3, max_lineas=3, px_min=40)
                        if d.get("bajada") else None)
            self.s_ico = 400
            alto = self.s_ico + 90 + self.tit.alto + ((40 + self.baj.alto) if self.baj else 0)
            y = CENTRO_Y - alto / 2 - 20
            self.ico_c = (W / 2, y + self.s_ico / 2 + 10)
            self.caja(W / 2 - self.s_ico / 2 - 20, y - 40, self.s_ico + 40, self.s_ico + 50, "regalo")
            self.tit.colocar_arriba(y + self.s_ico + 90)
            self.caja(*self.tit.caja(), d["titulo"])
            if self.baj:
                self.baj.colocar_arriba(self.tit.bottom + 40)
                self.caja(*self.baj.caja(), d["bajada"])
            self.t_txt = self.t0 + 0.9          # el titular empieza mientras se termina de dibujar el regalo
            return
        # terminal
        # la ventana deja aire a la zona segura: con el zoom lento (~3.6 % en 6 s) crece ~30 px hacia arriba
        self.bar_y, self.bar_h = ZONA_SUP + 40, 78
        self.win = (70, self.bar_y, W - 140, ZONA_INF - 44 - self.bar_y)
        self.caja(70, self.bar_y, W - 140, self.bar_h, d.get("archivo", "regalo.txt"))
        self.archivo = d.get("archivo", "regalo.txt")
        self.tit = Bloque(d["titulo"], "mono", int(d.get("tamano", 60)), 820, peso=500, peso_neg=500,
                          interlinea=1.3, max_lineas=3, px_min=40)
        self.baj = (Bloque(d["bajada"], "mono", 38, 800, interlinea=1.45, max_lineas=3, px_min=30)
                    if d.get("bajada") else None)
        alto_txt = self.tit.alto + ((30 + self.baj.alto) if self.baj else 0)
        if self.motivo == "clawd":
            cd = d.get("clawd")
            if not isinstance(cd, dict):
                raise SystemExit("Escena postal con motivo clawd: falta «clawd» (por ejemplo {\"pose\": \"caminando\", "
                                 "\"accesorio\": \"gorro\"}).")
            cd = dict({"accesorio": "gorro", "ancho": 0.25}, **cd)
            info, cuadros = pose_clawd(cd.get("pose", "base"), cd.get("accesorio"))
            f = factor_clawd(info, float(cd["ancho"]))
            cw, ch = cuadros[0].shape[1] * f, cuadros[0].shape[0] * f
            alto_mot = ch
        else:
            self.braille_w = 600
            alto_mot = 40 * (self.braille_w / (44 * 1.25)) * 1.1 + 40
        arriba, abajo = self.bar_y + self.bar_h + 60, self.win[1] + self.win[3] - 60
        y = arriba + max(0, (abajo - arriba - alto_mot - 100 - alto_txt) / 2)
        if self.motivo == "clawd":
            cd["x"], cd["y"] = round((W - cw) / 2), round(y)
            self.d = dict(d, clawd=cd)
            self.t_txt = self.t0 + 0.6          # gancho: a los 1.2 s ya hay texto
        else:
            self.braille_c = (W / 2, y + alto_mot / 2)
            self.t_txt = self.t0 + 0.4 + 0.04 * 40 + 0.15
        self.tit.colocar_arriba(y + alto_mot + 100)
        self.caja(*self.tit.caja(), d["titulo"])
        if self.baj:
            self.baj.colocar_arriba(self.tit.bottom + 30)
            self.caja(*self.baj.caja(), d["bajada"])

    def entrada_clawd(self):
        return self.t0 + 0.4

    # --- regalo a mano (variante tarjeta)
    def _regalo(self, t):
        cx, cy = self.ico_c
        k = self.s_ico / 120.0
        P = lambda pts: [(cx + (x - 60) * k, cy + (y - 60) * k) for x, y in pts]
        sw = 3.6 * k * 0.9
        t0 = self.t0 + 0.1
        caja = [_poli(P(_tiembla(p, s))) for p, s in (
            ([(26, 58), (61, 57), (98, 59), (97, 86), (99, 113), (60, 112), (25, 114), (27, 86), (26, 58)], 1),
            ([(61, 58), (60, 86), (62, 112)], 2))]
        tapa = [_poli(P(_tiembla(p, s))) for p, s in (
            ([(20, 45), (62, 43), (104, 46), (103, 58), (61, 59), (19, 58), (20, 45)], 3),
            ([(61, 44), (62, 58)], 4))]
        mono = [_poli(P(_bez(_tiembla(c, s, 1.2)))) for c, s in (
            ([(61, 43), (50, 27), (32, 23), (34, 35)], 5), ([(34, 35), (36, 45), (52, 45), (61, 43)], 6),
            ([(61, 43), (72, 26), (93, 23), (90, 35)], 7), ([(90, 35), (88, 45), (70, 46), (61, 43)], 8))]
        # tiempos: caja, tapa y moño en 1.4 s, en ese orden
        trazos = caja + tapa + mono
        total = sum(L for _, L in trazos)
        s, acum = "", 0.0
        p = prog(t, t0, 1.4, SUAVE) * total
        # la tapa (con moño) se levanta una vez y se asienta: sube 0.3 s y baja 0.5 s, sin pasarse
        ts = t0 + 1.75
        lift = -22 * k / 2.5 * (prog(t, ts, 0.3) - prog(t, ts + 0.3, 0.5, SUAVE))
        g_caja, g_tapa = "", ""
        for i, (dd, L) in enumerate(trazos):
            q = clamp((p - acum) / L)
            acum += L
            if q > 0:
                seg = trazo_parcial(dd, L, q, TINTA, f"{sw:.1f}")
                if i < len(caja):
                    g_caja += seg
                else:
                    g_tapa += seg
        # etiqueta colgante
        e = prog(t, t0 + 1.25, 0.35)
        if e > 0:
            pe = P(_tiembla([(14, 72), (40, 62), (47, 82), (22, 92)], 9, 1.0))
            g_caja += (f'<path d="M{" L".join(f"{x:.1f} {y:.1f}" for x, y in pe)} Z" fill="#e3dccb" stroke="{TINTA}" '
                       f'stroke-width="{sw:.1f}" stroke-linejoin="round" opacity="{e:.3f}"/>')
            dd, L = _poli(P(_bez(_tiembla([(58, 60), (52, 64), (46, 66), (42, 68)], 10, 0.8))))
            g_caja += trazo_parcial(dd, L, prog(t, t0 + 1.3, 0.4, SUAVE), TINTA, f"{sw * 0.8:.1f}")
        s += g_caja + f'<g transform="translate(0 {lift:.2f})">{g_tapa}</g>'
        # tres rayitas de brillo que salen de arriba del moño y se van
        for j, (a, b) in enumerate((((50, 14), (45, 2)), ((63, 12), (64, 0)), ((76, 15), (84, 4)))):
            ti = ts + 0.15 + 0.1 * j
            q = prog(t, ti, 0.3, SUAVE)
            sale = 1 - prog(t, ti + 0.9, 0.4)
            if q > 0 and sale > 0:
                (x1, y1), (x2, y2) = P([a, b])
                x2, y2 = x1 + (x2 - x1) * q, y1 + (y2 - y1) * q
                s += (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{TINTA}" '
                      f'stroke-width="{sw * 0.8:.1f}" stroke-linecap="round" opacity="{sale:.3f}"/>')
        return s

    # --- regalo en puntos braille (variante terminal, como «gift.txt»)
    @staticmethod
    @lru_cache(maxsize=None)
    def _mascara(cols=44, filas=40):
        out = {}
        for i in range(filas):
            for j in range(cols):
                u, v = (j + 0.5) / cols, (i + 0.5) / filas
                cinta = abs(u - 0.5) < 0.045
                if 0.40 <= v < 0.47 and 0.06 <= u <= 0.94:
                    out[(i, j)] = "r" if cinta or v < 0.425 else ("c" if i % 2 else "v")
                elif 0.49 <= v <= 1.0 and 0.11 <= u <= 0.89:
                    out[(i, j)] = "r" if cinta else ("c" if i % 2 else "v")
                else:
                    for cx in (0.34, 0.66):
                        if 0.72 < math.hypot((u - cx) / 0.16, (v - 0.21) / 0.15) < 1.0:
                            out[(i, j)] = "r"
                    if math.hypot((u - 0.5) / 0.05, (v - 0.36) / 0.05) < 1:
                        out[(i, j)] = "r"
        return tuple(sorted(out.items()))

    def _braille(self, t):
        cols, filas = 44, 40
        cx, cy = self.braille_c
        a = self.braille_w
        s_ = a / (cols * 1.25)
        X = lambda j: cx - a / 2 + j * s_ + (j // 2) * s_ * 0.5
        Y = lambda i: cy - filas * s_ * 1.1 / 2 + i * s_ + (i // 4) * s_ * 0.4
        col = {"v": NAV_VERDE, "c": NAV_VERDE_CLARO, "r": NAV_ROSA}
        r = s_ * 0.32
        ini = self.t0 + 0.4
        partes = []
        for (i, j), c in self._mascara():
            if t >= ini + 0.04 * i:
                partes.append(f'<circle cx="{X(j):.1f}" cy="{Y(i):.1f}" r="{r:.2f}" fill="{col[c]}"/>')
        return "".join(partes)

    def _ventana(self, t):
        p = prog(t, self.t0, 0.5)
        if p <= 0.001:
            return ""
        x, y, w, h = self.win
        bh = self.bar_h
        s = [f'<g opacity="{p:.3f}">',
             f'<path d="M{x} {y + bh} V{y + 18} Q{x} {y} {x + 18} {y} H{x + w - 18} Q{x + w} {y} {x + w} {y + 18} V{y + bh} Z" '
             f'fill="{TERM_BARRA}"/>']
        for k, c in enumerate(("#ed6a5e", "#f5bf4f", "#61c554")):
            s.append(f'<circle cx="{x + 42 + 36 * k}" cy="{y + bh / 2}" r="11" fill="{c}"/>')
        s.append(texto_svg(W / 2, y + bh / 2 + 10, self.archivo, "mono", 400, 30, TERM_TITULO, ancla="middle"))
        s.append(f'<path d="M{x} {y + bh} V{y + h - 18} Q{x} {y + h} {x + 18} {y + h} H{x + w - 18} Q{x + w} {y + h} '
                 f'{x + w} {y + h - 18} V{y + bh}" fill="none" stroke="{NAV_ROSA}" stroke-width="3" stroke-dasharray="10 10"/>')
        s.append("</g>")
        return "".join(s)

    def contenido(self, t, ctx):
        if self.variante == "tarjeta":
            s = self._regalo(t)
            s += self.tit.svg(t, self.t_txt, 0.12, self.tinta, ctx)
            if self.baj:
                s += self.baj.svg(t, self.tit.fin(self.t_txt, 0.12) + 0.1, 0.05, "#3a3935", ctx, dur=0.45,
                                  desenfoque=4, subir=8)
            return s
        s = self._ventana(t)
        if self.motivo == "regalo":
            s += self._braille(t)
        # en la terminal el texto aparece entero (como al imprimirse), no palabra por palabra
        s += self.tit.svg(t, self.t_txt, 0.0, CREMA, ctx, dur=0.4, desenfoque=0, subir=6)
        ult, px, t_fin = self.tit, self.tit.px, self.t_txt + 0.4
        if self.baj:
            s += self.baj.svg(t, self.t_txt + 0.3, 0.0, TERM_TENUE, ctx, dur=0.4, desenfoque=0, subir=6)
            ult, px, t_fin = self.baj, self.baj.px, self.t_txt + 0.7
        if t >= t_fin and ((t - t_fin) % 1.0) < 0.5:
            li = ult.n_lineas - 1
            xu = W / 2 + ult.ancho_lineas[li] / 2 + 10
            s += (f'<rect x="{xu:.1f}" y="{ult.base(li) - px * 0.8:.1f}" width="{px * 0.6:.1f}" height="{px:.1f}" '
                  f'fill="{TERM_TENUE}"/>')
        return s


# ---------------------------------------------------------------- figuras de datos
def _fmt(v, dec=None, unidad=""):
    if dec is None:
        dec = 0 if abs(v - round(v)) < 1e-9 else 1
    return f"{v:.{dec}f}{unidad}"


def _paso_bonito(rango, n=4):
    bruto = rango / max(1, n)
    e = 10 ** math.floor(math.log10(bruto)) if bruto > 0 else 1
    for k in (1, 2, 2.5, 5, 10):
        if bruto <= k * e:
            return k * e
    return 10 * e


def _escala(vals, cfg):
    """(min, max, paso) del eje: lo que diga el brief o redondeado hacia afuera (el cero se ve, salvo que se pida)."""
    lo, hi = cfg.get("min"), cfg.get("max")
    vmin, vmax = min(vals), max(vals)
    if lo is None:
        lo = 0 if vmin >= 0 else vmin
    if hi is None:
        hi = vmax
    paso = cfg.get("paso") or _paso_bonito(hi - lo)
    if cfg.get("min") is None:
        lo = math.floor(lo / paso) * paso
    if cfg.get("max") is None:
        hi = math.ceil(hi / paso - 1e-9) * paso
    return lo, hi, paso


def _ticks(lo, hi, paso):
    out, v = [], lo
    while v <= hi + paso * 1e-6:
        out.append(round(v, 6))
        v += paso
    return out


def _colores_series(series):
    """Un color de dato por figura: la serie con «resaltar» en naranja de datos, «comparar» en azul, lo demás gris."""
    if sum(1 for s in series if s.get("resaltar")) > 1:
        raise SystemExit("grafica: solo una serie puede llevar «resaltar».")
    if len(series) > 4:
        raise SystemExit("grafica: máximo 4 series (en vertical, 2 o 3 se leen mejor).")
    hay = any(s.get("resaltar") for s in series)
    out, grises = [], 0
    for k, s in enumerate(series):
        if s.get("resaltar") or (not hay and k == 0):
            out.append(DATO)
        elif s.get("comparar"):
            out.append(DATO_2)
        else:
            out.append(DATO_GRIS if grises == 0 else DATO_TENUE)
            grises += 1
    return out


def _barra_h(x, y, largo, grueso, color, r=8):
    if largo <= 0.5:
        return ""
    r = min(r, largo / 2, grueso / 2)
    return (f'<path d="M{x:.1f} {y:.1f} H{x + largo - r:.1f} Q{x + largo:.1f} {y:.1f} {x + largo:.1f} {y + r:.1f} '
            f'V{y + grueso - r:.1f} Q{x + largo:.1f} {y + grueso:.1f} {x + largo - r:.1f} {y + grueso:.1f} H{x:.1f} Z" '
            f'fill="{color}"/>')


def _barra_v(x, y_base, alto, grueso, color, r=8):
    if alto <= 0.5:
        return ""
    r = min(r, alto / 2, grueso / 2)
    top = y_base - alto
    return (f'<path d="M{x:.1f} {y_base:.1f} V{top + r:.1f} Q{x:.1f} {top:.1f} {x + r:.1f} {top:.1f} '
            f'H{x + grueso - r:.1f} Q{x + grueso:.1f} {top:.1f} {x + grueso:.1f} {top + r:.1f} V{y_base:.1f} Z" '
            f'fill="{color}"/>')


class Grafica(Escena):
    """Figura de datos con el sistema de Anthropic de 2026, en vertical: marco greige (el fondo «figura»), título
    corto en sans negrita, tarjeta marfil con la gráfica y pie de figura en dos niveles («Figura 1» en mono, el
    hallazgo en una frase en sans negrita, método y fuente en gris). Movimiento: la tarjeta sube, los ejes
    aparecen, las líneas se dibujan de izquierda a derecha (la serie resaltada al final), las barras crecen desde
    el eje, los puntos aparecen uno por uno; las etiquetas van al final de cada línea y el pie entra al último."""
    zoom_total = 0.015
    FORMAS = ("lineas", "barras_h", "barras_v", "puntos")
    PX_EJE, PX_ET = 30, 32

    def __init__(self, d, fondo, t0):
        if "fondo" not in d:
            d = dict(d, fondo="figura")
        super().__init__(d, fondo, t0)

    def duracion_def(self, d):
        return 7.0

    def armar(self):
        d = self.d
        self.forma = d.get("forma", "lineas")
        if self.forma not in self.FORMAS:
            raise SystemExit(f"Escena grafica: forma «{self.forma}» desconocida ({', '.join(self.FORMAS)}).")
        self.c_card = TARJETA_FIG if not self.oscuro else "#262624"
        self.c_txt_eje = TXT_EJE if not self.oscuro else "#b9b6ad"
        y = ZONA_SUP + 36
        self.tit = Bloque(d["titulo"].replace("**", ""), "sans", int(d.get("tamano", 56)), 900, peso=600, peso_neg=600,
                          max_lineas=2, px_min=44).colocar_arriba(y)
        self.caja(*self.tit.caja(), d["titulo"])
        y = self.tit.bottom
        self.sub = None
        if d.get("subtitulo"):
            self.sub = Bloque(d["subtitulo"], "sans", 32, 880, peso=500, peso_neg=600, interlinea=1.3, max_lineas=2,
                              px_min=26).colocar_arriba(y + 12)
            self.caja(*self.sub.caja(), d["subtitulo"])
            y = self.sub.bottom
        # pie de figura, de abajo hacia arriba
        A = W - 2 * MARGEN
        izq = dict(alinear="izquierda", x0=MARGEN)
        self.pie = []
        if d.get("figura"):
            self.pie.append(("figura", Bloque(d["figura"], "mono", 28, A, max_lineas=1, **izq)))
        if d.get("hallazgo"):
            self.pie.append(("hallazgo", Bloque(d["hallazgo"], "sans", 40, A, peso=600, peso_neg=600, interlinea=1.2,
                                                max_lineas=3, px_min=32, **izq)))
        if d.get("descripcion"):
            self.pie.append(("descripcion", Bloque(d["descripcion"], "sans", 29, A, interlinea=1.35, max_lineas=3,
                                                   px_min=24, **izq)))
        if d.get("fuente"):
            self.pie.append(("fuente", Bloque(d["fuente"], "mono", 23, A, interlinea=1.35, max_lineas=2, px_min=20, **izq)))
        abajo = ZONA_INF - 36
        for cual, b in reversed(self.pie):
            b.colocar_abajo(abajo)
            self.caja(*b.caja(), cual)
            abajo = b.top - (10 if cual != "hallazgo" else 14)
        top_pie = abajo
        yc = y + 40
        hc = top_pie - 40 - yc
        if hc < 560:
            raise SystemExit(f"Escena grafica: la tarjeta queda de {hc:.0f} px de alto (mínimo 560); acorta el título, "
                             "el subtítulo o el pie.")
        self.card = (60, yc, W - 120, hc)
        self.caja(*self.card, "tarjeta de la gráfica")
        # tiempos
        self.t_card = self.t0 + 0.25
        self.t_ejes = self.t_card + 0.35
        self.t_datos = self.t_ejes + 0.35
        getattr(self, "_armar_" + self.forma)()
        necesita = self.fin_datos - self.t_datos
        libre = self.dur - 2.7 - self.t_datos
        self.k = clamp(libre / necesita if necesita > 0 else 1, 0.55, 1.25)
        self.t_pie = self.t_datos + necesita * self.k + 0.25

    def momentos(self):
        return [(self.t_datos + (self.t_pie - self.t_datos) * 0.5, 1), (self.dur * 0.86, 0)]

    def T(self, rel):
        """Tiempo de la animación de datos, estirado o comprimido para que el pie entre a tiempo."""
        return self.t_datos + rel * self.k

    # ---- geometría común con ejes
    def _area(self, ancho_y, der, eje_y_tit=False, eje_x_tit=False, abajo=72):
        xc, yc, wc, hc = self.card
        izq = 34 + ancho_y + 20 + (44 if eje_y_tit else 0)
        arriba = 60
        abajo += 46 if eje_x_tit else 0
        self.area = (xc + izq, yc + arriba, wc - izq - der - 36, hc - arriba - abajo)
        if self.area[2] < 420:
            raise SystemExit("Escena grafica: no queda ancho para la gráfica; acorta los nombres de las series.")

    def _eje_y_svg(self, ticks, lo, hi, dec, unidad, rejilla=True, titulo=None):
        px0, py0, pw, ph = self.area
        Y = lambda v: py0 + ph * (1 - (v - lo) / (hi - lo))
        s = []
        for v in ticks:
            yy = Y(v)
            if rejilla and abs(v - lo) > 1e-9:
                s.append(f'<line x1="{px0}" y1="{yy:.1f}" x2="{px0 + pw}" y2="{yy:.1f}" stroke="{REJILLA}" stroke-width="2"/>')
            s.append(f'<line x1="{px0 - 10}" y1="{yy:.1f}" x2="{px0}" y2="{yy:.1f}" stroke="{EJE}" stroke-width="2.5"/>')
            s.append(texto_svg(px0 - 20, yy + 10, _fmt(v, dec, unidad), "sans", 400, self.PX_EJE, self.c_txt_eje,
                               ancla="end"))
        if titulo:
            xt, yt = self.card[0] + 44, py0 + ph / 2
            s.append(f'<text x="{xt:.1f}" y="{yt:.1f}" font-family="{FAMILIA["sans"]}" font-weight="500" font-size="28" '
                     f'fill="{self.c_txt_eje}" text-anchor="middle" transform="rotate(-90 {xt:.1f} {yt:.1f})">'
                     f'{escape(titulo)}</text>')
        s.append(f'<line x1="{px0}" y1="{py0 - 8}" x2="{px0}" y2="{py0 + ph}" stroke="{EJE}" stroke-width="2.5"/>')
        s.append(f'<line x1="{px0}" y1="{py0 + ph}" x2="{px0 + pw}" y2="{py0 + ph}" stroke="{EJE}" stroke-width="2.5"/>')
        return "".join(s)

    def _eje_x_tit(self):
        t = (self.d.get("eje_x") or {}).get("titulo")
        if not t:
            return ""
        px0, py0, pw, ph = self.area
        return texto_svg(px0 + pw / 2, py0 + ph + 104, t, "sans", 500, 28, self.c_txt_eje, ancla="middle")

    def _anotacion(self, t):
        an = self.d.get("anotacion")
        if not an:
            return ""
        q = prog(t, self.t_an, 0.45)
        if q <= 0:
            return ""
        px0, py0, pw, ph = self.area
        tw = medir(an["texto"], "sans", 500, 28)
        bw, bh = tw + 40, 56
        x = min(px0 + pw * float(an.get("x", 0.06)), px0 + pw - bw)
        y = py0 + ph * (1 - float(an.get("y", 0.92))) + 8 * (1 - q)
        return (f'<g opacity="{q:.3f}"><rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bh}" rx="14" '
                f'fill="{self.c_card}" stroke="{EJE}" stroke-width="2.5"/>'
                + texto_svg(x + 20, y + bh / 2 + 10, an["texto"], "sans", 500, 28, self.tinta) + "</g>")

    def _referencia(self, t, Y):
        ref = self.d.get("referencia")
        if not ref or "valor" not in ref:
            return ""
        q = prog(t, self.t_ejes + 0.2, 0.5)
        if q <= 0:
            return ""
        px0, py0, pw, ph = self.area
        yy = Y(ref["valor"])
        s = (f'<line x1="{px0}" y1="{yy:.1f}" x2="{px0 + pw * q:.1f}" y2="{yy:.1f}" stroke="{ERROR if not self.oscuro else CREMA}" '
             f'stroke-width="2.5" stroke-dasharray="10 8"/>')
        if ref.get("rotulo"):
            s += texto_svg(px0 + pw - 6, yy - 14, ref["rotulo"], "sans", 500, 26, self.c_txt_eje, q, ancla="end")
        return s

    # ---- líneas
    def _armar_lineas(self):
        d = self.d
        self.cats = d["categorias"]
        self.series = d["series"]
        self.cols = _colores_series(self.series)
        vals = [v for s in self.series for v in s["valores"] if v is not None]
        ey = d.get("eje_y") or {}
        self.lo, self.hi, paso = _escala(vals, ey)
        self.ticks = _ticks(self.lo, self.hi, paso)
        self.unidad, self.dec = d.get("unidad", ""), d.get("decimales")
        ancho_y = max(medir(_fmt(v, self.dec, self.unidad), "sans", 400, self.PX_EJE) for v in self.ticks)
        ancho_et = max(medir(s["nombre"], "sans", 600, self.PX_ET) for s in self.series) + 22
        self._area(ancho_y, ancho_et, bool(ey.get("titulo")), bool((d.get("eje_x") or {}).get("titulo")))
        px0, py0, pw, ph = self.area
        n = len(self.cats)
        self.X = lambda i: px0 + 30 + (pw - 60) * (i / max(1, n - 1))
        self.Y = lambda v: py0 + ph * (1 - (v - self.lo) / (self.hi - self.lo))
        # la serie resaltada entra al final: es lo último que se mira
        orden = sorted(range(len(self.series)), key=lambda k: 1 if self.cols[k] == DATO else 0)
        self.trazos = {}
        rel = 0.0
        for j, k in enumerate(orden):
            s = self.series[k]
            pts = [(self.X(i), self.Y(v)) for i, v in enumerate(s["valores"]) if v is not None]
            acum = [0.0]
            for a, b in zip(pts, pts[1:]):
                acum.append(acum[-1] + math.dist(a, b))
            dd = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
            self.trazos[k] = (pts, acum, dd, rel)
            rel += 1.5 if self.cols[k] == DATO else 1.1
        # etiquetas al final de cada línea, separadas si chocan
        fin = []
        for k, s in enumerate(self.series):
            pts = self.trazos[k][0]
            fin.append([pts[-1][1] + 10, k])
        fin.sort()
        for a, b in zip(fin, fin[1:]):
            if b[0] - a[0] < 38:
                b[0] = a[0] + 38
        self.y_et = {k: y for y, k in fin}
        self.fin_datos = self.t_datos + rel + 0.2
        self.dur_linea = {k: (1.5 if self.cols[k] == DATO else 1.1) - 0.15 for k in self.trazos}

    def _svg_lineas(self, t):
        px0, py0, pw, ph = self.area
        d = self.d
        e = prog(t, self.t_ejes, 0.45)
        s = ""
        if e > 0:
            g = []
            for b in d.get("bandas", []):
                xa, xb = max(px0, self.X(b["desde"]) - 20), min(px0 + pw, self.X(b["hasta"]) + 20)
                g.append(f'<rect x="{xa:.1f}" y="{py0:.1f}" width="{xb - xa:.1f}" height="{ph:.1f}" fill="{BANDA}"/>')
                if b.get("rotulo"):
                    g.append(texto_svg((xa + xb) / 2, py0 + 34, b["rotulo"], "sans", 600, 24, self.c_txt_eje,
                                       ancla="middle"))
            g.append(self._eje_y_svg(self.ticks, self.lo, self.hi, self.dec, self.unidad,
                                     titulo=(d.get("eje_y") or {}).get("titulo")))
            n = len(self.cats)
            cada = max(1, math.ceil(n / int(d.get("max_etiquetas_x", 6))))
            for i, c in enumerate(self.cats):
                if i % cada and i != n - 1:
                    continue
                x = self.X(i)
                g.append(f'<line x1="{x:.1f}" y1="{py0 + ph}" x2="{x:.1f}" y2="{py0 + ph + 10}" stroke="{EJE}" stroke-width="2.5"/>')
                for k, parte in enumerate(str(c).split("\n")):
                    g.append(texto_svg(x, py0 + ph + 46 + 30 * k, parte, "sans", 400, self.PX_EJE, self.c_txt_eje,
                                       ancla="middle"))
            g.append(self._eje_x_tit())
            s += f'<g opacity="{e:.3f}">{"".join(g)}</g>'
        s += self._referencia(t, self.Y)
        # las grises abajo, la resaltada encima
        for k in sorted(self.trazos, key=lambda k: 1 if self.cols[k] == DATO else 0):
            pts, acum, dd, rel = self.trazos[k]
            col = self.cols[k]
            p = prog(t, self.T(rel), self.dur_linea[k] * self.k, SUAVE)
            if p <= 0:
                continue
            total = acum[-1]
            grosor = 7 if col == DATO else 5
            s += trazo_parcial(dd, total, p, col, grosor)
            for (x, y), a in zip(pts, acum):
                q = clamp((p * total - a + 1) / 40)
                if q > 0:
                    s += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{(9 if col == DATO else 7) * (0.5 + 0.5 * q):.1f}" fill="{col}" opacity="{q:.3f}"/>'
            q = prog(t, self.T(rel) + self.dur_linea[k] * self.k - 0.1, 0.35)
            if q > 0:
                s += texto_svg(pts[-1][0] + 18, self.y_et[k], self.series[k]["nombre"], "sans", 600, self.PX_ET,
                               col if col != DATO_TENUE else self.c_txt_eje, q)
        return s + self._anotacion(t)

    # ---- barras horizontales (ranking: etiqueta encima, valor al final, sin rejilla)
    def _armar_barras_h(self):
        d = self.d
        items = d["barras"][:6]
        if d.get("ordenar", True):
            items = sorted(items, key=lambda it: -it["valor"])
        self.items = items
        hay = any(it.get("resaltar") for it in items)
        self.cols = [DATO if (it.get("resaltar") or (not hay and k == 0)) else
                     (DATO_TENUE if it.get("gris") else DATO_GRIS) for k, it in enumerate(items)]
        self.unidad, self.dec = d.get("unidad", ""), d.get("decimales")
        xc, yc, wc, hc = self.card
        self.area = (xc + 48, yc + 56, wc - 96, hc - 100)
        self.vmax = float((d.get("eje_y") or {}).get("max") or max(it["valor"] for it in items))
        self.ancho_val = max(medir(_fmt(it["valor"], self.dec, self.unidad), "sans", 600, 32) for it in items) + 22
        self.fin_datos = self.t_datos + 0.3 * (len(items) - 1) + 1.0

    def _svg_barras_h(self, t):
        px0, py0, pw, ph = self.area
        n = len(self.items)
        fila = min(ph / n, 220)
        grueso = min(64, fila * 0.34)
        y0 = py0 + (ph - fila * n) / 2          # con pocas barras, el bloque va centrado en la tarjeta
        s = ""
        e = prog(t, self.t_ejes, 0.45)
        if e > 0:
            s += (f'<line x1="{px0}" y1="{y0 - 6:.1f}" x2="{px0}" y2="{y0 + fila * n:.1f}" stroke="{EJE}" '
                  f'stroke-width="2.5" opacity="{e:.3f}"/>')
        for k, it in enumerate(self.items):
            yy = y0 + fila * k + (fila - (52 + grueso)) / 2
            ti = self.T(0.3 * k)
            q = prog(t, ti, 0.4)
            if q > 0:
                gris = self.cols[k] == DATO_TENUE
                s += texto_svg(px0 + 20, yy + 34 + 8 * (1 - q), it["etiqueta"], "sans", 600, 32,
                               self.c_txt_eje if gris else self.tinta, q)
            g = prog(t, ti + 0.1, 0.8 * self.k, SUAVE)
            largo = (pw - 20 - self.ancho_val) * it["valor"] / self.vmax
            s += _barra_h(px0, yy + 52, largo * g, grueso, self.cols[k])
            v = prog(t, ti + 0.1 + 0.7 * self.k, 0.3)
            if v > 0:
                s += texto_svg(px0 + largo + 16, yy + 52 + grueso / 2 + 11, _fmt(it["valor"], self.dec, self.unidad),
                               "sans", 600, 32, self.cols[k] if self.cols[k] == DATO else self.c_txt_eje, v)
        return s + self._anotacion(t)

    # ---- columnas (barras verticales con eje)
    def _armar_barras_v(self):
        d = self.d
        self.items = d["barras"][:6]
        hay = any(it.get("resaltar") for it in self.items)
        self.cols = [DATO if (it.get("resaltar") or (not hay and k == len(self.items) - 1)) else
                     (DATO_TENUE if it.get("gris") else DATO_GRIS) for k, it in enumerate(self.items)]
        self.unidad, self.dec = d.get("unidad", ""), d.get("decimales")
        ey = d.get("eje_y") or {}
        self.lo, self.hi, paso = _escala([it["valor"] for it in self.items], ey)
        self.ticks = _ticks(self.lo, self.hi, paso)
        ancho_y = max(medir(_fmt(v, self.dec, self.unidad), "sans", 400, self.PX_EJE) for v in self.ticks)
        self._area(ancho_y, 0, bool(ey.get("titulo")), bool((d.get("eje_x") or {}).get("titulo")),
                   abajo=72 + 30 * (max(len(str(it["etiqueta"]).split("\n")) for it in self.items) - 1))
        px0, py0, pw, ph = self.area
        self.Y = lambda v: py0 + ph * (1 - (v - self.lo) / (self.hi - self.lo))
        self.fin_datos = self.t_datos + 0.25 * (len(self.items) - 1) + 1.0

    def _svg_barras_v(self, t):
        px0, py0, pw, ph = self.area
        d = self.d
        n = len(self.items)
        slot = pw / n
        grueso = min(120, slot * 0.56)
        s = ""
        e = prog(t, self.t_ejes, 0.45)
        if e > 0:
            g = self._eje_y_svg(self.ticks, self.lo, self.hi, self.dec, self.unidad,
                                titulo=(d.get("eje_y") or {}).get("titulo"))
            for k, it in enumerate(self.items):
                x = px0 + slot * (k + 0.5)
                for j, parte in enumerate(str(it["etiqueta"]).split("\n")):
                    g += texto_svg(x, py0 + ph + 46 + 30 * j, parte, "sans", 400, self.PX_EJE, self.c_txt_eje,
                                   ancla="middle")
            g += self._eje_x_tit()
            s += f'<g opacity="{e:.3f}">{g}</g>'
        s += self._referencia(t, self.Y)
        base = self.Y(max(self.lo, 0))
        for k, it in enumerate(self.items):
            ti = self.T(0.25 * k)
            g = prog(t, ti, 0.75 * self.k, SUAVE)
            x = px0 + slot * (k + 0.5) - grueso / 2
            alto = base - self.Y(it["valor"])
            s += _barra_v(x, base, alto * g, grueso, self.cols[k])
            v = prog(t, ti + 0.65 * self.k, 0.3)
            if v > 0:
                s += texto_svg(x + grueso / 2, base - alto - 16, _fmt(it["valor"], self.dec, self.unidad), "sans", 600,
                               30, self.cols[k] if self.cols[k] == DATO else self.c_txt_eje, v, ancla="middle")
        return s + self._anotacion(t)

    # ---- puntos (dispersión)
    def _armar_puntos(self):
        d = self.d
        self.series = d["series"]
        cols = _colores_series(self.series)
        self.cols = [DATO_TENUE if c == DATO_GRIS else c for c in cols]
        xs = [p[0] for s in self.series for p in s["puntos"]]
        ys = [p[1] for s in self.series for p in s["puntos"]]
        ex, ey = d.get("eje_x") or {}, d.get("eje_y") or {}
        self.xlo, self.xhi, xp = _escala(xs, ex)
        self.lo, self.hi, yp = _escala(ys, ey)
        self.xticks = _ticks(self.xlo, self.xhi, xp)
        self.ticks = _ticks(self.lo, self.hi, yp)
        self.unidad, self.dec = d.get("unidad", ""), d.get("decimales")
        ancho_y = max(medir(_fmt(v, self.dec, self.unidad), "sans", 400, self.PX_EJE) for v in self.ticks)
        self._area(ancho_y, 20, bool(ey.get("titulo")), bool(ex.get("titulo")))
        px0, py0, pw, ph = self.area
        self.X = lambda v: px0 + pw * (v - self.xlo) / (self.xhi - self.xlo)
        self.Y = lambda v: py0 + ph * (1 - (v - self.lo) / (self.hi - self.lo))
        orden = sorted(range(len(self.series)), key=lambda k: 1 if self.cols[k] == DATO else 0)
        self.plan, rel = {}, 0.0
        for k in orden:
            pts = self.series[k]["puntos"]
            dt = min(0.07, 1.1 / max(1, len(pts)))
            self.plan[k] = (rel, dt)
            rel += len(pts) * dt + (0.7 if self.series[k].get("tendencia") else 0.2)
        self.fin_datos = self.t_datos + rel + 0.2

    def _svg_puntos(self, t):
        px0, py0, pw, ph = self.area
        d = self.d
        s = ""
        e = prog(t, self.t_ejes, 0.45)
        if e > 0:
            g = self._eje_y_svg(self.ticks, self.lo, self.hi, self.dec, self.unidad,
                                titulo=(d.get("eje_y") or {}).get("titulo"))
            for v in self.xticks:
                x = self.X(v)
                g += f'<line x1="{x:.1f}" y1="{py0 + ph}" x2="{x:.1f}" y2="{py0 + ph + 10}" stroke="{EJE}" stroke-width="2.5"/>'
                g += texto_svg(x, py0 + ph + 46, _fmt(v, self.dec), "sans", 400, self.PX_EJE, self.c_txt_eje, ancla="middle")
            g += self._eje_x_tit()
            s += f'<g opacity="{e:.3f}">{g}</g>'
        s += self._referencia(t, self.Y)
        for k in sorted(self.plan, key=lambda k: 1 if self.cols[k] == DATO else 0):
            ser, col = self.series[k], self.cols[k]
            rel, dt = self.plan[k]
            pts = ser["puntos"]
            for i, (vx, vy) in enumerate(pts):
                q = prog(t, self.T(rel + i * dt), 0.3)
                if q > 0:
                    s += (f'<circle cx="{self.X(vx):.1f}" cy="{self.Y(vy):.1f}" r="{10 * (0.5 + 0.5 * q):.1f}" '
                          f'fill="{col}" opacity="{q:.3f}"/>')
            tf = self.T(rel + len(pts) * dt) + 0.1
            if ser.get("tendencia") and len(pts) > 1:
                mx = sum(p[0] for p in pts) / len(pts)
                my = sum(p[1] for p in pts) / len(pts)
                sxx = sum((p[0] - mx) ** 2 for p in pts) or 1
                b1 = sum((p[0] - mx) * (p[1] - my) for p in pts) / sxx
                x1, x2 = min(p[0] for p in pts), max(p[0] for p in pts)
                q = prog(t, tf, 0.6, SUAVE)
                if q > 0:
                    xa, ya = self.X(x1), self.Y(my + b1 * (x1 - mx))
                    xb, yb = self.X(x2), self.Y(my + b1 * (x2 - mx))
                    s += (f'<line x1="{xa:.1f}" y1="{ya:.1f}" x2="{xa + (xb - xa) * q:.1f}" y2="{ya + (yb - ya) * q:.1f}" '
                          f'stroke="{col if col != DATO_TENUE else DATO_GRIS}" stroke-width="4" stroke-dasharray="14 10"/>')
            q = prog(t, tf + 0.4, 0.35)
            if q > 0:
                vx, vy = ser.get("rotulo_en") or max(pts, key=lambda p: p[0])
                s += texto_svg(self.X(vx), self.Y(vy) - 24, ser["nombre"], "sans", 600, self.PX_ET,
                               col if col != DATO_TENUE else self.c_txt_eje, q, ancla="end" if not ser.get("rotulo_en") else "middle")
        return s + self._anotacion(t)

    def contenido(self, t, ctx):
        s = self.tit.svg(t, self.t0, 0.08, self.tinta, ctx)
        if self.sub:
            s += self.sub.svg(t, self.tit.fin(self.t0, 0.08) - 0.1, 0.04, self.muted, ctx, dur=0.4, desenfoque=4, subir=8)
        p = prog(t, self.t_card, 0.55)
        if p > 0.001:
            x, y, w, h = self.card
            dy = 30 * (1 - p)
            s += f'<rect x="{x}" y="{y + dy:.1f}" width="{w}" height="{h:.1f}" rx="24" fill="{self.c_card}" opacity="{p:.3f}"/>'
        self.t_an = self.t_pie - 0.15
        s += getattr(self, "_svg_" + self.forma)(t)
        # pie en dos tiempos: «Figura 1» y el hallazgo; luego método y fuente
        ti = self.t_pie
        for cual, b in self.pie:
            if cual == "figura":
                s += b.svg(t, ti, 0.0, self.muted, ctx, dur=0.4, desenfoque=0, subir=8)
                ti += 0.2
            elif cual == "hallazgo":
                s += b.svg(t, ti, 0.07, self.tinta, ctx)
                ti = b.fin(ti, 0.07) + 0.05
            else:
                s += b.svg(t, ti, 0.0, self.muted, ctx, dur=0.45, desenfoque=0, subir=6)
                ti += 0.25
        return s


class Hallazgos(Escena):
    """Varios resultados sin «1. 2. 3.», uno tras otro. estilo «indice»: 01 02 03 en mono gris con filetes finos
    que se dibujan antes de cada fila (los índices de anthropic.com); título del hallazgo en sans negrita, línea
    serif gris y, si se pide, una cifra serif a la derecha. estilo «entradilla»: una entrada en negrita y una frase,
    en uno o dos grupos que se contraponen (con su nombre y una rayita de color)."""
    zoom_total = 0.015

    def duracion_def(self, d):
        n = len(d.get("items") or [it for g in d.get("grupos", []) for it in g["items"]])
        return 1.6 + 1.7 * n

    def armar(self):
        d = self.d
        self.estilo = d.get("estilo", "indice")
        if self.estilo not in ("indice", "entradilla"):
            raise SystemExit(f"Escena hallazgos: estilo «{self.estilo}» desconocido (indice, entradilla o tarjetas).")
        self.tit = (Bloque(d["titulo"], "serif", int(d.get("tamano", 84)), 880, alinear="izquierda", x0=MARGEN,
                           max_lineas=3) if d.get("titulo") else None)
        self.fte = (Bloque(d["fuente"], "mono", 23, W - 2 * MARGEN, interlinea=1.35, alinear="izquierda", x0=MARGEN,
                           max_lineas=2, px_min=20) if d.get("fuente") else None)
        self.c_regla = mezcla(self.tinta, self.fondo, 0.22)
        arriba, abajo = ZONA_SUP + 40, ZONA_INF - 40
        if self.fte:
            self.fte.colocar_abajo(abajo)
            self.caja(*self.fte.caja(), d["fuente"])
            abajo = self.fte.top - 40
        self.filas = []      # dict: num?, tit, txt?, cifra?, h, grupo?
        if self.estilo == "indice":
            items = d["items"][:5]
            cifras = any(it.get("cifra") for it in items)
            x_txt = MARGEN + 100
            ancho = W - MARGEN - x_txt - (220 if cifras else 0)
            for k, it in enumerate(items):
                tt = Bloque(it["titulo"], "sans", int(d.get("tamano_item", 50)), ancho, peso=600, peso_neg=600,
                            interlinea=1.2, alinear="izquierda", x0=x_txt, max_lineas=2, px_min=38)
                tx = (Bloque(it["texto"], "serif", 42, ancho, interlinea=1.28, alinear="izquierda", x0=x_txt,
                             max_lineas=3, px_min=32) if it.get("texto") else None)
                self.filas.append({"num": f"{k + 1:02d}", "tit": tt, "txt": tx, "cifra": it.get("cifra"),
                                   "h": tt.alto + ((12 + tx.alto) if tx else 0)})
        else:
            grupos = d.get("grupos") or [{"items": d["items"]}]
            if len(grupos) > 2 or any(len(g["items"]) > 3 for g in grupos):
                raise SystemExit("Escena hallazgos (entradilla): máximo 2 grupos de 3.")
            for j, g in enumerate(grupos):
                for q, it in enumerate(g["items"]):
                    lead = it["titulo"].strip().rstrip(".") + "."
                    texto = "**" + lead + "**" + ((" " + it["texto"]) if it.get("texto") else "")
                    b = Bloque(texto, "serif", int(d.get("tamano_item", 64)), W - 2 * MARGEN, interlinea=1.2,
                               alinear="izquierda", x0=MARGEN, max_lineas=4, px_min=44)
                    self.filas.append({"tit": b, "txt": None, "h": b.alto,
                                       "grupo": (j, g.get("nombre")) if q == 0 and g.get("nombre") else None,
                                       "nuevo_grupo": q == 0 and j > 0})
        n = len(self.filas)
        cont = sum(f["h"] for f in self.filas) + sum(70 for f in self.filas if f.get("grupo"))
        alto_tit = (self.tit.alto + 70) if self.tit else 0
        libre = abajo - arriba - alto_tit - cont
        extra = sum(1 for f in self.filas if f.get("nuevo_grupo"))
        if self.estilo == "indice":
            self.pad = clamp(libre / (2 * n + 1.5), 22, 64)
            usado = cont + 2 * self.pad * n
        else:
            self.pad = clamp(libre / max(1, n - 1 + 1.6 * extra + 1.5), 34, 90)
            usado = cont + self.pad * (n - 1 + 1.6 * extra)
        if alto_tit + usado > abajo - arriba + 1:
            raise SystemExit("Escena hallazgos: no cabe; usa menos elementos o textos más cortos.")
        y = arriba + (abajo - arriba - alto_tit - usado) * 0.46
        if self.tit:
            self.tit.colocar_arriba(y)
            self.caja(*self.tit.caja(), d["titulo"])
            y = self.tit.bottom + 70
        for f in self.filas:
            if self.estilo == "indice":
                f["y_regla"] = y
                f["tit"].colocar_arriba(y + self.pad)
                f["y_num"] = f["tit"].base(0)
                self.caja(MARGEN, f["tit"].top, 70, f["tit"].px, f["num"])
                if f["txt"]:
                    f["txt"].colocar_arriba(f["tit"].bottom + 12)
                    self.caja(*f["txt"].caja(), " ".join(p[0] for p in f["txt"].palabras))
                if f["cifra"]:
                    self.caja(W - MARGEN - 210, f["tit"].top - 10, 210, 90, f["cifra"])
                y += f["h"] + 2 * self.pad
            else:
                if f.get("nuevo_grupo"):
                    y += self.pad * 0.6
                if f.get("grupo"):
                    f["y_grupo"] = y
                    self.caja(MARGEN, y, 400, 56, f["grupo"][1])
                    y += 70
                f["tit"].colocar_arriba(y)
                y = f["tit"].bottom + self.pad
            self.caja(*f["tit"].caja(), " ".join(p[0] for p in f["tit"].palabras))
        self.y_fin = y
        ini = (self.tit.fin(self.t0, 0.12) + 0.15) if self.tit else self.t0 + 0.2
        self.S = clamp((self.dur - ini - 1.8) / n, 0.8, 2.4)
        self.ti = [ini + k * self.S for k in range(n)]

    def momentos(self):
        return [(self.ti[min(1, len(self.ti) - 1)] + 0.5, 1), (self.dur * 0.86, 0)]

    def contenido(self, t, ctx):
        s = self.tit.svg(t, self.t0, 0.12, self.tinta, ctx) if self.tit else ""
        for k, f in enumerate(self.filas):
            ti = self.ti[k]
            if self.estilo == "indice":
                # el filete se dibuja en tinta y luego se aclara: marca la fila nueva sin otro color
                p = prog(t, ti, 0.5, SUAVE)
                if p > 0:
                    osc = 1 - prog(t, ti + 0.9, 0.6)
                    col = mezcla(self.tinta, self.c_regla, 0.75 * osc) if osc > 0 else self.c_regla
                    s += (f'<line x1="{MARGEN}" y1="{f["y_regla"]:.1f}" x2="{MARGEN + (W - 2 * MARGEN) * p:.1f}" '
                          f'y2="{f["y_regla"]:.1f}" stroke="{col}" stroke-width="2"/>')
                q = prog(t, ti + 0.15, 0.4)
                if q > 0:
                    s += texto_svg(MARGEN, f["y_num"] + 8 * (1 - q), f["num"], "mono", 400, 38, self.muted, q)
                s += f["tit"].svg(t, ti + 0.2, 0.07, self.tinta, ctx)
                fin = f["tit"].fin(ti + 0.2, 0.07)
                if f["txt"]:
                    s += f["txt"].svg(t, fin, 0.03, self.muted, ctx, dur=0.4, desenfoque=4, subir=8)
                if f["cifra"]:
                    q = prog(t, fin, 0.45)
                    if q > 0:
                        s += texto_svg(W - MARGEN, f["y_num"] + 14 + 10 * (1 - q), f["cifra"], "serif", 400, 84,
                                       self.tinta, q, ancla="end")
            else:
                if f.get("grupo"):
                    j, nombre = f["grupo"]
                    p = prog(t, ti - 0.1, 0.4, SUAVE)
                    if p > 0:
                        col = DATO if j == 0 else DATO_GRIS
                        s += (f'<line x1="{MARGEN}" y1="{f["y_grupo"]:.1f}" x2="{MARGEN + 56 * p:.1f}" '
                              f'y2="{f["y_grupo"]:.1f}" stroke="{col}" stroke-width="5" stroke-linecap="round"/>')
                        s += texto_svg(MARGEN, f["y_grupo"] + 48, nombre, "sans", 600, 30, self.muted, p)
                s += f["tit"].svg(t, ti + (0.25 if f.get("grupo") else 0.0), 0.07, self.tinta, ctx)
        if self.fte:
            s += self.fte.svg(t, self.ti[-1] + 0.6, 0.0, self.muted, ctx, dur=0.45, desenfoque=0, subir=6)
        return s


# ---------------------------------------------------------------- listas con capas (pasos y hallazgos con «estilo»)
# Estilos nuevos de `pasos` (demo, nodos, diagonal, tareas) y de `hallazgos` (tarjetas). Salen de la investigación
# «tanda 2» y serios §2.4: tarjetas de UI flotantes con sombra, cursor, trazos a mano y «atenuada + foco» (lo base
# apagado en gris, lo relevante blanco y levantado). El estilo «pantalla» (clase Pasos) sigue siendo el de por defecto.

def tarjeta_svg(x, y, w, h, ctx, fill=BLANCO, rx=40, sombra=0.10, dy_sombra=16, borde=None, opacidad=1.0, extra=""):
    """Tarjeta redondeada con sombra suave (la sombra se apaga con `sombra`=0)."""
    s = ""
    if sombra > 0.002:
        s += (f'<rect x="{x + 10:.1f}" y="{y + dy_sombra:.1f}" width="{max(0, w - 20):.1f}" height="{h:.1f}" rx="{rx}" '
              f'fill="{TINTA}" opacity="{sombra * opacidad:.3f}" filter="url(#{ctx.sombra()})"/>')
    b = f' stroke="{borde}" stroke-width="2"' if borde else ""
    s += (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{fill}"{b} '
          f'opacity="{opacidad:.3f}"{extra}/>')
    return s


def cursor_flecha(x, y, op=1.0, escala=3.3, presion=0.0):
    """Puntero de flecha dibujado (punta en x, y): tinta con borde blanco. `presion` 0–1 lo achica un poco (clic)."""
    pts = [(0, 0), (0, 17), (4.2, 13.2), (7, 19.6), (9.6, 18.5), (6.9, 12.3), (12.4, 12.3)]
    k = escala * (1 - 0.12 * presion)
    d = "M" + " L".join(f"{x + px * k:.1f} {y + py * k:.1f}" for px, py in pts) + " Z"
    return (f'<path d="{d}" fill="{TINTA}" stroke="{BLANCO}" stroke-width="2.6" stroke-linejoin="round" '
            f'opacity="{op:.3f}"/>')


def lineas_bloque(b):
    """Texto de cada línea de un Bloque, con la x de su primera palabra."""
    out = []
    for li in range(b.n_lineas):
        pal = [p for p in b.palabras if p[3] == li]
        out.append((" ".join(p[0] for p in pal), pal[0][2], b.base(li)))
    return out


def escribir_svg(b, n, color, fam, peso, cursor=True, t=0.0, terminado=False, op=1.0, dy=0.0):
    """Los primeros `n` caracteres de un Bloque, con cursor de barra al final (sólido al escribir, parpadeo al acabar)."""
    s, quedan, cx, cy = "", n, None, None
    for txt, x, base in lineas_bloque(b):
        if quedan <= 0 and cx is not None:
            break
        parte = txt[:max(0, quedan)]
        if parte:
            s += texto_svg(x, base + dy, parte, fam, peso, b.px, color, op)
        cx, cy = x + medir(parte, fam, peso, b.px), base + dy
        quedan -= len(txt) + 1
    if cursor and cx is not None and (not terminado or (t % 1.0) < 0.5):
        s += (f'<rect x="{cx + 4:.1f}" y="{cy - b.px * 0.82:.1f}" width="3.5" height="{b.px * 1.02:.1f}" '
              f'fill="{color}" opacity="{op:.3f}"/>')
    return s


def subrayado_svg(b, p, color, grosor=6, dy=0.0, semilla=0):
    """Trazo a mano bajo las palabras en negrita de la primera línea que las tenga (se dibuja con p 0–1)."""
    neg = [w for w in b.palabras if w[1]]
    if not neg or p <= 0:
        return ""
    li = neg[0][3]
    ws = [w for w in neg if w[3] == li]
    x1, x2 = ws[0][2] - 6, ws[-1][2] + ws[-1][4] + 8
    y = b.base(li) + b.px * 0.16 + dy
    pts = [(x1, y + 4), (x1 + (x2 - x1) * 0.35, y - 1), (x1 + (x2 - x1) * 0.7, y + 3), (x2, y - 3)]
    P = Trazo._catmull(pts, 12)
    d = "M" + " L".join(f"{a:.1f} {c:.1f}" for a, c in P)
    largo = sum(math.dist(P[i], P[i + 1]) for i in range(len(P) - 1))
    return trazo_parcial(d, largo, p, color, grosor)


class _ListaCapas(Escena):
    """Base de los estilos con capas de `pasos`: cabecera fija (etiqueta sans, contador mono «02 / 04» y filete que
    se llena), tiempos por paso y el registro para la revisión (n, S, ts)."""
    zoom_total = 0.02
    CABECERA = True
    FINAL = 0.0          # segundos al final para el resumen

    def duracion_def(self, d):
        return 0.4 + 3.6 * len(d["pasos"][:6]) + self.FINAL

    def armar(self):
        d = self.d
        self.items = d["pasos"][:6]
        self.n = len(self.items)
        if self.n < 2:
            raise SystemExit("Escena pasos: hacen falta al menos 2 pasos.")
        self.etq = d.get("titulo", "")
        self.y_etq = ZONA_SUP + 84
        self.y_filete = ZONA_SUP + 122
        if self.CABECERA:
            self.caja(MARGEN, ZONA_SUP + 50, W - 2 * MARGEN, 80, self.etq or "cabecera de pasos", False)
        self.c_regla = mezcla(self.tinta, self.fondo, 0.2)
        self.c_atenuado = mezcla(BLANCO, self.fondo, 0.42)
        self.inicio_pasos()
        self.armar_estilo()

    def inicio_pasos(self, ini=None):
        ini = self.t0 if ini is None else ini
        self.S = (self.dur - ini - self.FINAL) / self.n
        self.ts = [ini + i * self.S for i in range(self.n)]
        self.t_final = self.dur - self.FINAL

    def armar_estilo(self):
        pass

    def actual(self, t):
        return max(i for i in range(self.n) if t >= self.ts[i]) if t >= self.ts[0] else 0

    def momentos(self):
        return [(self.ts[0] + 0.6, 1)] + [(ti + self.S * 0.8, 0) for ti in self.ts]

    def fijo(self, t, ctx):
        if not self.CABECERA:
            return ""
        op = prog(t, self.t0, 0.5)
        s = f'<g opacity="{op:.3f}">'
        if self.etq:
            s += texto_svg(MARGEN, self.y_etq, self.etq, "sans", 500, 34, self.tinta)
        for j in range(self.n):
            a = prog(t, self.ts[j] - 0.05, 0.35) if j > 0 else 1.0
            b = prog(t, self.ts[j + 1] - 0.05, 0.35) if j + 1 < self.n else 0.0
            vis = a * (1 - b)
            if vis > 0.001:
                dy = 12 * (1 - a) - 12 * b
                s += texto_svg(W - MARGEN, self.y_etq + dy, f"{j + 1:02d} / {self.n:02d}", "mono", 400, 32,
                               self.muted, vis, "end")
        x1, x2 = MARGEN, W - MARGEN
        s += f'<line x1="{x1}" y1="{self.y_filete}" x2="{x2}" y2="{self.y_filete}" stroke="{self.c_regla}" stroke-width="2"/>'
        lleno = 0.0
        for j in range(self.n):
            lleno += prog(t, self.ts[j] + (0.1 if j else 0.3), 0.7)
        if lleno > 0.001:
            s += (f'<line x1="{x1}" y1="{self.y_filete}" x2="{x1 + (x2 - x1) * lleno / self.n:.1f}" y2="{self.y_filete}" '
                  f'stroke="{self.tinta}" stroke-width="2.5"/>')
        return s + "</g>"


class PasosDemo(_ListaCapas):
    """Una idea por pantalla con la muestra de la acción: titular serif con un trazo a mano bajo la palabra clave y,
    debajo, una tarjeta blanca flotante (con dos hojas atenuadas detrás) donde se escribe solo el ejemplo: una pregunta
    con su etiqueta o una caja de prompt estilo Claude con botón de enviar. Abajo, la línea sans del paso."""
    zoom_total = 0.0
    EMPUJE = 0.45
    CW = W - 2 * MARGEN

    def armar_estilo(self):
        d = self.d
        arriba, abajo = self.y_filete + 70, ZONA_INF - 40
        self.ps = []
        for it in self.items:
            tit = Bloque(it["titulo"], "serif", int(d.get("tamano", 90)), 880, alinear="izquierda", x0=MARGEN,
                         max_lineas=3, px_min=60)
            txt = (Bloque(it["texto"], "sans", 42, 860, interlinea=1.35, alinear="izquierda", x0=MARGEN + 2,
                          max_lineas=3, px_min=32) if it.get("texto") else None)
            m = it.get("muestra")
            card = None
            if m:
                prompt = m.get("tipo") == "prompt"
                px = 48 if prompt else 54
                cuerpo = Bloque(m["texto"], "sans", px, self.CW - 112, interlinea=1.32, alinear="izquierda",
                                x0=MARGEN + 56, max_lineas=4, px_min=34)
                if prompt:
                    h = 56 + cuerpo.alto + 40 + 72 + 36
                else:
                    h = 56 + 44 + 30 + cuerpo.alto + 60
                card = {"prompt": prompt, "etq": m.get("etiqueta", ""), "cuerpo": cuerpo, "h": h,
                        "chars": sum(len(l[0]) + 1 for l in lineas_bloque(cuerpo))}
            alto = tit.alto + ((70 + card["h"] + 72) if card else 0) + ((48 + txt.alto) if txt else 0)
            top = max(arriba, (arriba + abajo) / 2 - alto / 2 - 10)
            if top + alto > abajo + 1:
                raise SystemExit(f"Escena pasos (demo): «{it['titulo']}» no cabe; acorta el título o la muestra.")
            tit.colocar_arriba(top)
            self.caja(*tit.caja(), it["titulo"], False)
            y = tit.bottom
            if card:
                card["y"] = y + 70
                self.otros.append(("tarjeta", MARGEN, card["y"], self.CW, card["h"] + 72, "muestra", False))
                if card["prompt"]:
                    card["cuerpo"].colocar_arriba(card["y"] + 56)
                else:
                    card["y_etq"] = card["y"] + 56 + 30
                    card["cuerpo"].colocar_arriba(card["y"] + 56 + 44 + 30)
                self.caja(*card["cuerpo"].caja(), m["texto"], False)
                y = card["y"] + card["h"] + 72
            if txt:
                txt.colocar_arriba(y + 48)
                self.caja(*txt.caja(), it["texto"], False)
            self.ps.append((tit, card, txt))

    def muestra(self, card, t, ti, ctx):
        p = prog(t, ti + 0.45, 0.6)
        if p <= 0.001:
            return ""
        x, w, h = MARGEN, self.CW, card["h"]
        dy = 50 * (1 - p)
        y = card["y"] + dy
        s = ""
        # dos hojas atenuadas detrás: la muestra es la de arriba de un montón
        for k, (ins, baja, a) in enumerate(((64, 68, 0.28), (32, 34, 0.6))):
            q = prog(t, ti + 0.55 + 0.08 * (1 - k), 0.6)
            s += tarjeta_svg(x + ins, y + baja * q, w - 2 * ins, h, ctx, mezcla(BLANCO, self.fondo, a), rx=40,
                             sombra=0.0, opacidad=p)
        s += tarjeta_svg(x, y, w, h, ctx, BLANCO, rx=40, sombra=0.12, dy_sombra=22, opacidad=p,
                         borde=LINEA if card["prompt"] else None)
        cuerpo = card["cuerpo"]
        t_esc = ti + 0.95
        dur_esc = min(1.6, card["chars"] * 0.032)
        n = int(card["chars"] * clamp((t - t_esc) / dur_esc)) if t >= t_esc else 0
        terminado = t >= t_esc + dur_esc
        if card["prompt"]:
            if n == 0:
                s += texto_svg(x + 56, cuerpo.base(0) + dy, "Escribe a Claude", "sans", 400, cuerpo.px,
                               mezcla(MUTED, BLANCO, 0.55), p)
            s += escribir_svg(cuerpo, n, TINTA, "sans", 400, True, t, terminado, p, dy)
            yb = y + h - 36 - 72
            # fila inferior: «+», el modelo y el botón cuadrado de enviar
            s += (f'<circle cx="{x + 56 + 30:.1f}" cy="{yb + 36:.1f}" r="30" fill="none" stroke="{LINEA}" '
                  f'stroke-width="2.5" opacity="{p:.3f}"/>'
                  f'<path d="M{x + 86:.1f} {yb + 22:.1f} V{yb + 50:.1f} M{x + 72:.1f} {yb + 36:.1f} H{x + 100:.1f}" '
                  f'stroke="{MUTED}" stroke-width="3" stroke-linecap="round" opacity="{p:.3f}"/>')
            bx = x + w - 56 - 72
            s += texto_svg(bx - 28, yb + 46, "Claude", "sans", 500, 30, MUTED, p, "end")
            pulsa = prog(t, t_esc + dur_esc + 0.35, 0.15) * (1 - prog(t, t_esc + dur_esc + 0.5, 0.3))
            k = 1 - 0.1 * pulsa
            cx, cy = bx + 36, yb + 36
            col = mezcla(NARANJA, TINTA, 1 - 0.25 * pulsa)
            s += (f'<g transform="translate({cx:.1f} {cy:.1f}) scale({k:.3f})" opacity="{p:.3f}">'
                  f'<rect x="-36" y="-36" width="72" height="72" rx="16" fill="{col}"/>'
                  f'<path d="M0 15 V-15 M-12 -3 L0 -15 L12 -3" fill="none" stroke="{BLANCO}" stroke-width="4.5" '
                  f'stroke-linecap="round" stroke-linejoin="round"/></g>')
        else:
            q = prog(t, ti + 0.7, 0.4)
            ye = card["y_etq"] + dy
            s += (f'<circle cx="{x + 56 + 9:.1f}" cy="{ye - 10:.1f}" r="9" fill="none" stroke="{MUTED}" '
                  f'stroke-width="3" opacity="{p * q:.3f}"/>')
            s += texto_svg(x + 56 + 32, ye, card["etq"], "sans", 600, 32, MUTED, p * q)
            s += escribir_svg(cuerpo, n, TINTA, "sans", 400, True, t, terminado, p, dy)
        return s

    def paso(self, i, t, ctx):
        tit, card, txt = self.ps[i]
        ti = self.ts[i]
        ini = ti + (0.2 if i == 0 else 0.3)
        s = tit.svg(t, ini, 0.1, self.tinta, ctx)
        fin = tit.fin(ini, 0.1)
        s += subrayado_svg(tit, prog(t, fin - 0.1, 0.7, SUAVE), self.acento, 6)
        if card:
            s += self.muestra(card, t, ti, ctx)
        if txt:
            s += txt.svg(t, max(fin, ti + 1.25), 0.04, self.muted, ctx, dur=0.4, desenfoque=4, subir=8)
        return s

    def contenido(self, t, ctx):
        k = self.actual(t)
        if k > 0 and t < self.ts[k] + self.EMPUJE:
            p = EASE((t - self.ts[k]) / self.EMPUJE)
            mb = 12 * math.sin(math.pi * p)
            f = f' filter="url(#{ctx.blur(mb, True)})"' if mb >= 0.5 else ""
            return (f'<g transform="translate({-p * W:.1f} 0)"{f}>{self.paso(k - 1, t, ctx)}</g>'
                    f'<g transform="translate({(1 - p) * W:.1f} 0)"{f}>{self.paso(k, t, ctx)}</g>')
        return self.paso(k, t, ctx)


class PasosNodos(_ListaCapas):
    """Diagrama de nodos: cada paso es una tarjeta-nodo con su chip mono «01», en columna y alternando a izquierda y
    derecha, unidos por flechas a mano que se dibujan. El nodo actual va blanco, levantado y abierto con su texto; los
    anteriores se atenúan y su chip pasa a palomita; los que faltan se ven punteados. Al final, todo como resumen."""
    FINAL = 1.3
    NW = 830
    GAP = 88

    def armar_estilo(self):
        d = self.d
        self.arriba, self.abajo = self.y_filete + 60, ZONA_INF - 40
        self.nodos = []
        for i, it in enumerate(self.items):
            x = MARGEN if i % 2 == 0 else W - MARGEN - self.NW
            tit = Bloque(it["titulo"], "serif", int(d.get("tamano_item", 52)), self.NW - 180, alinear="izquierda",
                         x0=x + 138, max_lineas=2, px_min=38).colocar_arriba(0)
            txt = (Bloque(it["texto"], "sans", 36, self.NW - 180, interlinea=1.32, alinear="izquierda", x0=x + 140,
                          max_lineas=3, px_min=28).colocar_arriba(0) if it.get("texto") else None)
            hc = 50 + tit.alto + 44
            he = hc + ((18 + txt.alto) if txt else 0)
            self.nodos.append({"x": x, "tit": tit, "txt": txt, "hc": max(hc, 136), "he": max(he, 136)})
        total = sum(nd["hc"] for nd in self.nodos) + max(nd["he"] - nd["hc"] for nd in self.nodos) + self.GAP * (self.n - 1)
        if total > self.abajo - self.arriba:
            raise SystemExit("Escena pasos (nodos): los nodos no caben; usa menos pasos o textos más cortos.")
        # caja de la columna (lo más alto que llega a ocupar)
        top = (self.arriba + self.abajo) / 2 - total / 2
        self.caja(MARGEN, top - 10, W - 2 * MARGEN, total + 20, "columna de nodos")
        self.inicio_pasos(self.t0 + 0.4)

    def momentos(self):
        return [(self.ts[0] + 0.6, 1)] + [(ti + self.S * 0.8, 0) for ti in self.ts] + [(self.dur - 0.3, 0)]

    def estado(self, i, t):
        ti = self.ts[i]
        sig = self.ts[i + 1] if i + 1 < self.n else self.t_final
        ap = prog(t, ti, 0.6)
        ex = prog(t, ti + 0.1, 0.55) * (1 - prog(t, sig, 0.5))
        fin = prog(t, self.t_final, 0.6)
        at = prog(t, sig, 0.5) * (1 - fin) if i + 1 < self.n else 0.0
        hecho = prog(t, sig - 0.05, 0.45, SUAVE)
        return ap, ex, at, hecho

    def contenido(self, t, ctx):
        est = [self.estado(i, t) for i in range(self.n)]
        hs = [nd["hc"] + (nd["he"] - nd["hc"]) * e[1] for nd, e in zip(self.nodos, est)]
        total = sum(hs) + self.GAP * (self.n - 1)
        y = (self.arriba + self.abajo) / 2 - total / 2
        ys = []
        for h in hs:
            ys.append(y)
            y += h + self.GAP
        s = ""
        c_flecha = mezcla(self.tinta, self.fondo, 0.55)
        aparece = prog(t, self.t0, 0.5)
        # nodos que faltan: contorno punteado tenue (se sabe cuánto queda)
        for i, nd in enumerate(self.nodos):
            ap = est[i][0]
            if ap < 0.999:
                op = 0.55 * aparece * (1 - ap)
                s += (f'<rect x="{nd["x"]:.1f}" y="{ys[i]:.1f}" width="{self.NW}" height="{hs[i]:.1f}" rx="36" '
                      f'fill="none" stroke="{c_flecha}" stroke-width="2.5" stroke-dasharray="10 12" opacity="{op:.3f}"/>')
                s += texto_svg(nd["x"] + 52, ys[i] + hs[i] / 2 + 11, f"{i + 1:02d}", "mono", 400, 30, c_flecha, op)
        # flechas a mano entre chips
        for i in range(self.n - 1):
            p = prog(t, self.ts[i + 1] - 0.55, 0.6, SUAVE)
            a, b = self.nodos[i], self.nodos[i + 1]
            sx, sy = a["x"] + 72, ys[i] + hs[i] + 12
            ex_, ey = b["x"] + 72, ys[i + 1] - 14
            dy = ey - sy
            sgn = 1 if b["x"] > a["x"] else -1
            pts = [(sx, sy), (sx + sgn * 6, sy + dy * 0.35), (ex_ - sgn * 10, sy + dy * 0.62), (ex_, ey)]
            P = Trazo._catmull(pts, 10)
            dd = "M" + " L".join(f"{u:.1f} {v:.1f}" for u, v in P)
            largo = sum(math.dist(P[k], P[k + 1]) for k in range(len(P) - 1))
            if p > 0:
                s += trazo_parcial(dd, largo, p, c_flecha, 4)
            q = prog(t, self.ts[i + 1] - 0.05, 0.25)
            if q > 0:
                ux, uy = P[-1][0] - P[-3][0], P[-1][1] - P[-3][1]
                L = math.hypot(ux, uy) or 1
                ux, uy = ux / L, uy / L
                for ang in (0.55, -0.55):
                    c, si = math.cos(ang), math.sin(ang)
                    hx = ex_ - 18 * (ux * c - uy * si)
                    hy = ey - 18 * (ux * si + uy * c)
                    s += (f'<line x1="{ex_:.1f}" y1="{ey:.1f}" x2="{hx:.1f}" y2="{hy:.1f}" stroke="{c_flecha}" '
                          f'stroke-width="4" stroke-linecap="round" opacity="{q:.3f}"/>')
        # nodos
        for i, nd in enumerate(self.nodos):
            ap, ex, at, hecho = est[i]
            if ap <= 0.001:
                continue
            x, y, h = nd["x"], ys[i], hs[i]
            lev = ex
            dx = (-30 if i % 2 == 0 else 30) * (1 - ap)
            y_l = y - 8 * lev + 30 * (1 - ap)
            fill = mezcla(BLANCO, self.fondo, 1 - 0.58 * at)
            g = [f'<g opacity="{ap:.3f}" transform="translate({dx:.1f} 0)">',
                 tarjeta_svg(x, y_l, self.NW, h, ctx, fill, rx=36, sombra=0.04 + 0.11 * lev - 0.04 * at,
                             dy_sombra=12 + 10 * lev)]
            # chip mono: tinta mientras es el actual, palomita cuando quedó hecho
            cx, cy = x + 72, y_l + 50 + nd["tit"].px * 0.45
            if hecho < 0.5 or i == self.n - 1 and t < self.t_final:
                col = mezcla(self.tinta, fill, 1 - 0.0 * at)
                g.append(f'<rect x="{cx - 38:.1f}" y="{cy - 24:.1f}" width="76" height="48" rx="24" fill="{TINTA}" '
                         f'opacity="{1 - 0.6 * at:.3f}"/>')
                g.append(texto_svg(cx, cy + 10, f"{i + 1:02d}", "mono", 500, 28, BLANCO, 1 - 0.3 * at, "middle"))
            else:
                g.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="24" fill="none" stroke="{mezcla(TINTA, fill, 0.5)}" '
                         f'stroke-width="2.5"/>')
                g.append(palomita(cx, cy, 22, clamp((hecho - 0.5) * 2), self.acento, 5))
            ct = mezcla(TINTA, MUTED, at)
            tit = nd["tit"]
            g.append(f'<g transform="translate(0 {y_l + 50:.1f})">'
                     + tit.svg(t, self.ts[i] + 0.15, 0.06, ct, ctx) + '</g>')
            if nd["txt"] and ex > 0.4:
                g.append(f'<g transform="translate(0 {y_l + 50 + tit.alto + 18:.1f})" opacity="{clamp((ex - 0.4) / 0.6):.3f}">'
                         + nd["txt"].svg(t, self.ts[i] + 0.55, 0.035, MUTED, ctx, dur=0.4, desenfoque=4, subir=8) + '</g>')
            g.append("</g>")
            s += "".join(g)
        return s


class PasosDiagonal(_ListaCapas):
    """Pasos apilados como documentos («historieta en una sola imagen»): titular serif arriba y cada paso como una
    tarjeta blanca que entra desde la derecha con un giro leve y se asienta encima de la anterior, corrida en diagonal
    hacia abajo. La nueva tapa el texto de la anterior, que queda como pestaña con su chip y su título. La de arriba
    lleva el chip en naranja."""
    CABECERA = False
    FINAL = 1.2
    CW = 760
    Y_CHIP = 30
    ROT = [-1.4, 1.0, -0.8, 1.2, -1.0, 0.8]

    def armar_estilo(self):
        d = self.d
        self.tit = Bloque(d.get("titulo") or "Paso a paso", "serif", int(d.get("tamano", 84)), 880,
                          alinear="izquierda", x0=MARGEN, max_lineas=2)
        self.tit.colocar_arriba(ZONA_SUP + 40)
        self.caja(*self.tit.caja(), d.get("titulo") or "Paso a paso")
        self.dx = (W - 2 * MARGEN - self.CW) / max(1, self.n - 1)
        self.cards = []
        for i, it in enumerate(self.items):
            x = MARGEN + i * self.dx
            tt = Bloque(it["titulo"], "serif", int(d.get("tamano_item", 48)), self.CW - 100, alinear="izquierda",
                        x0=x + 50, max_lineas=2, px_min=38)
            tx = (Bloque(it["texto"], "sans", 36, self.CW - 100, interlinea=1.34, alinear="izquierda", x0=x + 52,
                         max_lineas=3, px_min=28) if it.get("texto") else None)
            self.cards.append({"x": x, "tit": tt, "txt": tx})
        self.pest = max(self.Y_CHIP + 50 + 20 + c["tit"].alto for c in self.cards) + 14
        self.ch = max(self.pest, max(self.Y_CHIP + 50 + 20 + c["tit"].alto + ((22 + c["txt"].alto) if c["txt"] else 0)
                                     for c in self.cards) + 48)
        arriba = self.tit.bottom + 50
        total = self.pest * (self.n - 1) + self.ch
        abajo = ZONA_INF - 40
        if arriba + total > abajo:
            raise SystemExit("Escena pasos (diagonal): la escalera no cabe; usa menos pasos o textos más cortos.")
        y0 = arriba + (abajo - arriba - total) * 0.4
        for i, c in enumerate(self.cards):
            c["y"] = y0 + i * self.pest
            c["tit"].colocar_arriba(c["y"] + self.Y_CHIP + 50 + 20)
            if c["txt"]:
                c["txt"].colocar_arriba(c["tit"].bottom + 22)
            self.otros.append(("tarjeta", c["x"], c["y"] - 6, self.CW, self.ch + 12, f"hoja {i + 1}", True))
            self.caja(*c["tit"].caja(), self.items[i]["titulo"])
        self.inicio_pasos(self.tit.fin(self.t0, 0.12) - 0.1)

    def momentos(self):
        return [(self.ts[0] + 0.45, 1)] + [(ti + self.S * 0.8, 0) for ti in self.ts]

    def contenido(self, t, ctx):
        s = self.tit.svg(t, self.t0, 0.12, self.tinta, ctx)
        fin = prog(t, self.t_final, 0.6)
        for i, c in enumerate(self.cards):
            ti = self.ts[i]
            p = prog(t, ti, 0.8)
            if p <= 0.001:
                continue
            tapada = prog(t, self.ts[i + 1] + 0.35, 0.5) if i + 1 < self.n else 0.0
            x, y = c["x"], c["y"]
            dx = 720 * (1 - p)
            rot = self.ROT[i % 6] + 6 * (1 - p)
            cx, cy = x + self.CW / 2, y + self.ch / 2
            fill = mezcla(BLANCO, self.fondo, 1 - 0.12 * tapada * (1 - fin))
            g = [f'<g transform="translate({dx:.1f} {-20 * (1 - p):.1f}) rotate({rot:.2f} {cx:.1f} {cy:.1f})">',
                 tarjeta_svg(x, y, self.CW, self.ch, ctx, fill, rx=38, sombra=0.13 - 0.04 * tapada, dy_sombra=18)]
            # pestaña: chip mono y la etiqueta del paso; la hoja de arriba lleva el chip en naranja
            arriba = i == self.n - 1 or t < self.ts[i + 1] + 0.3
            ny, nx = y + self.Y_CHIP, x + 50
            if arriba:
                q = prog(t, ti + 0.45, 0.35)
                col = mezcla(NARANJA, TINTA, q) if i else NARANJA
                g.append(f'<rect x="{nx}" y="{ny}" width="80" height="50" rx="25" fill="{NARANJA}" opacity="{q:.3f}"/>'
                         f'<rect x="{nx}" y="{ny}" width="80" height="50" rx="25" fill="none" stroke="{TINTA}" '
                         f'stroke-width="2.5" opacity="{1 - q:.3f}"/>')
                g.append(texto_svg(nx + 40, ny + 35, f"{i + 1:02d}", "mono", 500, 28, mezcla(BLANCO, TINTA, q), 1, "middle"))
            else:
                g.append(f'<rect x="{nx}" y="{ny}" width="80" height="50" rx="25" fill="none" stroke="{TINTA}" '
                         f'stroke-width="2.5"/>')
                g.append(texto_svg(nx + 40, ny + 35, f"{i + 1:02d}", "mono", 500, 28, TINTA, 1, "middle"))
            g.append(texto_svg(nx + 104, ny + 35, f"Paso {i + 1} de {self.n}", "sans", 500, 28, MUTED, prog(t, ti + 0.5, 0.4)))
            # puntos de documento a la derecha de la pestaña
            for k in range(3):
                g.append(f'<circle cx="{x + self.CW - 60 + k * 16:.1f}" cy="{ny + 25:.1f}" r="4" fill="{LINEA}"/>')
            g.append(c["tit"].svg(t, ti + 0.6, 0.08, mezcla(TINTA, MUTED, 0.5 * tapada * (1 - fin)), ctx))
            if c["txt"]:
                # la hoja nueva tapa el texto: se apaga para que no asome por el canto
                g.append(c["txt"].svg(t, c["tit"].fin(ti + 0.6, 0.08) + 0.05, 0.035, MUTED, ctx, dur=0.4,
                                      desenfoque=4, subir=8, opacidad=1 - prog(t, self.ts[i + 1] + 0.1, 0.4)
                                      if i + 1 < self.n else 1.0))
            g.append("</g>")
            s += "".join(g)
        return s


class PasosTareas(_ListaCapas):
    """Panel de tareas tipo app sobre una ventana atenuada: cabecera (título sans 600 y contador mono «1/4 hechas»
    que sube) y una fila por paso con casilla redonda y título serif. La fila actual se abre con fondo tenue y su
    texto; un cursor llega a la casilla, hace clic, la casilla se llena con su palomita, el título pasa a gris y la
    fila se cierra mientras se abre la siguiente."""
    CABECERA = False
    FINAL = 1.0
    PX, PW = 200, 820

    def armar_estilo(self):
        d = self.d
        self.rows = []
        for it in self.items:
            tt = Bloque(it["titulo"], "serif", int(d.get("tamano_item", 46)), self.PW - 200, alinear="izquierda",
                        x0=self.PX + 128, max_lineas=2, px_min=38).colocar_arriba(0)
            tx = (Bloque(it["texto"], "sans", 33, self.PW - 200, interlinea=1.32, alinear="izquierda",
                         x0=self.PX + 130, max_lineas=3, px_min=28).colocar_arriba(0) if it.get("texto") else None)
            hc = 50 + tt.alto + 34
            he = hc + ((14 + tx.alto + 16) if tx else 0)
            self.rows.append({"tit": tt, "txt": tx, "hc": hc, "he": he})
        self.cab = 138
        alto = self.cab + sum(r["hc"] for r in self.rows) + max(r["he"] - r["hc"] for r in self.rows) + 30
        arriba, abajo = ZONA_SUP + 70, ZONA_INF - 60
        if alto > abajo - arriba - 80:
            raise SystemExit("Escena pasos (tareas): el panel no cabe; usa menos pasos o textos más cortos.")
        self.PY = arriba + (abajo - arriba - alto) / 2 + 20
        self.alto = alto
        # ventana base atenuada (detrás, más grande)
        self.base = (60, arriba - 20, 860, abajo - arriba + 20)
        self.otros.append(("tarjeta", *self.base, "ventana atenuada", True))
        self.otros.append(("tarjeta", self.PX, self.PY, self.PW, alto, "panel de tareas", True))
        self.caja(self.PX + 50, self.PY + 40, self.PW - 100, 60, d.get("titulo") or "Tareas")
        self.inicio_pasos(self.t0 + 0.9)

    def momentos(self):
        return [(self.t0 + 0.5, 1)] + [(ti + self.S * 0.86, 0) for ti in self.ts]

    def estado(self, i, t):
        ti = self.ts[i]
        sig = self.ts[i + 1] if i + 1 < self.n else self.dur + 9
        ex = prog(t, ti, 0.5) * (1 - prog(t, sig, 0.5))
        clic = ti + self.S - 0.85
        return ex, clic

    def contenido(self, t, ctx):
        s = ""
        ap = prog(t, self.t0, 0.7)
        bx, by, bw, bh = self.base
        cb = mezcla(BLANCO, self.fondo, 0.42)
        lin = mezcla(TINTA, cb, 0.10)
        g = [f'<g opacity="{ap:.3f}" transform="translate(0 {30 * (1 - ap):.1f})">',
             tarjeta_svg(bx, by, bw, bh, ctx, cb, rx=34, sombra=0.05, dy_sombra=10)]
        # barra lateral de la ventana base: búsqueda y renglones grises
        g.append(f'<rect x="{bx + 26}" y="{by + 30}" width="170" height="40" rx="12" fill="{lin}"/>')
        for k in range(9):
            w_ = [120, 96, 140, 84, 112, 130, 76, 104, 90][k]
            yk = by + 120 + k * 58 + (40 if k > 4 else 0)
            g.append(f'<rect x="{bx + 34}" y="{yk}" width="22" height="22" rx="6" fill="{lin}"/>'
                     f'<rect x="{bx + 68}" y="{yk + 5}" width="{w_}" height="12" rx="6" fill="{lin}"/>')
        g.append("</g>")
        s += "".join(g)
        # panel de tareas
        est = [self.estado(i, t) for i in range(self.n)]
        hs = [r["hc"] + (r["he"] - r["hc"]) * e[0] for r, e in zip(self.rows, est)]
        alto = self.cab + sum(hs) + 30
        p = prog(t, self.t0 + 0.2, 0.7)
        if p <= 0.001:
            return s
        x, y = self.PX, self.PY + 50 * (1 - p)
        hechas = sum(1 for i in range(self.n) if t >= est[i][1] + 0.35)
        g = [f'<g opacity="{p:.3f}">', tarjeta_svg(x, y, self.PW, alto, ctx, BLANCO, rx=40, sombra=0.13, dy_sombra=22)]
        g.append(texto_svg(x + 50, y + 82, self.d.get("titulo") or "Tareas", "sans", 600, 40, TINTA))
        # contador: el número nuevo sube con un fundido corto
        for j in range(self.n + 1):
            a = 1.0 if j == 0 else prog(t, est[j - 1][1] + 0.35, 0.35)
            b = prog(t, est[j][1] + 0.35, 0.35) if j < self.n else 0.0
            vis = a * (1 - b)
            if vis > 0.001:
                g.append(texto_svg(x + self.PW - 50, y + 80 + 12 * (1 - a) - 12 * b, f"{j}/{self.n} hechas", "mono",
                                   400, 30, MUTED, vis, "end"))
        g.append(f'<line x1="{x + 50}" y1="{y + self.cab - 10:.1f}" x2="{x + self.PW - 50}" y2="{y + self.cab - 10:.1f}" '
                 f'stroke="{LINEA}" stroke-width="2"/>')
        yr = y + self.cab
        cur = None
        for i, r in enumerate(self.rows):
            ex, clic = est[i]
            h = hs[i]
            entra = prog(t, self.t0 + 0.45 + 0.1 * i, 0.5)
            if ex > 0.001:
                g.append(f'<rect x="{x + 22}" y="{yr - 4:.1f}" width="{self.PW - 44}" height="{h - 6:.1f}" rx="24" '
                         f'fill="#f4f1ea" opacity="{ex:.3f}"/>')
            cx, cy = x + 76, yr + 46 + r["tit"].px * 0.42
            lleno = prog(t, clic + 0.08, 0.25)
            marca = prog(t, clic + 0.2, 0.35, SUAVE)
            g.append(f'<g opacity="{entra:.3f}">')
            g.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="22" fill="none" stroke="{mezcla(TINTA, BLANCO, 0.55)}" '
                     f'stroke-width="3"/>')
            if lleno > 0.001:
                g.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{22 * lleno:.1f}" fill="{TINTA}"/>')
                g.append(palomita(cx, cy, 18, marca, BLANCO, 4))
            onda = prog(t, clic, 0.5)
            if 0.001 < onda < 0.999:
                g.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{22 + 26 * onda:.1f}" fill="none" stroke="{LINEA}" '
                         f'stroke-width="3" opacity="{1 - onda:.3f}"/>')
            gris = prog(t, clic + 0.3, 0.4)
            g.append(f'<g transform="translate(0 {yr + 46:.1f})">'
                     + r["tit"].svg(t, self.t0 + 0.5 + 0.1 * i, 0.05, mezcla(MUTED, TINTA, gris), ctx, desenfoque=4)
                     + '</g>')
            if r["txt"] and ex > 0.35:
                g.append(f'<g transform="translate(0 {yr + 46 + r["tit"].alto + 14:.1f})" opacity="{clamp((ex - 0.35) / 0.65):.3f}">'
                         + r["txt"].svg(t, self.ts[i] + 0.3, 0.035, MUTED, ctx, dur=0.4, desenfoque=4, subir=8) + '</g>')
            g.append("</g>")
            if i + 1 < self.n:
                g.append(f'<line x1="{x + 50}" y1="{yr + h:.1f}" x2="{x + self.PW - 50}" y2="{yr + h:.1f}" '
                         f'stroke="#efece5" stroke-width="2" opacity="{1 - max(ex, est[i + 1][0]):.3f}"/>')
            # el cursor va a la casilla de la fila actual
            if self.ts[i] - 0.05 <= t < (self.ts[i + 1] if i + 1 < self.n else self.dur + 9):
                cur = (i, cx, cy, clic)
            yr += h
        g.append("</g>")
        s += "".join(g)
        if cur:
            i, cx, cy, clic = cur
            if i == 0:
                x0, y0 = x + self.PW - 120, y + alto - 40
            else:
                x0, y0 = cx + 6 - 64, cy - hs[i - 1] + 8 + 30
            q = prog(t, clic - 0.65, 0.6)
            arco = 26 * math.sin(math.pi * q)
            px_ = x0 + (cx + 6 - x0) * q + arco
            py_ = y0 + (cy + 8 - y0) * q
            sale = prog(t, clic + 0.3, 0.6)
            px_ -= 64 * sale            # se hace a un lado (al margen del panel) para que se vea la palomita
            py_ += 30 * sale
            pres = prog(t, clic, 0.08) * (1 - prog(t, clic + 0.12, 0.15))
            op = prog(t, self.ts[0] - 0.2, 0.4) if i == 0 else 1.0
            s += cursor_flecha(px_, py_, op, presion=pres)
        return s


class HallazgosTarjetas(Escena):
    """`hallazgos` con estilo «tarjetas»: rejilla de tarjetas blancas con sombra (2×2, 1×3, 2×3) que entran
    escalonadas; cada una con chip mono, título serif y línea sans. Después, la que se está leyendo se levanta y las
    demás se atenúan; al final, todas iguales."""
    zoom_total = 0.015
    GAP = 28

    def duracion_def(self, d):
        return 2.6 + 1.3 * len(d["items"][:6])

    def armar(self):
        d = self.d
        self.items = d["items"][:6]
        n = self.n = len(self.items)
        if n < 2:
            raise SystemExit("Escena hallazgos (tarjetas): hacen falta al menos 2 elementos.")
        self.tit = (Bloque(d["titulo"], "serif", int(d.get("tamano", 84)), 880, alinear="izquierda", x0=MARGEN,
                           max_lineas=2) if d.get("titulo") else None)
        self.fte = (Bloque(d["fuente"], "mono", 23, W - 2 * MARGEN, interlinea=1.35, alinear="izquierda", x0=MARGEN,
                           max_lineas=2, px_min=20) if d.get("fuente") else None)
        cols = 1 if n == 3 else 2
        filas = math.ceil(n / cols)
        arriba, abajo = ZONA_SUP + 40, ZONA_INF - 40
        if self.fte:
            self.fte.colocar_abajo(abajo)
            self.caja(*self.fte.caja(), d["fuente"])
            abajo = self.fte.top - 40
        alto_tit = (self.tit.alto + 70) if self.tit else 0
        cw = (W - 2 * MARGEN - self.GAP * (cols - 1)) / cols
        disp = abajo - arriba - alto_tit
        chmax = (disp - self.GAP * (filas - 1)) / filas
        px_t = int(d.get("tamano_item", 50 if cols == 2 else 58))
        self.cards = []
        for k, it in enumerate(self.items):
            tt = Bloque(it["titulo"], "serif", px_t, cw - 84, alinear="izquierda", x0=0, max_lineas=3, px_min=38)
            tx = (Bloque(it["texto"], "sans", 33 if cols == 2 else 35, cw - 84, interlinea=1.32, alinear="izquierda",
                         x0=2, max_lineas=3, px_min=26) if it.get("texto") else None)
            self.cards.append({"tit": tt, "txt": tx, "num": f"{k + 1:02d}"})
        # alto: lo que pida el texto más largo, con aire, sin pasar de lo disponible
        necesita = max(40 + 50 + 90 + c["tit"].alto + ((14 + c["txt"].alto) if c["txt"] else 0) + 40 for c in self.cards)
        self.chh = min(chmax, max(necesita, 470 if cols == 2 else 280))
        if necesita > chmax + 1:
            raise SystemExit("Escena hallazgos (tarjetas): no cabe; usa menos elementos o textos más cortos.")
        total = alto_tit + filas * self.chh + self.GAP * (filas - 1)
        y = arriba + (abajo - arriba - total) * 0.45
        if self.tit:
            self.tit.colocar_arriba(y)
            self.caja(*self.tit.caja(), d["titulo"])
            y = self.tit.bottom + 70
        for k, c in enumerate(self.cards):
            fila, col = divmod(k, cols)
            c["x"] = MARGEN + col * (cw + self.GAP)
            c["y"] = y + fila * (self.chh + self.GAP)
            c["w"] = cw
            # el texto va abajo de la tarjeta (como las tarjetas de anthropic.com): chip arriba, título y línea abajo
            fondo_txt = c["y"] + self.chh - 40
            alto_txt = c["tit"].alto + ((14 + c["txt"].alto) if c["txt"] else 0)
            c["tit"].colocar_arriba(fondo_txt - alto_txt)
            c["dx"] = c["x"] + 42
            if c["txt"]:
                c["txt"].colocar_arriba(c["tit"].bottom + 14)
            self.otros.append(("tarjeta", c["x"], c["y"], cw, self.chh, f"tarjeta {c['num']}", True))
            b = c["tit"].caja()
            self.caja(c["dx"] + b[0], b[1], b[2], b[3], self.items[k]["titulo"])
        ini = (self.tit.fin(self.t0, 0.12) - 0.2) if self.tit else self.t0
        self.te = [ini + k * 0.14 for k in range(n)]
        lect = self.te[-1] + 0.9
        self.S = clamp((self.dur - lect - 1.2) / n, 0.8, 2.2)
        self.tl = [lect + k * self.S for k in range(n)]
        self.t_final = self.tl[-1] + self.S

    def momentos(self):
        return [(self.te[-1] + 0.3, 1), (self.tl[min(1, self.n - 1)] + 0.6, 0), (self.dur - 0.3, 0)]

    def contenido(self, t, ctx):
        s = self.tit.svg(t, self.t0, 0.12, self.tinta, ctx) if self.tit else ""
        fin = prog(t, self.t_final, 0.5)
        for k, c in enumerate(self.cards):
            p = prog(t, self.te[k], 0.65)
            if p <= 0.001:
                continue
            foco = prog(t, self.tl[k], 0.4) * (1 - prog(t, self.tl[k] + self.S, 0.4))
            lectura = prog(t, self.tl[0] - 0.1, 0.4) * (1 - fin)
            at = lectura * (1 - foco)
            x, y, w, h = c["x"], c["y"] + 40 * (1 - p) - 10 * foco, c["w"], self.chh
            fill = mezcla(BLANCO, self.fondo, 1 - 0.55 * at)
            g = [f'<g opacity="{p:.3f}">',
                 tarjeta_svg(x, y, w, h, ctx, fill, rx=36, sombra=0.08 + 0.08 * foco - 0.06 * at, dy_sombra=14 + 10 * foco)]
            # chip mono arriba a la izquierda (tinta mientras se lee) y flechita de enlace arriba a la derecha
            nx, ny = x + 42, y + 40
            g.append(f'<rect x="{nx}" y="{ny:.1f}" width="80" height="50" rx="25" fill="{TINTA}" opacity="{foco:.3f}"/>'
                     f'<rect x="{nx}" y="{ny:.1f}" width="80" height="50" rx="25" fill="none" '
                     f'stroke="{mezcla(TINTA, fill, 0.5 + 0.5 * (1 - at))}" stroke-width="2.5" opacity="{1 - foco:.3f}"/>')
            g.append(texto_svg(nx + 40, ny + 35, c["num"], "mono", 500, 28, mezcla(BLANCO, mezcla(TINTA, MUTED, at), foco),
                               1, "middle"))
            ax, ay = x + w - 60, y + 65
            g.append(f'<path d="M{ax - 12:.1f} {ay + 12:.1f} L{ax + 12:.1f} {ay - 12:.1f} M{ax - 6:.1f} {ay - 12:.1f} '
                     f'L{ax + 12:.1f} {ay - 12:.1f} L{ax + 12:.1f} {ay + 6:.1f}" fill="none" '
                     f'stroke="{mezcla(MUTED, fill, 0.8 - 0.3 * at)}" stroke-width="3" stroke-linecap="round" '
                     f'stroke-linejoin="round"/>')
            ct = mezcla(TINTA, MUTED, at)
            dy = -10 * foco + 40 * (1 - p)
            g.append(f'<g transform="translate({c["dx"]:.1f} {dy:.1f})">'
                     + c["tit"].svg(t, self.te[k] + 0.2, 0.06, ct, ctx, desenfoque=4))
            if c["txt"]:
                g.append(c["txt"].svg(t, self.te[k] + 0.45, 0.03, MUTED, ctx, dur=0.4, desenfoque=3, subir=6,
                                      opacidad=1 - 0.4 * at))
            g.append("</g>")
            # trazo a mano bajo el título de la tarjeta que se lee
            if foco > 0.01:
                g.append(f'<g transform="translate({c["dx"]:.1f} {dy:.1f})">'
                         + subrayado_svg(_negrita_todo(c["tit"]), prog(t, self.tl[k] + 0.15, 0.55, SUAVE)
                                         * (1 - prog(t, self.tl[k] + self.S, 0.3)), self.acento, 5) + '</g>')
            g.append("</g>")
            s += "".join(g)
        if self.fte:
            s += self.fte.svg(t, self.te[-1] + 0.6, 0.0, self.muted, ctx, dur=0.45, desenfoque=0, subir=6)
        return s


def _negrita_todo(b):
    """Copia ligera de un Bloque con su primera línea marcada como negrita (para subrayarla)."""
    import copy
    c = copy.copy(b)
    neg = [w for w in b.palabras if w[1]]
    if neg:
        return b
    c.palabras = [(w, li == 0, x, li, an) for (w, _, x, li, an) in b.palabras]
    return c


ESTILOS_PASOS = {"pantalla": None, "demo": PasosDemo, "nodos": PasosNodos, "diagonal": PasosDiagonal,
                 "tareas": PasosTareas}


def _escena_pasos(d, fondo, t0):
    estilo = d.get("estilo", "pantalla")
    if estilo not in ESTILOS_PASOS:
        raise SystemExit(f"Escena pasos: estilo «{estilo}» desconocido ({', '.join(ESTILOS_PASOS)}).")
    return (ESTILOS_PASOS[estilo] or Pasos)(d, fondo, t0)


def _escena_hallazgos(d, fondo, t0):
    if d.get("estilo") == "tarjetas":
        return HallazgosTarjetas(d, fondo, t0)
    return Hallazgos(d, fondo, t0)


TIPOS = {"titular": Titular, "trazo": Trazo, "foto": Foto, "notificaciones": Notificaciones,
         "codigo": Codigo, "cierre": Cierre, "pasos": _escena_pasos, "carpetas": Carpetas, "camino": Camino,
         "pila": Pila, "ventana": Ventana, "grafica": Grafica, "hallazgos": _escena_hallazgos, "postal": Postal}


# ---------------------------------------------------------------- reel
class Reel:
    def __init__(self, brief):
        self.brief = brief
        fondo = brief.get("fondo", "greige")
        if fondo not in FONDOS:
            raise SystemExit(f"Fondo «{fondo}» desconocido. Usa uno de: {', '.join(FONDOS)}.")
        self.escenas, self.inicios = [], []
        self.avisos = []        # foto que se pasó sola a ventana, etc. (la revisión los muestra)
        t = 0.0
        for i, d in enumerate(brief["escenas"]):
            if d.get("tipo") not in TIPOS:
                raise SystemExit(f"Escena {i + 1}: tipo «{d.get('tipo')}» desconocido. Tipos: {', '.join(TIPOS)}.")
            d, motivo = foto_a_ventana(d, brief.get("tema") or d.get("tema"))
            if motivo:
                self.avisos.append(f"escena {i + 1}: «foto» pasa a «ventana» ({motivo}; \"a_sangre\": true lo impide)")
            if brief.get("tema") and "tema" not in d:
                d = dict(d, tema=brief["tema"], variante=brief.get("variante", "tarjeta"))
            if d.get("tema") == "navidad" and (brief.get("nieve") or d.get("nieve")):
                raise SystemExit("La nieve no va con el tema navidad: Claude no la usa en sus piezas de temporada.")
            if brief.get("nieve") and "nieve" not in d and d["tipo"] not in ("foto",):
                d = dict(d, nieve=True)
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
        sc = e.escala          # tema tarjeta: todo (menos el bloque LiFE) se encoge hacia el centro

        def esc(x, y, w, h):
            return W / 2 + (x - W / 2) * sc, CENTRO_Y + (y - CENTRO_Y) * sc, w * sc, h * sc
        for x, y, w, h, txt, con_zoom in e.cajas:
            if con_zoom:
                x = W / 2 + (x - W / 2) * zmax
                y = CENTRO_Y + (y - CENTRO_Y) * zmax
                w, h = w * zmax, h * zmax
            out.append((i, "texto", *esc(x, y, w, h), txt))
        for clase, x, y, w, h, etq, con_zoom in e.otros:
            if clase != "life":
                x, y, w, h = esc(x, y, w, h)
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
    """Momentos para la hoja de cuadros: por escena, a media entrada y ya asentada (en pasos y carpetas, uno por
    elemento). Máximo 8 en reels cortos y 16 en los de más de 16 s."""
    maximo = 8 if reel.total <= 16 else 16
    ts = []
    for e, ini in zip(reel.escenas, reel.inicios):
        if e.tipo == "cierre":
            ts += [(ini + min(0.9, e.dur * 0.3), e.tipo, 1), (ini + e.dur - 0.7, e.tipo, 0)]
        else:
            ts += [(ini + lt, e.tipo, pr) for lt, pr in e.momentos()]
    while len(ts) > maximo:
        medios = [k for k in range(1, len(ts) - 1) if ts[k][2] == 1]
        if medios:
            ts.pop(medios[len(medios) // 2])
        else:
            ts.pop(len(ts) // 2)
    return [(t, tipo) for t, tipo, _ in ts]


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
