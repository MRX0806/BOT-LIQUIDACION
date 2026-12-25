# Autor: Brisa Flores
# Fecha: 23/10/2026

import time
import warnings
from datetime import datetime, timedelta
from pywinauto.keyboard import send_keys
from clsNisira import clsNisira
from log import log
warnings.filterwarnings("ignore", message="32-bit application should be automated using 32-bit Python*")

def fnProcesoGeneral( oClase ):
    winADR = None
    cerrarNisira = False

    try:
        objListado = oClase.fnExecutarAPI_GET("ConceptoGastoExterior", "GetLiquidacionIE")
        liquidaciones = objListado.get("detail") or []

        if not liquidaciones:
            log.info("No existen liquidaciones pendientes para procesar.")
            return True
        
        #log.info("Activando el proceso para el modulo - PRODUCCION")
        #oClase.upd_estado_bot("liquidacion", "EN EJECUCION", "El bot se encuentra en ejecucion.")

        winADR = oClase.fnAbrirAplication()
        cerrarNisira = True
        winLiquidacion = oClase.fnModuloLiquidacion(winADR)

        for data in liquidaciones:
            try:
                oClase.fnSaltoLinea()
                log.info( f"Procesando liquidacion Cliente [{data['cliente']}] - Nro Despacho [{data['nro_despacho']}]")
                hoy = datetime.today()
                wFechaDesde = (hoy.replace(day=1) - timedelta(days=1)).replace(day=1).strftime("%d/%m/%Y")
                wFechaHasta = hoy.strftime("%d/%m/%Y")

                winADR, winLiquidacion = oClase.fnValidarNisiraAbierto(wFechaDesde, wFechaHasta)
                fecha = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
                oClase.fnAplicarFiltroDocumento( winLiquidacion, data['nro_factura'] )

                grid = winLiquidacion.child_window(title="O_grid1", control_type="Table")
                grid.wait("visible", timeout=5)
                grid.set_focus()

                objFilas = [fila for fila in grid.descendants(control_type="Custom") if fila.window_text().isdigit()]
                objFilas = oClase.fnRetornarFilas(objFilas)
                if objFilas:
                    log.info(f"Liquidacion ya existe {data['nro_factura']}")
                    oClase.fnActualizarEstadoLiquidacion(data["id"], "R", fecha)
                    continue

                log.info("Obteniendo controles")
                winEditLiqui = oClase.fnModuloRegistrarLiquidacion()
                labels, edits = oClase.obtener_controles_formulario(winEditLiqui)

                oClase.fnCabeceraLiquidacion(winEditLiqui, labels, edits, data)
                oClase.fnDetalleFactura(winEditLiqui, data)
                oClase.fnDetalleProducto(winEditLiqui, data)
                oClase.fnDetalleGastoExterior(winEditLiqui, data)
                time.sleep(1)

                if oClase.fnValidarErrorCriticoNisira():
                    oClase.fnEnviarCorreoSkyros( "BOT NISIRA LIQUIDACION", 'Se encontro un error critico de nisira', "Revisar el servidor 107", 'ERROR')
                    return False

                winEditLiqui.set_focus()
                winEditLiqui.type_keys("^w")
                oClase.fnSiMensajeSistema()
                time.sleep(2)

                if oClase.fnValidarErrorCriticoNisira():
                    oClase.fnEnviarCorreoSkyros( "BOT NISIRA LIQUIDACION", 'Se encontro un error critico de nisira', "Revisar el servidor 107", 'ERROR')
                    return False

                log.info("Cerrando Edicion Liquidacion")
                oClase.fnCerrarEdicionLiquidacionUpd()
                oClase.fnActualizarEstadoLiquidacion(data["id"], "F", fecha)
            except:
                log.exception('Ocurrio un error inesperdo...')
        return True
    except Exception as e:
        log.exception(f"Error durante el proceso liquidacion - {e}")
        oClase.fnEnviarCorreoSkyros( "BOT NISIRA LIQUIDACION", 'Se encontro un error critico de nisira', "Revisar el servidor 107", 'ERROR')
        return False
    finally:
        if cerrarNisira:
            try:
                time.sleep(1)
                oClase.fnCerrarNisiraForzado()
                log.info("Se ejecutó el cierre de Nisira.")
            except Exception:
                log.exception("No se pudo cerrar Nisira correctamente.")

if __name__ == "__main__":
    nisira = clsNisira()
    fnProcesoGeneral(nisira)