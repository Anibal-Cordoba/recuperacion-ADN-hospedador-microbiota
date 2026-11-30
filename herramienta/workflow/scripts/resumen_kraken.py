#!/usr/bin/env python3
"""Resumen de UNA muestra del control de falsos positivos de kraken2 (C4):
que fraccion de las lecturas declaradas humanas kraken2 reclasifica como
bacteriana/arqueal/viral.

Suma los dos reportes de kraken2_control (pareadas + singletons, corridas por
separado porque kraken2 no admite mezclar ambos formatos) -- sin esto se
ignoraria lo que kraken2 encontro en las singletons.

Formato del reporte de kraken2 (columnas sin encabezado): % del total,
lecturas acumuladas en ese clado, lecturas asignadas directo ahi, codigo de
rango (U=no clasificada, R=raiz, D=dominio, ...), taxon NCBI, nombre
(indentado por profundidad).

Uso: python resumen_kraken.py <report.txt> <singletons_report.txt> <muestra> <salida.tsv>
"""
import sys

f_rep, f_rep_s, m, salida = sys.argv[1:5]


def leer_reporte(ruta):
    """Devuelve (total_lecturas, lecturas_bacteria_arquea_virus) de un reporte
    de kraken2. total_lecturas = unclassified + root (todo lo que se le dio a
    kraken2). Bacteria/Archaea/Viruses se identifican por nombre en la columna
    de taxon -- son dominios (o, para Viruses, la raiz de esa rama) fijos en
    la taxonomia de NCBI, no dependen de la base de datos usada."""
    total = no_humano = 0
    for ln in open(ruta):
        c = ln.rstrip("\n").split("\t")
        if len(c) < 6:
            continue
        lecturas_clado, nombre = int(c[1]), c[5].strip()
        rango = c[3]
        if rango == "U" or nombre == "root":
            total += lecturas_clado
        if nombre in ("Bacteria", "Archaea", "Viruses"):
            no_humano += lecturas_clado
    return total, no_humano


tot_p, nohum_p = leer_reporte(f_rep)
tot_s, nohum_s = leer_reporte(f_rep_s)

total = tot_p + tot_s
no_humano = nohum_p + nohum_s
pct_no_humano = no_humano / total if total else 0

fila = [m, total, no_humano, pct_no_humano]
with open(salida, "w") as f:
    f.write("\t".join(str(x) for x in fila) + "\n")
