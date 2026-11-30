#!/usr/bin/env bash
#SBATCH --job-name=descarga_ref
#SBATCH --output=logs_cluster/descarga_ref_%j.out
#SBATCH --error=logs_cluster/descarga_ref_%j.err
#SBATCH --partition=internos
#SBATCH --time=2-00:00:00
#SBATCH --cpus-per-task=2
# CLUSTER-FIUNER (OroVerde): sin --mem/--mem-per-cpu a proposito -- misma razon
# que descargar_n90_cluster.sh (sinfo reporta MEMORY=1, mal configurado; un pedido
# explicito de memoria falla la validacion de sbatch).

# Baja ref/ (indice de bowtie2 para GRCh38 + base de kraken2) directo en el
# cluster, desde las mismas URLs precompiladas de genome-idx.s3.amazonaws.com que
# se usaron para armar la version local -- no hace falta bowtie2-build (tarda
# horas) ni construir el indice de kraken2 a mano.
#
# Por defecto baja la base COMPLETA de kraken2 (k2_pluspf, ~109,9 GB de indice,
# ~84,8 GB comprimido) -- indicacion del director, para correr con un nodo entero.
# Para la version capada (14,9 GB, la que se usaba en la PC local):
#   BASE_KRAKEN=capada sbatch workflow/preparacion_manual/descargar_referencia_cluster.sh
#
# Reintentable: si un archivo ya esta completo (indice de bowtie2, o la carpeta
# de kraken2 no vacia), lo saltea en vez de volver a bajarlo.
#
# Uso (parado dentro de herramienta/, como el resto del pipeline):
#   cd herramienta
#   sbatch workflow/preparacion_manual/descargar_referencia_cluster.sh
#   DESTINO=/ruta/con/espacio sbatch workflow/preparacion_manual/descargar_referencia_cluster.sh

set -uo pipefail

# activar conda -- ajustar la ruta si en tu cuenta no es ~/miniconda3 ni ~/anaconda3
for ruta in "$HOME/miniconda3" "$HOME/anaconda3" "/opt/conda"; do
  if [ -f "$ruta/etc/profile.d/conda.sh" ]; then
    source "$ruta/etc/profile.d/conda.sh"
    break
  fi
done

BASE_KRAKEN="${BASE_KRAKEN:-completa}"
DESTINO="${DESTINO:-ref}"
T2T="${T2T:-0}"

mkdir -p "$DESTINO"
cd "$DESTINO"
echo "destino          : $(pwd)"
echo "base de kraken2  : $BASE_KRAKEN"

FALLOS=0

# ---- indice de bowtie2 para GRCh38 (~4 GB) ----
if [ -f GRCh38.1.bt2 ]; then
  echo "indice de bowtie2 ya estaba, salteado"
else
  echo "bajando indice de bowtie2 (GRCh38)..."
  if curl -f -O https://genome-idx.s3.amazonaws.com/bt/GRCh38_noalt_as.zip; then
    unzip -o GRCh38_noalt_as.zip && rm GRCh38_noalt_as.zip
  else
    echo "ERROR: fallo la descarga del indice de bowtie2" >&2
    FALLOS=1
  fi
fi

# ---- base de kraken2 ----
if [ "$BASE_KRAKEN" = "completa" ]; then
  CARPETA_KRAKEN="k2_pluspf"
  URL_KRAKEN="https://genome-idx.s3.amazonaws.com/kraken/k2_pluspf_20260626.tar.gz"
else
  CARPETA_KRAKEN="k2_pluspf_16gb"
  URL_KRAKEN="https://genome-idx.s3.amazonaws.com/kraken/k2_pluspf_16_GB_20260626.tar.gz"
fi

if [ -d "$CARPETA_KRAKEN" ] && [ -n "$(ls -A "$CARPETA_KRAKEN" 2>/dev/null)" ]; then
  echo "base de kraken2 ($CARPETA_KRAKEN) ya estaba, salteada"
else
  echo "bajando base de kraken2 ($CARPETA_KRAKEN)..."
  ARCHIVO=$(basename "$URL_KRAKEN")
  if curl -f -O "$URL_KRAKEN"; then
    mkdir -p "$CARPETA_KRAKEN"
    tar -xzf "$ARCHIVO" -C "$CARPETA_KRAKEN"
    rm "$ARCHIVO"
  else
    echo "ERROR: fallo la descarga de la base de kraken2" >&2
    FALLOS=1
  fi
fi

cd ..
echo
if [ "$FALLOS" -ne 0 ]; then
  echo "Hubo fallas -- revisar arriba. Correr de nuevo retoma lo que falte." >&2
  exit 1
fi
echo "LISTO: ref/ armada en $DESTINO/"
du -sh "$DESTINO"/* 2>/dev/null
