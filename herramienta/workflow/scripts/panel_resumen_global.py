#!/usr/bin/env python3
"""Paso 4 (prompt.md), niveles int/full (analisis secundario, 63.581 y 160.278
rs): solo metricas globales -- NO se escribe la tabla larga por SNP (pedido
explicito, son demasiadas combinaciones muestra-SNP para que valga la pena
materializarla). Se usa para mostrar que la conclusion del panel gwas (944,
con evidencia GWAS) no depende de que tan amplio sea el panel.

Uso: python panel_resumen_global.py <nivel> <reporte_dir> <dir_cobertura> <muestra1> [...]
"""
import sys

sys.path.insert(0, "workflow/scripts")
from panel_utils import UMBRALES, leer_regions, leer_thresholds

nivel, reporte_dir, cob_dir, *muestras = sys.argv[1:]
assert nivel in ("int", "full")

rs_panel = [ln.split("\t")[3].strip() for ln in open(f"ref/panel/{nivel}.bed")]
n_rs = len(rs_panel)

total = con_cero = 0
combos_cumplen = {u: 0 for u in UMBRALES}
alguna_muestra = {u: set() for u in UMBRALES}
snps_por_muestra = {u: [] for u in UMBRALES}  # un valor por muestra, para mediana/min/max

for m in muestras:
    prof = leer_regions(f"{cob_dir}/{m}.regions.bed.gz")
    thr = leer_thresholds(f"{cob_dir}/{m}.thresholds.bed.gz")
    conteo_m = {u: 0 for u in UMBRALES}
    for rs in rs_panel:
        total += 1
        if prof.get(rs, 0.0) == 0:
            con_cero += 1
        t = thr.get(rs, {u: False for u in UMBRALES})
        for u in UMBRALES:
            if t[u]:
                combos_cumplen[u] += 1
                alguna_muestra[u].add(rs)
                conteo_m[u] += 1
    for u in UMBRALES:
        snps_por_muestra[u].append(conteo_m[u])

import statistics as st

with open(f"{reporte_dir}/panel_{nivel}_global.tsv", "w") as f:
    f.write("metrica\tvalor\n")
    f.write(f"n_rs_panel\t{n_rs}\n")
    f.write(f"n_muestras\t{len(muestras)}\n")
    f.write(f"total_combinaciones\t{total}\n")
    f.write(f"pct_combinaciones_cero\t{con_cero/total*100 if total else 0:.4f}\n")
    for u in UMBRALES:
        f.write(f"pct_combinaciones_q{u}\t{combos_cumplen[u]/total*100 if total else 0:.4f}\n")
        f.write(f"n_snps_con_alguna_muestra_q{u}\t{len(alguna_muestra[u])}\n")
        vals = snps_por_muestra[u]
        f.write(f"snps_por_muestra_q{u}_mediana\t{st.median(vals):.1f}\n")
        f.write(f"snps_por_muestra_q{u}_min\t{min(vals)}\n")
        f.write(f"snps_por_muestra_q{u}_max\t{max(vals)}\n")

print(f"{nivel}: {n_rs} rs x {len(muestras)} muestras = {total} combinaciones, "
      f"{con_cero/total*100 if total else 0:.2f}% con profundidad cero")
