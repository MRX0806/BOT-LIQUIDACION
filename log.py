import logging
import os
from datetime import datetime

def fnCrearLog(nombreBot="botLiquidacion"):
    rutaLog = r"C:\ROBOT\LOG"
    os.makedirs(rutaLog, exist_ok=True)

    fechaActual = datetime.now().strftime("%Y-%m-%d")
    archivoLog = os.path.join(rutaLog, f"Log_{nombreBot}_{fechaActual}.log")

    log = logging.getLogger(nombreBot)
    log.setLevel(logging.INFO)

    if log.handlers:
        return log

    formato = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s", datefmt="%d/%m/%Y %H:%M:%S")
    archivoHandler = logging.FileHandler(archivoLog, encoding="utf-8")
    archivoHandler.setFormatter(formato)
    log.addHandler(archivoHandler)

    consolaHandler = logging.StreamHandler()
    consolaHandler.setFormatter(formato)
    log.addHandler(consolaHandler)
    return log

# CREAR LOGGER GLOBAL
log = fnCrearLog()