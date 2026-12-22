#!/usr/bin/env python3
"""Piezas de movimiento para las láminas animadas (las usa laminas.py).

Aquí vive lo que no depende del tipo de lámina: la curva de entrada, el largo de un
trazo SVG (para dibujarlo con stroke-dasharray), el armado del MP4 con ffmpeg en
paralelo y la hoja de cuadros para revisar.

Las reglas salen de investigacion/tanda2.md ("Movimiento"): todo frena al llegar
con cubic-bezier(0.2, 0.8, 0.2, 1), sin rebote; el texto aparece palabra por
palabra; los trazos se dibujan solos en ~1 s; el clip termina con un fundido
corto al fondo vacío para que el bucle de Instagram no corte.
"""
import hashlib, io, math, os, re, shutil, subprocess

FPS = 30
FUNDIDO_FINAL = 0.4      # el contenido se va al fondo vacío al final del clip
ESPERA = 2.4             # segundos quietos después de la última entrada
DUR_MIN, DUR_MAX = 4.0, 7.0


# ---------------------------------------------------------------- curvas

def _bezier(x1, y1, x2, y2, n=1500):
    """cubic-bezier como en CSS: tabla precalculada de x -> y."""
    def bx(s): return 3 * (1 - s) ** 2 * s * x1 + 3 * (1 - s) * s * s * x2 + s ** 3
    def by(s): return 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s * s * y2 + s ** 3
    tabla = []
    for i in range(n + 1):
        x = i / n
        lo, hi = 0.0, 1.0
        for _ in range(36):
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


EASE = _bezier(0.2, 0.8, 0.2, 1)        # sale rápido, llega lento, sin rebote
SUAVE = _bezier(0.45, 0, 0.25, 1)        # trazos y cursor: arranca y frena como una mano


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def prog(t, inicio, dur, curva=EASE):
    if t is None:
        return 1.0
    return curva(clamp((t - inicio) / dur)) if dur > 0 else float(t >= inicio)


def duracion(fin_entradas):
    """Largo del clip: entradas + espera + fundido, entre 4 y 7 s, en cuadros exactos."""
    d = clamp(fin_entradas + ESPERA + FUNDIDO_FINAL, DUR_MIN, DUR_MAX)
    return round(d * FPS) / FPS


# ---------------------------------------------------------------- largo de un trazo

_NUM = re.compile(r"[MLCQZHVmlcqzhv]|-?\d*\.?\d+(?:e-?\d+)?")


def puntos_trazo(d, pasos=24):
    """Muestrea un path SVG con comandos absolutos M, L, H, V, C, Q y Z.
    Devuelve [(x, y, largo_acumulado)]."""
    tk = _NUM.findall(d)
    pts, i, cmd = [], 0, None
    x = y = x0 = y0 = 0.0

    def num():
        nonlocal i
        v = float(tk[i]); i += 1
        return v

    def agrega(px, py, nuevo=False):
        if nuevo or not pts:
            pts.append((px, py, pts[-1][2] if pts else 0.0))
        else:
            lx, ly, ll = pts[-1]
            pts.append((px, py, ll + math.hypot(px - lx, py - ly)))

    while i < len(tk):
        if tk[i].isalpha():
            cmd = tk[i]; i += 1
            if cmd in "Zz":
                agrega(x0, y0); x, y = x0, y0
                continue
        if cmd == "M":
            x, y = num(), num(); x0, y0 = x, y; agrega(x, y, True); cmd = "L"
        elif cmd == "L":
            x, y = num(), num(); agrega(x, y)
        elif cmd == "H":
            x = num(); agrega(x, y)
        elif cmd == "V":
            y = num(); agrega(x, y)
        elif cmd == "C":
            c1x, c1y, c2x, c2y, ex, ey = (num() for _ in range(6))
            for k in range(1, pasos + 1):
                s = k / pasos
                agrega((1 - s) ** 3 * x + 3 * (1 - s) ** 2 * s * c1x + 3 * (1 - s) * s * s * c2x + s ** 3 * ex,
                       (1 - s) ** 3 * y + 3 * (1 - s) ** 2 * s * c1y + 3 * (1 - s) * s * s * c2y + s ** 3 * ey)
            x, y = ex, ey
        elif cmd == "Q":
            cx, cy, ex, ey = (num() for _ in range(4))
            for k in range(1, pasos + 1):
                s = k / pasos
                agrega((1 - s) ** 2 * x + 2 * (1 - s) * s * cx + s * s * ex,
                       (1 - s) ** 2 * y + 2 * (1 - s) * s * cy + s * s * ey)
            x, y = ex, ey
        else:   # comando que no se mide (relativo o arco): se salta el número
            i += 1
    return pts


def largo_trazo(d):
    pts = puntos_trazo(d)
    return pts[-1][2] if pts else 0.0


def tramo_en_x(d, x_ini, x_fin):
    """Largo acumulado donde el trazo entra a [x_ini, x_fin] por primera vez y donde sale
    por última vez (para dibujar solo el pedazo de un trazo largo que cae en una lámina)."""
    pts = puntos_trazo(d, 40)
    dentro = [p[2] for p in pts if x_ini <= p[0] <= x_fin]
    if not dentro:
        return 0.0, 0.0
    return min(dentro), max(dentro)


# ---------------------------------------------------------------- render y video

def ffmpeg_bin():
    ff = shutil.which("ffmpeg")
    if ff:
        return ff
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        raise SystemExit("Falta ffmpeg. Instálalo o corre: python3 -m pip install imageio-ffmpeg")


_ZOOM = 1.0
_FUENTES = None


def _png(svg):
    import resvg_py
    # Ojo: no pasar skip_system_fonts=True; deja el texto en blanco.
    kw = {"zoom": _ZOOM} if _ZOOM != 1.0 else {}
    return bytes(resvg_py.svg_to_bytes(svg_string=svg, font_dirs=[_FUENTES], **kw))


def armar_video(svgs, salida, fuentes, fps=FPS, zoom=1.0, crf=22, trabajadores=4):
    """svgs: lista de SVG (uno por cuadro). Los cuadros repetidos (la espera) se rasterizan
    una sola vez. Devuelve la lista de PNG por cuadro (bytes) para armar la hoja."""
    global _ZOOM, _FUENTES
    from multiprocessing import get_context
    _ZOOM, _FUENTES = zoom, fuentes
    claves = [hashlib.md5(s.encode()).hexdigest() for s in svgs]
    unicos, orden = {}, []
    for c, s in zip(claves, svgs):
        if c not in unicos:
            unicos[c] = s
            orden.append(c)
    with get_context("fork").Pool(trabajadores) as pool:
        pngs = dict(zip(orden, pool.map(_png, [unicos[c] for c in orden], chunksize=2)))
    cmd = [ffmpeg_bin(), "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(fps), "-c:v", "png",
           "-i", "-", "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-crf", str(crf), "-preset", "medium", "-r", str(fps), "-movflags", "+faststart", "-an", salida]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for c in claves:
        proc.stdin.write(pngs[c])
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit("ffmpeg falló al armar el MP4.")
    return [pngs[c] for c in claves], len(orden)


def tiempos_hoja(fin, total):
    """Seis momentos: cuatro durante las entradas, uno ya quieto y uno en el fundido final."""
    return [fin * 0.2, fin * 0.42, fin * 0.64, fin * 0.86, min(total - 0.8, fin + 0.6), total - 0.2]


def hoja_cuadros(cuadros, salida, fps):
    """cuadros: [(t, png_bytes)] -> JPG de 3x2 con el segundo debajo de cada cuadro."""
    from PIL import Image, ImageDraw, ImageFont
    tw, th, pad, pie = 360, 450, 14, 34
    cols, filas = 3, math.ceil(len(cuadros) / 3)
    hoja = Image.new("RGB", (cols * tw + (cols + 1) * pad, filas * (th + pie) + (filas + 1) * pad), "#f2efe8")
    dr = ImageDraw.Draw(hoja)
    try:
        f = ImageFont.truetype(os.path.join(_FUENTES or "", "dm-sans-latin-500-normal.ttf"), 20)
    except OSError:
        f = ImageFont.load_default()
    for k, (t, data) in enumerate(cuadros):
        im = Image.open(io.BytesIO(data)).convert("RGB").resize((tw, th), Image.LANCZOS)
        c, r = k % cols, k // cols
        x, y = pad + c * (tw + pad), pad + r * (th + pie + pad)
        hoja.paste(im, (x, y))
        dr.text((x + 2, y + th + 7), f"{t:4.2f} s", font=f, fill="#141413")
    hoja.save(salida, quality=84)
