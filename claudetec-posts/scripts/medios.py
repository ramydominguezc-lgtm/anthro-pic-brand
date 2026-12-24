#!/usr/bin/env python3
"""Video dentro de las láminas y Clawd (los usa laminas.py).

Video: cualquier campo de foto (`foto`, `foto_fondo`, `captura`, cada elemento de
`medios`) puede ser un .mp4, .mov o .webm. En la lámina fija se usa el cuadro de
`inicio_video + 1.0` s como póster; en la animada el video corre en su lugar,
sincronizado con el reloj de la lámina y en bucle si es más corto. Cada video se
decodifica una sola vez con ffmpeg y se guarda en memoria.

Clawd: carga las poses de assets/clawd/ (pose.json y cuadros) a 1 px por celda y
las sube por un entero con vecino más cercano, como la skill de reels. Nunca se
escala por un factor no entero: el pixel art se emborrona.
"""
import base64, io, json, os, subprocess
from functools import lru_cache

from componer import RAIZ
from movimiento import ffmpeg_bin

EXT_VIDEO = (".mp4", ".mov", ".webm", ".m4v")
CLAWD = os.path.join(RAIZ, "assets", "clawd")
POSTER = 1.0            # segundos después de inicio_video: el cuadro que sale en la lámina fija


def ruta_abs(ruta):
    return ruta if os.path.isabs(ruta) else os.path.join(RAIZ, ruta)


def es_video(ruta):
    return bool(ruta) and str(ruta).lower().endswith(EXT_VIDEO)


# ---------------------------------------------------------------- video

@lru_cache(maxsize=None)
def info_video(ruta):
    """(ancho, alto, duración en s, fps) con ffprobe."""
    ffprobe = os.path.join(os.path.dirname(ffmpeg_bin()), "ffprobe")
    if not os.path.exists(ffprobe):
        ffprobe = "ffprobe"
    try:
        sal = subprocess.run([ffprobe, "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "stream=width,height,r_frame_rate:format=duration", "-of", "json", ruta],
                             capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        raise SystemExit(f"No se pudo leer el video {ruta} (falta ffprobe o el archivo está dañado).")
    d = json.loads(sal)
    s = d["streams"][0]
    num, den = (float(v) for v in s["r_frame_rate"].split("/"))
    return int(s["width"]), int(s["height"]), float(d["format"]["duration"]), (num / den if den else 30.0)


@lru_cache(maxsize=None)
def cuadros_video(ruta):
    """Todos los cuadros del video como imágenes RGB (se decodifica una vez). Devuelve (cuadros, fps)."""
    from PIL import Image
    w, h, _, fps = info_video(ruta)
    crudo = subprocess.run([ffmpeg_bin(), "-v", "error", "-i", ruta, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                           capture_output=True, check=True).stdout
    n = len(crudo) // (w * h * 3)
    if not n:
        raise SystemExit(f"El video {ruta} no trae cuadros.")
    t = w * h * 3
    return [Image.frombytes("RGB", (w, h), crudo[k * t:(k + 1) * t]) for k in range(n)], fps


def cuadro_en(ruta, t, inicio=0.0):
    """El cuadro que se ve en el segundo t de la lámina: el video arranca en `inicio` y se repite
    desde ahí si es más corto que la lámina."""
    cuadros, fps = cuadros_video(ruta)
    n0 = min(len(cuadros) - 1, max(0, int(round(inicio * fps))))
    largo = len(cuadros) - n0
    return cuadros[n0 + int(max(0.0, t) * fps) % largo]


@lru_cache(maxsize=None)
def poster(ruta, inicio=0.0):
    """Cuadro de `inicio + 1.0` s (o el último, si el video es más corto) como imagen RGB."""
    from PIL import Image
    _, _, dur, _ = info_video(ruta)
    ts = max(0.0, min(inicio + POSTER, dur - 0.05))
    png = subprocess.run([ffmpeg_bin(), "-v", "error", "-ss", f"{ts:.3f}", "-i", ruta, "-frames:v", "1",
                          "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True, check=True).stdout
    if not png:   # -ss justo al final no da cuadro: el último que haya
        png = subprocess.run([ffmpeg_bin(), "-v", "error", "-sseof", "-0.2", "-i", ruta, "-frames:v", "1",
                              "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGB")


@lru_cache(maxsize=None)
def poster_b64(ruta, inicio=0.0):
    """El póster como JPEG en base64, para la lámina fija (siempre los mismos bytes)."""
    buf = io.BytesIO()
    poster(ruta, inicio).save(buf, "JPEG", quality=92)
    return base64.b64encode(buf.getvalue()).decode()


# ---------------------------------------------------------------- Clawd

POSES = ("base", "audifonos", "bandera", "caminando", "saltando", "confeti",
         "durmiendo", "saludando", "programando", "pensando", "cafe", "navidad", "computadora")   # ver assets/clawd/FUENTES.md
POSES_FONDO_CLARO = {"bandera", "cafe"}   # asta, damero y taza en tinta: se pierden sobre fondo oscuro
ALTO_MIN = 170                        # más chico se lee como silueta recortada (LEEME de clawd)


@lru_cache(maxsize=None)
def pose_clawd(pose):
    """pose.json, el cuadro fijo y los cuadros animados, a 1 px por celda (arreglos RGBA)."""
    import numpy as np
    from PIL import Image
    carpeta = os.path.join(CLAWD, pose)
    if not os.path.isfile(os.path.join(carpeta, "pose.json")):
        raise SystemExit(f"Pose de Clawd «{pose}» desconocida. Hay: {', '.join(POSES)}.")
    info = json.load(open(os.path.join(carpeta, "pose.json"), encoding="utf-8"))
    k = int(info["celda"])
    baja = lambda a: np.array(Image.open(a).convert("RGBA"))[k // 2::k, k // 2::k]
    fijo = baja(os.path.join(carpeta, "estatico.png"))
    if info.get("cuadros"):
        cuadros = [baja(os.path.join(carpeta, "cuadros", f"{i:04d}.png")) for i in range(info["cuadros"])]
    else:
        cuadros = [fijo]
    return info, fijo, cuadros


@lru_cache(maxsize=None)
def clawd_b64(pose, i, factor):
    """Cuadro i de la pose (None = el fijo) subido a `factor` px por celda, PNG en base64."""
    import numpy as np
    from PIL import Image
    info, fijo, cuadros = pose_clawd(pose)
    c = fijo if i is None else cuadros[i]
    im = Image.fromarray(np.repeat(np.repeat(c, factor, 0), factor, 1), "RGBA")
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode()


@lru_cache(maxsize=None)
def silueta_clawd(pose):
    """Unión del alfa de todos los cuadros (y el fijo) a 1 px por celda: lo que Clawd llega a
    ocupar en algún momento. Sirve para que no pise nada ni en la fija ni en el video."""
    import numpy as np
    _, fijo, cuadros = pose_clawd(pose)
    m = fijo[..., 3] > 0
    for c in cuadros:
        m |= c[..., 3] > 0
    return m


def factor_clawd(pose, ancho_px=None, w=1080):
    """Px por celda: el cuerpo (sin bandera ni confeti) mide `ancho_px` (por defecto 20 % del
    lienzo), dentro de 15 a 25 % del ancho y nunca de menos de 170 px de alto."""
    info = pose_clawd(pose)[0]
    _, _, cw, ch = info["cuerpo"]
    objetivo = float(ancho_px) if ancho_px else 0.20 * w
    lo, hi = minimo_factor(pose, w), int(0.25 * w // cw)
    return int(max(lo, min(hi, round(objetivo / cw))))


def minimo_factor(pose, w=1080):
    info = pose_clawd(pose)[0]
    _, _, cw, ch = info["cuerpo"]
    f = max(1, -(-int(0.15 * w) // cw))
    while ch * f < ALTO_MIN:
        f += 1
    return f
