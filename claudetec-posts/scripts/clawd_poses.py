#!/usr/bin/env python3
"""Poses nuevas de Clawd para assets/clawd/ (pose.json, cuadros/, estatico.png).

Dos fuentes:

  importar  Toma un GIF de jin3107/pixel-pet (MIT, ver assets/clawd/FUENTES.md), lo baja a
            1 px por celda (su rejilla es de 8 px = media celda de Clawd, la misma que usa
            assets/clawd/), normaliza el coral, la sombra y los ojos a los de la marca,
            recorta, expande los cuadros a ritmo constante y lo sube a `celda` px por celda.

  dibujar   Poses dibujadas aquí, celda por celda, sobre el Clawd de assets/clawd/base
            (hoy: `cafe`). No copian cuadros de nadie.

    python3 scripts/clawd_poses.py importar <gif> <pose> [--desde N] [--hasta N]
            [--fijo N] [--fps 12.5] [--nota "..."]
    python3 scripts/clawd_poses.py dibujar cafe

No ejecuta nada del repositorio de origen: solo lee el GIF con Pillow.
"""
import argparse
import json
import os
import shutil

import numpy as np
from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLAWD = os.path.join(RAIZ, "assets", "clawd")

CORAL = (217, 119, 87)        # #d97757
SOMBRA = (184, 101, 74)       # #b8654a
OJO = (20, 20, 19)            # #141413
# colores de pixel-pet que son el mismo coral, la misma sombra o los ojos
EQUIVALENTES = {
    (216, 118, 86): CORAL, (217, 119, 87): CORAL,
    (190, 104, 77): SOMBRA,
    (0, 0, 0): OJO, (20, 20, 19): OJO,
}
LADO_LARGO = 512              # como las poses de clawd-biblioteca


def _cuadros_gif(ruta):
    im = Image.open(ruta)
    cuadros, ms = [], []
    for i in range(im.n_frames):
        im.seek(i)
        cuadros.append(np.array(im.convert("RGBA")))
        ms.append(int(im.info.get("duration") or 80))
    return cuadros, ms


def _a_celdas(a, k=8):
    """Toma el centro de cada celda de k px y comprueba que la celda sea pareja."""
    h, w = a.shape[0] // k * k, a.shape[1] // k * k
    a = a[:h, :w]
    bloques = a.reshape(h // k, k, w // k, k, 4)
    if not (bloques == bloques[:, :1, :, :1]).all():
        raise SystemExit("El GIF no está en una rejilla de 8 px; no se puede bajar sin emborronar.")
    return a[k // 2::k, k // 2::k].copy()


def _normaliza(c):
    c = c.copy()
    c[c[..., 3] < 128] = 0
    c[..., 3][c[..., 3] > 0] = 255
    rgb = c[..., :3]
    for de, a in EQUIVALENTES.items():
        m = (rgb == de).all(-1) & (c[..., 3] > 0)
        rgb[m] = a
    return c


def _cuerpo(c):
    """Caja (x, y, ancho, alto) en celdas del coral del cuerpo en un cuadro quieto."""
    m = (c[..., :3] == CORAL).all(-1) & (c[..., 3] > 0)
    ys, xs = np.nonzero(m)
    return [int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)]


def _guarda(pose, cuadros, fijo, fps, fuente, nota=None, celda=None, cuerpo=None):
    union = np.zeros(cuadros[0].shape[:2], bool)
    for c in cuadros + [fijo]:
        union |= c[..., 3] > 0
    ys, xs = np.nonzero(union)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    recorta = lambda c: c[y0:y1, x0:x1]
    cuadros = [recorta(c) for c in cuadros]
    fijo = recorta(fijo)
    alto, ancho = fijo.shape[:2]
    k = celda or max(1, LADO_LARGO // max(alto, ancho))
    sube = lambda c: Image.fromarray(np.repeat(np.repeat(c, k, 0), k, 1), "RGBA")
    # el cuerpo se mide con Clawd de pie para que el tamaño cuadre con las demás poses
    cuerpo = cuerpo or _cuerpo(cuadros[0])
    destino = os.path.join(CLAWD, pose)
    if os.path.isdir(destino):
        shutil.rmtree(destino)
    os.makedirs(os.path.join(destino, "cuadros"))
    sube(fijo).save(os.path.join(destino, "estatico.png"), optimize=True)
    for i, c in enumerate(cuadros):
        sube(c).save(os.path.join(destino, "cuadros", f"{i:04d}.png"), optimize=True)
    info = {"pose": pose, "ancho": int(ancho * k), "alto": int(alto * k), "celda": int(k),
            "cuerpo": cuerpo, "fps": round(float(fps), 4), "cuadros": len(cuadros), "bucle": True,
            "fuente": fuente}
    if nota:
        info["nota"] = nota
    json.dump(info, open(os.path.join(destino, "pose.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=2)
    print(f"{pose}: {len(cuadros)} cuadros a {fps} fps ({len(cuadros) / fps:.1f} s), "
          f"{ancho * k}×{alto * k}, celda {k}, cuerpo {cuerpo}")


def importar(a):
    crudos, ms = _cuadros_gif(a.gif)
    hasta = a.hasta if a.hasta is not None else len(crudos)
    sel = list(range(a.desde, hasta))
    paso = 1000.0 / a.fps
    cuadros = []
    for i in sel:
        c = _normaliza(_a_celdas(crudos[i]))
        cuadros += [c] * max(1, round(ms[i] / paso))
    fijo = _normaliza(_a_celdas(crudos[a.fijo if a.fijo is not None else sel[0]]))
    fuente = f"jin3107/pixel-pet docs/media/{os.path.basename(a.gif)} (MIT, © 2026 Jinn)"
    if a.desde or a.hasta is not None:
        fuente += f", cuadros {a.desde}–{hasta - 1}"
    de_pie = _normaliza(_a_celdas(crudos[0]))      # los GIF de pixel-pet empiezan con Clawd de pie
    _guarda(a.pose, cuadros, fijo, a.fps, fuente, a.nota, cuerpo=_cuerpo(de_pie))


# ---------------------------------------------------------------- poses dibujadas aquí

def _base():
    info = json.load(open(os.path.join(CLAWD, "base", "pose.json"), encoding="utf-8"))
    k = int(info["celda"])
    a = np.array(Image.open(os.path.join(CLAWD, "base", "estatico.png")).convert("RGBA"))
    return a[k // 2::k, k // 2::k].copy()


def _pinta(lienzo, filas, x, y, colores):
    for r, fila in enumerate(filas):
        for c, ch in enumerate(fila):
            if ch in colores:
                lienzo[y + r, x + c] = (*colores[ch], 255)


TAZA = [            # 7 × 6 celdas, asa a la derecha
    "kkkkk..",
    "kbbbkkk",
    "kbbbk.k",
    "kbbbkkk",
    "kbbbk..",
    "kkkkk..",
]
VAPOR = [           # tres cuadros de vapor que sube y se mece (3 × 4 celdas)
    [".v.", "v..", ".v.", "..v"],
    ["v..", ".v.", "..v", ".v."],
    [".v.", "..v", ".v.", "v.."],
]


def dibuja_cafe():
    """Clawd con una taza de café en la pinza derecha: el vapor sube, Clawd parpadea y da un
    sorbo (la taza sube una celda). Dibujado aquí sobre la rejilla de assets/clawd/base, con
    la idea (no los cuadros) del descanso con café de ItzSkyeYT/clawd-pet."""
    base = _base()                                  # 16 × 24; brazos en las filas 4–7
    alto, ancho = base.shape[:2]
    arriba, der = 9, 3                              # aire para la taza y el vapor
    colores = {"k": OJO, "b": (240, 238, 230), "v": (142, 142, 142)}

    def cuadro(i, parpadea=False, sorbo=False):
        c = np.zeros((alto + arriba, ancho + der, 4), np.uint8)
        cuerpo = base.copy()
        if sorbo:                                    # la pinza derecha sube una celda con la taza
            pinza = cuerpo[4:8, 20:24].copy()
            cuerpo[4:8, 20:24] = 0
            cuerpo[3:7, 20:24] = pinza
        c[arriba:, :ancho] = cuerpo
        if parpadea:                                 # ojos cerrados: solo la mitad de abajo
            for x0 in (6, 16):
                c[arriba + 2, x0:x0 + 2] = (*CORAL, 255)
        ty = arriba + 4 - len(TAZA) - (1 if sorbo else 0)   # la taza descansa en la pinza
        tx = 20
        _pinta(c, TAZA, tx, ty, colores)
        _pinta(c, VAPOR[i % 3], tx + 1, ty - 4, colores)
        return c

    secuencia = []
    for i in range(18):
        secuencia.append(cuadro(i, parpadea=i in (7, 8), sorbo=i in (12, 13, 14)))
    fijo = cuadro(0)
    _guarda("cafe", secuencia, fijo, 6.0, "dibujado en claudetec-posts/scripts/clawd_poses.py sobre assets/clawd/base",
            "Taza y vapor propios; idea de la escena tomada solo como referencia de ItzSkyeYT/clawd-pet (arte con todos los derechos reservados, no se copió).")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("importar")
    i.add_argument("gif")
    i.add_argument("pose")
    i.add_argument("--desde", type=int, default=0)
    i.add_argument("--hasta", type=int)
    i.add_argument("--fijo", type=int)
    i.add_argument("--fps", type=float, default=12.5)
    i.add_argument("--nota")
    d = sub.add_parser("dibujar")
    d.add_argument("pose", choices=["cafe"])
    a = p.parse_args()
    if a.cmd == "importar":
        importar(a)
    else:
        dibuja_cafe()


if __name__ == "__main__":
    main()
