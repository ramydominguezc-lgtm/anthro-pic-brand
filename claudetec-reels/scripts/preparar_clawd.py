#!/usr/bin/env python3
"""Arma el juego curado de Clawd que usan claudetec-posts y claudetec-reels.

    python3 scripts/preparar_clawd.py <biblioteca> <svg-audifonos> [--destino DIR ...]

<biblioteca> es la carpeta de la skill clawd-biblioteca (con bandera/, caminando/,
confeti/, saltando/) y <svg-audifonos> es assets/clawd/clawd-headphones.svg de
anthro-pic-brand. Por defecto escribe en claudetec-posts/assets/clawd/ y en
claudetec-reels/assets/clawd/.

Cada pose sale como:
  <pose>/estatico.png          PNG transparente, pixel art nítido (vecino más cercano), ~512 px de lado largo
  <pose>/cuadros/0000.png...   (solo animadas) la secuencia ya expandida a ritmo constante
  <pose>/pose.json             {"fps", "cuadros", "bucle", "ancho", "alto", "celda", "cuerpo", ...}

"celda" son los px que mide una celda del pixel art en esos PNG; con ella el
motor de reels baja la pose a 1 px por celda y la vuelve a subir a un múltiplo
entero, para que nunca salga borrosa.
"""
import argparse, json, os, shutil, sys
import numpy as np
from PIL import Image, ImageSequence

RAIZ_SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAIZ_REPO = os.path.dirname(RAIZ_SKILL)
DESTINOS = [os.path.join(RAIZ_REPO, "claudetec-posts", "assets", "clawd"),
            os.path.join(RAIZ_SKILL, "assets", "clawd")]
LARGO = 512

# pose: (archivo dentro de la biblioteca, celda en px del GIF, ms por tiempo, cuadro para el estático)
ANIMADAS = {
    "bandera": ("bandera/clawd-bandera-transparente.gif", 16, 70, 0),
    "caminando": ("caminando/clawd-caminando-transparente.gif", 16, 80, 2),
    "saltando": ("saltando/clawd-saltando-transparente.gif", 16, 1000 / 12, 3),
    "confeti": ("confeti/clawd-confeti-transparente.gif", 16, 125, 2),
}


def a_celdas(im, celda):
    """RGBA del GIF -> arreglo de 1 px por celda (toma el centro de cada celda) y comprueba que sea exacto."""
    a = np.array(im.convert("RGBA"))
    a[a[..., 3] < 128] = 0
    a[a[..., 3] >= 128, 3] = 255
    chica = a[celda // 2::celda, celda // 2::celda]
    rec = np.repeat(np.repeat(chica, celda, 0), celda, 1)[:a.shape[0], :a.shape[1]]
    if not np.array_equal(rec, a):
        raise SystemExit("El GIF no cae en una retícula exacta; revisa la celda.")
    return chica


def subir(chica, k):
    return Image.fromarray(np.repeat(np.repeat(chica, k, 0), k, 1), "RGBA")


def recortar(cuadros):
    """Recorta todos los cuadros a la caja que los une (en celdas), para que la pose no brinque."""
    al = np.zeros(cuadros[0].shape[:2], bool)
    for c in cuadros:
        al |= c[..., 3] > 0
    ys, xs = np.nonzero(al)
    return [c[ys.min():ys.max() + 1, xs.min():xs.max() + 1] for c in cuadros]


CORALES = {(0xd9, 0x77, 0x57), (0xb8, 0x65, 0x4a), (0xda, 0x77, 0x57)}


def caja_cuerpo(chicas):
    """Caja (en celdas) del cuerpo de Clawd: la mayor mancha coral de cada cuadro, unida en todos los cuadros.

    Sirve para medir a Clawd sin contar el confeti, la bandera ni los audífonos."""
    x0 = y0 = 10 ** 9
    x1 = y1 = -1
    for c in chicas:
        h, w = c.shape[:2]
        m = np.zeros((h, w), bool)
        for col in CORALES:
            m |= (c[..., 0] == col[0]) & (c[..., 1] == col[1]) & (c[..., 2] == col[2]) & (c[..., 3] > 0)
        visto = np.zeros_like(m)
        mejor = None
        for sy, sx in zip(*np.nonzero(m)):
            if visto[sy, sx]:
                continue
            pila, pts = [(sy, sx)], []
            visto[sy, sx] = True
            while pila:
                y, x = pila.pop()
                pts.append((y, x))
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < h and 0 <= xx < w and m[yy, xx] and not visto[yy, xx]:
                        visto[yy, xx] = True
                        pila.append((yy, xx))
            if mejor is None or len(pts) > len(mejor):
                mejor = pts
        ys = [p[0] for p in mejor]
        xs = [p[1] for p in mejor]
        x0, y0, x1, y1 = min(x0, min(xs)), min(y0, min(ys)), max(x1, max(xs)), max(y1, max(ys))
    return x0, y0, x1 - x0 + 1, y1 - y0 + 1


def escribir(dest, pose, chicas, cuenta_por_cuadro, fps, estatico_i, extra):
    k = max(1, round(LARGO / max(chicas[0].shape[:2])))
    carpeta = os.path.join(dest, pose)
    shutil.rmtree(carpeta, ignore_errors=True)
    os.makedirs(carpeta)
    subir(chicas[estatico_i], k).save(os.path.join(carpeta, "estatico.png"), optimize=True)
    alto, ancho = chicas[0].shape[0] * k, chicas[0].shape[1] * k
    cx, cy, cw, ch = caja_cuerpo(chicas)
    info = {"pose": pose, "ancho": ancho, "alto": alto, "celda": k,
            # caja del cuerpo en celdas (x, y, ancho, alto), sin objetos ni confeti: con ella se mide el tamaño
            "cuerpo": [int(cx), int(cy), int(cw), int(ch)]}
    if len(chicas) > 1:
        os.makedirs(os.path.join(carpeta, "cuadros"))
        n = 0
        for c, veces in zip(chicas, cuenta_por_cuadro):
            img = subir(c, k)
            for _ in range(veces):
                img.save(os.path.join(carpeta, "cuadros", f"{n:04d}.png"), optimize=True)
                n += 1
        info.update({"fps": round(fps, 4), "cuadros": n, "bucle": True})
    else:
        info.update({"fps": 0, "cuadros": 0, "bucle": False})
    info.update(extra)
    with open(os.path.join(carpeta, "pose.json"), "w", encoding="utf-8") as fh:
        json.dump(info, fh, ensure_ascii=False, indent=2)
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("biblioteca")
    ap.add_argument("svg_audifonos")
    ap.add_argument("--destino", action="append")
    a = ap.parse_args()
    destinos = a.destino or DESTINOS
    poses = {}
    for pose, (archivo, celda, ms, est) in ANIMADAS.items():
        gif = Image.open(os.path.join(a.biblioteca, archivo))
        chicas, duraciones = [], []
        for fr in ImageSequence.Iterator(gif):
            chicas.append(a_celdas(fr, celda))
            duraciones.append(fr.info.get("duration", ms))
        chicas = recortar(chicas)
        cuenta = [max(1, round(d / ms)) for d in duraciones]
        poses[pose] = (chicas, cuenta, 1000 / ms, est, {"fuente": "clawd-biblioteca/" + archivo})
    # base: el primer cuadro de la caminata (de frente, quieto), mismo dibujo que las animadas
    cam = ANIMADAS["caminando"]
    gif = Image.open(os.path.join(a.biblioteca, cam[0]))
    base = recortar([a_celdas(next(ImageSequence.Iterator(gif)), cam[1])])
    poses["base"] = (base, [1], 0, 0, {"fuente": "clawd-biblioteca/" + cam[0] + " (cuadro 0, quieto)"})
    # audífonos: el SVG de anthro-pic-brand rasterizado a 16 px por celda
    import resvg_py
    png = bytes(resvg_py.svg_to_bytes(svg_path=a.svg_audifonos, width=28 * 16, height=28 * 16))
    import io
    im = Image.open(io.BytesIO(png))
    aud = np.array(im.convert("RGBA"))
    # el SVG trae un desplazamiento de media celda vertical: se muestrea en el centro de cada celda real
    al = aud[..., 3] > 128
    ys = np.nonzero(al.any(1))[0]
    off = ys.min() % 16
    chica = aud[off + 8::16, 8::16].copy()
    chica[chica[..., 3] < 128] = 0
    chica[chica[..., 3] >= 128, 3] = 255
    poses["audifonos"] = (recortar([chica]), [1], 0, 0,
                          {"fuente": "anthro-pic-brand/assets/clawd/clawd-headphones.svg",
                           "nota": "Otro dibujo (el de la skill de marca): no mezclar con las demás en una misma pieza."})
    for dest in destinos:
        os.makedirs(dest, exist_ok=True)
        for pose, (chicas, cuenta, fps, est, extra) in poses.items():
            info = escribir(dest, pose, chicas, cuenta, fps, est, extra)
            print(f"{dest}/{pose}: {info['ancho']}x{info['alto']} px, celda {info['celda']}, "
                  f"{info['cuadros']} cuadros a {info['fps']} fps")


if __name__ == "__main__":
    main()
