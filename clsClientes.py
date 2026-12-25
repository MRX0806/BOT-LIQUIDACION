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
from log import log

class clsClientes(clsConfig):
    def __init__(self):
        super().__init__()

    def cliente_sunbelle( cls, self, winEditLiqui, objDescripcion ):
        try:
            self.fnAsegurarDesktopActivo()
            aCodigosUsados = []
            aTotalItemsNisira = []
            
            winEditLiqui.set_focus()
            x_ini, y_ini = self.punto_dinamico_ventana(winEditLiqui, 100, 580)
            ultimo_codigo_leida = None
            alto_fila = 20
            y_base = 580

            raw_calculos = objDescripcion.get('calculos') or ''
            calculo = raw_calculos.split('|') if raw_calculos else []
            homologaciones = objDescripcion.get('homologacion', [])  # lista de dicts: pBuscar, pHomologacion, estado
            detalle_items = objDescripcion.get('detalle_item', [])
            ids_usados = set()
            y_actual = y_base

            for i in range(len(detalle_items)):
                try:
                    self.fnAsegurarDesktopActivo()
                    winEditLiqui.set_focus()
                    winEditLiqui.click_input(coords=(x_ini, y_ini))
                    time.sleep(0.5)

                    aCodigos = []
                    intentos_fin_grilla = 0
                    intentos_saltos_usados = 0
                    while True:
                        for _ in range(3):
                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            winEditLiqui.click_input(coords=(x_ini, y_actual))
                            self.fnCtrlLiquidacion(winEditLiqui, "AC")
                            codigo_actual = pyperclip.paste().strip()

                            if codigo_actual and len(codigo_actual) == 12:
                                break

                        if codigo_actual and codigo_actual not in aTotalItemsNisira:
                            aTotalItemsNisira.append(codigo_actual)           

                        if codigo_actual in aCodigosUsados:
                            intentos_saltos_usados += 1
                            if intentos_saltos_usados >= len(detalle_items):
                                log.info(f"Todas las filas alcanzables ya fueron usadas - {codigo_actual}")
                                break
                            #finif

                            if y_actual >= 800:
                                y_actual = y_base
                                for _ in range(5):
                                    self.fnAsegurarDesktopActivo()
                                    winEditLiqui.set_focus()
                                    keyboard.send_keys("{DOWN}")
                                    time.sleep(0.2)
                                #finfor
                                self.fnAsegurarDesktopActivo()
                                winEditLiqui.set_focus()
                                winEditLiqui.click_input(coords=(x_ini, y_actual))
                            #finif

                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            keyboard.send_keys("{DOWN}")
                            y_actual += alto_fila
                            time.sleep(0.3)
                            continue
                        #finif

                        if (codigo_actual == ultimo_codigo_leida) or (aCodigos and codigo_actual in aCodigos):
                            intentos_fin_grilla += 1
                            if y_actual >= 800:
                                y_actual = y_base
                                for _ in range(5):
                                    self.fnAsegurarDesktopActivo()
                                    winEditLiqui.set_focus()
                                    keyboard.send_keys("{DOWN}")
                                    time.sleep(0.2)
                                #finfor

                                self.fnAsegurarDesktopActivo()
                                winEditLiqui.set_focus()
                                winEditLiqui.click_input(coords=(x_ini, y_actual))
                            #finif

                            if intentos_fin_grilla >= 3:
                                log.info(f"Fin de grilla o sin cambios - {codigo_actual}")
                                break
                            #finif

                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            keyboard.send_keys("{DOWN}")
                            time.sleep(0.3)
                            y_actual += alto_fila
                            continue
                        #finif

                        intentos_fin_grilla = 0
                        ultimo_codigo_leida = codigo_actual
                        aCodigos.append(codigo_actual)
                        
                        winEditLiqui.set_focus()
                        self.fnAsegurarDesktopActivo()
                        winEditLiqui.click_input(coords=(350, y_actual ))

                        descripcion_actual = ''
                        self.fnAsegurarDesktopActivo()
                        self.fnCtrlLiquidacion(winEditLiqui, "AC")
                        descripcion_actual = pyperclip.paste().strip()

                        desc_nisira_kg, des_completo_nisira = self._homologar_y_cortar_kg(descripcion_actual, homologaciones)
                        log.info(f"Descripción homologada y cortada en KG: '{desc_nisira_kg}'")

                        # 2. Busca el item correspondiente en detalle_item sin repetir usados
                        item = self._buscar_item_detalle(detalle_items, desc_nisira_kg, ids_usados)
                        if not item:
                            log.warning(f"No se encontró item en detalle_item para '{desc_nisira_kg}', bajando fila...")
                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            keyboard.send_keys("{DOWN}")
                            time.sleep(0.3)

                            y_actual += alto_fila
                            if y_actual >= 800:
                                y_actual = y_base
                                for _ in range(5):
                                    self.fnAsegurarDesktopActivo()
                                    winEditLiqui.set_focus()
                                    keyboard.send_keys("{DOWN}")
                                    time.sleep(0.2)
                                #finfor
                            #finif

                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            winEditLiqui.click_input(coords=(x_ini, y_actual))
                            continue

                        # 3. Extrae OZ y calcula importe con el item encontrado
                        match_oz = re.search(r"(\d+(?:\.\d+)?)\s*OZ\b", descripcion_actual, re.IGNORECASE)
                        oz_num = float(match_oz.group(1)) if match_oz else None
                        es_pint_desc = bool(re.search(r"\bPINT\b", descripcion_actual, re.IGNORECASE))

                        pCalculoItem = None
                        coincidencia = None

                        if oz_num is not None:
                            for c in calculo:
                                m_calc = re.search(r"(\d+(?:\.\d+)?)\s*OZ\b", c, re.IGNORECASE)
                                if m_calc and float(m_calc.group(1)) == oz_num:
                                    coincidencia = c
                                    break
                                # Si es 11 OZ en Nisira, permite empatar con el tramo PINT de 'calculo' si no tiene OZ
                                if oz_num == 11.0 and not m_calc and re.search(r"\bPINT\b", c, re.IGNORECASE):
                                    coincidencia = c
                                    break

                        elif es_pint_desc:
                            coincidencia = next( (c for c in calculo if re.search(r"\bPINT\b", c, re.IGNORECASE)), None )

                        if not coincidencia :
                            log.warning(f"Sin tramo de cálculo para '{descripcion_actual}', pasando al siguiente...")
                            break

                        pCalculoItem = coincidencia.split("=", 1)[-1].strip()
                        wImporteLiquidado = item['cantidad'] * float(pCalculoItem)
                        wImporteLiquidadoFormateado = f"{wImporteLiquidado:.2f}"

                        # ASIGNANDO MONTO
                        valor_actual = ''
                        intentos_monto = 0
                        max_intentos_monto = 3
                        while valor_actual != wImporteLiquidadoFormateado and intentos_monto < max_intentos_monto:
                            intentos_monto += 1
                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            winEditLiqui.click_input(coords=(350, y_actual))
                            keyboard.send_keys("{TAB 2}")

                            self.fnCtrlLiquidacion(winEditLiqui)
                            keyboard.send_keys(str(wImporteLiquidadoFormateado))
                            keyboard.send_keys("{ENTER}")
                            time.sleep(1)

                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            winEditLiqui.click_input(coords=(350, y_actual))
                            keyboard.send_keys("{TAB 2}")
                            time.sleep(1)

                            self.fnCtrlLiquidacion(winEditLiqui, "AC")
                            valor_actual = pyperclip.paste().replace(',', '').strip()

                        if valor_actual != wImporteLiquidadoFormateado:
                            log.warning(f"Monto no confirmado en {codigo_actual}: esperado={wImporteLiquidadoFormateado}, actual={valor_actual}")
                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            keyboard.send_keys("{DOWN}")
                            y_actual += alto_fila
                            time.sleep(0.3)
                            continue
                        #finif

                        aCodigosUsados.append(codigo_actual)
                        ids_usados.add(item['id'])
                        self.fnActualizarDescripcion(2, objDescripcion['id'], item['id'], des_completo_nisira)

                        self.fnAsegurarDesktopActivo()
                        winEditLiqui.click_input(coords=(100, y_actual))
                        time.sleep(0.2)

                        self.fnAsegurarDesktopActivo()
                        winEditLiqui.set_focus()
                        keyboard.send_keys("{DOWN}")
                        time.sleep(0.3)
                        break
                    # finWhile
                    
                    y_actual += 20
                    time.sleep(0.3)
                except Exception as e:
                    log.warning(f"Ocurrio un error en detalle producto {i}: {e}")
            # finfor
            return len(aCodigosUsados), len(aTotalItemsNisira)
        except Exception as e:
            log.exception(f"Ocurrio un error en detalle producto: {e}")
            return 0, 0
        finally:
            log.info("Se completo el ingreso de la Descripcion del Producto...")
            time.sleep(1)

    def cliente_preciofijo( cls, self, winEditLiqui, objDescripcion  ):
        try:
            self.fnAsegurarDesktopActivo()
            aCodigosUsados = []
            aTotalItemsNisira = []
            
            winEditLiqui.set_focus()
            x_ini, y_ini = self.punto_dinamico_ventana(winEditLiqui, 100, 580)
            ultimo_codigo_leida = None
            alto_fila = 20
            y_base = 580

            homologaciones = objDescripcion.get('homologacion', [])  # lista de dicts: pBuscar, pHomologacion, estado
            detalle_items = objDescripcion.get('detalle_item', [])
            ids_usados = set()
            y_actual = y_base

            for i in range(len(detalle_items)):
                try:
                    self.fnAsegurarDesktopActivo()
                    winEditLiqui.set_focus()
                    winEditLiqui.click_input(coords=(x_ini, y_actual))
                    time.sleep(0.5)

                    aCodigos = []
                    intentos_fin_grilla = 0
                    intentos_saltos_usados = 0
                    while True:
                        for _ in range(3):
                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            winEditLiqui.click_input(coords=(x_ini, y_actual))
                            self.fnCtrlLiquidacion(winEditLiqui, "AC")
                            codigo_actual = pyperclip.paste().strip()

                            if codigo_actual and len(codigo_actual) == 12:
                                break

                        if codigo_actual and codigo_actual not in aTotalItemsNisira:
                            aTotalItemsNisira.append(codigo_actual) 

                        if codigo_actual in aCodigosUsados:
                            intentos_saltos_usados += 1
                            if intentos_saltos_usados >= len(detalle_items):
                                log.info(f"Todas las filas alcanzables ya fueron usadas - {codigo_actual}")
                                break
                            #finif

                            if y_actual >= 800:
                                y_actual = y_base
                                for _ in range(5):
                                    self.fnAsegurarDesktopActivo()
                                    winEditLiqui.set_focus()
                                    keyboard.send_keys("{DOWN}")
                                    time.sleep(0.2)
                                #finfor
                                self.fnAsegurarDesktopActivo()
                                winEditLiqui.set_focus()
                                winEditLiqui.click_input(coords=(x_ini, y_actual))
                            #finif

                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            keyboard.send_keys("{DOWN}")
                            time.sleep(0.3)
                            y_actual += alto_fila
                            continue
                        #finif

                        if (codigo_actual == ultimo_codigo_leida) or (aCodigos and codigo_actual in aCodigos):
                            intentos_fin_grilla += 1
                            if y_actual >= 800:
                                y_actual = y_base
                                for _ in range(5):
                                    self.fnAsegurarDesktopActivo()
                                    winEditLiqui.set_focus()
                                    keyboard.send_keys("{DOWN}")
                                    time.sleep(0.2)
                                #finfor

                                self.fnAsegurarDesktopActivo()
                                winEditLiqui.set_focus()
                                winEditLiqui.click_input(coords=(x_ini, y_actual))
                            #finif

                            if intentos_fin_grilla >= 3:
                                log.info(f"Fin de grilla o sin cambios - {codigo_actual}")
                                break
                            #finif

                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            keyboard.send_keys("{DOWN}")
                            y_actual += alto_fila
                            time.sleep(0.3)
                            continue
                        #finif

                        intentos_fin_grilla = 0
                        ultimo_codigo_leida = codigo_actual
                        aCodigos.append(codigo_actual)
                        
                        winEditLiqui.set_focus()
                        self.fnAsegurarDesktopActivo()
                        winEditLiqui.click_input(coords=(350, y_actual ))

                        descripcion_actual = ''
                        self.fnAsegurarDesktopActivo()
                        self.fnCtrlLiquidacion(winEditLiqui, "AC")
                        descripcion_actual = pyperclip.paste().strip()

                        desc_nisira_kg, des_completo_nisira = self._homologar_y_cortar_kg(descripcion_actual, homologaciones)
                        log.info(f"Descripción homologada: '{desc_nisira_kg}'")

                        # 2. Busca el item correspondiente en detalle_item sin repetir usados
                        item = self._buscar_item_detalle(detalle_items, desc_nisira_kg, ids_usados)
                        if not item:
                            log.warning(f"No se encontró item en detalle_item para '{desc_nisira_kg}', bajando fila...")
                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            keyboard.send_keys("{DOWN}")
                            y_actual += alto_fila
                            time.sleep(0.3)

                            if y_actual >= 800:
                                y_actual = y_base
                                for _ in range(5):
                                    self.fnAsegurarDesktopActivo()
                                    winEditLiqui.set_focus()
                                    keyboard.send_keys("{DOWN}")
                                    time.sleep(0.2)
                                #finfor
                            #finif

                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            winEditLiqui.click_input(coords=(x_ini, y_actual))
                            continue

                        if ('FLETE' in desc_nisira_kg or 'SEGURO' in desc_nisira_kg):
                            wImporteLiquidado = float(item.get("total") or 0)
                        else:
                            wTotalCantidad = sum(float(item.get("total") or 0) for item in detalle_items)
                            wImporteLiquidado = wTotalCantidad

                        wImporteLiquidadoFormateado = f"{wImporteLiquidado:.2f}"

                        # ASIGNANDO MONTO
                        valor_actual = ''
                        intentos_monto = 0
                        max_intentos_monto = 3
                        while valor_actual != wImporteLiquidadoFormateado and intentos_monto < max_intentos_monto:
                            intentos_monto += 1
                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            winEditLiqui.click_input(coords=(350, y_actual))
                            keyboard.send_keys("{TAB 2}")

                            self.fnCtrlLiquidacion(winEditLiqui)
                            keyboard.send_keys(str(wImporteLiquidadoFormateado))
                            keyboard.send_keys("{ENTER}")
                            time.sleep(1)

                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            winEditLiqui.click_input(coords=(350, y_actual))
                            keyboard.send_keys("{TAB 2}")
                            time.sleep(1)

                            self.fnCtrlLiquidacion(winEditLiqui, "AC")
                            valor_actual = pyperclip.paste().replace(',', '').strip()

                        if valor_actual != wImporteLiquidadoFormateado:
                            log.warning(f"Monto no confirmado en {codigo_actual}: esperado={wImporteLiquidadoFormateado}, actual={valor_actual}")
                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            keyboard.send_keys("{DOWN}")
                            y_actual += alto_fila
                            time.sleep(0.3)
                            continue
                        #finif

                        aCodigosUsados.append(codigo_actual)
                        ids_usados.add(item['id'])
                        self.fnActualizarDescripcion( 2, objDescripcion['id'], item['id'], des_completo_nisira)

                        self.fnAsegurarDesktopActivo()
                        winEditLiqui.click_input(coords=(100, y_actual))
                        time.sleep(0.2)

                        self.fnAsegurarDesktopActivo()
                        winEditLiqui.set_focus()
                        keyboard.send_keys("{DOWN}")
                        time.sleep(0.3)
                        break

                    # finWhile
                    y_actual += 20
                    time.sleep(0.3)
                except Exception as e:
                    log.warning(f"Ocurrio un error en detalle producto {i}: {e}")
            # finfor
            return  len(aCodigosUsados), len(aTotalItemsNisira)
        except Exception as e:
            log.exception(f"Ocurrio un error en detalle producto: {e}")
            return 0, 0
        finally:
            log.info("Se completo el ingreso de la Descripcion del Producto...")
            time.sleep(1)

    def cliente_fairconnection( cls, self, winEditLiqui, objDescripcion  ):
        try:
            self.fnAsegurarDesktopActivo()
            aCodigosUsados = []
            aTotalItemsNisira = []
            
            winEditLiqui.set_focus()
            x_ini, y_ini = self.punto_dinamico_ventana(winEditLiqui, 100, 580)
            ultimo_codigo_leida = None
            alto_fila = 20
            y_base = 580

            homologaciones = objDescripcion.get('homologacion', [])  # lista de dicts: pBuscar, pHomologacion, estado
            detalle_items = objDescripcion.get('detalle_item', [])
            detalle_especial = objDescripcion.get('descripciones_fairconnection', [])
            items_unificados = [ {**item, "size": item.get("size", None), "_origen": "especial"} for item in detalle_especial ] + [ {**item, "_origen": "normal"} for item in detalle_items ]
            ids_usados = set()
            y_actual = y_base

            for i, item in enumerate(items_unificados):
                try:
                    aCodigos = []
                    if y_actual >= 800:
                        y_actual = y_base
                        for _ in range(5):
                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            keyboard.send_keys("{DOWN}")
                            time.sleep(0.2)
                        #finfor
                    #finif

                    self.fnAsegurarDesktopActivo()
                    winEditLiqui.set_focus()
                    winEditLiqui.click_input(coords=(x_ini, y_actual))
                    time.sleep(1)

                    intentos_fin_grilla = 0
                    intentos_saltos_usados = 0
                    while True:
                        for _ in range(3):
                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            winEditLiqui.click_input(coords=(x_ini, y_actual))
                            self.fnCtrlLiquidacion(winEditLiqui, "AC")
                            codigo_actual = pyperclip.paste().strip()

                            if codigo_actual and len(codigo_actual) == 12:
                                break
                            
                        if codigo_actual and codigo_actual not in aTotalItemsNisira:
                            aTotalItemsNisira.append(codigo_actual)        

                        if codigo_actual in aCodigosUsados:
                            intentos_saltos_usados += 1
                            if intentos_saltos_usados >= len(items_unificados):
                                log.info(f"Todas las filas alcanzables ya fueron usadas - {codigo_actual}")
                                break
                            #finif

                            if y_actual >= 800:
                                y_actual = y_base
                                for _ in range(5):
                                    self.fnAsegurarDesktopActivo()
                                    winEditLiqui.set_focus()
                                    keyboard.send_keys("{DOWN}")
                                    time.sleep(0.2)
                                #finfor
                                self.fnAsegurarDesktopActivo()
                                winEditLiqui.set_focus()
                                winEditLiqui.click_input(coords=(x_ini, y_actual))
                            #finif

                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            keyboard.send_keys("{DOWN}")
                            time.sleep(0.3)
                            y_actual += alto_fila
                            continue
                        #finif

                        if (codigo_actual == ultimo_codigo_leida) or (aCodigos and codigo_actual in aCodigos):
                            intentos_fin_grilla += 1
                            if y_actual >= 800:
                                y_actual = y_base
                                for _ in range(5):
                                    self.fnAsegurarDesktopActivo()
                                    winEditLiqui.set_focus()
                                    keyboard.send_keys("{DOWN}")
                                    time.sleep(0.2)
                                #finfor

                                self.fnAsegurarDesktopActivo()
                                winEditLiqui.set_focus()
                                winEditLiqui.click_input(coords=(x_ini, y_actual))
                            #finif

                            if intentos_fin_grilla >= 5:
                                log.info(f"Fin de grilla o sin cambios - {codigo_actual}")
                                break
                            #finif

                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            keyboard.send_keys("{DOWN}")
                            time.sleep(0.3)
                            y_actual += alto_fila
                            continue
                        #finif

                        intentos_fin_grilla = 0
                        ultimo_codigo_leida = codigo_actual
                        aCodigos.append(codigo_actual)
                        
                        winEditLiqui.set_focus()
                        self.fnAsegurarDesktopActivo()
                        winEditLiqui.click_input(coords=(350, y_actual ))

                        descripcion_actual = ''
                        self.fnAsegurarDesktopActivo()
                        self.fnCtrlLiquidacion(winEditLiqui, "AC")
                        descripcion_actual = pyperclip.paste().strip()

                        desc_nisira_kg, des_completo_nisira = self._homologar_y_cortar_c_size(descripcion_actual, homologaciones)
                        log.info(f"Descripción homologada: '{desc_nisira_kg}'")

                        # 2. Busca el item correspondiente en detalle_item sin repetir usados
                        item = self._buscar_item_detalle_especial(homologaciones, items_unificados, desc_nisira_kg, des_completo_nisira, ids_usados )
                        if not item:
                            log.warning(f"No se encontró item en detalle_item para '{desc_nisira_kg}', bajando fila...")
                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            keyboard.send_keys("{DOWN}")
                            time.sleep(0.3)

                            y_actual += alto_fila
                            if y_actual >= 800:
                                y_actual = y_base
                                for _ in range(5):
                                    self.fnAsegurarDesktopActivo()
                                    winEditLiqui.set_focus()
                                    keyboard.send_keys("{DOWN}")
                                    time.sleep(0.2)
                                #finfor
                            #finif
                            
                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            winEditLiqui.click_input(coords=(x_ini, y_actual))
                            continue

                        if item['_origen'] == 'normal':
                            if ('FLETE' in desc_nisira_kg or 'SEGURO' in desc_nisira_kg):
                                wImporteLiquidado = float(item.get("total") or 0)
                            else:
                                wTotalCantidad = sum(float(item.get("total") or 0) for item in detalle_items)
                                wImporteLiquidado = wTotalCantidad
                        else:
                            wImporteLiquidado = float(item.get("amount") or 0)
                        
                        wImporteLiquidadoFormateado = f"{wImporteLiquidado:.2f}"
                        
                        # ASIGNANDO MONTO
                        valor_actual = ''
                        intentos_monto = 0
                        max_intentos_monto = 3
                        while valor_actual != wImporteLiquidadoFormateado and intentos_monto < max_intentos_monto:
                            intentos_monto += 1
                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            winEditLiqui.click_input(coords=(350, y_actual))
                            keyboard.send_keys("{TAB 2}")

                            self.fnCtrlLiquidacion(winEditLiqui)
                            keyboard.send_keys(str(wImporteLiquidadoFormateado))
                            keyboard.send_keys("{ENTER}")
                            time.sleep(1)

                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            winEditLiqui.click_input(coords=(350, y_actual))
                            keyboard.send_keys("{TAB 2}")
                            time.sleep(1)

                            self.fnCtrlLiquidacion(winEditLiqui, "AC")
                            valor_actual = pyperclip.paste().replace(',', '').strip()

                        if valor_actual != wImporteLiquidadoFormateado:
                            log.warning(f"Monto no confirmado en {codigo_actual}: esperado={wImporteLiquidadoFormateado}, actual={valor_actual}")
                            self.fnAsegurarDesktopActivo()
                            winEditLiqui.set_focus()
                            keyboard.send_keys("{DOWN}")
                            y_actual += alto_fila
                            time.sleep(0.3)
                            continue
                        #finif

                        aCodigosUsados.append(codigo_actual)
                        ids_usados.add(item['id'])

                        if item['_origen'] == 'normal':
                            self.fnActualizarDescripcion( 2, objDescripcion['id'], item['id'], des_completo_nisira )
                        else:
                            self.fnActualizarDescripcion( 3, objDescripcion['id'], item['id'], des_completo_nisira )

                        self.fnAsegurarDesktopActivo()
                        winEditLiqui.click_input(coords=(100, y_actual))
                        time.sleep(0.2)

                        self.fnAsegurarDesktopActivo()
                        winEditLiqui.set_focus()
                        keyboard.send_keys("{DOWN}")
                        time.sleep(0.3)
                        break

                    y_actual += 20
                    time.sleep(0.3)

                    if 'SEGURO' in des_completo_nisira:
                        break
                    
                except Exception as e:
                    log.warning(f"Ocurrio un error en detalle producto {i}: {e}")
            # finfor
            return len(aCodigosUsados), len(aTotalItemsNisira)
        
        except Exception as e:
            log.exception(f"Ocurrio un error en detalle producto - {objDescripcion['cliente']}: {e}")
            return 0, 0
        finally:
            log.info("Se completo el ingreso de la Descripcion del Producto...")
            time.sleep(1)

    