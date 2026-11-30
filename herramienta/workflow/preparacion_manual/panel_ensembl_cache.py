#!/usr/bin/env python3
"""Paso 2 (prompt.md): resuelve rs -> coordenadas GRCh38 via la API REST de
Ensembl (POST /variation/homo_sapiens, lotes de hasta 200 ids).

Se corre sobre la UNION de ref/panel/{gwas,int,full}_rs.tsv. Desde que int/full
dejaron de ser el universo completo y pasaron a ser una muestra aleatoria de
2000 (ver panel_extraer_rs.py), full ya NO es superset de gwas/int -- antes
alcanzaba con resolver full solo, ahora hace falta la union de los tres
(~4.944 rs como mucho, muchisimo menos que resolver 160k/63k enteros).

Pensado para correr desde el nodo de login del cluster (o cualquier maquina
con salida a internet), NUNCA desde un nodo de computo via sbatch -- los
nodos de computo de este cluster pueden no tener salida a internet (mismo
motivo que descargar_n90_cluster.sh). La regla de Snakemake que consume la
cache (panel_coordenadas) FALLA con un mensaje claro si no la encuentra, en
vez de intentar generarla.

Resumible: si se corta a mitad de camino, correr de nuevo retoma desde el
primer lote con ids que no esten todavia en la cache -- no vuelve a consultar
lo que ya tiene.

Uso: python panel_ensembl_cache.py                  # panel nutrigen (el que usa el flujo)
     python panel_ensembl_cache.py <archivo_rs.tsv>  # otro panel (ad-hoc)
"""
import json
import sys
import time

import requests

CACHE = "ref/panel/ensembl_cache.json"
URL = "https://rest.ensembl.org/variation/homo_sapiens?"
LOTE = 50           
# el limite real del endpoint es 200 ids (verificado: 1000 tira HTTP 400
# "limit of 200 is in place", correccion al prompt original), pero desde
# esta conexion un lote de 200 tarda ~90s y hace timeout -- 50 tarda ~26s,
# confirmado real. Desde una red mas rapida (ej. nodo de login del cluster)
# puede subirse hasta 200 sin problema.
PAUSA_SEG = 0.5

if len(sys.argv) > 1:
    archivos = [sys.argv[1]]
#else:
#    archivos = ["ref/panel/gwas_rs.tsv", "ref/panel/int_rs.tsv", "ref/panel/full_rs.tsv"]
else:
    archivos = ["ref/panel/nutrigen_rs.tsv"]

vistos, ids = set(), []
for archivo in archivos:
    for ln in open(archivo).readlines()[1:]:  # salteo encabezado
        rs = ln.split("\t")[0].strip()
        if rs and rs not in vistos:
            vistos.add(rs)
            ids.append(rs)
print(f"archivos: {archivos}")
print(f"total de rs a resolver (union, sin repetidos): {len(ids)}")

try:
    cache = json.load(open(CACHE))
except FileNotFoundError:
    cache = {}
print(f"ya en cache: {len(cache)}")

faltan = [i for i in ids if i not in cache]
lotes = [faltan[i:i + LOTE] for i in range(0, len(faltan), LOTE)]
print(f"faltan: {len(faltan)} rs, en {len(lotes)} lotes")

def pedir_lote(lote, intentos_max=5):
    """POST de un lote. Devuelve el JSON, o None si agoto los intentos (el
    caller decide que hacer -- partir el lote y reintentar de a uno, no
    perder la corrida entera por un lote problematico)."""
    intentos = 0
    while True:
        intentos += 1
        try:
            r = requests.post(URL, headers={"Content-Type": "application/json", "Accept": "application/json"},
                               json={"ids": lote}, timeout=90)
        except requests.exceptions.RequestException as e:
            if intentos > intentos_max:
                return None
            espera = min(5 * intentos, 60)
            print(f"    {type(e).__name__} (intento {intentos}/{intentos_max}), esperando {espera}s", file=sys.stderr)
            time.sleep(espera)
            continue
        if r.status_code == 429:
            espera = float(r.headers.get("Retry-After", 5))
            print(f"    429 (limite de tasa), esperando {espera}s", file=sys.stderr)
            time.sleep(espera)
            continue
        if r.status_code >= 500:
            # error del lado de Ensembl (visto real, ~10% de los lotes en
            # pruebas) -- no es RequestException (la request SI llego), asi
            # que necesita su propio retry aca.
            if intentos > intentos_max:
                return None
            espera = min(5 * intentos, 60)
            print(f"    {r.status_code} de Ensembl (intento {intentos}/{intentos_max}), esperando {espera}s", file=sys.stderr)
            time.sleep(espera)
            continue
        r.raise_for_status()
        return r.json()


for n, lote in enumerate(lotes, 1):
    datos = pedir_lote(lote)
    if datos is None:
        # el lote entero fallo tras los reintentos -- se parte de a uno para
        # no perder el resto del lote por un solo rs problematico.
        print(f"  lote {n}/{len(lotes)}: fallo tras reintentos, partiendo de a uno", file=sys.stderr)
        datos = {}
        for rs_id in lote:
            d_uno = pedir_lote([rs_id], intentos_max=2)
            if d_uno:
                datos.update(d_uno)
    for rs_id in lote:
        if rs_id not in datos:
            cache[rs_id] = {"error": "no_resuelto"}
            continue
        v = datos[rs_id]
        maps = [m for m in v.get("mappings", []) if m.get("assembly_name") == "GRCh38"]
        if not maps:
            cache[rs_id] = {"error": "sin_mapeo_GRCh38"}
            continue
        if len(maps) > 1:
            cache[rs_id] = {"error": f"mapeo_multiple_GRCh38 ({len(maps)})"}
            continue
        m = maps[0]
        alelos = m["allele_string"].split("/")
        es_snv = v.get("var_class") == "SNP" and all(len(a) == 1 for a in alelos)
        maf = v.get("MAF")
        cache[rs_id] = {
            "cromosoma": m["seq_region_name"],
            "posicion": m["start"],
            "fin": m["end"],
            "alelos": m["allele_string"],
            "var_class": v.get("var_class"),
            "es_snv": es_snv,
            # MAF global de Ensembl, viene en la misma respuesta de /variation
            # sin pedir nada extra (confirmado 2026-10-13) -- None si Ensembl
            # no la calculo para este rs (pasa para ~1/3 de los rs, visto real
            # sobre el panel gwas).
            "maf": maf if isinstance(maf, (int, float)) else None,
        }
    if n % 10 == 0 or n == len(lotes):
        json.dump(cache, open(CACHE, "w"))
        print(f"  lote {n}/{len(lotes)} -- guardado ({len(cache)} en cache)")
    time.sleep(PAUSA_SEG)

json.dump(cache, open(CACHE, "w"))
print(f"LISTO: {CACHE} con {len(cache)} rs")
