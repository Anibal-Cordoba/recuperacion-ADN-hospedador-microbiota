#!/usr/bin/env python3
"""Figura del barrido de umbral de MAPQ (C3): como
varian `frac_host` y la cobertura de `chrM` segun el piso de MAPQ que se
exija, sobre las columnas *_q{0,10,20,30,42} que ya escribe resumen_muestra.py
en fraccion_hospedador.tsv -- no recalcula nada, solo grafica.

Pensada para elegir UMBRAL_COBERTURA (en resumen_muestra.py) con datos en vez
de por conveccion. Una vez tomada la decision, para dejar de generarla en
corridas futuras alcanza con comentar la linea de este archivo en `rule all`
(Snakefile) -- las columnas *_q* de las que sale no hace falta tocarlas, salen
gratis del mismo calculo que ya hace falta para host_q*.

Uso: python figura_barrido_mapq.py [entrada.tsv] [salida.png]
Sin argumentos usa res/reporte/fraccion_hospedador.tsv y res/reporte/barrido_mapq.png.
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.pyplot as plt
import pandas as pd

ENTRADA = sys.argv[1] if len(sys.argv) > 1 else "res/reporte/fraccion_hospedador.tsv"
SALIDA = sys.argv[2] if len(sys.argv) > 2 else "res/reporte/barrido_mapq.png"

UMBRALES = [0, 10, 20, 30, 42]

mpl.rcParams.update({
    "font.size": 8, "axes.titlesize": 9, "axes.labelsize": 8,
    "xtick.labelsize": 7, "ytick.labelsize": 7,
    "axes.spines.top": False, "axes.spines.right": False,
    "figure.dpi": 110, "savefig.dpi": 300,
})
AZUL, ROJO = "#3f6d8c", "#c05c3e"

det = pd.read_csv(ENTRADA, sep="\t")
n = det.muestra.nunique()

fig, (axA, axB) = plt.subplots(1, 2, figsize=(7.8, 3.4), constrained_layout=True)


def panel(ax, prefijo, titulo, ylabel):
    for i, u in enumerate(UMBRALES):
        y = det[f"{prefijo}_q{u}"]
        ax.scatter([i] * len(y), y, s=26, color=AZUL, alpha=0.75,
                   zorder=3, edgecolor="white", linewidth=0.5)
        med = y.median()
        ax.plot([i - 0.28, i + 0.28], [med, med], color=ROJO, lw=2, zorder=4)
    ax.set_xticks(range(len(UMBRALES)))
    ax.set_xticklabels([f"q{u}" if u else "sin filtro" for u in UMBRALES])
    ax.set_xlabel("Umbral de MAPQ")
    ax.set_ylabel(ylabel, labelpad=16)
    ax.set_title(titulo, loc="left")
    ax.grid(axis="y", alpha=0.25, lw=0.5)
    ax.set_axisbelow(True)


# escala lineal a proposito (no logaritmica): lo que importa ver es cuanto se
# mueve CADA muestra entre umbrales, no comparar ordenes de magnitud entre
# muestras -- y una escala log con este rango de datos (menos de una decada)
# obliga a matplotlib a mostrar ticks menores anchos que chocan con el rotulo.
panel(axA, "frac_host", f"frac_host vs. umbral ({n} muestras)", "frac_host")
axA.scatter([], [], s=26, color=AZUL, label="una muestra")
axA.plot([], [], color=ROJO, lw=2, label="mediana")
axA.legend(frameon=False, loc="lower right", fontsize=6.8)

panel(axB, "cobertura_chrM", "Cobertura de chrM vs. umbral", "cobertura_chrM (x)")

for ax, letra in ((axA, "a"), (axB, "b")):
    ax.text(-0.24, 1.04, letra, transform=ax.transAxes, fontweight="bold", fontsize=10)

fig.savefig(SALIDA, bbox_inches="tight")

# --- chequeo de solapamiento de rotulos (mismo criterio que figura_recursos.py,
# mas rotulos de eje: un ylabel rotado roza por margen interno la caja de un
# tick vecino sin que haya superposicion visual real -- verificado a ojo) ---
r = fig.canvas.get_renderer()
estructurales = ({t for ax in fig.axes for t in ax.get_xticklabels() + ax.get_yticklabels()}
                  | {ax.xaxis.label for ax in fig.axes} | {ax.yaxis.label for ax in fig.axes})
tx = [(t, t.get_window_extent(r)) for t in fig.findobj(mpl.text.Text)
      if t.get_text().strip() and t.get_visible()]
ov = [(a.get_text()[:24], b.get_text()[:24])
      for i, (a, ba) in enumerate(tx) for b, bb in tx[i + 1:]
      if ba.overlaps(bb) and not (a in estructurales and b in estructurales)]
assert not ov, f"rótulos superpuestos: {ov}"
print(f"{SALIDA} escrita | solapamientos: {ov if ov else 'ninguno'}")
