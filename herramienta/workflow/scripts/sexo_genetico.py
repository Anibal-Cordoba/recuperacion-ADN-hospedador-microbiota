#!/usr/bin/env python3
"""Predice el sexo genetico de UNA muestra a partir de idxstats, sin alinear
ni calcular nada nuevo -- lecturas y largo de chrX/chrY/autosomas ya estan en
el archivo que usa resumen_muestra.py.

Metrica primaria -- razon Y:X (C13): una mujer (XX)
tiene 2 copias de X y 0 de Y, un hombre (XY) tiene 1 de cada uno -- normalizando
por el largo de cada cromosoma (chrX y chrY no miden lo mismo), la densidad de
lecturas en chrY deberia ser ~0 en mujeres y notablemente mayor en hombres.
Referencia: PMID 40763378 (DOI 10.1016/j.forsciint.2025.112585, Forensic Sci
Int 2025). UMBRAL_RAZON_Y_X = 0.34 es el umbral de deteccion (-b0/b1) del
modelo de regresion logistica de ese trabajo, que alcanzo >92% de exactitud
sobre metagenomas fecales de 626 individuos, con cuatro protocolos de
extraccion de ADN y configuraciones de secuenciacion tanto pareada como simple.

OJO -- el umbral solo se transfiere tal cual si las regiones pseudoautosomicas
PAR1 y PAR2 del cromosoma Y estan enmascaradas en la referencia. PAR1/PAR2 son
identicas entre X e Y: si NO estan enmascaradas, una muestra XX recibe lecturas
en chrY provenientes del PAR y razon_y_x tiene un piso por encima de cero, lo
que puede empujar una muestra al lado equivocado del corte. Verificacion
empirica pendiente: mirar la distribucion de razon_y_x en las muestras de sexo
declarado femenino -- si estan pegadas a cero, el PAR esta enmascarado y 0.34
se aplica directo; si se agrupan en un valor claramente distinto de cero, ese
es el piso y el umbral hay que recalibrarlo sobre estos datos, declarando el
valor final.

Metrica de respaldo -- razon X:autosomas (Rx): espera ~1.0 en XX y ~0.5 en XY,
porque una persona XX tiene dos copias de X por cada juego diploide de
autosomas y una XY tiene una. Su ventaja es que NO usa el cromosoma Y en
absoluto, asi que es inmune al problema de PAR descrito arriba, y por eso sirve
de metrica de respaldo si razon_y_x no separa limpio los dos grupos. Metodo
adaptado a baja cobertura: PMID 32107273 (DOI 10.1534/g3.119.400833, G3 2020),
validado sobre genomas de baja cobertura de 15 individuos de sexo conocido.
razon_y_x sigue siendo la metrica primaria y sexo_predicho se calcula solo a
partir de ella; razon_x_auto se reporta pero NO decide la prediccion.

Uso: python sexo_genetico.py <idxstats.txt> <muestra> <salida.tsv>
"""
import sys

UMBRAL_RAZON_Y_X = 0.34

# lista explicita, no por descarte -- ver CAMBIO 2: sumar por descarte metería
# decoys y contigs no ubicados (GL/KI/KZ, "_random", "_alt", "chrUn") en el
# denominador y distorsionaria la razon. Acepta ambas convenciones de nombre.
AUTOSOMAS = {f"chr{i}" for i in range(1, 23)} | {str(i) for i in range(1, 23)}

fi, m, salida = sys.argv[1:4]

lecturas_x = largo_x = lecturas_y = largo_y = 0
lecturas_autosomas = largo_autosomas = 0
for ln in open(fi):
    c = ln.split("\t")
    if len(c) < 4:
        continue
    nombre, largo, n = c[0], int(c[1]), int(c[2])
    if nombre == "chrX":
        lecturas_x, largo_x = n, largo
    elif nombre == "chrY":
        lecturas_y, largo_y = n, largo
    elif nombre in AUTOSOMAS:
        lecturas_autosomas += n
        largo_autosomas += largo

densidad_x = lecturas_x / largo_x if largo_x else 0
densidad_y = lecturas_y / largo_y if largo_y else 0
razon_y_x = densidad_y / densidad_x if densidad_x else float("inf") if densidad_y else 0
sexo_predicho = "XY" if razon_y_x >= UMBRAL_RAZON_Y_X else "XX"

densidad_autosomas = lecturas_autosomas / largo_autosomas if largo_autosomas else 0
razon_x_auto = densidad_x / densidad_autosomas if densidad_autosomas else 0

fila = [m, lecturas_x, largo_x, lecturas_y, largo_y, densidad_x, densidad_y, razon_y_x, sexo_predicho,
        lecturas_autosomas, largo_autosomas, densidad_autosomas, razon_x_auto]
with open(salida, "w") as f:
    f.write("\t".join(str(x) for x in fila) + "\n")
