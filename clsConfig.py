import os
import yaml
import requests
from clsEstandar import clsEstandar
from log import log


class clsConfig(clsEstandar):
    def __init__(self):
        super().__init__()
        with open(r"C:\ROBOT\CONFIG\config.yaml", "r", encoding="utf-8") as f:
            self.aDataConfig = yaml.safe_load(f)

        self.wRutaAPI = self.aDataConfig["api"]["ruta"].strip()
        self.wCopiarCorreo = self.aDataConfig["bots"]["botLiquidacion"].get("copiarCorreo", "").strip()
        self.wParaCorreo = self.aDataConfig["bots"]["botLiquidacion"].get("paraCorreo", "").strip()

        self.dir = self.aDataConfig["nisira"]["dir"].strip()
        self.wRuta = self.aDataConfig["nisira"]["ruta"].strip()
        self.wUsuario = self.aDataConfig["nisira"]["user"].strip()
        self.wClave = self.aDataConfig["nisira"]["pwd"].strip()
        self.wRutafile = self.aDataConfig["nisira"]["rutafile"].strip()

    # ============================================================
    # API
    # ============================================================
    def fnExecutarAPI_GET(self, pNombreApi, pFuncionApi, pDataGet=None):
        return requests.get(url=f"{self.wRutaAPI}{pNombreApi}/{pFuncionApi}", params=pDataGet or {}).json()

    def fnExecutarAPI_POST(self, pNombreApi, pFuncionApi, pDataPost):
        return requests.post(url=f"{self.wRutaAPI}{pNombreApi}/{pFuncionApi}", json=pDataPost, headers={"Accept": "*/*", "Content-Type": "application/json"}).json()

    def fnExecutarAPI_PUT(self, pNombreApi, pFuncionApi, pDataPut=None):
        return requests.put(url=f"{self.wRutaAPI}{pNombreApi}/{pFuncionApi}", json=pDataPut or {}).json()

    def fnEnviarCorreoSkyros(self, pAsunto, pMensajePrincipal, pAccionRequerida, tipo = 'WARNING'):
        jsonCorreo = {
            "to": self.wParaCorreo,
            "cc": self.wCopiarCorreo,
            "ccoo": "",
            "asunto": pAsunto,
            "tituloHeader": pAsunto,
            "mensajePrincipal": pMensajePrincipal,
            "accionRequerida": pAccionRequerida,
            "detalleTecnico": "",
            "tipoNotificacion": tipo,
            "base64": None,
            "nroRecibo": None,
            "nroRuc": None,
            "nroSolicitud": None,
            "nroExpediente": None,
            "fechaDoc": None,
            "fechaPago": None,
            "usuario": None,
            "contrasenia": None,
        }
        rptaCorreo = self.fnExecutarAPI_POST("Correo", "SendEmail", jsonCorreo)
        log.info(rptaCorreo.get("message", ""))

    def fnActualizarEstadoLiquidacion(self, pId, pEstado, pFecha):
        try:
            fnJsonEstado = {
                                "pIntCod": 1,
                                "id": pId,
                                "estado": pEstado,
                                "fecha": pFecha,
                                "pIdItem": 0,
                                "pDescripcion": ""
                            }
            self.fnExecutarAPI_PUT("ConceptoGastoExterior", "UpdEstadoLiquidacion", fnJsonEstado)
            log.info("Se actualizo el estado exitosamente")
        except Exception as e:
            log.error("ERROR: " + str(e))

    def fnActualizarDescripcion(self, cod, pId, pIntItem, pDescripcion):
        try:
            fnJsonDescripcion = {
                                "pIntCod": cod,
                                "id": pId,
                                "pIdItem": pIntItem,
                                "pDescripcion": pDescripcion,
                                "estado": "",
                                "fecha": None,
                                
                            }
            self.fnExecutarAPI_PUT("ConceptoGastoExterior", "UpdEstadoLiquidacion", fnJsonDescripcion)
            log.info("Se actualizo el estado exitosamente")
        except Exception as e:
            log.error("ERROR: " + str(e))

    # ============================================================
    # CATÁLOGOS / TRANSFORMACIÓN DE DATOS
    # ============================================================
    def fnRetornarCodigoPlanta(self, planta):
        plantas = {
            "PY": "002",
            "PD": "003",
            "PT": "014",
            "PM": "026",
            "CH": "062",
        }
        return plantas.get(planta, "")

    def enriquecer_detalle_gasto(self, json_data):
        mapeo_codigos_gasto = {
                                "FLETE"                 : "001",
                                "COMISION"              : "002",
                                "RESELECCION"           : "003",
                                "REBATE"                : "004",
                                "OTROS"                 : "005",
                                "SEGURO"                : "006",
                                "PHD"                   : "007",
                                "DEMURRAGE"             : "008",
                                "INLAND"                : "009",
                                "HANDLING"              : "010",
                                "PREMIUMS-FAIR FOR LIFE": "011",
                                "REEMPAQUE"             : "012",
                                "COMISION BANCARIA"     : "013",
                                "TARIFF USA"            : "014",
                                "IMPUESTOS (VAT)"       : "015",
                                "CONTROL DE CALIDAD"    : "016",
                                "COLD STORAGE FEES"     : "017"
                            }

        for gasto in json_data.get("detalle_gasto_exterior", []):
            desc = gasto.get("descripcion", "").strip().upper()
            if desc in mapeo_codigos_gasto:
                gasto["codigo"] = mapeo_codigos_gasto[desc]

        if "detalle_gasto_exterior" in json_data:
            json_data["detalle_gasto_exterior"] = sorted(json_data["detalle_gasto_exterior"], key=lambda x: x.get("codigo", "999"))

        return json_data
