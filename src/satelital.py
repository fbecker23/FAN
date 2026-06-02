#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu May 28 10:54:44 2026

@author: fernando
"""

import subprocess
from pathlib import Path
import xarray as xr
from pathlib import Path
import warnings

warnings.filterwarnings("ignore")

def procesar_lotes_snap_chl_sst(dir_chl, dir_sst, dir_salida, ruta_xml, ruta_par, ruta_gpt="/home/fernando/esa-snap/bin/gpt"):
    path_chl = Path(dir_chl)
    path_sst = Path(dir_sst)
    path_salida = Path(dir_salida)
    
    path_salida.mkdir(parents=True, exist_ok=True)
    
    archivos_chl = sorted(list(path_chl.glob('*.nc')))
    archivos_sst = sorted(list(path_sst.glob('*.nc')))
    
    if len(archivos_chl) != len(archivos_sst):
        print(f"⚠️ Error: Diferente cantidad de archivos CHL ({len(archivos_chl)}) y SST ({len(archivos_sst)}).")
        return
        
    # 1. Filtrar solo los archivos nuevos
    tareas_pendientes = []
    
    for archivo_chl, archivo_sst in zip(archivos_chl, archivos_sst):
        nombre_limpio = archivo_chl.stem
        nombre_salida = f"Proy_{nombre_limpio}.nc"
        ruta_salida_esperada = path_salida / nombre_salida
        
        # Validamos si el archivo final YA existe en la carpeta procesada
        if not ruta_salida_esperada.exists():
            # Si no existe, lo agregamos a la lista de pendientes
            tareas_pendientes.append((archivo_chl, archivo_sst, ruta_salida_esperada))
            
    # 2. Informar el estado
    if not tareas_pendientes:
        print("✅ No hay imágenes nuevas para procesar. Todo está al día.")
        return
        
    print(f"Se encontraron {len(tareas_pendientes)} imágenes nuevas. Iniciando procesamiento...")
    
    # 3. Procesar solo los pendientes
    for i, (archivo_chl, archivo_sst, ruta_salida) in enumerate(tareas_pendientes):
        print(f"\nProcesando {i+1} de {len(tareas_pendientes)}: {ruta_salida.name}")
        
        comando = [
            ruta_gpt, 
            str(ruta_xml),
            "-p", str(ruta_par),
            f"-Pfilechl={str(archivo_chl)}",
            f"-Pfilesst={str(archivo_sst)}",
            f"-Pofile={str(ruta_salida)}"
        ]
        
        resultado = subprocess.run(comando, capture_output=True, text=True)
        
        if resultado.returncode == 0:
            print(" ✅ Éxito.")
        else:
            print(" ❌ Error en SNAP:")
            print(resultado.stderr)
            
            
def aplicar_flags_clorofila(data):
    """Aplica los flags de calidad para clorofila."""
    # Nota: Asegurate de que los sufijos _M coincidan con la salida de tu SNAP
    if 'chl_M' not in data.variables:
        return data
    
    chl_conditions = (
        (data['chlfail_chl_M'] != 1) &
        (data['land_chl_M'] != 1) &
        (data['bowtiedel_chl_M'] != 1) &
        (data['straylight_chl_M'] != 1) &
        (data['cldice_chl_M'] != 1) &
        (data['chl_M'] > 0)
    )
    data['chl_M'] = data['chl_M'].where(chl_conditions)
    return data

def aplicar_flags_sst(data):
    """Aplica los flags de calidad para SST."""
    # Nota: Asegurate de que los sufijos _S coincidan con la salida de tu SNAP
    if 'sst_S' not in data.variables:
        return data
    
    sst_conditions = (
        (data['bad_sst_S'] != 3) &
        (data['bad_sst_S'] != 4) &
        (data['bowtiedel_sst_S'] != 1) &
        (data['straylight_sst_S'] != 1) &
        (data['sst_S'] > -4)
    )
    data['sst_S'] = data['sst_S'].where(sst_conditions)
    return data

def aplicar_flags_lote(dir_entrada, dir_salida):
    """
    Lee los netCDF procesados por SNAP, aplica las máscaras de calidad 
    y los guarda en una nueva carpeta listos para visualizar.
    """
    path_entrada = Path(dir_entrada)
    path_salida = Path(dir_salida)
    path_salida.mkdir(parents=True, exist_ok=True)
    
    archivos = list(path_entrada.glob("*.nc"))
    if not archivos:
        print(f"⚠️ No se encontraron archivos para flagear en {dir_entrada}")
        return
        
    for archivo in archivos:
        ruta_destino = path_salida / archivo.name
        
        # Procesamiento incremental: si ya está flageado, lo saltamos
        if ruta_destino.exists():
            continue
            
        print(f"Aplicando flags a: {archivo.name}...")
        try:
            data = xr.open_dataset(archivo)
            data = aplicar_flags_clorofila(data)
            data = aplicar_flags_sst(data)
            
            data.to_netcdf(ruta_destino)
            data.close()
            print("  ✓ Archivo limpio guardado.")
        except Exception as e:
            print(f"  ✗ Error flageando {archivo.name}: {e}")