#!/usr/bin/env bash
# Registra UNA VEZ el entorno en el que corrio la ejecucion. Sin esto, los tiempos
# medidos no son interpretables: 40 min/muestra en 12 hilos y en 4 hilos son
# resultados distintos, y la version de la herramienta cambia el rendimiento.
set -uo pipefail
salida="${1:-res/reporte/entorno.txt}"
mkdir -p "$(dirname "$salida")"

{
  echo "# entorno de ejecucion"
  echo "fecha_utc: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo
  echo "## maquina"
  # nproc (sin --all) respeta la afinidad de CPU del proceso que lo llama, que en
  # ciertos contextos de ejecucion queda restringida a 1 aunque la maquina tenga
  # mas. --all cuenta los procesadores online de verdad, sin ese problema.
  echo "nucleos_logicos: $(nproc --all)"
  echo "modelo_cpu: $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | sed 's/^ *//')"
  echo "ram_total_gb: $(awk '/MemTotal/ {printf "%.1f", $2/1048576}' /proc/meminfo)"
  echo "ram_disponible_gb: $(awk '/MemAvailable/ {printf "%.1f", $2/1048576}' /proc/meminfo)"
  echo "swap_total_gb: $(awk '/SwapTotal/ {printf "%.1f", $2/1048576}' /proc/meminfo)"
  echo "kernel: $(uname -sr)"
  echo
  echo "## disco del directorio de trabajo"
  df -h . | tail -1 | awk '{print "punto_de_montaje: "$6"\ntamano: "$2"\nusado: "$3"\ndisponible: "$4}'
  # rotacional=1 es disco mecanico, 0 es SSD. Cambia el tiempo de E/S por 5-10x.
  # lsblk resuelve el disco padre bien en cualquier nomenclatura (sda1->sda,
  # nvme0n1p4->nvme0n1); el sed viejo solo sacaba digitos finales y fallaba en NVMe.
  disp=$(df --output=source . | tail -1)
  disco=$(lsblk -no pkname "$disp" 2>/dev/null)
  [ -z "$disco" ] && disco=$(basename "$disp")
  rot=$(cat "/sys/block/$disco/queue/rotational" 2>/dev/null || echo "?")
  echo "rotacional (1=mecanico, 0=SSD): $rot"
  echo
  echo "## versiones de herramientas"
  # capturamos toda la salida antes de recortar: bowtie2 invoca un subproceso que
  # imprime un warning de arquitectura antes de la version real, y cortar con
  # 'head' en vivo sobre el pipe le manda SIGPIPE a mitad de camino (exit 141),
  # lo que disparaba el "|| echo AUSENTE" aunque la herramienta si estuviera.
  for h in fastp bowtie2 samtools mosdepth kraken2 snakemake python; do
    full=$("$h" --version 2>&1)
    v=$(printf '%s\n' "$full" | grep -m1 -iv "Failed to launch")
    [ -z "$v" ] && v=$(printf '%s\n' "$full" | head -1)
    printf "%-10s %s\n" "$h:" "$v"
  done
  echo
  echo "## indices"
  echo "indice_humano: ${2:-no informado}"
  echo "kraken_db: ${3:-no informado}"
} > "$salida"
cat "$salida"
