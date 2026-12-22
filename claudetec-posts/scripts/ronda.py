#!/usr/bin/env python3
"""Compone y revisa todos los encargos de una carpeta, y arma una hoja de contactos.

    python3 scripts/ronda.py ejemplos/ pruebas/ronda-1/
"""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from componer import componer
from revisar import revisar
from PIL import Image

ent, sal = sys.argv[1], sys.argv[2]
os.makedirs(sal, exist_ok=True)
filas, pngs, pasan = [], [], 0
for f in sorted(glob.glob(os.path.join(ent, "*.json"))):
    enc = json.load(open(f, encoding="utf-8"))
    png = os.path.join(sal, os.path.basename(f).replace(".json", ".png"))
    componer(enc, png)
    m, fam, checks, vs, paso, ok = revisar(enc, png)
    pasan += paso
    fallos = ", ".join(k for k, _, p, _ in checks if not p) or "—"
    vicios = len([x for x in vs if not x.startswith("AVISO")])
    filas.append(f"| {os.path.basename(png)} | {enc['tipo']} | {ok}/9 | {fallos} | {vicios} | {'sí' if paso else 'no'} |")
    pngs.append(png)
ims = [Image.open(p).convert("RGB") for p in pngs]
H = 700
th = [im.resize((int(im.width * H / im.height), H)) for im in ims]
hoja = Image.new("RGB", (sum(t.width for t in th) + 10 * (len(th) + 1), H + 20), (60, 60, 60))
x = 10
for t in th:
    hoja.paste(t, (x, 10)); x += t.width + 10
hoja.save(os.path.join(sal, "hoja.png"))
tabla = "| Pieza | Tipo | Métricas | Falla en | Vicios | Pasa |\n|---|---|---|---|---|---|\n" + "\n".join(filas)
open(os.path.join(sal, "resultado.md"), "w", encoding="utf-8").write(tabla + f"\n\n{pasan} de {len(filas)} piezas pasan.\n")
print(tabla); print(f"\n{pasan} de {len(filas)} piezas pasan.")
