#!/usr/bin/env python3
"""Compone y revisa todos los carruseles y láminas de una carpeta (motor laminas.py).

    python3 scripts/ronda_laminas.py ejemplos/carruseles/ pruebas/ronda-3/
    python3 scripts/ronda_laminas.py ejemplos/carruseles/ salida/ --animar [--vista]

Revisa lámina por lámina con los rangos de su familia y arma una hoja de contactos
con una fila por encargo. Con --animar también saca el MP4 de cada lámina y su hoja
de cuadros (<nombre>-N-cuadros.jpg); la revisión corre siempre sobre el PNG fijo,
que es el estado final del video. --vista hace los videos a mitad de tamaño y 15 fps.
"""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from laminas import componer_laminas, laminas_de
from revisar import revisar
from PIL import Image

ent, sal = sys.argv[1], sys.argv[2]
# --life RUTA: agrega el bloque LiFE a todos los encargos (el PNG no viene en el repo)
LIFE = sys.argv[sys.argv.index("--life") + 1] if "--life" in sys.argv else None
ANIMAR, VISTA = "--animar" in sys.argv, "--vista" in sys.argv
os.makedirs(sal, exist_ok=True)
filas, renglones, pasan, total = [], [], 0, 0
for f in sorted(glob.glob(os.path.join(ent, "*.json"))):
    enc = json.load(open(f, encoding="utf-8"))
    if LIFE and not enc.get("life"):
        enc["life"] = LIFE
    nombre = os.path.splitext(os.path.basename(f))[0]
    try:
        pngs = componer_laminas(enc, sal, nombre, animar=ANIMAR, vista=VISTA)
    except (SystemExit, Exception) as err:  # un encargo roto no tumba la ronda: cuenta como fallo
        n = len(laminas_de(enc)); total += n
        filas.append(f"| {nombre} | - | - | - | NO SE COMPUSO: {err} | - | no ({n} láminas) |")
        print(f"ERROR en {nombre}: {err}", file=sys.stderr)
        continue
    for lam, png in zip(laminas_de(enc), pngs):
        e = {**lam, "_lamina": True, "formato": enc.get("formato", "post"), "_fondo": enc.get("fondo", "greige"),
             "_tema": lam.get("tema") or enc.get("tema")}
        if enc.get("foto_fondo") and lam["tipo"] in ("portada", "cierre"):
            e["foto_fondo"] = enc["foto_fondo"]
        m, fam, checks, vs, paso, ok = revisar(e, png)
        total += 1; pasan += paso
        fallos = ", ".join(k for k, _, p, _ in checks if not p) or "-"
        vic = [x for x in vs if not x.startswith("AVISO")]
        filas.append(f"| {os.path.basename(png)} | {lam['tipo']} | {fam} | {ok}/9 | {fallos} | {len(vic)} | {'sí' if paso else 'no'} |")
        for x in vic:
            filas.append(f"|  | | | | {x} | | |")
    renglones.append(pngs)
H = 540
filas_img = []
for pngs in renglones:
    th = [Image.open(p).convert("RGB").resize((432, H)) for p in pngs]
    r = Image.new("RGB", (442 * 6 + 10, H + 10), (60, 60, 60))
    for i, t in enumerate(th[:6]):
        r.paste(t, (10 + 442 * i, 10))
    filas_img.append(r)
if not filas_img:
    raise SystemExit("Ningún encargo se compuso.")
hoja = Image.new("RGB", (filas_img[0].width, sum(r.height for r in filas_img) + 10), (60, 60, 60))
y = 0
for r in filas_img:
    hoja.paste(r, (0, y)); y += r.height
hoja.save(os.path.join(sal, "hoja.jpg"), quality=82)
tabla = "| Lámina | Tipo | Familia | Métricas | Falla en | Vicios | Pasa |\n|---|---|---|---|---|---|---|\n" + "\n".join(filas)
open(os.path.join(sal, "resultado.md"), "w", encoding="utf-8").write(tabla + f"\n\n{pasan} de {total} láminas pasan.\n")
print(tabla); print(f"\n{pasan} de {total} láminas pasan.")
