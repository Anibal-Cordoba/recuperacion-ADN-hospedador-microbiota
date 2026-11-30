#!/usr/bin/env python3
"""Paso 2b (prompt.md): cruza la lista de rs de un nivel del panel contra la
cache de Ensembl (panel_ensembl_cache.py) y escribe la tabla intermedia de
coordenadas GRCh38, mas un archivo de descartes con el motivo.

- Solo SNVs (var_class == SNP de Ensembl, alelos de 1 base cada uno): el resto
  (indels, no resueltos, mapeo multiple/ambiguo) va a descartes, no al BED.
- Para el nivel "gwas" se conservan trait/efecto de panel_extraer_rs.py en la
  tabla de coordenadas, para poder decir con que esta asociado un SNP.
- Para el nivel "nutrigen" (panel principal nuevo, 2026-10-13) se agrega ADEMAS
  un filtro de frecuencia alelica (MAF): se descartan los rs sin MAF calculado
  por Ensembl (~1/3 del total, visto real sobre el panel gwas) y los que
  tienen MAF <= UMBRAL_MAF_MINIMO (variantes raras, estandar de poblaciones
  = 0.05, no el 0.001 que se habia barajado antes -- ver conversacion:
  medido sobre gwas, con 0.001 casi no se descartaba nada, con 0.05 se
  descarta el ~7% de los que SI tienen MAF). Este filtro NO se aplica a
  gwas/int/full -- esos quedan exactamente como estaban.

Uso: python panel_coordenadas.py <gwas|int|full|nutrigen>
"""
import json
import sys

UMBRAL_MAF_MINIMO = 0.05

nivel = sys.argv[1]
assert nivel in ("gwas", "int", "full", "nutrigen")

cache = json.load(open("ref/panel/ensembl_cache.json"))
rs_tabla = [ln.rstrip("\n").split("\t") for ln in open(f"ref/panel/{nivel}_rs.tsv")]
cabecera, filas = rs_tabla[0], rs_tabla[1:]
idx_rs = cabecera.index("rs")

coords, descartes, no_snv = [], [], []
for fila in filas:
    rs = fila[idx_rs]
    info = cache.get(rs)
    if info is None:
        descartes.append((rs, "no_esta_en_la_cache"))
        continue
    if "error" in info:
        descartes.append((rs, info["error"]))
        continue
    if not info["es_snv"]:
        no_snv.append((rs, info["var_class"], info["alelos"]))
        descartes.append((rs, f"no_es_snv ({info['var_class']}, {info['alelos']})"))
        continue
    if nivel == "nutrigen":
        maf = info.get("maf")
        if maf is None:
            descartes.append((rs, "sin_frecuencia_alelica"))
            continue
        if maf <= UMBRAL_MAF_MINIMO:
            descartes.append((rs, f"maf_muy_bajo ({maf:.5f} <= {UMBRAL_MAF_MINIMO})"))
            continue
    coords.append(fila + [info["cromosoma"], str(info["posicion"]), info["alelos"]])

cab_out = cabecera + ["cromosoma", "posicion", "alelos"]
with open(f"ref/panel/{nivel}_coords.tsv", "w") as f:
    f.write("\t".join(cab_out) + "\n")
    for c in coords:
        f.write("\t".join(c) + "\n")

with open(f"ref/panel/{nivel}_descartes.tsv", "w") as f:
    f.write("rs\tmotivo\n")
    for rs, motivo in descartes:
        f.write(f"{rs}\t{motivo}\n")

print(f"{nivel}: {len(filas)} rs de entrada -> {len(coords)} con coordenadas SNV, {len(descartes)} descartados")
from collections import Counter
print("  motivos de descarte:", dict(Counter(m.split(" ")[0].split("(")[0].strip() for _, m in descartes)))
