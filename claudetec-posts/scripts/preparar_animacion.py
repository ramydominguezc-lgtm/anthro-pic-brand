#!/usr/bin/env python3
"""Copia una animación de pixel art a la skill: assets/animaciones/<nombre>/ (y la copia de reels).

    python3 scripts/preparar_animacion.py <carpeta de fotogramas o .gif> <nombre> [--representativo N]

Baja los cuadros a 1 px por celda (comprueba que no se pierde nada), saca la secuencia y el
ritmo de la hoja CSS que trae clawd-animaciones (o del GIF) y escribe:

    assets/animaciones/<nombre>/animacion.json   celda, ancho, alto, secuencia [[cuadro, ms]],
                                                 ciclo_ms, representativo, fuente
    assets/animaciones/<nombre>/cuadros/0000.png …

`--representativo N` elige el cuadro que sale en la lámina fija (por defecto el más lleno).
Anota el origen en assets/animaciones/FUENTES.md a mano.
"""
import argparse, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pixelanim
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("origen")
ap.add_argument("nombre")
ap.add_argument("--representativo", type=int)
a = ap.parse_args()

an = pixelanim.cargar(os.path.abspath(a.origen))
rep = an.representativo if a.representativo is None else a.representativo
skill = pixelanim.RAIZ_SKILL
destinos = [os.path.join(skill, "assets", "animaciones", a.nombre),
            os.path.join(os.path.dirname(skill), "claudetec-reels", "assets", "animaciones", a.nombre)]
for d in destinos:
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(os.path.join(d, "cuadros"))
    for i, c in enumerate(an.cuadros):
        Image.fromarray(c, "RGBA").save(os.path.join(d, "cuadros", f"{i:04d}.png"), optimize=True)
    json.dump({"celda": an.celda, "ancho": an.ancho, "alto": an.alto,
               "cuadros": len(an.cuadros), "ciclo_ms": round(an.ciclo * 1000),
               "representativo": rep, "secuencia": [list(x) for x in an.secuencia],
               "fuente": f"clawd-animaciones de ClaudeTec, pedido «{os.path.basename(os.path.dirname(os.path.abspath(a.origen))) if a.origen.rstrip('/').endswith('fotogramas') else os.path.basename(a.origen)}»"},
              open(os.path.join(d, "animacion.json"), "w", encoding="utf-8"), ensure_ascii=False)
print(f"{a.nombre}: {len(an.cuadros)} cuadros de {an.ancho}x{an.alto} celdas (celda {an.celda} px), "
      f"ciclo {an.ciclo:.2f} s, representativo {rep}")
