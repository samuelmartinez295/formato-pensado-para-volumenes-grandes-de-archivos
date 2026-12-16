"""Lanzador mínimo para medir la memoria de un programa en Linux y macOS.

    python -I -S lanzador.py <archivo_memoria> <programa> [argumentos...]

En Linux, ru_maxrss cuenta también la memoria del proceso que hizo fork antes del exec. Si el
programa medido se lanzara directamente desde la comparativa, heredaría como mínimo la memoria
de Python con todos sus datos cargados (unos 90 MB). Este lanzador ocupa unos pocos MB, así que
el pico medido es el del programa. Escribe el pico en KB en <archivo_memoria> y sale con el
mismo código que el programa.
"""
import os
import sys

archivo, orden = sys.argv[1], sys.argv[2:]
pid = os.fork()
if pid == 0:
    try:
        os.execvp(orden[0], orden)
    finally:
        os._exit(127)
_, estado, uso = os.wait4(pid, 0)
with open(archivo, "w") as fh:
    fh.write(str(uso.ru_maxrss))
sys.exit(os.waitstatus_to_exitcode(estado))
