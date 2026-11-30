#!/usr/bin/env python3
"""Parseo compartido de las salidas de `mosdepth --by <bed> -T 1,2,4` para el
modulo de cobertura del panel de SNPs (paso 4, prompt.md). Las usan
panel_resumen_gwas.py (tabla larga + 3 resumenes) y panel_resumen_global.py
(solo el resumen global, para los niveles int/full)."""
import gzip

UMBRALES = (1, 2, 4)


def leer_regions(ruta_regions_gz):
    """{rs: profundidad_media} desde prefix.regions.bed.gz (chrom start end name mean)."""
    out = {}
    with gzip.open(ruta_regions_gz, "rt") as f:
        for ln in f:
            c = ln.rstrip("\n").split("\t")
            out[c[3]] = float(c[4])
    return out


def leer_thresholds(ruta_thresholds_gz):
    """{rs: {umbral: bool}} desde prefix.thresholds.bed.gz. Formato verificado real:
    "#chrom start end region 1X 2X 4X", columnas 4/5/6 para los umbrales de UMBRALES
    en ese mismo orden. Region de 1 base: el conteo es 0 o 1, directo si cumple."""
    out = {}
    with gzip.open(ruta_thresholds_gz, "rt") as f:
        cabecera = f.readline().rstrip("\n").split("\t")
        assert cabecera[4:7] == [f"{u}X" for u in UMBRALES], f"orden de columnas inesperado: {cabecera}"
        for ln in f:
            c = ln.rstrip("\n").split("\t")
            out[c[3]] = {u: int(c[4 + i]) >= 1 for i, u in enumerate(UMBRALES)}
    return out
