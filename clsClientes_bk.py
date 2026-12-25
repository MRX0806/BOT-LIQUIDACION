    
'''
    def cliente_fairconnection( cls, self, winEditLiqui, objDescripcion  ):
        try:
            log.info("Seleccionando pestaña - Producto")
            self.fnAsegurarDesktopActivo()

            winEditLiqui.set_focus()
            x_ini, y_ini = self.punto_dinamico_ventana(winEditLiqui, 100, 580)
            ultimo_codigo_leida = None

            homologaciones = objDescripcion.get('homologacion', [])  # lista de dicts: pBuscar, pHomologacion, estado
            detalle_items = objDescripcion.get('detalle_item', [])
            detalle_especial = objDescripcion.get('descripciones_fairconnection', [])
            ids_usados = set()

            y_base = 580
            alto_fila = 20
            fila_idx = 0
            
            for i in range(len(detalle_especial)):
                self.fnAsegurarDesktopActivo()
                winEditLiqui.set_focus()
                winEditLiqui.click_input(coords=(x_ini, y_ini))
                time.sleep(0.5)

                intentos_fin_grilla = 0
                while True:
                    self.fnAsegurarDesktopActivo()
                    winEditLiqui.set_focus()
                    self.fnCtrlLiquidacion(winEditLiqui, "AC")
                    codigo_actual = pyperclip.paste().strip()
                    time.sleep(1)

                    if codigo_actual == ultimo_codigo_leida:
                        intentos_fin_grilla += 1
                        if intentos_fin_grilla >= 10:
                            log.info(f"Estamos en una nueva fila - {codigo_actual}")
                            break

                        keyboard.send_keys("{DOWN}")
                        time.sleep(0.3)
                        y_ini += 20

                        # AQUÍ: acotar y_ini al borde real de la ventana/grilla
                        rect = winEditLiqui.rectangle()
                        y_max = min(800, rect.bottom - 25)
                        if y_ini > y_max:
                            y_ini = y_base  # o break si ya no hay más filas visibles

                        self.fnAsegurarDesktopActivo()
                        winEditLiqui.set_focus()
                        winEditLiqui.click_input(coords=(x_ini, y_ini))
                        continue

                    intentos_fin_grilla = 0
                    ultimo_codigo_leida = codigo_actual
                    
                    winEditLiqui.set_focus()
                    self.fnAsegurarDesktopActivo()
                    winEditLiqui.click_input(coords=(350, y_ini ))

                    descripcion_actual = ''
                    self.fnAsegurarDesktopActivo()
                    self.fnCtrlLiquidacion(winEditLiqui, "AC")
                    descripcion_actual = pyperclip.paste().strip()

                    desc_nisira_kg, des_completo_nisira = self._homologar_y_cortar_c_size(descripcion_actual, homologaciones)
                    log.info(f"Descripción homologada: '{desc_nisira_kg}'")

                    # 2. Busca el item correspondiente en detalle_item sin repetir usados
                    item = self._buscar_item_detalle_especial(homologaciones, detalle_especial, desc_nisira_kg, des_completo_nisira, ids_usados )
                    if not item:
                        log.warning(f"No se encontró item en detalle_item para '{desc_nisira_kg}', bajando fila...")
                        keyboard.send_keys("{DOWN}")
                        time.sleep(0.3)
                        y_ini += 20

                        self.fnAsegurarDesktopActivo()
                        winEditLiqui.set_focus()
                        winEditLiqui.click_input(coords=(x_ini, y_ini))
                        continue

                    wImporteLiquidado = float(item.get("amount") or 0)
                    wImporteLiquidadoFormateado = f"{wImporteLiquidado:.2f}"

                    # ASIGNANDO MONTO
                    time.sleep(2)
                    winEditLiqui.set_focus()
                    self.fnAsegurarDesktopActivo()
                    keyboard.send_keys("{TAB 2}")

                    self.fnCtrlLiquidacion(winEditLiqui)
                    keyboard.send_keys(str(wImporteLiquidadoFormateado))
                    keyboard.send_keys("{ENTER}")

                    winEditLiqui.set_focus()
                    self.fnAsegurarDesktopActivo()
                    winEditLiqui.click_input(coords=(350, y_ini ))
                    keyboard.send_keys("{TAB 2}")

                    self.fnCtrlLiquidacion(winEditLiqui, "AC")
                    valor_actual = pyperclip.paste().replace(',', '').strip()

                    if valor_actual == wImporteLiquidadoFormateado:
                        ids_usados.add(item['id'])
                        self.fnActualizarDescripcionEspecial(objDescripcion['id'], item['id'], des_completo_nisira)

                        self.fnAsegurarDesktopActivo()
                        winEditLiqui.click_input(coords=(180, y_ini))
                        time.sleep(0.2)
                        break

                    keyboard.send_keys("{DOWN}")
                    time.sleep(0.3)
                # finWhile
                y_ini += 20
                time.sleep(0.3)
            # finfor

            for i in range(len(detalle_items)):
                self.fnAsegurarDesktopActivo()
                winEditLiqui.set_focus()
                winEditLiqui.click_input(coords=(x_ini, y_ini))
                time.sleep(0.5)

                intentos_fin_grilla = 0
                while True:
                    self.fnAsegurarDesktopActivo()
                    winEditLiqui.set_focus()
                    self.fnCtrlLiquidacion(winEditLiqui, "AC")
                    codigo_actual = pyperclip.paste().strip()
                    time.sleep(1)

                    if codigo_actual == ultimo_codigo_leida:
                        intentos_fin_grilla += 1
                        if intentos_fin_grilla >= 10:
                            log.info(f"Estamos en una nueva fila - {codigo_actual}")
                            break

                        keyboard.send_keys("{DOWN}")
                        time.sleep(0.3)
                        y_ini += 20

                        # AQUÍ: acotar y_ini al borde real de la ventana/grilla
                        self.fnAsegurarDesktopActivo()
                        rect = winEditLiqui.rectangle()
                        y_max = min(800, rect.bottom - 25)
                        if y_ini > y_max:
                            y_ini = y_base  # o break si ya no hay más filas visibles

                        self.fnAsegurarDesktopActivo()
                        winEditLiqui.set_focus()
                        winEditLiqui.click_input(coords=(x_ini, y_ini))
                        continue

                    intentos_fin_grilla = 0
                    ultimo_codigo_leida = codigo_actual
                    
                    winEditLiqui.set_focus()
                    self.fnAsegurarDesktopActivo()
                    winEditLiqui.click_input(coords=(350, y_ini ))

                    descripcion_actual = ''
                    self.fnAsegurarDesktopActivo()
                    self.fnCtrlLiquidacion(winEditLiqui, "AC")
                    descripcion_actual = pyperclip.paste().strip()

                    desc_nisira_kg, des_completo_nisira = self._homologar_y_cortar_c_size(descripcion_actual, homologaciones)
                    log.info(f"Descripción homologada: '{desc_nisira_kg}'")

                    # 2. Busca el item correspondiente en detalle_item sin repetir usados
                    item = self._buscar_item_detalle_especial(homologaciones, detalle_especial, desc_nisira_kg, des_completo_nisira, ids_usados )
                    if not item:
                        log.warning(f"No se encontró item en detalle_item para '{desc_nisira_kg}', bajando fila...")
                        keyboard.send_keys("{DOWN}")
                        time.sleep(0.3)
                        y_ini += 20

                        self.fnAsegurarDesktopActivo()
                        winEditLiqui.set_focus()
                        winEditLiqui.click_input(coords=(x_ini, y_ini))
                        continue

                    if ('FLETE' in desc_nisira_kg or 'SEGURO' in desc_nisira_kg):
                        wImporteLiquidado = float(item.get("total") or 0)
                    else:
                        wTotalCantidad = sum(float(item.get("total") or 0) for item in detalle_items)
                        wImporteLiquidado = wTotalCantidad

                    wImporteLiquidadoFormateado = f"{wImporteLiquidado:.2f}"

                    # ASIGNANDO MONTO
                    time.sleep(2)
                    winEditLiqui.set_focus()
                    self.fnAsegurarDesktopActivo()
                    keyboard.send_keys("{TAB 2}")

                    self.fnCtrlLiquidacion(winEditLiqui)
                    keyboard.send_keys(str(wImporteLiquidadoFormateado))
                    keyboard.send_keys("{ENTER}")

                    winEditLiqui.set_focus()
                    self.fnAsegurarDesktopActivo()
                    winEditLiqui.click_input(coords=(350, y_ini ))
                    keyboard.send_keys("{TAB 2}")

                    self.fnCtrlLiquidacion(winEditLiqui, "AC")
                    valor_actual = pyperclip.paste().replace(',', '').strip()

                    if valor_actual == wImporteLiquidadoFormateado:
                        ids_usados.add(item['id'])
                        self.fnActualizarDescripcionEspecial(objDescripcion['id'], item['id'], des_completo_nisira)

                        self.fnAsegurarDesktopActivo()
                        winEditLiqui.click_input(coords=(180, y_ini))
                        time.sleep(0.2)
                        break

                    keyboard.send_keys("{DOWN}")
                    time.sleep(0.3)
                # finWhile
                y_ini += 20
                time.sleep(0.3)
            # finfor
            return True
        
        except Exception as e:
            log.exception(f"Ocurrio un error en detalle producto - {objDescripcion['cliente']}: {e}")
            return False
        finally:
            log.info("Se completo el ingreso de la Descripcion del Producto...")
            time.sleep(1)
    
    
    def cliente_preciofijo( cls, self, winEditLiqui, objDescripcion  ):
        try:
            log.info("Seleccionando pestaña - Producto")
            self.fnAsegurarDesktopActivo()
            
            winEditLiqui.set_focus()
            x_ini, y_ini = self.punto_dinamico_ventana(winEditLiqui, 100, 580)
            ultimo_codigo_leida = None

            calculo = objDescripcion['calculos'].split('|') if calculo else 0
            homologaciones = objDescripcion.get('homologacion', [])  # lista de dicts: pBuscar, pHomologacion, estado
            detalle_items = objDescripcion.get('detalle_item', [])
            ids_usados = set()

            for i in range(len(detalle_items)):
                self.fnAsegurarDesktopActivo()
                winEditLiqui.set_focus()
                winEditLiqui.click_input(coords=(x_ini, y_ini))
                time.sleep(0.5)

                intentos_fin_grilla = 0
                while True:
                    self.fnAsegurarDesktopActivo()
                    winEditLiqui.set_focus()
                    self.fnCtrlLiquidacion(winEditLiqui, "AC")
                    codigo_actual = pyperclip.paste().strip()
                    time.sleep(1)

                    if codigo_actual == ultimo_codigo_leida:
                        intentos_fin_grilla += 1
                        if intentos_fin_grilla >= 10:
                            log.info(f"Estamos en una nueva fila - {codigo_actual}")
                            break
                        keyboard.send_keys("{DOWN}")
                        time.sleep(0.3)
                        y_ini += 20

                        self.fnAsegurarDesktopActivo()
                        winEditLiqui.set_focus()
                        winEditLiqui.click_input(coords=(x_ini, y_ini))
                        continue

                    intentos_fin_grilla = 0
                    ultimo_codigo_leida = codigo_actual
                    
                    winEditLiqui.set_focus()
                    self.fnAsegurarDesktopActivo()
                    winEditLiqui.click_input(coords=(350, y_ini ))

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
                        keyboard.send_keys("{DOWN}")
                        time.sleep(0.3)
                        y_ini += 20

                        self.fnAsegurarDesktopActivo()
                        winEditLiqui.set_focus()
                        winEditLiqui.click_input(coords=(x_ini, y_ini))
                        continue

                    if ('FLETE' in desc_nisira_kg or 'SEGURO' in desc_nisira_kg):
                        wImporteLiquidado = float(item.get("total") or 0)
                    else:
                        wTotalCantidad = sum(float(item.get("total") or 0) for item in detalle_items)
                        wImporteLiquidado = wTotalCantidad

                    wImporteLiquidadoFormateado = f"{wImporteLiquidado:.2f}"

                    # ASIGNANDO MONTO
                    time.sleep(2)
                    winEditLiqui.set_focus()
                    self.fnAsegurarDesktopActivo()
                    keyboard.send_keys("{TAB 2}")

                    self.fnCtrlLiquidacion(winEditLiqui)
                    keyboard.send_keys(str(wImporteLiquidadoFormateado))
                    keyboard.send_keys("{ENTER}")

                    winEditLiqui.set_focus()
                    self.fnAsegurarDesktopActivo()
                    winEditLiqui.click_input(coords=(350, y_ini ))
                    keyboard.send_keys("{TAB 2}")

                    self.fnCtrlLiquidacion(winEditLiqui, "AC")
                    valor_actual = pyperclip.paste().replace(',', '').strip()

                    if valor_actual == wImporteLiquidadoFormateado:
                        ids_usados.add(item['id'])
                        self.fnActualizarDescripcion(objDescripcion['id'], item['id'], des_completo_nisira)

                        self.fnAsegurarDesktopActivo()
                        winEditLiqui.click_input(coords=(180, y_ini))
                        time.sleep(0.2)
                        break

                    keyboard.send_keys("{DOWN}")
                    time.sleep(0.3)
                # finWhile
                y_ini += 20
                time.sleep(0.3)

            # finfor
            return True
        except Exception as e:
            log.exception(f"Ocurrio un error en detalle producto: {e}")
            return False
        finally:
            log.info("Se completo el ingreso de la Descripcion del Producto...")
            time.sleep(1)
'''
