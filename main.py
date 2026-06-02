#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu May 28 10:57:56 2026

@author: fernando
"""

import xarray as xr
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
import matplotlib.pyplot as plt

# Importamos las funciones desde nuestros propios módulos
from src.satelital import procesar_lotes_snap_chl_sst, aplicar_flags_lote
from src.visualizacion import plotear_mapa_satelital, plotear_perfil_ctd, loadCPT

def main():
    print("--- INICIANDO PROYECTO FAN PAMPA AZUL ---")
    
    # Interruptores generales del proyecto
    EJECUTAR_SATELITAL = True
    EJECUTAR_IN_SITU = False
    
    if EJECUTAR_SATELITAL:
        # ==========================================
        # 1. Definimos las rutas y archivos específicos para cada sensor
        # ==========================================
    
        configuracion_sensores = {
            "VIIRS": {
                "dir_chl": "data/raw/viirs/chl",
                "dir_sst": "data/raw/viirs/sst",
                "dir_salida_snap": "data/processed/viirs/1_snap_out",
                "dir_salida_flags": "data/processed/viirs/2_flaged",
                "dir_figuras": "data/processed/viirs/3_figures",
                "xml": "gpt_VIIRS_csat_sst.xml",
                "par": "gpt_VIIRS_csat_sst.par"
            },
            "MODIS": {
                "dir_chl": "data/raw/modis/chl",
                "dir_sst": "data/raw/modis/sst",
                "dir_salida_snap": "data/processed/modis/1_snap_out",
                "dir_salida_flags": "data/processed/modis/2_flaged",
                "dir_figuras": "data/processed/modis/3_figures",
                "xml": "gpt_MODIS_csat_sst.xml",
                "par": "gpt_MODIS_csat_sst.par"
            },
            "SENTINEL3": {
                "dir_chl": "data/raw/sentinel3/chl",
                "dir_sst": "data/raw/sentinel3/sst",
                "dir_salida_snap": "data/processed/sentinel3/1_snap_out",
                "dir_salida_flags": "data/processed/sentinel3/2_flaged",
                "dir_figuras": "data/processed/sentinel3/3_figures",
                "xml": "gpt_s3.xml",
                "par": "gpt_s3.par"
            },
            "PACE": {
                "dir_chl": "data/raw/pace/chl",
                "dir_sst": "data/raw/pace/sst",
                "dir_salida_snap": "data/processed/pace/1_snap_out",
                "dir_salida_flags": "data/processed/pace/2_flaged",
                "dir_figuras": "data/processed/pace/3_figures",
                "xml": "gpt_PACE.xml",
                "par": "gpt_PACE.par"
            }
        }
        
        # ==========================================
        # 2. Elegimos qué sensor queremos procesar en esta corrida
        # ==========================================
    
        sensor_elegido = "MODIS"  # Solo cambiás este nombre y el script hace el resto
        
        # LEER BATIMETRÍA APARTE (Una sola vez)
        ruta_batimetria = "data/external/gebco_2024_n-20.0_s-60.0_w-70.0_e-45.0.nc"
        try:
            ds_bati = xr.open_dataset(ruta_batimetria)
            print(" ✓ Archivo de batimetría cargado correctamente.")
        except FileNotFoundError:
            print(f"⚠️ Alerta: No se encontró el archivo de batimetría en {ruta_batimetria}. Los mapas no tendrán isobatas.")
            ds_bati = None
            
        if sensor_elegido in configuracion_sensores:
            print(f"Preparando entorno para procesar: {sensor_elegido}")
            
            # Extraemos la configuración específica del diccionario
            config = configuracion_sensores[sensor_elegido]
            
            # 3. Llamamos a la función genérica pasándole los datos específicos
            procesar_lotes_snap_chl_sst(
                dir_chl=config["dir_chl"],
                dir_sst=config["dir_sst"],
                dir_salida=config["dir_salida_snap"],
                ruta_xml=config["xml"],
                ruta_par=config["par"]
            )
        else:
            print(f"Error: El sensor {sensor_elegido} no está en la configuración.")
            return

        # ==========================================
        # 3. APLICAR FLAGS
        # ==========================================
        print("\n[SATELITAL] Aplicando máscaras de calidad...")
        aplicar_flags_lote(
            dir_entrada=config["dir_salida_snap"],
            dir_salida=config["dir_salida_flags"]
        )
        
        # ==========================================
        # 4. LECTURA Y VISUALIZACIÓN DE DATOS
        # ==========================================
        
        print("\n[VISUALIZACIÓN] Generando mapas espaciales...")
        
        from pathlib import Path
        
        # DEFINIMOS Y CREAMOS LA CARPETA DE FIGURAS
        carpeta_figuras = Path(config["dir_figuras"])
        carpeta_figuras.mkdir(parents=True, exist_ok=True)
        
        carpeta_final = Path(config["dir_salida_flags"])
        archivos_listos = list(carpeta_final.glob("*.nc"))
        
        if not archivos_listos:
            print("⚠️ No hay imágenes procesadas y flageadas para graficar.")
        
        for ruta_imagen_procesada in archivos_listos:
            print(f"\n > Abriendo {ruta_imagen_procesada.name}...")
            
            # Extraemos el nombre base del archivo sin el .nc para usarlo en el PNG de salida
            nombre_base = ruta_imagen_procesada.stem
            
            # --- ARMADO DEL RECUADRO ---
            # Suponiendo que el nombre es "Proy_AQUA_MODIS.20241114T192001"
            # Hacemos un split por el punto para extraer la fecha.
            try:
                fecha_cruda = nombre_base.split('.')[1] # Extrae "20241114T192001"
                # Formateamos un poco (YYYY-MM-DD)
                fecha_formateada = f"{fecha_cruda[0:4]}-{fecha_cruda[4:6]}-{fecha_cruda[6:8]}"
            except IndexError:
                fecha_formateada = "Fecha Desconocida"

            texto_info = f"Sensor: {sensor_elegido}\nFecha: {fecha_formateada}"
            path_logo_SHN = "data/external/SHN_Argentina_escudo.png"
                    
            try:
                ds = xr.open_dataset(ruta_imagen_procesada)
                
                # --- A. Mapa de SST ---
                print(" > Ploteando SST...")
                fig_sst = plotear_mapa_satelital(
                    ds = ds, 
                    variable='sst_S',
                    ds_bati=ds_bati,
                    cmap = plt.cm.coolwarm, 
                    levels=np.arange(9, 15, 0.1), 
                    label_cbar='SST (°C)',
                    texto_recuadro=texto_info,
                    path_logo=path_logo_SHN
                )
                # Opcional: guardar la figura
                ruta_salida_sst = carpeta_figuras / f"SST_{sensor_elegido}_{fecha_cruda}.png"
                fig_sst.savefig(ruta_salida_sst, dpi=300, bbox_inches='tight')
                print(f"   ✓ Mapa de SST guardado en: {ruta_salida_sst}")
                plt.close('all')
                
                # --- B. Mapa de Clorofila-a (Con paleta CPT personalizada) ---
                print(" > Ploteando Clorofila-a...")
                ruta_paleta = "colorbar/paleta_chl.cpt" 
                cpt_dict = loadCPT(ruta_paleta)
        
                if cpt_dict is not None:
                    cmap_clorofila = LinearSegmentedColormap('cpt', cpt_dict, 101)
                    niveles_chl = np.linspace(0.2, 4, 101)
        
                    fig_chl = plotear_mapa_satelital(
                        ds=ds, 
                        variable='chl_M', 
                        ds_bati = ds_bati,
                        cmap=cmap_clorofila, 
                        levels=niveles_chl, 
                        label_cbar='CSAT (mg m$^{-3}$)',
                        texto_recuadro=texto_info,
                        path_logo=path_logo_SHN
                    )
                    
                    # Opcional: guardar la figura
                    ruta_salida_chl = carpeta_figuras / f"CHL_{nombre_base}.png"
                    fig_chl.savefig(ruta_salida_chl, dpi=300, bbox_inches='tight')
                    print(f"   ✓ Mapa de Clorofila guardado en: {ruta_salida_chl}")
                
                # Mostramos todas las figuras generadas
                # plt.show()
                ds.close()
                plt.close('all')
        
            except FileNotFoundError:
                print(f"⚠️ No se encontró la imagen para graficar en: {ruta_imagen_procesada}")
                print("Asegurate de que SNAP haya procesado los datos correctamente.")
        
        
            print("--- PROCESAMIENTO FINALIZADO ---")
        
    if EJECUTAR_IN_SITU:
        print("\n[IN SITU] Procesando datos de campaña...")
        # 1. Llamar a src.in_situ para leer los .txt de nutrientes
        # 2. Procesar los perfiles de los CTD
        # 3. Llamar a src.visualizacion para plotear los perfiles verticales

if __name__ == "__main__":
    main()