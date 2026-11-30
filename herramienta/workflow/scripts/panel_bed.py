#!/usr/bin/env python3
"""Paso 3 (prompt.md): arma el BED de un nivel del panel a partir de su tabla
de coordenadas (panel_coordenadas.py). Una entrada por SNP, una sola base.

BED es base-cero y medio-abierto: un SNP en la posicion P (1-based, como lo
da Ensembl) va como (P-1, P) -- la base P queda cubierta, ninguna otra.

Nomenclatura de cromosomas: Ensembl devuelve nombres sin prefijo ("1", "X",
"MT"); el BAM de este proyecto (indice GRCh38_noalt_as) usa "chr1", "chrX",
"chrM". Se verifica contra el idxstats real de una muestra, no se asume.

Uso: python panel_bed.py <gwas|int|full|nutrigen> <idxstats_de_referencia.txt>
"""
import sys

nivel, ruta_idx = sys.argv[1], sys.argv[2]
assert nivel in ("gwas", "int", "full", "nutrigen")

contigs_bam = {ln.split("\t")[0] for ln in open(ruta_idx) if ln.split("\t")[0] != "*"}


def a_nombre_bam(cromosoma):
    if cromosoma == "MT":
        return "chrM"
    return "chr" + cromosoma


filas = [ln.rstrip("\n").split("\t") for ln in open(f"ref/panel/{nivel}_coords.tsv")]
cabecera, datos = filas[0], filas[1:]
idx_rs = cabecera.index("rs")
idx_chr = cabecera.index("cromosoma")
idx_pos = cabecera.index("posicion")

bed = []
sin_match = set()
for fila in datos:
    rs, cromosoma, pos = fila[idx_rs], fila[idx_chr], int(fila[idx_pos])
    contig = a_nombre_bam(cromosoma)
    if contig not in contigs_bam:
        sin_match.add(contig)
        continue
    bed.append((contig, pos - 1, pos, rs))

# ---- verificacion automatica: >=90% de los contigs del BED tienen que matchear el BAM ----
contigs_bed = {b[0] for b in bed} | sin_match
if contigs_bed:
    frac = len(contigs_bed & contigs_bam) / len(contigs_bed)
else:
    frac = 0
if frac < 0.90:
    sys.exit(
        f"ERROR: solo {frac:.1%} de los contigs del BED ({nivel}) matchean el BAM "
        f"({ruta_idx}). Contigs sin match: {sorted(sin_match)[:10]}... "
        "Revisar la convencion de nombres antes de seguir."
    )

bed.sort(key=lambda b: (b[0], b[1]))
with open(f"ref/panel/{nivel}.bed", "w") as f:
    for c, s, e, rs in bed:
        f.write(f"{c}\t{s}\t{e}\t{rs}\n")

print(f"{nivel}: {len(datos)} coordenadas -> {len(bed)} en el BED "
      f"({frac:.1%} de contigs con match; {len(sin_match)} contigs sin match descartados)")
