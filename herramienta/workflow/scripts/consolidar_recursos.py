#!/usr/bin/env python3
"""Consolida las mediciones de recursos de todas las reglas y muestras.

Lee bench/{regla}/{muestra}.tsv, generado por benchmark: de snakemake: SUMA de
RSS de todo el arbol de procesos, muestreada cada 0,5 s los primeros ~15 s y
cada 30 s despues.

Salidas:
  {carpeta_reporte}/recursos.tsv     una fila por (regla, muestra)
  {carpeta_reporte}/recursos_resumen.tsv  una fila por regla

Uso: python consolidar_recursos.py [carpeta_bench] [carpeta_reporte]
Sin argumentos usa bench/ y res/reporte/ (la corrida "piloto_local" por defecto,
ver CORRIDA en el Snakefile) -- el Snakefile pasa las carpetas de la corrida activa.
"""
import sys
from pathlib import Path

import pandas as pd

BENCH = Path(sys.argv[1] if len(sys.argv) > 1 else "bench")
CARPETA_REPORTE = Path(sys.argv[2] if len(sys.argv) > 2 else "res/reporte")
SALIDA_DET = CARPETA_REPORTE / "recursos.tsv"
SALIDA_RES = CARPETA_REPORTE / "recursos_resumen.tsv"

filas = []
for tsv in sorted(BENCH.glob("*/*.tsv")):
    regla, muestra = tsv.parent.name, tsv.stem
    b = pd.read_csv(tsv, sep="\t").iloc[0].to_dict()
    fila = {
        "regla": regla,
        "muestra": muestra,
        "wall_s": b["s"],
        "wall_hms": b["h:m:s"],
        "rss_arbol_max_mb": b["max_rss"],     # suma del arbol, muestreada
        "uss_max_mb": b.get("max_uss"),
        "cpu_time_s": b.get("cpu_time"),
        "io_in_mb": b.get("io_in"),
        "io_out_mb": b.get("io_out"),
        "carga_media": b.get("mean_load"),
    }
    # eficiencia de paralelizacion: cuanto CPU se uso por segundo de reloj
    if fila.get("cpu_time_s") and fila["wall_s"]:
        fila["hilos_efectivos"] = round(fila["cpu_time_s"] / fila["wall_s"], 2)
    filas.append(fila)

if not filas:
    sys.exit("no se encontro ningun bench/*/*.tsv — ¿corriste el pipeline?")

det = pd.DataFrame(filas).sort_values(["regla", "muestra"])
SALIDA_DET.parent.mkdir(parents=True, exist_ok=True)
det.to_csv(SALIDA_DET, sep="\t", index=False, float_format="%.2f")

# --- resumen por regla ---
n_corrida = det.muestra.nunique()
g = det.groupby("regla")
res = pd.DataFrame({
    "n_trabajos": g.size(),
    "wall_mediana_min": g.wall_s.median() / 60,
    "wall_max_min": g.wall_s.max() / 60,
    "wall_total_h": g.wall_s.sum() / 3600,
    "rss_arbol_max_gb": g.rss_arbol_max_mb.max() / 1024,
    "hilos_efectivos_medio": g.hilos_efectivos.mean() if "hilos_efectivos" in det else pd.NA,
})
res = res.sort_values("wall_total_h", ascending=False).round(3)
res.to_csv(SALIDA_RES, sep="\t")

tot = det.wall_s.sum() / 3600
print(f"corrida: {n_corrida} muestras, {len(det)} trabajos, {tot:.2f} h de reloj sumadas")
print(f"pico de RAM observado: {det.rss_arbol_max_mb.max()/1024:.2f} GB (suma del arbol)")
print(res.to_string())
