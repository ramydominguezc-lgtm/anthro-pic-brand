#!/usr/bin/env python3
"""Mide una pieza (PNG/JPG) con las métricas del análisis de branding.

Uso: python3 medir.py pieza.png [--json] [--recortar]
--recortar quita el marco negro de un visor (capturas de referencia).
"""
import sys, json, colorsys
import numpy as np
from PIL import Image

NARANJA = np.array([217, 119, 87])
CREMA = np.array([250, 249, 245])
OSCURO = np.array([20, 20, 19])


def recortar_negro(img):
    a = np.asarray(img.convert("RGB")).astype(int)
    lum = a.mean(axis=2)
    cols = np.where((lum > 14).mean(axis=0) > 0.6)[0]
    if len(cols):
        lum = lum[:, cols[0]:cols[-1] + 1]
    filas = np.where((lum > 14).mean(axis=1) > 0.6)[0]
    if len(filas) == 0 or len(cols) == 0:
        return img
    return img.crop((cols[0], filas[0], cols[-1] + 1, filas[-1] + 1))


def kmeans(px, k=6, it=12, seed=0):
    rng = np.random.default_rng(seed)
    c = px[rng.choice(len(px), k, replace=False)].astype(float)
    for _ in range(it):
        d = ((px[:, None, :] - c[None]) ** 2).sum(-1)
        lab = d.argmin(1)
        for j in range(k):
            m = px[lab == j]
            if len(m):
                c[j] = m.mean(0)
    return c, np.bincount(lab, minlength=k) / len(px)


def medir(ruta, recortar=False):
    img = Image.open(ruta).convert("RGB")
    if recortar:
        img = recortar_negro(img)
    w, h = img.size
    peq = img.resize((200, int(200 * h / w)))
    a = np.asarray(peq).astype(float)
    px = a.reshape(-1, 3)

    cent, frac = kmeans(px)
    orden = np.argsort(-frac)
    paleta = [{"hex": "#%02x%02x%02x" % tuple(int(v) for v in cent[i]),
               "area": round(float(frac[i]), 3)} for i in orden]

    fondo = cent[orden[0]]
    dist_fondo = np.sqrt(((a - fondo) ** 2).sum(-1))
    tinta = dist_fondo > 40

    # aire: franja horizontal vacía más alta, como fracción del alto
    filas_vacias = tinta.mean(1) < 0.01
    mejor = cur = 0
    for v in filas_vacias:
        cur = cur + 1 if v else 0
        mejor = max(mejor, cur)
    aire = mejor / tinta.shape[0]

    # sangra: fracción del borde que toca contenido
    borde = np.concatenate([tinta[0], tinta[-1], tinta[:, 0], tinta[:, -1]])
    sangra = float(borde.mean())

    # naranja de marca
    d_nar = np.sqrt(((px - NARANJA) ** 2).sum(-1))
    naranja = float((d_nar < 45).mean())

    # saturación media
    hsv = np.array([colorsys.rgb_to_hsv(*(p / 255)) for p in px[::7]])
    sat = float(hsv[:, 1].mean())

    lum_fondo = float(fondo.mean())
    tipo_fondo = "claro" if lum_fondo > 200 else ("oscuro" if lum_fondo < 60 else "medio/foto")

    # simetría horizontal de la tinta: 1 = centrado, ~0 = cargado a un lado
    col = tinta.mean(0)
    if col.sum() > 0:
        xs = np.arange(len(col))
        cx = (col * xs).sum() / col.sum() / len(col)
    else:
        cx = 0.5
    centrado = 1 - abs(cx - 0.5) * 2

    # colores con presencia real (>3% del área)
    n_colores = int((frac > 0.03).sum())

    # contraste: fondo contra el grupo de color más lejano en luminancia (WCAG)
    def lum(c):
        c = c / 255
        c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    lf = lum(fondo)
    # El texto ocupa poco: en vez de los grupos de k-means (que lo mezclan con grises),
    # se toma el 0.3 % de píxeles más lejano en luminancia respecto al fondo.
    lpx = 0.2126 * px[:, 0] + 0.7152 * px[:, 1] + 0.0722 * px[:, 2]
    extremo = np.percentile(lpx, 0.3) if lum_fondo > 127 else np.percentile(lpx, 99.7)
    lo = lum(np.array([extremo] * 3))
    contraste = (max(lf, lo) + 0.05) / (min(lf, lo) + 0.05)

    return {
        "archivo": ruta.split("/")[-1],
        "medida": f"{w}x{h}",
        "proporcion": round(w / h, 3),
        "fondo": tipo_fondo,
        "paleta": paleta[:5],
        "colores_presentes": n_colores,
        "naranja_area": round(naranja, 3),
        "saturacion_media": round(sat, 3),
        "densidad_tinta": round(float(tinta.mean()), 3),
        "aire_max": round(aire, 3),
        "sangra": round(sangra, 3),
        "centrado": round(float(centrado), 3),
        "contraste": round(float(contraste), 1),
    }


if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    rec = "--recortar" in sys.argv
    res = [medir(r, rec) for r in args]
    if "--json" in sys.argv:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        for r in res:
            pal = " ".join(f"{p['hex']}:{p['area']}" for p in r["paleta"])
            print(f"{r['archivo']:<36} {r['medida']:>9} fondo={r['fondo']:<10} nar={r['naranja_area']:<6} "
                  f"sat={r['saturacion_media']:<6} dens={r['densidad_tinta']:<6} aire={r['aire_max']:<6} "
                  f"sangra={r['sangra']:<6} centr={r['centrado']:<6} ncol={r['colores_presentes']}  {pal}")
