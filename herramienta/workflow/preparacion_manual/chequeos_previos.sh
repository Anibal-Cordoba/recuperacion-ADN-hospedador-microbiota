#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════════════════════════
# Chequeos previos a la corrida del pipeline de ADN del hospedador.
#
#   bash chequeos_previos.sh
#
# Correr desde herramienta/ del repositorio. Solo lee y reporta: no modifica,
# no crea y no borra ningun archivo del proyecto.
#
# Cada chequeo imprime OK, AVISO o PROBLEMA.
#   OK       -> nada que hacer
#   AVISO    -> revisalo, pero no impide correr
#   PROBLEMA -> arreglalo antes de lanzar
#
# Al final imprime un veredicto y sale con codigo 1 si hubo algun PROBLEMA.
# ═══════════════════════════════════════════════════════════════════════════

CFG="${CFG:-config/config.yaml}"
N_PROB=0
N_AVISO=0

ok()    { echo "  OK        $1"; }
aviso() { echo "  AVISO     $1"; N_AVISO=$((N_AVISO+1)); }
prob()  { echo "  PROBLEMA  $1"; N_PROB=$((N_PROB+1)); }
titulo(){ echo; echo "═══ $1"; }

leer() {
  grep -E "^[[:space:]]*$1[[:space:]]*:" "$CFG" 2>/dev/null | head -1 \
    | sed -E 's/^[^:]+:[[:space:]]*//; s/[[:space:]]*#.*$//; s/^"//; s/"$//' \
    | xargs
}

# numero de columna de un encabezado en la tabla de muestras, o vacio
idx() { [ -f "$TABLA" ] && head -1 "$TABLA" | tr '\t' '\n' | grep -n "^$1$" | cut -d: -f1; }
IM=""; IG=""

# ───────────────────────────────────────────────────────────────────────────
# ¿Estamos en el entorno donde va a correr el pipeline?
#
# Los chequeos de herramientas, referencia, indice y base de kraken2 solo
# tienen sentido en la maquina donde se va a ejecutar, con el entorno activado.
# Si se corre en otra parte (por ejemplo la PC local, para revisar la tabla),
# esos chequeos darian falsos PROBLEMA. Se detecta por la presencia de
# samtools y se degradan a AVISO.
#
# Forzar a mano si hace falta:  ENTORNO=1 bash chequeos_previos.sh
#                               ENTORNO=0 bash chequeos_previos.sh
if [ -z "${ENTORNO:-}" ]; then
  command -v samtools >/dev/null 2>&1 && ENTORNO=1 || ENTORNO=0
fi

# severidad para los chequeos que dependen del entorno
sev() { [ "$ENTORNO" = "1" ] && prob "$1" || aviso "$1  [no verificable aca]"; }

# ───────────────────────────────────────────────────────────────────────────
titulo "0. Configuracion"

if [ ! -f "$CFG" ]; then
  echo "  No se encuentra $CFG. Corre este script desde la raiz del repositorio,"
  echo "  o pasa la ruta:  CFG=ruta/al/config.yaml bash chequeos_previos.sh"
  exit 1
fi

# Tres de estos valores se pasan por --config al lanzar y NO viven en el
# config.yaml, o viven ahí con el valor local. Se pueden sobreescribir con
# variables de entorno, usando los mismos valores que pasa el lanzador:
#
#   DATOS=~/tesina_n90 RAM=125 CORRIDA=piloto3_cluster TABLA=config/muestras_piloto3_cluster.tsv \
#     bash workflow/preparacion_manual/chequeos_previos.sh
#
#   datos_predescargados -> no existe en config.yaml, lo pasa correr_cluster.sh
#   ram_total_gb         -> 15 en config.yaml (PC local); en el cluster es 125
#   corrida              -> "piloto_local" en config.yaml; en el cluster se pasa
#   tabla_muestras       -> no existe en config.yaml (se pasa siempre); cada corrida usa la suya
TABLA="${TABLA:-$(leer tabla_muestras)}"
DATOS="${DATOS:-$(leer datos_predescargados)}"
RAM="${RAM:-$(leer ram_total_gb)}"
CORRIDA="${CORRIDA:-$(leer corrida)}"
INDICE=$(leer indice_humano)
KDB=$(leer kraken_db)
MODO=$(leer modo_bowtie2)

echo "  tabla_muestras        : ${TABLA:-<vacio>}"
echo "  datos_predescargados  : ${DATOS:-<vacio, se copia desde el almacenamiento remoto>}"
echo "  indice_humano         : ${INDICE:-<vacio>}"
echo "  kraken_db             : ${KDB:-<vacio>}"
echo "  ram_total_gb          : ${RAM:-<vacio>}"
echo "  corrida               : ${CORRIDA:-<vacio>}"
echo "  modo_bowtie2          : ${MODO:-<vacio>}"
echo
if [ "$ENTORNO" = "1" ]; then
  echo "  entorno de ejecucion  : SI (samtools disponible) -- se verifica todo"
else
  echo "  entorno de ejecucion  : NO (samtools ausente)"
  echo "    Los bloques 1, 4 y 5 dependen de la maquina donde corre el pipeline."
  echo "    Aca se reportan como AVISO, no como PROBLEMA. Para verificarlos de"
  echo "    verdad, corre este script EN EL CLUSTER, con el entorno ya activado."
  echo "    Lo que si es valido aca: el bloque 2 (tabla) y el 3 (punteros)."
fi
if [ -n "${SLURM_JOB_ID:-}" ]; then
  echo "  contexto              : dentro de un job de SLURM (id $SLURM_JOB_ID)"
else
  echo "  contexto              : fuera de SLURM -- si esto es un nodo de login,"
  echo "                          la RAM y los nucleos que se midan NO son los del"
  echo "                          nodo de computo donde va a correr el trabajo."
fi


titulo "2. Integridad de la tabla de muestras"

if [ ! -f "$TABLA" ]; then
  prob "no existe $TABLA"
else
  COLS=$(head -1 "$TABLA" | tr '\t' ' ')
  NFILAS=$(awk 'NR>1 && NF>0' "$TABLA" | wc -l | xargs)
  echo "  columnas : $COLS"
  echo "  filas    : $NFILAS"


  IM=$(idx muestra); IG=$(idx grupo)

  [ -n "$IM" ] && ok "columna 'muestra' presente (#$IM)" || prob "falta la columna 'muestra'; el Snakefile la indexa por ese nombre"
  [ -n "$IG" ] && ok "columna 'grupo' presente (#$IG)"   || prob "falta la columna 'grupo'"

  if [ -n "$IM" ]; then
    DUP=$(awk -v a="$IM" -F'\t' 'NR>1 && $a!=""{print $a}' "$TABLA" | sort | uniq -d)
    [ -z "$DUP" ] && ok "sin identificadores de muestra repetidos" \
                  || prob "muestras repetidas: $(echo $DUP | tr '\n' ' ')"
  fi

  # celdas vacias en cualquier columna
  VAC=$(awk -F'\t' -v NC="$(head -1 "$TABLA" | awk -F'\t' '{print NF}')" \
        'NR>1 && NF>0 { for(i=1;i<=NC;i++) if($i=="" || $i ~ /^[[:space:]]*$/) {print NR; break} }' "$TABLA")
  [ -z "$VAC" ] && ok "sin celdas vacias" \
                || aviso "celdas vacias en las filas: $(echo $VAC | tr '\n' ' ')"

  if [ -n "$IG" ]; then
    echo "  distribucion por grupo:"
    awk -v b="$IG" -F'\t' 'NR>1 && $b!=""{print $b}' "$TABLA" | sort | uniq -c | sed 's/^/    /'
    echo "  -> si vas a seleccionar 90 de 93, decidi y documenta AHORA que 3 salen"
    echo "     y con que criterio. Elegirlas despues de ver los resultados no se defiende."
  fi
fi

# ───────────────────────────────────────────────────────────────────────────
titulo "3. Disponibilidad de los datos"
# Dos modos: si datos_predescargados apunta a una carpeta local con los FASTQ
# ya bajados, se verifica que cada muestra tenga su par R1/R2. Si esta vacio,
# el pipeline copia desde el almacenamiento remoto y lo unico verificable de
# antemano es que cada fila tenga su puntero.

if [ -n "$DATOS" ] && [ -d "$DATOS" ]; then
  echo "  modo: datos locales en '$DATOS'"
  echo "  patron esperado: {muestra}_{grupo}_R1.fastq.gz y _R2.fastq.gz"
  if [ -n "$IM" ] && [ -n "$IG" ]; then
    TOT=0; MAL=0
    while IFS= read -r pre; do
      TOT=$((TOT+1))
      n=$(ls "$DATOS"/${pre}_R1.fastq.gz "$DATOS"/${pre}_R2.fastq.gz 2>/dev/null | wc -l | xargs)
      if [ "$n" -ne 2 ]; then
        MAL=$((MAL+1)); echo "    FALTA  ${pre}  (archivos hallados: $n de 2)"
      fi
    done < <(awk -v a="$IM" -v b="$IG" -F'\t' 'NR>1 && $a!=""{print $a"_"$b}' "$TABLA")
    echo "  revisadas: $TOT | incompletas: $MAL"
    if [ "$MAL" -eq 0 ]; then
      ok "todas las muestras tienen su par R1/R2"
    else
      prob "$MAL muestras sin su par completo -- cada una hace fallar su tanda"
      echo "            Antes de rebajarlas: revisa si es un problema de NOMBRE."
      echo "            El grupo tiene que estar escrito igual que en la tabla,"
      echo "            mayusculas y acentos incluidos."
    fi
  fi
else
  echo "  modo: sin datos locales -- el pipeline los trae desde el almacenamiento remoto"
  # busca una columna que sirva de puntero
  PTR=""
  for c in zymo_id link url enlace archivo ruta drive_id id; do
    i=$(idx "$c"); [ -n "$i" ] && { PTR="$c"; IP="$i"; break; }
  done
  if [ -n "$PTR" ]; then
    echo "  columna puntero detectada: '$PTR' (#$IP)"
    VACP=$(awk -v p="$IP" -F'\t' 'NR>1 && NF>0 && ($p=="" || $p ~ /^[[:space:]]*$/){c++} END{print c+0}' "$TABLA")
    DUPP=$(awk -v p="$IP" -F'\t' 'NR>1 && $p!=""{print $p}' "$TABLA" | sort | uniq -d | head -5)
    [ "$VACP" = "0" ] && ok "todas las filas tienen '$PTR'" \
                      || prob "$VACP filas sin '$PTR' -- esas muestras no se van a poder traer"
    [ -z "$DUPP" ] && ok "sin punteros repetidos" \
                   || prob "punteros repetidos (dos muestras apuntando al mismo dato): $(echo $DUPP | tr '\n' ' ')"
  else
    aviso "no encontre columna de puntero (zymo_id/link/url/...). Verifica a mano como localiza el pipeline cada muestra"
  fi
  echo "  -> el chequeo de pares R1/R2 se corre DESPUES de la descarga:"
  echo "     volve a ejecutar este script con datos_predescargados apuntando a la carpeta"
fi

# ───────────────────────────────────────────────────────────────────────────
titulo "4. Parametros de lanzamiento"

# 4a. colision de la carpeta de corrida
if [ -n "$CORRIDA" ]; then
  if [ -d "res/$CORRIDA/reporte" ] && [ -n "$(ls -A "res/$CORRIDA/reporte" 2>/dev/null)" ]; then
    prob "res/$CORRIDA/reporte YA tiene resultados. Lanzar con corrida='$CORRIDA' los sobreescribe."
    echo "            Pasa --config corrida=<nombre_nuevo> al lanzar, o cambialo en el config."
    echo "            Contenido actual:"
    ls "res/$CORRIDA/reporte" 2>/dev/null | sed 's/^/              /'
  else
    ok "res/$CORRIDA esta libre; no se sobreescribe nada"
  fi
fi

# 4b. base de kraken2 contra la RAM declarada
if [ -n "$KDB" ] && [ -d "$KDB" ]; then
  KGB=$(du -sBG "$KDB" 2>/dev/null | cut -f1 | tr -d 'G')
  echo "  tamano de $KDB : ${KGB:-?} GB   |   ram_total_gb declarada: ${RAM:-?} GB"
  if [ -n "$KGB" ] && [ -n "$RAM" ]; then
    if [ "$KGB" -gt "$RAM" ] 2>/dev/null; then
      sev "la base de kraken2 (${KGB} GB) no entra en la RAM declarada (${RAM} GB)"
      echo "            En el cluster: --config ram_total_gb=<RAM real del nodo>, y pedir un nodo"
      echo "            con memoria suficiente para cargar la base completa."
      echo "            En local: usar la version reducida de la base."
    else
      ok "la base de kraken2 entra en la RAM declarada"
    fi
  fi
elif [ -n "$KDB" ]; then
  aviso "no existe la carpeta $KDB -- kraken2_control va a fallar cuando llegue"
fi

# 4c. RAM declarada contra la RAM de la maquina
RAM_REAL=$(free -g 2>/dev/null | awk '/^Mem:/{print $2}')
if [ -n "$RAM_REAL" ] && [ -n "$RAM" ]; then
  echo "  RAM de esta maquina: ${RAM_REAL} GB  |  declarada: ${RAM} GB"
  [ "$RAM" -le "$RAM_REAL" ] 2>/dev/null \
    && ok "la RAM declarada no excede la de la maquina" \
    || sev "declaras ${RAM} GB y la maquina tiene ${RAM_REAL} GB (medida en esta maquina)"
fi

# 4d. el indice de bowtie2 existe
if [ -n "$INDICE" ]; then
  FALTAN=""
  for e in .1.bt2 .2.bt2 .3.bt2 .4.bt2 .rev.1.bt2 .rev.2.bt2; do
    [ -f "${INDICE}${e}" ] || FALTAN="$FALTAN ${e}"
  done
  [ -z "$FALTAN" ] && ok "el indice de bowtie2 esta completo en '$INDICE'" \
                   || sev "faltan archivos del indice en '$INDICE':$FALTAN"
fi