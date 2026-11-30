#!/usr/bin/env python3
"""Paso 4 (prompt.md), generico por nivel: arma las 4 salidas pedidas a
partir de los mosdepth --by de todas las muestras. Mapq y duplicados ya
quedaron fijados al correr mosdepth (regla panel_mosdepth); este script solo
lee y consolida.

Generalizacion (2026-10-13) de panel_resumen_gwas.py (que queda intacta,
sigue sirviendo para el panel gwas comentado) para que el panel "nutrigen"
(panel principal nuevo, filtrado por MAF en vez de por evidencia GWAS)
tenga el mismo detalle que gwas tenia -- no el resumen liviano de
panel_resumen_global.py que usan int/full.

Uso: python panel_resumen_detallado.py <nivel> <reporte_dir> <dir_cobertura> <muestra1> [muestra2 ...]
  dir_cobertura/{muestra}.regions.bed.gz y {muestra}.thresholds.bed.gz ya existen (mosdepth).

Salidas en <reporte_dir>/panel_{nivel}_*:
  - _larga.tsv.gz      : muestra, rs, cromosoma, posicion, profundidad
  - _por_snp.tsv        : rs, n_muestras_q1, n_muestras_q2, n_muestras_q4 (de las muestras dadas)
  - _por_muestra.tsv    : muestra, n_snps_q1, n_snps_q2, n_snps_q4 (sobre el total del panel)
  - _global.tsv         : % de combinaciones muestra-SNP con profundidad cero, total combinaciones
"""
import gzip
import sys

sys.path.insert(0, "workflow/scripts")
from panel_utils import UMBRALES, leer_regions, leer_thresholds

nivel, reporte_dir, cob_dir, *muestras = sys.argv[1:]

bed = [ln.split("\t")[3].strip() for ln in open(f"ref/panel/{nivel}.bed")]
rs_panel = bed
n_rs = len(rs_panel)

con_cero = 0
total = 0
por_snp = {rs: {u: 0 for u in UMBRALES} for rs in rs_panel}
por_muestra = []

with gzip.open(f"{reporte_dir}/panel_{nivel}_larga.tsv.gz", "wt") as larga:
    larga.write("muestra\trs\tprofundidad\n")
    for m in muestras:
        prof = leer_regions(f"{cob_dir}/{m}.regions.bed.gz")
        thr = leer_thresholds(f"{cob_dir}/{m}.thresholds.bed.gz")
        fila_m = {"muestra": m}
        for u in UMBRALES:
            fila_m[u] = 0
        for rs in rs_panel:
            p = prof.get(rs, 0.0)
            larga.write(f"{m}\t{rs}\t{p}\n")
            total += 1
            if p == 0:
                con_cero += 1
            t = thr.get(rs, {u: False for u in UMBRALES})
            for u in UMBRALES:
                if t[u]:
                    por_snp[rs][u] += 1
                    fila_m[u] += 1
        por_muestra.append(fila_m)

with open(f"{reporte_dir}/panel_{nivel}_por_snp.tsv", "w") as f:
    f.write("rs\t" + "\t".join(f"n_muestras_q{u}" for u in UMBRALES) + "\n")
    for rs in rs_panel:
        f.write(rs + "\t" + "\t".join(str(por_snp[rs][u]) for u in UMBRALES) + "\n")

with open(f"{reporte_dir}/panel_{nivel}_por_muestra.tsv", "w") as f:
    f.write("muestra\t" + "\t".join(f"n_snps_q{u}" for u in UMBRALES) + "\n")
    for fila_m in por_muestra:
        f.write(fila_m["muestra"] + "\t" + "\t".join(str(fila_m[u]) for u in UMBRALES) + "\n")

with open(f"{reporte_dir}/panel_{nivel}_global.tsv", "w") as f:
    f.write("n_rs_panel\tn_muestras\ttotal_combinaciones\tpct_combinaciones_cero\n")
    f.write(f"{n_rs}\t{len(muestras)}\t{total}\t{con_cero/total*100 if total else 0:.4f}\n")

print(f"{nivel}: {n_rs} rs x {len(muestras)} muestras = {total} combinaciones, "
      f"{con_cero} con profundidad cero ({con_cero/total*100 if total else 0:.2f}%)")
