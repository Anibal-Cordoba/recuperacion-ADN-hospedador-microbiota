#!/usr/bin/env python3
"""Figura de recursos de la corrida: tiempo por etapa y pico de RAM contra el techo de la PC.

Uso: python scripts/figura_recursos.py [RAM_TOTAL_GB] [entrada.tsv] [salida.png]
Sin el 2do/3er argumento usa res/reporte/recursos.tsv y res/reporte/recursos.png
(la corrida "piloto_local" por defecto, ver CORRIDA en el Snakefile) -- el
Snakefile pasa las rutas de la corrida activa.
"""
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib as mpl
import matplotlib.pyplot as plt
import pandas as pd

RAM_GB = float(sys.argv[1]) if len(sys.argv) > 1 else 15.0
ENTRADA = sys.argv[2] if len(sys.argv) > 2 else "res/reporte/recursos.tsv"
SALIDA  = sys.argv[3] if len(sys.argv) > 3 else "res/reporte/recursos.png"

mpl.rcParams.update({
    "font.size": 8, "axes.titlesize": 9, "axes.labelsize": 8,
    "xtick.labelsize": 7, "ytick.labelsize": 7,
    "axes.spines.top": False, "axes.spines.right": False,
    "figure.dpi": 110, "savefig.dpi": 300,
})
AZUL, ROJO, VERDE, GRIS = "#3f6d8c", "#c05c3e", "#4a7c59", "#8794a3"

det = pd.read_csv(ENTRADA, sep="\t")
orden = det.groupby("regla").wall_s.median().sort_values(ascending=False).index.tolist()
n_piloto = det.muestra.nunique()

fig, (axA, axB) = plt.subplots(1, 2, figsize=(7.4, 3.4))

# --- a: tiempo por etapa, un punto por muestra ---
for i, regla in enumerate(orden):
    d = det[det.regla == regla]
    axA.scatter(d.wall_s / 60, [i] * len(d), s=26, color=AZUL, alpha=0.75,
                zorder=3, edgecolor="white", linewidth=0.5)
    med = d.wall_s.median() / 60
    axA.plot([med, med], [i - 0.28, i + 0.28], color=ROJO, lw=2, zorder=4)
axA.set_yticks(range(len(orden)))
axA.set_yticklabels(orden)
axA.invert_yaxis()
axA.set_xlabel("Tiempo de reloj por muestra (min)")
axA.set_title(f"Tiempo por etapa ({n_piloto} muestras del piloto)", loc="left")
axA.grid(axis="x", alpha=0.25, lw=0.5)
axA.set_axisbelow(True)
axA.scatter([], [], s=26, color=AZUL, label="una muestra")
axA.plot([], [], color=ROJO, lw=2, label="mediana")
axA.legend(frameon=False, loc="lower right", fontsize=6.8)

# --- b: pico de RAM contra el techo de la maquina ---
res = det.groupby("regla").agg(arbol=("rss_arbol_max_mb", "max")).reindex(orden) / 1024
y = range(len(orden))
axB.barh(list(y), res.arbol, height=0.5, color=AZUL,
         label="suma del árbol de procesos")
axB.axvline(RAM_GB, color=ROJO, ls="--", lw=1.1)
# rótulo arriba, en coordenadas mixtas (x en datos, y en fracción del eje): así no
# puede pisar ni las barras ni la leyenda, sea cual sea la escala de los datos
from matplotlib.transforms import blended_transform_factory
axB.text(RAM_GB * 0.985, 0.42, f"RAM de la PC ({RAM_GB:.0f} GB)", color=ROJO,
         fontsize=6.8, ha="center", va="center", rotation=90,
         transform=blended_transform_factory(axB.transData, axB.transAxes))
axB.set_yticks(list(y))
axB.set_yticklabels(orden)
axB.invert_yaxis()
axB.set_xlim(0, max(RAM_GB * 1.08, res.arbol.max() * 1.15))
axB.set_xlabel("Pico de RAM (GB)")
axB.set_title("Pico de RAM por etapa", loc="left")
axB.grid(axis="x", alpha=0.25, lw=0.5)
axB.set_axisbelow(True)
axB.legend(frameon=False, loc="lower right", fontsize=6.8)

for ax, letra in ((axA, "a"), (axB, "b")):
    ax.text(-0.16, 1.04, letra, transform=ax.transAxes, fontweight="bold", fontsize=10)

fig.tight_layout()
fig.savefig(SALIDA, bbox_inches="tight")

# --- chequeo de solapamiento de rotulos ---
r = fig.canvas.get_renderer()
ticks = {t for ax in fig.axes for t in ax.get_xticklabels() + ax.get_yticklabels()}
tx = [(t, t.get_window_extent(r)) for t in fig.findobj(mpl.text.Text)
      if t.get_text().strip() and t.get_visible()]
# se comparan TODOS los pares, incluidos los textos de las leyendas; solo se excluyen
# los pares tick-contra-tick, que matplotlib ya separa por su cuenta
ov = [(a.get_text()[:24], b.get_text()[:24])
      for i, (a, ba) in enumerate(tx) for b, bb in tx[i + 1:]
      if ba.overlaps(bb) and not (a in ticks and b in ticks)]
assert not ov, f"rótulos superpuestos: {ov}"
print(f"{SALIDA} escrita | solapamientos: {ov if ov else 'ninguno'}")
print(f"total de reloj de la corrida: {det.wall_s.sum()/3600:.2f} h")
