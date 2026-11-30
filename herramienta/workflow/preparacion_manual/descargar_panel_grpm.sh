#!/usr/bin/env bash
# Baja el dataset de referencia de polimorfismos nutrigenéticos de De Filippis
# et al. 2025 (PMID 40436186, DOI 10.1016/j.jbi.2025.104845), publicado en
# Zenodo (https://zenodo.org/records/14052302) -- insumo de C5 (cobertura con
# mosdepth sobre un panel de genes).
#
# OJO: este dataset trae gen/rsID/PMID/MeSH, pero NO coordenadas genomicas --
# hay que buscarlas aparte (Ensembl BioMart o UCSC Table Browser) al armar el
# BED. Tampoco reemplaza el archivo propio ya curado (config/, con los
# polimorfismos agregados a mano que no estan en este dataset) -- se usan
# juntos: el propio como base, este como referencia cruzada / genes
# adicionales a considerar.
#
# Chico (~17 MB comprimido, ~20 MB los 3 parquet) -- se baja liviano, no hace
# falta sbatch ni nodo del cluster, corre igual de bien en la PC local.
#
# Uso (parado dentro de herramienta/, como el resto del pipeline):
#   bash workflow/preparacion_manual/descargar_panel_grpm.sh
set -euo pipefail

DESTINO="ref/nutrigenetica"
URL="https://zenodo.org/records/14052302/files/nutrigenetic_dataset.zip"

mkdir -p "$DESTINO"

if [ -f "$DESTINO/nutrigenetic_dataset/grpm_nutrigen_int.parquet" ]; then
  echo "ya estaba descargado, salteado ($DESTINO)"
  exit 0
fi

echo "bajando dataset de De Filippis et al. 2025 desde Zenodo..."
curl -f -o "$DESTINO/nutrigenetic_dataset.zip" "$URL"
unzip -o -q "$DESTINO/nutrigenetic_dataset.zip" -d "$DESTINO"
rm "$DESTINO/nutrigenetic_dataset.zip"

echo "LISTO: $DESTINO/nutrigenetic_dataset/"
ls -la "$DESTINO/nutrigenetic_dataset/"
