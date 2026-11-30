#!/usr/bin/env python3
"""Funciones compartidas para leer `samtools idxstats`/`mosdepth` y clasificar
lecturas del hospedador por categoria de contig (chrM / nuclear / otros) y por
umbral de MAPQ. Las usa resumen_muestra.py.

Categorias de contig (2026-10-09, reorganizacion de fraccion_hospedador.tsv):
  - chrM: el contig mitocondrial (nombrado chrM/MT/chrMT segun el indice).
  - nuclear: SOLO chr1-22, chrX, chrY (o sin el prefijo "chr", misma
    convencion que AUTOSOMAS en sexo_genetico.py).
  - otros: todo lo demas -- contigs no ubicados, _random, _alt, decoys,
    chrEBV. Verificado real sobre las 90: son entre 1,0% y 7,4% de las
    lecturas del hospedador (mediana 1,5%), lejos del "<0,01%" que decia un
    comentario viejo de este archivo -- esa cifra vieja estaba mal.
"""
import subprocess

CONTIGS_CHRM = {"chrM", "MT", "chrMT"}
CONTIGS_NUCLEARES = {f"chr{i}" for i in range(1, 23)} | {str(i) for i in range(1, 23)} \
    | {"chrX", "chrY", "X", "Y"}


def contar_categorias_por_umbral(bam, umbral):
    """Filtra el BAM por MAPQ >= umbral y clasifica las lecturas mapeadas en
    tres categorias exhaustivas y excluyentes: chrM, nuclear, otros. Por
    construccion, chrM + nuclear + otros == host (la llamada no necesita
    verificar esto aparte, es una identidad del propio conteo).

    Devuelve (host_total, chrM, nuclear, otros) -- todo en lecturas (conteo),
    no en profundidad.
    """
    p = subprocess.run(
        f"samtools view -b -q {umbral} {bam} | samtools idxstats -",
        shell=True, capture_output=True, text=True, check=True,
    )
    host = chrM = nuclear = otros = 0
    for ln in p.stdout.splitlines():
        c = ln.split("\t")
        if len(c) < 4:
            continue
        nombre, n = c[0], int(c[2])
        if nombre == "*":
            continue  # linea de no-mapeadas de idxstats, no es un contig
        host += n
        if nombre in CONTIGS_CHRM:
            chrM += n
        elif nombre in CONTIGS_NUCLEARES:
            nuclear += n
        else:
            otros += n
    return host, chrM, nuclear, otros


def leer_tasa_duplicados(ruta_stats):
    """Parsea el archivo de estadisticas de `samtools markdup -s -f` --
    lineas "CLAVE: valor". Devuelve la tasa de duplicados (proporcion 0-1)
    sobre el BAM del hospedador (DUPLICATE TOTAL / READ)."""
    d = {}
    for ln in open(ruta_stats):
        if ":" not in ln or ln.startswith("COMMAND"):
            continue
        clave, valor = ln.strip().split(":", 1)
        d[clave.strip()] = valor.strip()
    total = int(d.get("READ", 0))
    dup = int(d.get("DUPLICATE TOTAL", 0))
    return dup / total if total else 0


def _sumar_bases_largos(ruta_summary, contigs_deseados):
    L = B = 0
    for ln in open(ruta_summary):
        c = ln.rstrip("\n").split("\t")
        if c[0] not in contigs_deseados:
            continue
        L += int(c[1])
        B += int(c[2])
    return B / L if L else 0


def leer_cobertura_nuclear_mosdepth(ruta_summary):
    """Profundidad media del genoma NUCLEAR (chr1-22, chrX, chrY -- NO
    chrM, NI los contigs 'otros') desde el resumen de mosdepth (sin BED).
    Antes esta funcion sumaba "todo lo que no es chrM", lo que mezclaba los
    contigs no principales adentro del nuclear -- se corrige aca para usar
    el mismo criterio de 3 categorias que contar_categorias_por_umbral."""
    return _sumar_bases_largos(ruta_summary, CONTIGS_NUCLEARES)


def leer_cobertura_chrM_mosdepth(ruta_summary):
    """Profundidad media de chrM, de la MISMA corrida de mosdepth que
    leer_cobertura_nuclear_mosdepth (el summary.txt ya trae una fila por
    contig, incluido chrM -- no hace falta una corrida de mosdepth aparte)."""
    return _sumar_bases_largos(ruta_summary, CONTIGS_CHRM)
