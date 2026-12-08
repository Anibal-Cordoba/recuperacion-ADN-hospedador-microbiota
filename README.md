# Recuperación de ADN del hospedador en metagenomas de muestras fecales

Flujo de trabajo en Snakemake para identificar, cuantificar y extraer las
lecturas humanas presentes en datos de metagenómica de muestras fecales.
Incluye control de calidad (fastp), separación de lecturas del hospedador
(Bowtie2 contra GRCh38), control taxonómico (Kraken2), predicción del sexo
genético, cálculo de profundidad nuclear y mitocondrial, y sondeo de cobertura
sobre un panel de variantes de interés nutrigenético.

## Sobre la tesina

Este repositorio acompaña la tesina de grado *Recuperación de material
genético del hospedador en microbiota de materia fecal humana: un
acercamiento a la nutrigenómica* (Licenciatura en Bioinformática, Facultad de
Ingeniería, Universidad Nacional de Entre Ríos, 2026), de Aníbal Córdoba,
dirigida por el Dr. Juan Pablo Bustamante y codirigida por el Lic. Rodrigo
Peralta.

Los datos de metagenómica de muestras fecales contienen una fracción de
lecturas que provienen del propio participante. La tesina evalúa la
viabilidad técnica de recuperar, separar y caracterizar ese material genético
mediante un flujo automatizado y reproducible, sin requerir muestreos
adicionales. El flujo se aplicó a 90 muestras del ensayo clínico MicrobiAr,
treinta por estadio metabólico (obesidad, prediabetes y diabetes tipo 2). Con
las lecturas recuperadas se cuantificó su rendimiento, se comparó su
distribución entre estadios y según la escala de Bristol, y se realizó un
sondeo exploratorio de la cobertura alcanzada sobre el panel de variantes.

## Contenido

```
herramienta/
├── workflow/Snakefile            # reglas del flujo
├── workflow/scripts/             # scripts que llaman las reglas
├── workflow/envs/                # entorno conda
├── workflow/preparacion_manual/  # descarga de referencias y del panel
├── config/config.yaml            # parámetros de la corrida
├── ref/panel/                    # panel de variantes de interés nutrigenético
└── correr_cluster.sh             # ejecución en un cluster SLURM
```

Instalación, preparación de referencias y ejecución: ver
[`herramienta/README.md`](herramienta/README.md).

## Datos y privacidad

Este repositorio contiene solo el código del flujo de trabajo. No incluye datos
de secuenciación, metadatos clínicos, tablas de muestras ni resultados por
muestra, que pertenecen al ensayo clínico del que provienen las muestras.

## Autoría

Desarrollado por Aníbal Córdoba como parte de su tesina de grado (Facultad de Ingeniería, UNER).
