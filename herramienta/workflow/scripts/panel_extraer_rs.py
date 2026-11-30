#!/usr/bin/env python3
"""Paso 1 (prompt.md): extrae la lista de rs de cada nivel del dataset de
De Filippis et al. 2025 (ref/nutrigenetica/nutrigenetic_dataset/*.parquet).

Niveles activos (gwas es subconjunto de int, confirmado por inspeccion
previa: grpm_nutrigen_int_gwas.GRPM_RSID subset de grpm_nutrigen_int.rsid):
  - gwas: grpm_nutrigen_int_gwas.parquet, columna GRPM_RSID (944 rs) -- panel
    VIEJO, con evidencia GWAS, reemplazado por "nutrigen" como panel
    principal (2026-10-13). Se sigue generando (es barato) porque la regla
    panel_resumen_gwas queda comentada en el Snakefile por si hace falta
    comparar.
  - nutrigen: grpm_nutrigen_int.parquet, columna rsid (63.581 rs), ENTERO --
    panel PRINCIPAL (2026-10-13), reemplaza a "gwas". El universo "int" ya
    viene sin evidencia de enfermedad (sin columnas GWAS_DISEASE/TRAIT ni
    GWAS_OR-BETA); el filtro de este panel es frecuencia alelica (MAF > 0.05,
    ver panel_coordenadas.py), no evidencia GWAS -- motivo del cambio.

COMENTADOS (2026-10-17, decision tomada): "int" (muestra aleatoria de 2000
del mismo universo que nutrigen, grpm_nutrigen_int.parquet) y "full" (muestra
de 2000 de grpm_nutrigen.parquet, 160.278 rs) eran analisis secundarios --
"mostrar que la conclusion no depende de que tan amplio sea el panel" -- pero
la cobertura nuclear global ya medida con mosdepth (ver Snakefile, rule
cobertura_mosdepth) responde la misma pregunta sin medir nada nuevo, asi que
se dejaron de generar. El codigo queda comentado mas abajo, no borrado, por
si se retoman -- igual que la regla panel_resumen_global y los
wildcard_constraints de nivel en el Snakefile. Los archivos que ya estan en
disco (ref/panel/int_rs.tsv, full_rs.tsv, *_muestreo.txt, *.bed, etc.)
tambien quedan, por la misma razon.

Uso: python panel_extraer_rs.py
"""
import pandas as pd

BASE = "ref/nutrigenetica/nutrigenetic_dataset/"
OUT = "ref/panel/"
MUESTREO_N = 2000
MUESTREO_SEMILLA = 42

# ---- gwas: un rs puede repetirse por mas de un estudio/trait -- nos quedamos
# con la primera fila por rs (orden del archivo), documentado: no es "la mejor"
# asociacion, es la primera que aparece. Si hiciera falta elegir por fuerza de
# evidencia, se ordenaria por SEMANTIC_SIMILARITY o GWAS_OR-BETA antes de dedup.
gwas = pd.read_parquet(BASE + "grpm_nutrigen_int_gwas.parquet")
gwas_u = gwas.drop_duplicates(subset="GRPM_RSID", keep="first")[[
    "GRPM_RSID", "GRPM_GENE", "GWAS_DISEASE/TRAIT", "GWAS_MAPPED_TRAIT",
    "GWAS_STRONGEST_SNP-RISK_ALLELE", "GWAS_OR-BETA", "GWAS_STUDY", "GWAS_STUDY_ID",
]].rename(columns={
    "GRPM_RSID": "rs", "GRPM_GENE": "gen", "GWAS_DISEASE/TRAIT": "trait",
    "GWAS_MAPPED_TRAIT": "trait_mapeado", "GWAS_STRONGEST_SNP-RISK_ALLELE": "snp_alelo_riesgo",
    "GWAS_OR-BETA": "or_beta", "GWAS_STUDY": "estudio", "GWAS_STUDY_ID": "estudio_id",
})
gwas_u.to_csv(OUT + "gwas_rs.tsv", sep="\t", index=False)


# ---- COMENTADA (2026-10-17): armaba la muestra aleatoria de 2000 rs para
# los niveles secundarios "int"/"full" -- sin uso ahora que ambos estan
# comentados mas abajo, se deja por si se retoman.
# def muestrear_y_guardar(nombre, df_u):
#     universo = len(df_u)
#     n = min(MUESTREO_N, universo)
#     muestra = df_u.sample(n=n, random_state=MUESTREO_SEMILLA).sort_values("rs")
#     muestra.to_csv(OUT + f"{nombre}_rs.tsv", sep="\t", index=False)
#     with open(OUT + f"{nombre}_muestreo.txt", "w") as f:
#         f.write(f"universo\t{universo}\n")
#         f.write(f"muestra\t{n}\n")
#         f.write(f"semilla\t{MUESTREO_SEMILLA}\n")
#         f.write("metodo\tpandas.DataFrame.sample(random_state=semilla), sin reemplazo\n")
#     return muestra


inter = pd.read_parquet(BASE + "grpm_nutrigen_int.parquet")
inter_u = inter.drop_duplicates(subset="rsid", keep="first")[["rsid", "gene"]].rename(
    columns={"rsid": "rs", "gene": "gen"})

# ---- "int" COMENTADO (2026-10-17, ver nota arriba). inter_u (la lectura de
# arriba) se mantiene SIN comentar porque "nutrigen" la reutiliza entera.
# inter_muestra = muestrear_y_guardar("int", inter_u)

# ---- nutrigen: panel NUEVO (2026-10-13), reemplaza a gwas como panel
# principal -- mismo universo que "int" (grpm_nutrigen_int.parquet,
# 63.581 rs), pero ENTERO, sin muestrear: el filtro real para este panel es
# frecuencia alelica (MAF, ver panel_coordenadas.py), no evidencia GWAS de
# enfermedad -- motivo del cambio: el panel gwas trae SNPs con evidencia de
# asociacion a enfermedad (columnas GWAS_DISEASE/TRAIT, GWAS_OR-BETA), que
# es justo lo que no se quiere para un panel nutrigenomico general. ----
inter_u.to_csv(OUT + "nutrigen_rs.tsv", sep="\t", index=False)
print(f"nutrigen: {len(inter_u)} rs (universo completo de int, sin muestrear) -> {OUT}nutrigen_rs.tsv")

# ---- "full" COMENTADO (2026-10-17, ver nota arriba).
# full = pd.read_parquet(BASE + "grpm_nutrigen.parquet")
# full_u = full.drop_duplicates(subset="rsid", keep="first")[["rsid", "gene"]].rename(
#     columns={"rsid": "rs", "gene": "gen"})
# full_muestra = muestrear_y_guardar("full", full_u)

print(f"gwas: {len(gwas_u)} rs (completo) -> {OUT}gwas_rs.tsv")

# ---- verificacion de subconjunto COMENTADA (2026-10-17): dependia de
# full_u ("int"/"full" comentados arriba). Sin full generado no hay contra
# que verificarlo automaticamente -- gwas e int siguen siendo subconjuntos
# de full por construccion (ver inspeccion previa en el docstring).
# assert set(gwas_u["rs"]).issubset(set(full_u["rs"])), "gwas no es subconjunto de full"
# assert set(inter_u["rs"]).issubset(set(full_u["rs"])), "int no es subconjunto de full"
# print("Verificado (sobre el universo completo, no las muestras): gwas e int son subconjuntos de full.")
