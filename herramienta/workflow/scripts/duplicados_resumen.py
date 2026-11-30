#!/usr/bin/env python3
"""Paso 5 (prompt.md): consolida las tasas de duplicados de todas las
muestras en una tabla unica versionable (mediana, minimo, maximo).

Las dos metricas quedan SEPARADAS a proposito, sin combinarlas ni calcular
diferencias entre ellas: tienen metodo y denominador distintos (ver resumen_muestra.py).
  - frac_duplicados_host: samtools markdup, sobre lecturas humanas mapeadas.
  - frac_duplicados_libreria: estimacion de fastp, sobre la muestra completa
    antes de separar el hospedador.
Ambas son proporciones 0-1, no porcentajes -- se llamaban "pct_" hasta la
reorganizacion de fraccion_hospedador.tsv (2026-10-09), renombradas ahi por
ese motivo (ver fraccion_hospedador_columnas.md); los valores en si no
cambiaron, solo el nombre de columna que este script lee.

Fuente: res/{corrida}/reporte/fraccion_hospedador.tsv, que ya trae ambas
columnas por muestra (no hace falta leer los 90 archivos individuales de
nuevo, serian redundantes con lo que ya consolida reporte_fraccion).

Uso: python duplicados_resumen.py <fraccion_hospedador.tsv> <salida.tsv>
"""
import csv
import statistics as st
import sys

entrada, salida = sys.argv[1:3]
filas = list(csv.DictReader(open(entrada), delimiter="\t"))

with open(salida, "w") as f:
    f.write("metrica\tn_muestras\tmediana\tminimo\tmaximo\n")
    for col in ("frac_duplicados_host", "frac_duplicados_libreria"):
        v = [float(r[col]) for r in filas]
        f.write(f"{col}\t{len(v)}\t{st.median(v):.4f}\t{min(v):.4f}\t{max(v):.4f}\n")

print(f"LISTO: {salida} ({len(filas)} muestras)")
