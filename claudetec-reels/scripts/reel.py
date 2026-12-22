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
(hojas que se apilan en un marco) y ventana (foto o clip en una tarjeta).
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

    def duracion_def(self, d):
        return DURACION_DEF[d["tipo"]]

    def momentos(self):
        """Momentos (locales) para la hoja de cuadros: (segundo, prioridad); 0 = asentado, 1 = a media entrada."""
        return [(min(0.9, self.dur * 0.3), 1), (self.dur * 0.82, 0)]

    def fondo_svg(self, t):
        """Fondo plano; con «nieve», unos copos de pixel art que caen despacio (detrás de todo)."""
        if MASCARA:
            return ""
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
        """Capa fija encima de todo: Clawd (y el bloque LiFE en el cierre)."""
        return self.clawd.svg(t) if self.clawd else ""

    def dibujar_todo(self, t, ctx):
        return self.dibujar(t, ctx) + self.encima(t, ctx)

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

    def dibujar(self, t, ctx):
        z = self.zoom(t)
        tr = f"translate({W / 2:.1f} {CENTRO_Y:.1f}) scale({z:.5f}) translate({-W / 2:.1f} {-CENTRO_Y:.1f})"
        return self.fondo_svg(t) + f'<g transform="{tr}">{self.contenido(t, ctx)}</g>{self.fijo(t, ctx)}'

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
            s += trazo_parcial(self.d_path, self.largo, L / self.largo, NARANJA, 8)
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
            s += palomita(cx + 4, cy - 4, 30, prog(t, self.tk[i], 0.4, SUAVE), NARANJA, 7)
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
        if self.ch > disp:
            self.ch = int(disp)
        y = top + max(0, (ZONA_INF - 40 - top - alto_tit - alto_pie - self.ch) / 2)
        if self.tit:
            self.tit.colocar_arriba(y)
            self.caja(*self.tit.caja(), d["titulo"])
            y = self.tit.bottom + 70
        self.cx_, self.cy_ = (W - self.cw) / 2, y
        self.otros.append(("tarjeta", self.cx_, self.cy_, self.cw, self.ch + 70, "ventana", False))
        if self.pie:
            self.pie.colocar_arriba(y + self.ch + 40)
            self.caja(*self.pie.caja(), d["texto"], False)
        self.medio = Medio(d.get("medio") or d.get("foto") or d["video"], float(d.get("foco_x", 0.5)),
                           float(d.get("foco_y", 0.5)), self.cw, int(self.ch), float(d.get("inicio_video", 0)))
        self.ta = (self.tit.fin(self.t0, 0.12) - 0.2) if self.tit else self.t0

    def repisa(self):
        return (self.cx_, self.cx_ + self.cw, self.cy_)

    def entrada_clawd(self):
        return self.ta + 0.7

    def contenido(self, t, ctx):
        s = self.tit.svg(t, self.t0, 0.12, self.tinta, ctx) if self.tit else ""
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


TIPOS = {"titular": Titular, "trazo": Trazo, "foto": Foto, "notificaciones": Notificaciones,
         "codigo": Codigo, "cierre": Cierre, "pasos": Pasos, "carpetas": Carpetas, "camino": Camino,
         "pila": Pila, "ventana": Ventana}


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
