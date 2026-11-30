# herramienta/ — flujo de recuperación de ADN del hospedador

Flujo de trabajo en Snakemake que identifica, cuantifica y extrae las lecturas
humanas presentes en metagenomas de muestras fecales.

## Instalación

```bash
conda env create -f workflow/envs/pipeline.yaml
conda activate tesina
```

## Antes de la primera corrida

Los scripts de `workflow/preparacion_manual/` se corren una sola vez, desde
dentro de `herramienta/`, antes de lanzar `correr_cluster.sh`:

1. **Referencias** (no están en el repositorio por su tamaño; se guardan en
   `ref/`):
   ```bash
   sbatch workflow/preparacion_manual/descargar_referencia_cluster.sh
   ```
   Descarga el índice de Bowtie2 de GRCh38 (`ref/GRCh38.*.bt2`) y la base de
   Kraken2 (`ref/k2_pluspf/`; con `BASE_KRAKEN=capada`, la versión reducida
   `ref/k2_pluspf_16gb/`). Si un archivo ya está completo, lo saltea.

2. **Conjunto GRPM** (solo para el módulo del panel):
   ```bash
   bash workflow/preparacion_manual/descargar_panel_grpm.sh
   ```
   Descarga el conjunto de De Filippis et al. (2025) a `ref/nutrigenetica/`.

3. **Caché de Ensembl** (opcional): `ref/panel/ensembl_cache.json` ya viene
   incluido. Se regenera solo si cambia la lista de variantes del panel; el
   script necesita salida a internet:
   ```bash
   python workflow/preparacion_manual/panel_ensembl_cache.py
   ```

4. **Muestras**: los FASTQ se ubican en una carpeta propia (ver "Cómo entran
   las muestras").

5. **Chequeo previo**, con todo lo anterior listo y la tabla de muestras:
   ```bash
   bash workflow/preparacion_manual/chequeos_previos.sh
   ```
   Valida `config.yaml`, la tabla, que existan los pares R1/R2, que no se pise
   una corrida existente, la memoria disponible y el índice de Bowtie2.

6. Lanzar la corrida (ver "Uso en el cluster").

## Estructura

```
herramienta/
├── correr_cluster.sh          # corre el flujo completo en el cluster (sbatch)
├── config/
│   └── config.yaml            # rutas, parámetros y límites de memoria
├── ref/
│   └── panel/                 # panel de variantes de interés nutrigenético
└── workflow/
    ├── Snakefile              # reglas del flujo
    ├── envs/pipeline.yaml     # entorno conda
    ├── scripts/               # scripts que corren dentro de una regla
    └── preparacion_manual/    # scripts que se corren a mano, una vez
```

## Panel de variantes

`ref/panel/` contiene el panel de variantes de interés nutrigenético sobre el
que se mide la cobertura: las variantes del conjunto GRPM (De Filippis et al.,
2025) con frecuencia del alelo menor superior a 0,05 según Ensembl, sus
coordenadas en GRCh38 (`nutrigen.bed`, `nutrigen_coords.tsv`) y las variantes
descartadas con su motivo (`nutrigen_descartes.tsv`).

## Cómo entran las muestras

El Snakefile se corre siempre desde dentro de `herramienta/`, porque todas las
rutas del flujo son relativas a esta carpeta. Las muestras se leen de una
carpeta que se pasa con `--config datos_predescargados=<ruta>` (o con la
variable `DATOS_PRE` en `correr_cluster.sh`). El flujo lee los FASTQ desde ahí,
sin copiarlos ni borrarlos.

Los archivos deben seguir el patrón `{muestra}_{grupo}_R1.fastq.gz` y
`{muestra}_{grupo}_R2.fastq.gz`, con `grupo` escrito igual que en la tabla de
muestras. El flujo no asume una cantidad de muestras: la define la tabla.

## Tabla de muestras

Archivo separado por tabulaciones con dos columnas obligatorias: `muestra`
(identificador único) y `grupo`. Las demás columnas no las lee el código.

```
muestra	grupo
M01	grupo_a
M02	grupo_b
```

## Uso en el cluster

```bash
cd herramienta
CORRIDA=<nombre> sbatch correr_cluster.sh <ruta/a/tabla_muestras.tsv>
```

`CORRIDA` es obligatorio, para no sobrescribir una corrida anterior, y da
nombre a la subcarpeta dentro de `res/` y `bench/`. Variables opcionales:
`DATOS_PRE`, `CORES`, `RAM_MB`, `REINTENTOS`, `ESPERA_SEG`.

## Salidas

Cada corrida escribe en `res/{CORRIDA}/` y `bench/{CORRIDA}/`, relativos a
`herramienta/`. Los reportes consolidados quedan en `res/{CORRIDA}/reporte/`
(`fraccion_hospedador.tsv`, `sexo_genetico.tsv`, `panel_nutrigen_*.tsv`,
`recursos.tsv`, entre otros).
