#!/usr/bin/env python3
"""Calcula el resumen de UNA muestra y lo escribe como una fila de TSV, sin
encabezado -- ver COLUMNAS_RESUMEN en el Snakefile para el orden exacto, y
res/{corrida}/reporte/fraccion_hospedador_columnas.md (generado por
reporte_fraccion, al lado del TSV) para la convencion de nombres.

Reorganizado 2026-10-09: el TSV guarda SOLO valores primitivos (conteos de
lecturas y profundidades medidas por mosdepth) -- ninguna fraccion,
porcentaje ni razon; esos calculos se hacen en R (ver analisis/). A dos
umbrales de MAPQ fijos (20 y 30, UMBRALES_COBERTURA), no un barrido de 5 --
el barrido ya cumplio su proposito (justificar 30), ver rule barrido_mapq
(comentada en el Snakefile, no eliminada).

Cada lectura del hospedador se clasifica en exactamente una de tres
categorias exhaustivas (cobertura_utils.contar_categorias_por_umbral):
chrM, nuclear (chr1-22/chrX/chrY) u otros (contigs no ubicados, _random,
decoys -- verificado real: son 1,0%-7,4% de las lecturas del
hospedador, mediana 1,5%; un comentario viejo de este archivo decia
"<0,01%", estaba mal).

cobertura_nuclear_q*/cobertura_chrM_q* salen de mosdepth (bases alineadas,
no lecturas x largo), siempre con duplicados excluidos (-F 1796) -- no hay
version "con duplicados" en el TSV: se verifico real (10 muestras de
corrida_completa) que la caida de profundidad en chrM por duplicados es del
mismo orden que la tasa de duplicados medida (7,8%-23,1% de caida vs
7,1%-20,6% de duplicados), asi que no hacia falta conservar esa segunda
pasada en el pipeline.

Uso: python resumen_muestra.py <bam> <fastp.json> <dup_stats.txt> <mosdepth_q20.txt> <mosdepth_q30.txt> <muestra> <salida.tsv>
"""
import json
import sys

from cobertura_utils import (contar_categorias_por_umbral, leer_cobertura_chrM_mosdepth,
                             leer_cobertura_nuclear_mosdepth, leer_tasa_duplicados)

UMBRALES_COBERTURA = [20, 30]

bam, fj, fd, fc_q20, fc_q30, m, salida = sys.argv[1:8]
cobertura_por_umbral = {20: fc_q20, 30: fc_q30}

datos_fastp = json.load(open(fj))

fila = [m, datos_fastp["summary"]["after_filtering"]["total_reads"]]

# ---- lecturas: host_qN, luego las 3 categorias en el mismo orden que
# COLUMNAS_RESUMEN (todas por umbral primero, no todas por categoria) ----
por_umbral = {u: contar_categorias_por_umbral(bam, u) for u in UMBRALES_COBERTURA}
for u in UMBRALES_COBERTURA:
    host, chrM, nuclear, otros = por_umbral[u]
    # identidad por construccion (un solo pase de idxstats clasificado en 3
    # categorias excluyentes) -- si esto fallara seria un bug de clasificacion,
    # no un caso real a tolerar.
    assert chrM + nuclear + otros == host, (
        f"{m} q{u}: chrM({chrM}) + nuclear({nuclear}) + otros({otros}) != host({host})"
    )
fila += [por_umbral[u][0] for u in UMBRALES_COBERTURA]  # host_q20, host_q30
fila += [por_umbral[u][1] for u in UMBRALES_COBERTURA]  # lecturas_chrM_q20, _q30
fila += [por_umbral[u][2] for u in UMBRALES_COBERTURA]  # lecturas_nuclear_q20, _q30
fila += [por_umbral[u][3] for u in UMBRALES_COBERTURA]  # lecturas_otros_q20, _q30

# ---- cobertura (mosdepth, sin duplicados, bases alineadas) ----
fila += [leer_cobertura_nuclear_mosdepth(cobertura_por_umbral[u]) for u in UMBRALES_COBERTURA]
fila += [leer_cobertura_chrM_mosdepth(cobertura_por_umbral[u]) for u in UMBRALES_COBERTURA]

# ---- duplicados (proporcion 0-1, no porcentaje -- nombre corregido
# 2026-10-09: se llamaban "pct_" pero guardaban 0-1, no 0-100) ----
fila += [
    leer_tasa_duplicados(fd),                      # frac_duplicados_host
    datos_fastp["duplication"]["rate"],            # frac_duplicados_libreria
]

with open(salida, "w") as f:
    f.write("\t".join(str(x) for x in fila) + "\n")
