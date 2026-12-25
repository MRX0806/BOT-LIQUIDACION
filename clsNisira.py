import time
import pyperclip
import win32con
import ctypes
import win32gui
import comtypes
import re
from pywinauto import Application, Desktop, keyboard, mouse
from pywinauto.controls.uiawrapper import UIAWrapper
from pywinauto.keyboard import send_keys
from pywinauto.timings import wait_until
from datetime import datetime
from clsConfig import clsConfig
from clsClientes import clsClientes
from log import log

class clsNisira(clsConfig):
    def __init__(self):
        super().__init__()

    # ============================================================
    # SESIÓN, VENTANAS Y ERRORES
    # ============================================================
    def fnObtenerWinNisira(self):
        ventanas = Desktop(backend="win32").windows(title_re=r".*nisira.*DON RICARDO*")
        if not ventanas:
            return None

        principal = next((w for w in ventanas if self._ventana_activa(w)), ventanas[0])
        for w in ventanas:
            if w.handle == principal.handle:
                continue
            try:
                log.info("Cerrando ventana duplicada de Nisira...")
                w.close()
                time.sleep(1)
            except Exception:
                pass
        return principal

    def fnAbrirAplication(self):
        log.info("Abriendo Nisira")
        while True:
            try:
                winADR = self.fnObtenerWinNisira()
                if winADR is not None:
                    self._enfocar_seguro(winADR)
                    log.info("Nisira ya está logueado.")
                    return winADR

                ventana = Desktop(backend="uia").window(title_re=r".*NISIRA ERP.*")
                if ventana.exists(timeout=3):
                    log.info("Nisira ya está abierto en Login. Se ingresarán las credenciales.")
                    self._enfocar_seguro(ventana)
                else:
                    log.info("Nisira no está abierto. Iniciando aplicación...")
                    Application(backend="win32").start(cmd_line=self.wRuta, work_dir=self.dir)
                    time.sleep(3)
                    ventana = Desktop(backend="uia").window(title_re=r".*NISIRA ERP.*")
                    ventana.wait("exists visible", timeout=30)

                #cbobdatos = ventana.child_window(title="cbobdatos", control_type="ComboBox")
                #cbobdatos.set_focus()
                #cbobdatos.type_keys("{DOWN 3}")
                #self.fnValidar(cbobdatos, "enter")
                #time.sleep(1)

                login = ventana.child_window(title="Ingreso - password", control_type="Window")
                if not login.exists(timeout=10):
                    winADR = self.fnObtenerWinNisira()
                    if winADR is not None:
                        return winADR
                    raise Exception("No se encontró la ventana de login.")

                usuario = login.child_window(control_type="Edit", found_index=1)
                password = login.child_window(control_type="Edit", found_index=0)
                btn_aceptar = login.child_window(title=" Aceptar", control_type="Button")

                log.info("Ingresando usuario y contraseña")
                self.fnValidar(usuario, "click")
                self.fnValidarCampo(usuario, self.wUsuario)

                self.fnValidar(password, "click")
                self.fnValidarCampo(password, self.wClave)

                btn_aceptar.set_focus()
                send_keys("{SPACE}")
                time.sleep(2)

                winADR = self.fnObtenerWinNisira()
                if winADR is None:
                    raise Exception("Nisira se cerró o no inició después del login.")

                self._enfocar_seguro(winADR)
                log.info("Ingreso correctamente")
                return winADR

            except Exception as e:
                log.error("ERROR fnAbrirAplication: " + str(e))
                winADR = self.fnObtenerWinNisira()
                if winADR is not None:
                    log.info("Nisira ya se encuentra logueado.")
                    return winADR

                try:
                    ventana = Desktop(backend="uia").window(title_re=r".*NISIRA ERP.*")
                    if ventana.exists(timeout=3):
                        log.warning("Nisira sigue abierto en Login. No se abrirá otra instancia.")
                        time.sleep(2)
                        continue
                except Exception:
                    pass

                log.warning("Nisira no está abierto. Se volverá a intentar.")
                time.sleep(2)

    def fnValidarErrorCriticoNisira(self):
        try:
            pidNisira = self._obtener_pid_nisira()
            if pidNisira is None:
                return False

            excluidos = {"nisira erp", "ingreso - password"}
            patrones = (
                "mensaje del sistema",
                "error del sistema",
                "control de licencias",
                "control de asistencia",
                "sqlstate",
                "no se encuentra el alias",
                "desenlazando objeto",
                "expiró el tiempo de espera",
                "expiro el tiempo de espera",
                "error de conexión",
                "error de conexion",
                "error",
                "inicio de sesión en microsoft sql server"
            )

            for w in Desktop(backend="uia").windows():
                try:
                    if w.process_id() != pidNisira:
                        continue
                    titulo = w.window_text().lower()
                    if titulo in excluidos or "packing list" in titulo or "edicion packing list" in titulo:
                        continue

                    texto = " ".join(c.window_text() for c in w.descendants() if c.window_text().strip()).lower()
                    if any(p in f"{titulo} {texto}" for p in patrones):
                        log.error("Diálogo crítico de Nisira detectado: " + w.window_text())
                        try:
                            btn = w.child_window(title_re=".*Aceptar.*|.*OK.*|.*Sí.*|.*Yes.*", control_type="Button")
                            btn.click_input()
                        except Exception:
                            self._enfocar_seguro(w)
                            send_keys("{ENTER}")
                        time.sleep(1)
                        self.fnCerrarNisiraForzado()
                        return True
                except Exception:
                    pass
        except Exception as e:
            log.error("Error validando diálogo crítico Nisira: " + str(e))
        return False

    def fnCerrarNisiraForzado(self):
        try:
            ventanas = Desktop(backend="win32").windows(title_re=r".*nisira.*DON RICARDO*")
            for w in ventanas:
                try:
                    log.info("Cerrando Nisira...")
                    app = Application(backend="win32").connect(handle=w.handle)
                    app.kill()
                    time.sleep(2)
                except Exception as e:
                    log.error("No se pudo cerrar una ventana Nisira: " + str(e))
        except Exception as e:
            log.error("Error cerrando Nisira: " + str(e))

    def fnMaximizarVentana(self, win):
        try:
            ventana = win.wrapper_object()
            hwnd = ventana.handle
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
            time.sleep(0.5)
            win32gui.ShowWindow(hwnd, win32con.SW_MAXIMIZE)
            time.sleep(1)
            return ventana
        except Exception as e:
            log.error(f"No se pudo maximizar la ventana: {str(e)}")
            return win

    def fnAceptarMensajeSistema(self, winADR_uia=None, timeout=15):
        if winADR_uia is None:
            winADR_uia = Desktop(backend="uia").window(title_re=r".*nisira.*DON RICARDO*")
        inicio = time.time()
        while time.time() - inicio < timeout:
            try:
                winMensaje = next(c for c in winADR_uia.descendants() if c.window_text().lower() == "mensaje del sistema")
                next(c for c in winMensaje.descendants() if c.window_text() == "Aceptar").click_input()
                return
            except Exception:
                time.sleep(0.5)
        log.warning("No apareció el mensaje del sistema.")

    def fnSiMensajeSistema(self, winADR_uia=None, timeout=15):
        winADR_uia = Desktop(backend="uia").window(title_re=r".*nisira.*DON RICARDO*")
        inicio = time.time()
        while time.time() - inicio < timeout:
            try:
                winMensaje = next(c for c in winADR_uia.descendants() if c.window_text().lower() == "mensaje del sistema")
                next(c for c in winMensaje.descendants() if c.window_text().lower() == "si").click_input()
                return
            except Exception:
                time.sleep(0.5)
        log.info("No apareció el mensaje del sistema.")

    # ============================================================
    # NAVEGACIÓN Y PANTALLAS DE LIQUIDACIÓN
    # ============================================================
    def fnModuloLiquidacion(self, winADR):
        winADR_uia = Desktop(backend="uia").window(title_re=r".*nisira.*DON RICARDO*")
        try:
            winModuloUIA = winADR_uia.child_window(title_re=r".*Liquidación de Ventas Exterior - lst_liqventasexterior.*", class_name="nisira9c000000")
            if winModuloUIA.wait("visible", timeout=10):
                winModuloUIA.set_focus()
                log.info("Liquidacion de Ventas Exterior del modulo GESTION DE VENTAS está abierto.")
                return winModuloUIA
        except Exception:
            pass

        log.info("Abriendo Modulo")
        while True:
            try:
                winADR.set_focus()
                winADR.type_keys("%M")
                time.sleep(2)

                log.info("Seleccionando Modulos -> Gestion de Ventas")
                winADR.type_keys("{DOWN 2}")
                self.fnValidar(winADR, "enter")
                time.sleep(1)

                winUIA = Desktop(backend="uia").window(handle=winADR.handle)
                if not winUIA.child_window(title="VENTAS", control_type="Button").exists(timeout=5):
                    raise Exception("No se seleccionó correctamente el módulo VENTAS")
                break
            except Exception as e:
                log.error("ERROR módulo: " + str(e))
                if self.fnValidarErrorCriticoNisira():
                    raise Exception("Nisira cerrado por error crítico")
                winADR = self.fnObtenerWinNisira() or self.fnAbrirAplication()
                time.sleep(1)

        log.info("Abriendo Movimientos")
        while True:
            try:
                winADR.set_focus()
                send_keys("%")
                send_keys("{RIGHT 2}")
                self.fnValidar(winADR, "enter")
                time.sleep(1)

                log.info("Seleccionando Movimientos -> Liquidacion de ventas")
                winADR.type_keys("{DOWN 2}")
                self.fnValidar(winADR, "enter")
                time.sleep(1)

                winModuloUIA = winADR_uia.child_window(title_re=r".*Liquidación de Ventas Exterior - lst_liqventasexterior.*", class_name="nisira9c000000")
                winModuloUIA.wait("visible", timeout=10)
                winModuloUIA.set_focus()
                return winModuloUIA
            except Exception as e:
                log.error("ERROR Liquidacion de Ventas: " + str(e))
                time.sleep(1)

    def fnModuloRegistrarLiquidacion(self):
        for _ in range(3):
            try:
                log.info("Abriendo ventana de registro de Liquidación de Ventas Exterior")
                winADR = Desktop(backend="uia").window(title_re=r".*nisira.*DON RICARDO.*")
                time.sleep(2)

                winADR.set_focus()
                winADR.type_keys("^n")
                time.sleep(2)

                winModuloUIA = winADR.child_window(title_re=r".*Liquidación de Ventas Exterior - edt_liqventasexterior.*", class_name="nisira9c000000")
                if winModuloUIA.exists(timeout=20):
                    winModuloUIA.set_focus()
                    winModuloUIA = self.fnMaximizarVentana(winModuloUIA)
                    log.info("Liquidacion del módulo Gestion de Ventas está abierto.")
                    return winModuloUIA
                log.warning("No se encontró la ventana Edición de Liquidacion.")
            except Exception as e:
                log.error(f"Error al abrir el módulo de Liquidacion: {e}")
        return None

    def fnCerrarEdicionLiquidacionUpd(self):
        try:
            ventanas = []
            win32gui.EnumChildWindows(win32gui.GetDesktopWindow(), lambda h, _: ventanas.append(h) if "Liquidación de Ventas Exterior - edt_liqventasexterior" in win32gui.GetWindowText(h) else None, None)
            if not ventanas:
                log.info("No hay ventanas de Liquidación de Ventas Exterior abiertas.")
                return True

            for hwnd in ventanas:
                try:
                    if not win32gui.IsWindow(hwnd) or not win32gui.IsWindowVisible(hwnd):
                        continue
                    winLiqui = Desktop(backend="win32").window(handle=hwnd).wrapper_object()
                    winLiqui.set_focus()
                    winLiqui.type_keys("^q")
                    try:
                        wait_until(5, 0.5, lambda h=hwnd: not win32gui.IsWindow(h))
                        log.info("Ventana de Liquidación de Ventas Exterior cerrada correctamente.")
                    except TimeoutError:
                        log.warning("No se pudo confirmar el cierre de la ventana de Liquidación de Ventas Exterior.")
                except Exception as e:
                    log.warning(f"Error cerrando la ventana de liquidación: {e}")
            return True
        except Exception as e:
            log.error(f"Error al cerrar Liquidación de Ventas Exterior: {e}")
            return False

    def fnAplicarFiltroCliente(self, winModulo, cliente):
        winADR = None
        try:
            log.info(f"Abriendo filtro para buscar el cliente Destino - {cliente}")
            winFiltro = None
            for intento in range(5):
                try:
                    winModulo.set_focus()
                    arrFiltro = []
                    win32gui.EnumChildWindows(win32gui.GetDesktopWindow(), lambda h, _: arrFiltro.append(h) if win32gui.GetWindowText(h) == "Buscar" else None, None)
                    if arrFiltro and wait_until(60, 0.5, lambda: win32gui.IsWindowVisible(arrFiltro[0])):
                        winFiltro = Desktop(backend="win32").window(handle=arrFiltro[0]).wrapper_object()
                        winFiltro.set_focus()
                        log.info("¡Ventana de búsqueda localizada con éxito!")
                        break
                    log.warning(f"No se abrió el filtro. Intento {intento + 1}/5")
                except Exception as e:
                    log.warning(f"Error buscando el filtro: {e}")
            else:
                raise Exception("No se pudo abrir el filtro después de 5 intentos")

            time.sleep(2)
            winFiltro.set_focus()
            winADR = Desktop(backend="uia").window(title_re=r".*nisira.*DON RICARDO.*")
            campo_ingresar_dato = winADR.child_window(control_type="Edit", found_index=0)
            campo_ingresar_dato.set_focus()
            time.sleep(1)

            winFiltro.type_keys("^a")
            winFiltro.type_keys(str(cliente), with_spaces=True)
            time.sleep(0.5)

            self._tab_y_enter(winFiltro, 1)
            time.sleep(0.5)
            self._tab_y_enter(winFiltro, 2)
            self.fnAceptarMensajeSistema(winADR)
        except Exception as ex:
            self.fnAceptarMensajeSistema(winADR)
            log.error("ERROR: " + str(ex))

    def fnIngresarInputFactura(self, winUIA, inputFac, data):
        winUIA.set_focus()
        inputFac.double_click_input()
        time.sleep(0.5)
        inputFac.type_keys("^a")
        inputFac.type_keys("{BACKSPACE}")
        inputFac.type_keys(data.strip())
        time.sleep(1)

    def fnValidarNisiraAbierto(self, pFechaDesde, pFechaHasta):
        try:
            winADR_uia = Desktop(backend="uia").window(title_re=".*nisira AGRICOLA DON RICARDO S.A.C.*")
            if not winADR_uia.exists(timeout=10):
                raise Exception("Nisira no está abierto")
            self.fnCerrarEdicionLiquidacionUpd()

            winModuloUIA = winADR_uia.child_window(title_re=r".*Liquidación de Ventas Exterior - lst_liqventasexterior.*", class_name="nisira9c000000")
            if not winModuloUIA.exists(timeout=10):
                raise Exception("Packing List no está abierto")
            self.fnIngresarFechasBusqueda(winModuloUIA, pFechaDesde, pFechaHasta)
            return winADR_uia, winModuloUIA

        except Exception as e:
            log.error("Nisira cerrado o Packing List no disponible. Reabriendo...")
            log.error("Detalle: " + str(e))
            winADR = self.fnAbrirAplication()
            self.fnCerrarEdicionLiquidacionUpd()
            winModuloUIA = self.fnModuloLiquidacion()

            winADR_uia = Desktop(backend="uia").window(title_re=".*nisira AGRICOLA DON RICARDO S.A.C.*")
            self.fnIngresarFechasBusqueda(winModuloUIA, pFechaDesde, pFechaHasta)
            return winADR_uia, winModuloUIA
        
    # ============================================================
    # PROCESOS DE LIQUIDACIÓN EN NISIRA
    # ============================================================
    def fnCabeceraLiquidacion(self, winEditLiqui, labels, edits, data):
        try:
            objListCodPlanta = self.fnExecutarAPI_GET("ConceptoGastoExterior", "GetCodigosPlanta")['detail']
            wPlanta = str(data.get('planta', '')).strip().upper()
            pCodigoPlanta = next( ( str(item.get('codigo', '')).strip() for item in (objListCodPlanta or []) if str(item.get('planta', '')).strip().upper() == wPlanta ), '' )

            for _ in range(3):
                if not pCodigoPlanta:
                    log.error(f"No se encontro el cogido de la planta a partir de su abreviatura [{data['planta']}]")
                    self.fnEnviarCorreoSkyros("MONITOREO LQUIDACION - ERROR DE NOMBRE PLANTA", f"La abreviatura de la planta es distinta al bot [{data['planta']}]", "Enviar el nombre correcto de la planta")
                    return False

                log.info("Ingresando Sucursal")
                while True:
                    pInputSucursal = self.fnIngresarDatoValidado(winEditLiqui, labels, edits, "Sucursal", pCodigoPlanta, "vertical")
                    if pInputSucursal == pCodigoPlanta:
                        log.info(f"Se asigno la Sucursal: {pCodigoPlanta}")
                        time.sleep(1)
                        break
                    time.sleep(1)

                log.info("Ingresando Cliente Destino")
                for _ in range(3):
                    try:
                        winEditLiqui.set_focus()
                        botones_busca = [b for b in winEditLiqui.descendants(control_type="Button") if b.window_text().lower() == "btnbusca"]
                        if botones_busca:
                            winEditLiqui.set_focus()
                            botones_busca[0].click_input()
                            self.fnAplicarFiltroCliente(winEditLiqui, data['cliente'].replace(',',''))
                            if self.fnRetornarTotalDiferencia(labels, edits, "cliente") != "":
                                log.info(f"Se asigno el Cliente: {data['cliente']}")
                                time.sleep(1)
                                break
                    except Exception:
                        time.sleep(1)

                '''log.info("Ingresando Nro de Despacho")
                while True:
                    self.fnIngresarDatoValidado(winEditLiqui, labels, edits, "Nro. Embarque", data["nro_despacho"][-3:])
                    if self.fnRetornarTotalDiferencia(labels, edits, "Nro. Embarque") == data["nro_despacho"][-3:]:
                        log.info(f"Se asigno el Nro de Embarque: {data['nro_despacho'][-3:]}")
                        time.sleep(1)
                        break
                    time.sleep(1)

                log.info("Ingresando Nro de Contenedor")
                while True:
                    self.fnIngresarDatoValidado(winEditLiqui, labels, edits, "Referencia Embarque", data["contenedor"])
                    if self.fnRetornarTotalDiferencia(labels, edits, "Referencia Embarque") == data["contenedor"]:
                        log.info(f"Se asigno el Nro de Contenedor: {data['contenedor']}")
                        time.sleep(1)
                        break
                    time.sleep(1)'''

                log.info("Ingresando Moneda")
                objListMonxCli = self.fnExecutarAPI_GET("ConceptoGastoExterior", "GetMonedaXCliente")['detail']
                pCliente = str(data.get('cliente', '')).strip().upper()
                pCodigoMoneda = next( ( str(item.get('codigo_moneda', '')).strip() for item in (objListMonxCli or []) if str(item.get('cliente', '')).strip().upper() == pCliente ), '' )

                if not pCodigoMoneda:
                    log.error(f"No se encontro el cogido de la Moneda a partir del cliente [{data['cliente']}]")
                    self.fnEnviarCorreoSkyros("MONITOREO LQUIDACION - ERROR DE TIPO DE MONEDA", f"El cliente [{data['cliente']}] no tienen el codigo de moneda correcto", "Revisar el tipo de moneda.")
                    return False

                while True:
                    pInputMoneda = self.fnValidandoSinBuscar(winEditLiqui, labels, edits, "Moneda", pCodigoMoneda)
                    if pInputMoneda == pCodigoMoneda:
                        log.info(f"Se asigno el Tipo de Moneda: {pCodigoMoneda}")
                        time.sleep(1)
                        break
                    time.sleep(1)
                
                while True:
                    ctrlFechaLiquidado = self.fecha_liquidado( labels, edits)
                    fecha_formateada = datetime.fromisoformat(data["fecha_recepcion_liq"]).strftime("%d/%m/%Y %H:%M:%S")
                    winEditLiqui.set_focus()
                    
                    ctrlFechaLiquidado.click_input()
                    ctrlFechaLiquidado.type_keys("^a{BACKSPACE}")
                    time.sleep(1)
                    
                    ctrlFechaLiquidado.type_keys(str(fecha_formateada), with_spaces=True)
                    time.sleep(1)

                    inputFechaLiquidado = ctrlFechaLiquidado.legacy_properties().get("Value")
                    if inputFechaLiquidado == fecha_formateada:
                        break
                    time.sleep(1)

                break
        except Exception:
            log.exception("Ocurrio un error...")
        finally:
            log.info("Se completo el llenado de la cabecera")
            time.sleep(2)

    def fecha_liquidado(self, labels, edits):
        wLblItem = next(l for l in labels if "FECHA LIQUIDADO" in str(l.get("texto", "")).upper())
        wRight = wLblItem["right"]
        wMidY = wLblItem["mid_y"]

        wCandidatos = []
        for e in edits:
            if isinstance(e, dict):
                wLeft = e.get("left")
                wTop = e.get("top")
                wBottom = e.get("bottom")
                wCtrl = e.get("ctrl") or e.get("control") or e.get("element")
                wEditMidY = e.get("mid_y")
                if wEditMidY is None and wTop is not None and wBottom is not None:
                    wEditMidY = (wTop + wBottom) // 2
                #finif
            else:
                wRect = e.rectangle()
                wLeft = wRect.left
                wTop = wRect.top
                wBottom = wRect.bottom
                wCtrl = e
                wEditMidY = (wRect.top + wRect.bottom) // 2
            #finif

            if wCtrl is None or wLeft is None or wEditMidY is None:
                continue
            #finif

            # Misma altura y a la derecha del label, pero dentro de un rango razonable en X (evita controles lejanos de otra columna)
            if abs(wEditMidY - wMidY) <= 12 and wRight <= wLeft <= (wRight + 350):
                if wCtrl.is_visible() and wCtrl.is_enabled():
                    wCandidatos.append((wLeft, wCtrl))
                #finif
            #finif
        #finfor

        wCandidatos.sort(key=lambda x: x[0])
        return wCandidatos[0][1] if wCandidatos else None
    
    def fnDetalleFactura(self, winEditLiqui, data):
        try:
            log.info("Ingresando Detalles de la Factura")
            winEditLiqui.set_focus()
            winListaDocumentos = None

            for _ in range(3):
                try:
                    self.fnAsegurarDesktopActivo()
                    winEditLiqui.set_focus()
                    x_bus, y_bus = self.punto_dinamico_ventana(winEditLiqui, 200, 350)

                    # Clic inicial para enfocar la grilla
                    self.fnAsegurarDesktopActivo()
                    winEditLiqui.click_input(coords=(x_bus, y_bus))
                    time.sleep(2)

                    self.fnCtrlEspeciales(winEditLiqui, "INSERT")
                    time.sleep(2)

                    self.fnAsegurarDesktopActivo()
                    winEditLiqui.set_focus()
                    send_keys("{F2}")
                    time.sleep(5)

                    winADR = Desktop(backend="win32").window(title_re=r".*DON RICARDO.*")
                    winListaDocumentos = winADR.child_window(class_name="nisira9c000000", title="Lista de Documentos Pendientes - aux_aplicacion", backend="uia")
                    time.sleep(5)
                    if winListaDocumentos.exists():
                        break
                    time.sleep(1)
                except Exception:
                    pass

            if winListaDocumentos:
                winListaDocumentosUIA = Desktop(backend="uia").window(handle=winListaDocumentos.element_info.handle)
                winListaDocumentosUIA.set_focus()

                arrFactura = data["nro_factura"].replace("FAC", "").replace('-', '').strip().split()
                txtTipoDocumento = winListaDocumentosUIA.child_window(auto_id="", control_type="Edit", found_index=4)
                txtSerieDocumento = winListaDocumentosUIA.child_window(auto_id="", control_type="Edit", found_index=2)
                txtNumeroDocumento = winListaDocumentosUIA.child_window(auto_id="", control_type="Edit", found_index=3)
                btnFiltro = winListaDocumentosUIA.child_window(title="btnfiltro", control_type="Button")
                btnAceptar = winListaDocumentosUIA.child_window(title="Aceptar", control_type="Button")

                self.fnIngresarInputFactura(winListaDocumentosUIA, txtTipoDocumento, "FAC")
                self.fnIngresarInputFactura(winListaDocumentosUIA, txtSerieDocumento, arrFactura[0])
                self.fnIngresarInputFactura(winListaDocumentosUIA, txtNumeroDocumento, arrFactura[1])

                winListaDocumentosUIA.set_focus()
                btnFiltro.double_click_input()
                time.sleep(1)

                winListaDocumentosUIA.set_focus()
                btnAceptar.double_click_input()
                time.sleep(1)
            else:
                log.warning("No se abrio La lista de documentos pendientes")
        except Exception as e:
            log.exception(f"Ocurrio un error... {e}")
        finally:
            log.info("Se completo el ingreso de la Factura...")
            time.sleep(2)

    def fnDetalleProducto(self, winEditLiqui, objDescripcion):
        try:
            oClientes = clsClientes()
            log.info("Seleccionando pestaña - Producto")
            detalle_items = objDescripcion.get('detalle_item', [])

            self.fnAsegurarDesktopActivo()
            winEditLiqui.set_focus()
            x_bus, y_bus = self.punto_dinamico_ventana(winEditLiqui, 300, 530)
            winEditLiqui.click_input(coords=(x_bus, y_bus))
            time.sleep(0.5)

            winEditLiqui.set_focus()
            x_ini, y_ini = self.punto_dinamico_ventana(winEditLiqui, 100, 580)
            winEditLiqui.click_input(coords=(x_ini, y_ini))
            for _ in range(10):
                winEditLiqui.set_focus()
                keyboard.send_keys("{PGUP}")
                time.sleep(0.1)

            keyboard.send_keys("^{HOME}")
            time.sleep(0.5)

            wTotalFilasUsadas, wTotalFilasNisira = 0, 0
            if 'SUN BELLE' in objDescripcion['cliente']:
                wTotalFilasFacturas = len(objDescripcion['detalle_item'])
                wTotalFilasUsadas, wTotalFilasNisira = oClientes.cliente_sunbelle( self, winEditLiqui, objDescripcion  )
            elif 'FAIRCONNECTION' in objDescripcion['cliente']:
                wTotalFilasFacturas = len(objDescripcion['descripciones_fairconnection']) + len(objDescripcion['detalle_item'])
                wTotalFilasUsadas, wTotalFilasNisira = oClientes.cliente_fairconnection( self, winEditLiqui, objDescripcion  )
            else:
                wTotalFilasFacturas = len(objDescripcion['detalle_item'])
                wTotalFilasUsadas, wTotalFilasNisira = oClientes.cliente_preciofijo( self, winEditLiqui, objDescripcion  )

            if wTotalFilasUsadas != 0 and wTotalFilasUsadas != wTotalFilasNisira:
                log.info( f"Filas reales ingresadas: {wTotalFilasUsadas}")

                pMensajeCorreo = (
                        f"Se encontro una inconsistencia entre los items mostrados en nisira y los proporcionados en la factura.<br>"
                        f"Cantidad de filas ingresadas: {wTotalFilasUsadas}<br>"
                        f"Cantidad de filas en Nisira: {wTotalFilasNisira}<br>"
                        f"Cantidad de filas en Factura: {wTotalFilasFacturas}"
                )        
                self.fnEnviarCorreoSkyros( "BOT NISIRA LIQUIDACION", pMensajeCorreo, f"Revisar la liquidacion con el Nro Despacho {objDescripcion['nro_despacho']}" )

            # finfor
            return True
        except Exception as e:
            log.exception(f"Ocurrio un error en detalle producto: {e}")
            return False
        finally:
            log.info("Apartado Productos realizado correctamente...")
            time.sleep(1)

    def fnDetalleGastoExterior(self, winEditLiqui, arrData):
        try:
            gastos_ext = arrData.setdefault('detalle_gasto_exterior', [])
            existentes = {str(g.get('descripcion') or '').strip().upper() for g in gastos_ext}

            for item in arrData.get('detalle_item') or []:
                desc_item = str(item.get('descripcion') or '').upper()
                for concepto in ('FLETE', 'SEGURO'):
                    if concepto in desc_item and concepto not in existentes:
                        gastos_ext.append({'descripcion': concepto, 'valor_total': item.get('total')})
                        existentes.add(concepto)

            objListCodGasto = self.fnExecutarAPI_GET("ConceptoGastoExterior", "GetCodigosGasto")['detail']
            log.info("Ingresando Detalle [Gastos Exterior]")

            winEditLiqui.set_focus()
            self.fnAsegurarDesktopActivo()
            x_bus, y_bus = self.punto_dinamico_ventana(winEditLiqui, 480, 510)
            winEditLiqui.click_input(coords=(x_bus, y_bus))
            time.sleep(0.3)

            for _ in range(5):
                keyboard.send_keys("{PGUP}")
                time.sleep(0.1)
            #finfor

            keyboard.send_keys("^{HOME}")
            time.sleep(0.3)

            y_base = 580
            alto_fila = 20
            fila_idx = 0

            x, y = self.punto_dinamico_ventana(winEditLiqui, 100, y_base)
            winEditLiqui.set_focus()
            self.fnAsegurarDesktopActivo()
            winEditLiqui.click_input(coords=(x, y))
            
            wMapaConceptos = { str(item.get("concepto", "")).strip().upper(): item for item in (objListCodGasto or []) }
            arrDetalleUnificado = []
            for data in arrData.get("detalle_gasto_exterior", []):
                wDescripcion = str(data.get("descripcion", "")).strip().upper()
                wConceptoInfo = wMapaConceptos.get(wDescripcion, {})
                wCodigo = str(wConceptoInfo.get("codigo", "")).strip()
                arrDetalleUnificado.append({
                    **data,
                    "id": wConceptoInfo.get("id"),
                    "concepto": wConceptoInfo.get("concepto", wDescripcion),
                    "codigo": wCodigo,
                    "_orden": int(wCodigo) if wCodigo.isdigit() else float("inf")
                })
            #finfor
            arrDetalleUnificado.sort(key=lambda x: x["_orden"])
            y_actual = y_base

            for i, data in enumerate(arrDetalleUnificado):
                pCodigoDetalle = data["codigo"]
                nMonto = float(data.get("valor_total") or 0)
                
                while True:
                    x_cod, y_cod = self.punto_dinamico_ventana(winEditLiqui, 100, y_actual)
                    winEditLiqui.set_focus()
                    self.fnAsegurarDesktopActivo()
                    winEditLiqui.click_input(coords=(x_cod, y_cod))
                    time.sleep(0.15)

                    pCodigoNisira = ""
                    for _ in range(5):
                        try:
                            self.fnCtrlLiquidacion(winEditLiqui, "AC")
                            time.sleep(0.15)
                            pCodigoNisira = pyperclip.paste().strip()
                            if pCodigoNisira.isdigit():
                                break
                            #finif
                            winEditLiqui.set_focus()
                            keyboard.send_keys("{TAB}")
                            time.sleep(0.15)
                        except Exception:
                            pass
                    #finfor

                    bCoincide = (pCodigoNisira == pCodigoDetalle) or ( pCodigoNisira.isdigit()  and pCodigoDetalle.isdigit() and int(pCodigoNisira) == int(pCodigoDetalle) )
                    if bCoincide:
                        break
                    #finif

                    if pCodigoNisira.isdigit() and pCodigoDetalle.isdigit():
                        if int(pCodigoNisira) > int(pCodigoDetalle):
                            y_actual -= alto_fila
                            fila_idx = max(0, fila_idx - 1)
                            if y_actual < y_base:
                                y_actual = y_base
                                fila_idx = 0
                            #finif
                        else:
                            y_actual += alto_fila
                            fila_idx += 1
                        #finif
                    else:
                        y_actual += alto_fila
                        fila_idx += 1
                    #finif

                    if y_actual >= 800:
                        y_actual = y_base
                        for _ in range(5):
                            winEditLiqui.set_focus()
                            keyboard.send_keys("{DOWN}")
                            time.sleep(0.2)
                        #finfor
                    #finif
                #finwhile

                log.info(f"Fila {i + 1} validada correctamente: [{data['descripcion']}] (monto={nMonto}, fila_idx={fila_idx})")
                self.fnCtrlLiquidacion(winEditLiqui, "TAB")
                keyboard.send_keys(str(data["valor_total"]))
                keyboard.send_keys("{ENTER}")
                time.sleep(1)

                if nMonto > 0:
                    x_dist, y_dist = self.punto_dinamico_ventana(winEditLiqui, 580, y_actual)
                    winEditLiqui.set_focus()
                    self.fnAsegurarDesktopActivo()
                    winEditLiqui.click_input(coords=(x_dist, y_dist))
                    time.sleep(0.3)

                    winEditLiqui.set_focus()
                    keyboard.send_keys("p")
                    keyboard.send_keys("{ENTER}")
                    time.sleep(0.2)

                    keyboard.send_keys("{TAB 2}")
                    time.sleep(0.3)
                else:
                    log.info(f"Fila {i + 1} sin monto ({nMonto}): se omite asignación de Peso.")
                #finif
            #finfor
        except Exception as e:
            log.exception(f"Ocurrio un error en Detalle Gasto Exterior: {e}")
        finally:
            log.info("Se completo el ingreso de Gasto Exterior...")
            time.sleep(1)
    
    def fnDetalleGastosRelacionados(self, winEditLiqui, arrData):
        try:
            log.info("Ingresando Detalle [Gastos Relacionados]")
            self.fnAsegurarDesktopActivo()
            winEditLiqui.set_focus()
            x_bus, y_bus = self.punto_dinamico_ventana(winEditLiqui, 480, 530 )
            winEditLiqui.click_input(coords=(x_bus, y_bus))
            time.sleep(0.5)

            x, y = 400, 580
            self.fnAsegurarDesktopActivo()
            winEditLiqui.set_focus()
            winEditLiqui.click_input(coords=(x, y))
            self.fnCtrlEspeciales(winEditLiqui, "INSERT")

            for data in arrData.get("detalle_gasto_relacionados", []):
                self.fnAsegurarDesktopActivo()
                winEditLiqui.set_focus()
                winEditLiqui.click_input(coords=(300, y))
                time.sleep(1)

                for campo, log_msg in (
                    (str(data["operador"]).strip(), "Ingresando RUC operador"),
                    (str(data["factura_operacion"]).strip(), "Ingresando Nro Factura"),
                    (str(data["monto_factura"]).strip(), "Ingresando Monto Total"),
                ):
                    log.info(log_msg)
                    self.fnCtrlLiquidacion(winEditLiqui)
                    keyboard.send_keys(campo)
                    self.fnCtrlLiquidacion(winEditLiqui, "TAB")
        except Exception as e:
            log.exception(f"Ocurrio un error en Detalle Gastos Relacionados: {e}")
        finally:
            log.info("Se completo el ingreso de Gastos Relacionados...")
            time.sleep(1)

    # ============================================================
    # HELPERS INTERNOS
    # ============================================================
    def fn_contar_filas_grdproductos(self, win_wrapper, nombre_tabla: str = "grdproductos") -> int:
        def _buscar(el):
            if el.control_type == "Table" and el.name == nombre_tabla:
                return el
            for c in el.children():
                r = _buscar(c)
                if r is not None:
                    return r
            return None

        tbl = _buscar(win_wrapper.element_info)
        if not tbl:
            return 0

        view = next((c for c in tbl.children() if c.control_type == "Table" and c.name == "View 1"), tbl)
        filas = [UIAWrapper(c) for c in view.children() if c.control_type == "Custom"]

        reales = 0
        for f in filas:
            for d in [f] + f.descendants():
                try:
                    ptr = d.element_info.element.GetCurrentPattern(10002)
                    if ptr:
                        vp = ptr.QueryInterface(comtypes.gen.UIAutomationClient.IUIAutomationValuePattern)
                        if (vp.CurrentValue or "").strip():
                            reales += 1
                            break
                except Exception:
                    pass
        return reales
    
    def fnIngresarFechasBusqueda(self, winLiquidacion, pFechaDesde, pFechaHasta):
        winLiquidacion.wait("visible", timeout=10)
        winLiquidacion.set_focus()

        edits = winLiquidacion.descendants(control_type="Edit")
        edits_fecha = [e for e in edits if e.is_enabled() and e.rectangle().top < 220]

        if len(edits_fecha) < 2:
            raise Exception("No se encontraron campos de fecha")

        txtDesde = edits_fecha[-2]
        txtHasta = edits_fecha[-1]
        btnActualizar = winLiquidacion.child_window(title="Actualizar", control_type="Button")
        self.fnActualizarFecha(txtDesde, pFechaDesde)
        self.fnActualizarFecha(txtHasta, pFechaHasta)
        self.fnValidar(btnActualizar, "click")
        time.sleep(2)

    def fnAplicarFiltroDocumento(self, win, pDocumento ):
        def fnAbrirFiltro(win_modulo):
            for intento in range(5):
                try:
                    win_modulo.set_focus()
                    send_keys("^f")
                    time.sleep(2)

                    arr_filtro = []
                    win32gui.EnumChildWindows(
                        win32gui.GetDesktopWindow(),
                        lambda h, _: arr_filtro.append(h)
                        if win32gui.IsWindow(h) and win32gui.GetWindowText(h) == "Aplicar Filtro - filtro"
                        else None,
                        None,
                    )

                    if arr_filtro:
                        hwnd = int(arr_filtro[-1])
                        if wait_until(10, 0.5, lambda: win32gui.IsWindowVisible(hwnd)):
                            win_filtro = Desktop(backend="win32").window(handle=hwnd).wrapper_object()
                            win_filtro.set_focus()
                            return win_filtro, hwnd

                    log.warning(f"No se abrió el filtro. Intento {intento + 1}/5")
                except Exception as e:
                    log.warning(f"Error buscando el filtro: {e}")

            raise Exception("No se pudo abrir el filtro después de 5 intentos")

        try:
            log.info(f"Aplicando filtros por UIA -> Documento: '{pDocumento}'")
            _, hwnd_filtro = fnAbrirFiltro(win)

            win_uia = Desktop(backend="uia").window(handle=hwnd_filtro)
            win_uia.wait("exists visible enabled", timeout=5)
            win_uia.set_focus()
            
            titulos_cbo = [
                el.name
                for el in win_uia.element_info.descendants()
                if el.control_type == "ComboBox"
                and "cbo_campo" in f"{el.name or ''} {el.automation_id or ''}".lower()
                and el.name
            ]

            cbo_campo = win_uia.child_window(title=titulos_cbo[0], control_type="ComboBox")
            txt_valor = win_uia.child_window(title="H", control_type="Edit")
            btn_where = win_uia.child_window(title="Cmd_Where", control_type="Button")
            btn_aceptar = win_uia.child_window(title="Aceptar", control_type="Button")
            
            win_uia.set_focus()
            cbo_campo.click_input()
            time.sleep(0.2)
            send_keys("{HOME}")
            time.sleep(0.2)

            cont = 0
            while True:
                wOpcionSeleccionada = cbo_campo.selected_text()
                if wOpcionSeleccionada == "DOCVENTA":
                    send_keys("{ENTER}")
                    break
                #finif

                send_keys("{DOWN}")
                time.sleep(0.25)

                cont += 1
                if cont > 7:
                    cont = 0
                    cbo_campo.click_input()
                    time.sleep(0.2)
                    send_keys("{HOME}")
                    time.sleep(0.2)
                #finif

                time.sleep(0.5)
            #finwhile

            txt_valor.click_input()
            time.sleep(0.2)
            send_keys("{END}+{HOME}{BACKSPACE}{BACKSPACE}")
            txt_valor.click_input()
            pDocumento = pDocumento.rsplit(' ', 1)[0] + '-' + pDocumento.rsplit(' ', 1)[1]
            send_keys(f"{str(pDocumento)}", with_spaces=True)
            time.sleep(0.3)

            btn_where.click_input()
            time.sleep(0.5)
            
            btn_aceptar.click_input()
            time.sleep(1)

            log.info("Filtros de fecha y documento aplicados correctamente.")
            return True

        except Exception as e:
            log.error(f"Error aplicando filtros por UIA: {e}")
            try:
                send_keys("{ESC}")
            except Exception:
                pass
            return False
    
    def _ventana_activa( self, win):
        try:
            return win.is_visible() and win.is_enabled()
        except Exception:
            return False

    def _enfocar_seguro( self, win):
        try:
            win.set_focus()
        except Exception:
            pass

    def _tab_y_enter(self, win, tabs):
        for _ in range(tabs):
            win.set_focus()
            win.type_keys("{TAB}")
            time.sleep(0.5)
        win.set_focus()
        win.type_keys("{ENTER}")
        time.sleep(0.5)

    def _obtener_pid_nisira(self):
        winADR = self.fnObtenerWinNisira()
        if winADR is not None:
            return winADR.process_id()

        ventana = Desktop(backend="uia").window(title_re=".*NISIRA ERP.*")
        ventana.wait("visible", timeout=30)
        ventanaLogin = ventana.child_window(title="Ingreso - password", control_type="Window")
        if not ventanaLogin.exists(timeout=10):
            return None
        return ventanaLogin.process_id()

    def _homologar_y_cortar_kg(self, texto: str, homologaciones: list[dict]) -> tuple[str, str]:
        if not texto:
            return "", ""

        limpio = re.sub(r"\s+", " ", texto.upper()).strip()
        p_completo_match = ""

        reglas_ordenadas = sorted(
            (r for r in homologaciones if str(r.get("estado", "1")) == "1"),
            key=lambda r: len(str(r.get("pAbreviatura", "")).strip()),
            reverse=True,
        )

        for regla in reglas_ordenadas:
            origen = str(regla.get("pAbreviatura", "")).strip().upper()
            destino = str(regla.get("pCompleto", "")).strip().upper()
            if not origen or not destino:
                continue

            patron_inicio = r"^" + r"\s+".join(re.escape(p) for p in origen.split()) + r"(?=\s|$)"
            if re.search(patron_inicio, limpio):
                p_completo_match = destino
                limpio = re.sub(patron_inicio, lambda m: destino, limpio, count=1).strip()
                break

        # Servicios de tu tabla: sin KG, devuelven su homologación completa
        es_servicio = bool(re.search(r"\b(FLETE|SEGURO|SEGUROS)\b", p_completo_match))
        if es_servicio:
            return p_completo_match, p_completo_match

        # Productos: corta hasta '<numero>KG' para empatar con Nisira
        match_kg = re.search(r"^(.*?\d+(?:\.\d+)?\s*KG)\b", limpio)
        if match_kg:
            cortado = re.sub(r"(\d+(?:\.\d+)?)\s+KG\b", r"\1KG", match_kg.group(1)).strip()
            return cortado, limpio

        return (p_completo_match or limpio).strip(), limpio.strip()

    def _buscar_item_detalle(self, detalle_items: list[dict], desc_nisira_kg: str, ids_usados: set) -> dict | None:
        for it in detalle_items:
            if it.get("id") in ids_usados:
                continue
            desc_json_kg, _ = self._homologar_y_cortar_kg(it.get("descripcion", ""), [])
            if desc_nisira_kg and desc_json_kg and desc_nisira_kg == desc_json_kg:
                return it
        return None

    def _homologar_y_cortar_c_size(self, texto: str,  homologaciones: list[dict], des_completo_nisira:str = "", size: str = "") -> tuple[str, str]:
        if not texto:
            return "", ""

        limpio = re.sub(r"\s+", " ", texto.upper()).strip()
        p_completo_match = ""

        reglas_ordenadas = sorted(
            (r for r in homologaciones if str(r.get("estado", "1")) == "1"),
            key=lambda r: len(str(r.get("pAbreviatura", "")).strip()),
            reverse=True,
        )

        for regla in reglas_ordenadas:
            origen = str(regla.get("pAbreviatura", "")).strip().upper()
            destino = str(regla.get("pCompleto", "")).strip().upper()
            if not origen or not destino:
                continue

            patron_inicio = r"^" + r"\s+".join(re.escape(p) for p in origen.split()) + r"(?=\s|$)"
            if re.search(patron_inicio, limpio):
                p_completo_match = destino
                limpio = re.sub(patron_inicio, lambda m: destino, limpio, count=1).strip()
                break

        # Servicios: sin calibre, devuelven su homologación completa
        es_servicio = bool(re.search(r"\b(FLETE|SEGURO|SEGUROS)\b", p_completo_match))
        if es_servicio:
            return p_completo_match, p_completo_match

        # Productos: corta hasta 'C<size>' (ej. C1X, C1, C2, C3) para empatar con Nisira
        w_size = re.escape(size.strip().upper()) if size else r"(?:1X|2X|[1-9])"
        match_c_size = re.search(rf"^(.*?\bC\s*{w_size})\b", des_completo_nisira)
        if match_c_size:
            cortado = re.sub(rf"\bC\s*({w_size})\b", r"C\1", match_c_size.group(1)).strip()
            return cortado, limpio

        return (p_completo_match or limpio).strip(), limpio.strip()

    def _buscar_item_detalle_especial( self, homologaciones, detalle_items: list[dict], desc_nisira_c_size: str, des_completo_nisira: str, ids_usados: set) -> dict | None:
        
        for it in detalle_items:
            if it.get("id") in ids_usados:
                continue
            size = it.get("size", "")
            idBuscador = it.get("variety") or it.get("descripcion")
            desc_json_c_size, _ = self._homologar_y_cortar_c_size( idBuscador, homologaciones, des_completo_nisira, size=size )
            if desc_nisira_c_size and desc_json_c_size and (desc_nisira_c_size == desc_json_c_size or desc_json_c_size in desc_nisira_c_size):
                return it
        return None

    def fnAsegurarDesktopActivo(self):
        user32 = ctypes.windll.user32
        user32.OpenInputDesktop.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
        user32.OpenInputDesktop.restype = ctypes.c_void_p
        user32.CloseDesktop.argtypes = [ctypes.c_void_p]
        user32.CloseDesktop.restype = ctypes.c_int

        hdesk_input = user32.OpenInputDesktop(0, False, 0x0183)
        if hdesk_input:
            user32.CloseDesktop(hdesk_input)
            return True
        return False