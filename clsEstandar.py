import time
from pywinauto import Desktop, keyboard
from pywinauto.keyboard import send_keys
from log import log

class clsEstandar:
    def __init__(self):
        self.existe = True

    def fnSaltoLinea( self ):
        print("\n" )

    def fnValidar(self, input_ctrl, tipo, timeout=50):
        tiempo = 0
        while tiempo <= timeout:
            try:
                if tipo == "click":
                    input_ctrl.click_input()
                if tipo == "enter":
                    input_ctrl.type_keys("{ENTER}")
                return True
            except Exception:
                time.sleep(1)
            finally:
                tiempo += 1
        return False

    def fnActualizarFecha(self, pCampo, pNuevoCampo):
        while True:
            try:
                if pCampo.get_value() != pNuevoCampo:
                    pCampo.set_focus()
                    pCampo.click_input()
                    time.sleep(0.5)
                    send_keys("^a")
                    time.sleep(0.5)
                    send_keys("{BACKSPACE}")
                    time.sleep(0.5)
                    send_keys(pNuevoCampo, with_spaces=True)
                    time.sleep(0.5)
                else:
                    break
            except Exception:
                pass
    
    def fnRetornarFilas(self, objFilas):
        filas_con_data = []
        for fila in objFilas:
            valores = []
            for ctrl in fila.descendants():
                try:
                    valor = ctrl.get_value()
                except Exception:
                    valor = ctrl.window_text()
                valor = str(valor).strip()
                if valor and valor not in ["Text1", "O_checkbox1"]:
                    valores.append(valor)
            if valores:
                filas_con_data.append(fila)
        return filas_con_data
    
    def fnValidarCampo(self, campo, texto):
        while True:
            try:
                campo.type_keys(texto, with_spaces=True)
                if campo.get_value() == texto:
                    break
                campo.set_edit_text("")
            except Exception as e:
                log.warning("Error ingresando campo: " + str(e))
                ventana = Desktop(backend="uia").window(title_re=".*NISIRA ERP.*")
                login = ventana.child_window(title="Ingreso - password", control_type="Window")
                if not ventana.exists(timeout=1) or not login.exists(timeout=1):
                    raise Exception("Nisira se cerró abruptamente durante el ingreso de credenciales")

                if self.fnValidarErrorCriticoNisira():
                    raise Exception("Nisira cerrado por error crítico")

                try:
                    campo.set_edit_text("")
                except Exception:
                    raise Exception("El control del login perdió su referencia")
            finally:
                time.sleep(1)

    def fnCtrlLiquidacion(self, win, tipo=""):
        try:
            win.set_focus()
            if tipo == "":
                keyboard.send_keys("^a")
                time.sleep(0.2)
                keyboard.send_keys("{BACKSPACE}")
                time.sleep(0.2)
            elif tipo == "TBSP":
                keyboard.send_keys("{TAB}")
                time.sleep(0.2)
                keyboard.send_keys("^a")
                time.sleep(0.2)
                keyboard.send_keys("{BACKSPACE}")
                time.sleep(0.2)
            elif tipo == "TAB":
                keyboard.send_keys("{TAB}")
                time.sleep(0.2)
            elif tipo == "AC":
                keyboard.send_keys("^a")
                time.sleep(0.1)
                keyboard.send_keys("^c")
                time.sleep(0.2)
            elif tipo == "TAC":
                keyboard.send_keys("{TAB}")
                time.sleep(0.2)
                keyboard.send_keys("^a")
                time.sleep(0.1)
                keyboard.send_keys("^c")
                time.sleep(0.2)
            elif tipo == "TENTER":
                keyboard.send_keys("{TAB}")
                time.sleep(0.2)
                keyboard.send_keys("{ENTER}")
                time.sleep(0.2)
        except Exception:
            pass

    def fnCtrlEspeciales(self, win, tipo=""):
        try:
            if tipo == "INSERT":
                win.set_focus()
                win.type_keys("^{INSERT}")
                time.sleep(2)
            elif tipo == "ENTER":
                win.set_focus()
                keyboard.send_keys("{ENTER}")
                time.sleep(2)
        except Exception:
            pass

    def obtener_controles_formulario(self, winEdit):
        labels, edits = [], []
        for ctrl in winEdit.descendants():
            try:
                tipo = ctrl.element_info.control_type
                rect = ctrl.rectangle()
                if tipo in ["Text", "Static"]:
                    texto = ctrl.window_text().strip()
                    if not texto:
                        continue
                    labels.append({
                        "texto": texto,
                        "left": rect.left,
                        "right": rect.right,
                        "top": rect.top,
                        "bottom": rect.bottom,
                        "mid_y": rect.mid_point().y,
                    })
                elif tipo == "Edit":
                    edits.append({
                        "ctrl": ctrl,
                        "left": rect.left,
                        "right": rect.right,
                        "top": rect.top,
                        "bottom": rect.bottom,
                        "mid_y": rect.mid_point().y,
                    })
            except Exception:
                continue
        return labels, edits

    def buscar_label_para_edit(self, edit_info, labels, tolerancia_y=10):
        candidatos = []
        edit_left = edit_info["left"]
        edit_mid_y = edit_info["mid_y"]

        for label in labels:
            if abs(label["mid_y"] - edit_mid_y) > tolerancia_y:
                continue
            if label["right"] > edit_left:
                continue
            distancia = edit_left - label["right"]
            candidatos.append((distancia, label["texto"]))

        if not candidatos:
            return None
        return min(candidatos, key=lambda x: x[0])[1]

    def fnObtenerControlesPorLabel(self, labels, edits, pLabel, modo="horizontal", posicion=None, tolerancia_y=10):
        arrResultado = []
        oLabel = next((o for o in labels if o["texto"].strip().lower() == pLabel.strip().lower()), None)
        if not oLabel:
            return None if posicion is not None else []

        for edit_info in edits:
            if modo == "horizontal":
                label = self.buscar_label_para_edit(edit_info, labels, tolerancia_y)
                if label != pLabel:
                    continue
            elif modo == "vertical":
                if edit_info["top"] < oLabel["bottom"]:
                    continue
                if abs(edit_info["left"] - oLabel["left"]) > 100:
                    continue

            arrResultado.append({
                "ctrl": edit_info["ctrl"],
                "id": edit_info["ctrl"].element_info.automation_id,
                "left": edit_info["left"],
                "top": edit_info["top"],
                "mid_y": edit_info["mid_y"],
            })

        arrResultado.sort(key=lambda x: (x["mid_y"], x["left"]))
        if posicion is not None:
            return arrResultado[posicion] if 0 <= posicion < len(arrResultado) else None
        return arrResultado

    def fnIngresarDatoValidado(self, winModuloUIA, labels, edits, pBuscar, pTexto, modo="horizontal", pPosicion=0):
        try:
            winModuloUIA.set_focus()
            oDatoRetornar = self.fnObtenerControlesPorLabel(labels, edits, pBuscar, modo=modo, posicion=pPosicion)
            if not oDatoRetornar:
                log.warning(f"No se encontró el campo: {pBuscar}, posición: {pPosicion}")
                return False

            ctrl = oDatoRetornar["ctrl"]
            if not ctrl.is_visible() or not ctrl.is_enabled():
                log.warning(f"El campo {pBuscar} no está visible o habilitado")
                return False

            ctrl.click_input()
            ctrl.type_keys("^a")
            ctrl.type_keys("{BACKSPACE}")
            time.sleep(1)

            ctrl.type_keys(str(pTexto), with_spaces=True)
            ctrl.type_keys("{TAB}")
            time.sleep(0.5)

            try:
                valor_asignado = ctrl.get_value()
            except Exception:
                valor_asignado = ctrl.window_text()
            return str(valor_asignado).strip()
        except Exception as e:
            log.warning(f"Error al ingresar dato en '{pBuscar}': {e}")
            return False

    def fnValidandoSinBuscar(self, winModuloUIA, labels, edits, pBuscar, pTexto, modo="horizontal", pPosicion=0):
        try:
            winModuloUIA.set_focus()
            oDatoRetornar = self.fnObtenerControlesPorLabel(labels, edits, pBuscar, modo=modo, posicion=pPosicion)
            if not oDatoRetornar:
                log.warning(f"No se encontró el campo: {pBuscar}, posición: {pPosicion}")
                return False

            ctrl = oDatoRetornar["ctrl"]
            if not ctrl.is_visible() or not ctrl.is_enabled():
                log.warning(f"El campo {pBuscar} no está visible o habilitado")
                return False

            ctrl.click_input()
            ctrl.type_keys("^a")
            ctrl.type_keys(str(pTexto), with_spaces=True)

            try:
                valor_asignado = ctrl.get_value()
            except Exception:
                valor_asignado = ctrl.window_text()
            return str(valor_asignado).strip()
        except Exception as e:
            log.warning(f"Error al ingresar dato en '{pBuscar}': {e}")
            return False

    def fnRetornarTotalDiferencia(self, labels, edits, nombre_campo):
        try:
            criterio_busqueda = str(nombre_campo).lower().strip()
            for edit_info in edits:
                label = self.buscar_label_para_edit(edit_info, labels)
                if label and criterio_busqueda in str(label).lower().strip():
                    ctrl = edit_info["ctrl"]
                    try:
                        valor = ctrl.get_value()
                    except Exception:
                        valor = ctrl.window_text()
                    return str(valor).strip()
            return ""
        except Exception as ex:
            log.error("ERROR fnRetornarTotalDiferencia : " + str(ex))
            return ""

    def punto_dinamico_ventana(self, win, x_fijo=980, y_fijo=580, ancho_ref=1920, alto_ref=1080, usar_origen_ventana=False):
        rect = win.rectangle()
        ancho_actual = max(1, rect.right - rect.left)
        alto_actual = max(1, rect.bottom - rect.top)

        # Si x_fijo/y_fijo se midieron desde (0,0) de pantalla o desde rect.left/rect.top
        rel_x = (x_fijo - rect.left) if usar_origen_ventana else x_fijo
        rel_y = (y_fijo - rect.top) if usar_origen_ventana else y_fijo

        # Fracción respecto al tamaño de referencia (0.0 a 1.0+ si se sale)
        fx = max(0.0, min(1.0, rel_x / max(1, ancho_ref)))
        fy = max(0.0, min(1.0, rel_y / max(1, alto_ref)))

        # Mapear proporcionalmente al tamaño actual de la ventana
        x_calc = int(rect.left + fx * ancho_actual)
        y_calc = int(rect.top + fy * alto_actual)

        # Asegurar que quede dentro de los límites de la ventana
        x_calc = max(rect.left, min(rect.right - 1, x_calc))
        y_calc = max(rect.top, min(rect.bottom - 1, y_calc))
        return x_calc, y_calc
