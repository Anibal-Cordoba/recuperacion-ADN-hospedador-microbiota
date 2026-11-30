#!/usr/bin/env bash
#SBATCH --job-name=pipeline_tesina
#SBATCH --output=logs_cluster/pipeline_%j.out
#SBATCH --error=logs_cluster/pipeline_%j.err
#SBATCH --partition=internos
#SBATCH --cpus-per-task=48
#SBATCH --exclusive
#SBATCH --time=4-00:00:00
# tiempo subido de 2 a 4 dias despues del piloto de 6 muestras en el cluster
# (2026-09-07): kraken2 con la base completa tardo hasta 195,9 min en la
# muestra mas pesada. Con 48 hilos y 8 por muestra entran ~6 en paralelo; en el
# peor caso, 93 muestras / 6 en paralelo * ~3h16 son mas de 50h -- muy cerca del
# limite viejo de 48h. Verificado con datos reales, no estimado de antemano.

# CLUSTER-FIUNER (OroVerde): sin --mem/--mem-per-cpu (memoria mal configurada en
# sinfo, ver descargar_n90_cluster.sh). --cpus-per-task=48 pide los 48 hilos del
# nodo -- OJO: si tu SLURM rechaza "--exclusive" (la guia del cluster no lo
# menciona, no esta confirmado que lo soporte), sacalo -- --cpus-per-task=48 solo
# ya reserva el nodo entero en la practica porque no queda hilo libre para nadie
# mas. --exclusive es una capa extra por si la memoria no esta bien trackeada
# (verificado que no lo esta) y algo mas pudiera colarse igual.
#
# --restart-times 2 (2026-09-30): /home esta montado por red (NFS) -- bajo
# carga (muchas muestras en paralelo, o el cluster compartido con otros
# usuarios) el montaje puede tartamudear un instante y tirar "OSError:
# Input/output error" justo al arrancar python, lo que hace fallar la regla
# que se estuviera corriendo en ese momento (visto real: 6 de 90 en
# resumen_muestra, sin relacion con el dato de esas muestras ni con el
# codigo). Reintentar automaticamente hasta 2 veces alcanza para eso -- no
# tapa un fallo real y repetible (ese sigue fallando igual a la 3ra vez).
#
# Reintento del propio `snakemake` como COMANDO (2026-10-04): el mismo hiccup
# de NFS puede pegarle al proceso de snakemake ANTES de que llegue a arrancar
# (visto real: "OSError: Input/output error" al importar snakemake.cli, el
# job termina sin haber tocado una sola muestra) -- ahi --restart-times no
# ayuda, porque Snakemake todavia no existe para reintentar nada. Por eso el
# comando de abajo esta en un bucle `until` que reintenta el COMANDO entero
# (no reglas individuales) hasta REINTENTOS veces, con una pausa breve entre
# intentos. --rerun-incomplete hace que cada reintento retome donde quedo, no
# arranque de cero. Si se agotan los reintentos, el script falla de verdad
# (exit != 0) en vez de imprimir "LISTO" igual -- antes, con `set -uo
# pipefail` sin `-e`, el script seguia y mentia que habia terminado bien
# aunque snakemake hubiera reventado al arrancar (visto real: job 47962).

# Corre el pipeline de Snakemake completo. Las muestras tienen que estar ya
# descargadas y quietas en $DATOS_PRE: este lanzador no copia nada, asi que no
# hace falta batching y se piden todas las muestras de la tabla de una.
#
# La tabla de muestras se pasa como primer argumento y vive fuera de la
# herramienta: config/ solo guarda config.yaml y una tabla de ejemplo con el
# formato esperado (columnas: muestra, zymo_id, grupo, lote).
#
# CORRIDA nombra la subcarpeta dentro de res/ y bench/ para esta ejecucion (ver
# CORRIDA en workflow/Snakefile, SIN valor por defecto a proposito desde
# 2026-09-27) -- pasarlo SIEMPRE explicito, para no pisar una ejecucion vieja
# con datos nuevos en la misma carpeta.
#
# Uso:
#   CORRIDA=<nombre> sbatch correr_cluster.sh <ruta/a/tabla_muestras.tsv>
set -uo pipefail

TABLA="${1:?Uso: sbatch correr_cluster.sh <config/tabla_muestras.tsv>}"
DATOS_PRE="${DATOS_PRE:-$HOME/tesina_n90}"
CORES="${CORES:-48}"
RAM_MB="${RAM_MB:-120000}"
CORRIDA="${CORRIDA:?Uso: CORRIDA=nombre sbatch correr_cluster.sh <tabla> -- sin default a proposito, ver comentario arriba}"

echo "tabla de muestras : $TABLA"
echo "datos precargados : $DATOS_PRE"
echo "cores / ram_mb     : $CORES / $RAM_MB"
echo "corrida            : $CORRIDA (carpeta res/$CORRIDA/, bench/$CORRIDA/)"

[ -f "$TABLA" ] || { echo "ERROR: no encuentro $TABLA" >&2; exit 1; }
[ -d "$DATOS_PRE" ] || { echo "ERROR: no encuentro $DATOS_PRE (¿corriste descargar_n90_cluster.sh?)" >&2; exit 1; }
[ -f ref/GRCh38.1.bt2 ] || { echo "ERROR: falta ref/ (¿corriste descargar_referencia_cluster.sh?)" >&2; exit 1; }
[ -f ref/panel/nutrigen.bed ] || [ -f ref/panel/ensembl_cache.json ] || {
  echo "ERROR: falta el panel. Se necesita ref/panel/nutrigen.bed, o bien" >&2
  echo "ref/panel/ensembl_cache.json para que el flujo lo construya." >&2
  echo "Ver workflow/preparacion_manual/panel_ensembl_cache.py" >&2
  exit 1
}
# activar conda -- ajustar la ruta si en tu cuenta no es ~/miniconda3 ni ~/anaconda3
for ruta in "$HOME/miniconda3" "$HOME/anaconda3" "/opt/conda"; do
  if [ -f "$ruta/etc/profile.d/conda.sh" ]; then
    source "$ruta/etc/profile.d/conda.sh"
    break
  fi
done
#conda activate tesina

REINTENTOS="${REINTENTOS:-3}"
ESPERA_SEG="${ESPERA_SEG:-30}"
intento=1
until snakemake --snakefile workflow/Snakefile \
  --cores "$CORES" \
  --resources mem_mb="$RAM_MB" \
  --config tabla_muestras="$TABLA" datos_predescargados="$DATOS_PRE" ram_total_gb=125 corrida="$CORRIDA" \
  --rerun-incomplete \
  --restart-times 2
do
  codigo=$?
  if [ "$intento" -ge "$REINTENTOS" ]; then
    echo "ERROR: snakemake fallo $intento veces (ultimo codigo $codigo) -- no reintento mas." >&2
    echo "Revisar logs_cluster/pipeline_${SLURM_JOB_ID}.err antes de relanzar." >&2
    exit "$codigo"
  fi
  echo "snakemake fallo (codigo $codigo, intento $intento/$REINTENTOS) -- reintentando en ${ESPERA_SEG}s" \
       "(probable hiccup de NFS al arrancar python, ver OSError: Input/output error en site-packages)." >&2
  intento=$((intento + 1))
  sleep "$ESPERA_SEG"
done

echo
echo "LISTO. Mirá (carpeta de esta corrida: res/$CORRIDA/):"
echo "  res/$CORRIDA/reporte/fraccion_hospedador.tsv    <- fraccion de hospedador + cobertura por muestra"
echo "  res/$CORRIDA/reporte/recursos_resumen.tsv       <- tiempo y RAM por etapa"
echo "  res/$CORRIDA/multiqc/*/multiqc_report.html      <- QC antes/despues del recorte, por grupo"
