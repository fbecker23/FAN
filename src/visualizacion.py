#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu May 28 10:57:14 2026

@author: fernando
"""

import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import cartopy.io.shapereader as shpreader
import matplotlib.ticker as mticker
from matplotlib.colors import LinearSegmentedColormap
import matplotlib.patches as mpatches
import matplotlib.image as mpimg
import colorsys
import numpy as np

import warnings

# Ignoramos el warning específico de la conversión de polígonos de Cartopy/Shapely
warnings.filterwarnings(
    "ignore", 
    message=".*Shapefile format requires that polygons contain at least one exterior ring.*"
)

# ==========================================
# 0. FUNCIONES UTILITARIAS (Paletas de color)
# ==========================================

def loadCPT(path):
    """
    Genera un diccionario de colores a partir de un archivo .cpt
    para crear paletas personalizadas.
    """
    try:
        with open(path, 'r') as f:
            lines = f.readlines()
    except FileNotFoundError:
        print(f"Error: No se encontró el archivo {path}")
        return None
    
    x, r, g, b = np.array([]), np.array([]), np.array([]), np.array([])
    colorModel = 'RGB'
    
    for l in lines:
        ls = l.split()
        if not ls: continue # Evita lineas en blanco
        
        if l[0] == '#':
            if ls[-1] == 'HSV':
                colorModel = 'HSV'
            continue
            
        if ls[0] in ['B', 'F', 'N']:
            pass
        else:
            x = np.append(x, float(ls[0]))
            r = np.append(r, float(ls[1]))
            g = np.append(g, float(ls[2]))
            b = np.append(b, float(ls[3]))
            x = np.append(x, float(ls[4]))
            r = np.append(r, float(ls[5]))
            g = np.append(g, float(ls[6]))
            b = np.append(b, float(ls[7]))
            
    if colorModel == 'HSV':
        for i in range(r.shape[0]):
            rr, gg, bb = colorsys.hsv_to_rgb(r[i]/360., g[i], b[i])
            r[i], g[i], b[i] = rr, gg, bb
            
    if colorModel == 'RGB':
        r, g, b = r/255.0, g/255.0, b/255.0
        
    xNorm = (x - x[0])/(x[-1] - x[0])
    red, green, blue = [], [], []
    
    for i in range(len(x)):
        red.append([xNorm[i], r[i], r[i]])
        green.append([xNorm[i], g[i], g[i]])
        blue.append([xNorm[i], b[i], b[i]])
        
    return {'red': red, 'green': green, 'blue': blue}

# ==========================================
# 1. FUNCIONES AYUDANTES (El "Lienzo")
# ==========================================-64.55, -64.2, -42.75, -42.48
def crear_mapa_base_con_features(extremos=[-64.55, -64.2, -42.75, -42.48]):
    """Crea el mapa base de Cartopy con costas, ríos y grilla."""
    fig = plt.figure(figsize=(15, 10))
    ax = fig.add_axes([0.1, 0.1, 0.8, 0.8], projection=ccrs.Mercator())
    ax.set_extent(extremos, crs=ccrs.PlateCarree())
    
    # 1. Definimos la costa GSHHS de alta resolución.
    # Al agregarle facecolor='lightgray', pinta el continente sin necesidad de Natural Earth.
    costa_alta_res = cfeature.GSHHSFeature(scale='f', levels=[1])
    ax.add_feature(costa_alta_res, edgecolor='black', facecolor='lightgray', linewidth=1)
    
    # 2. Lagos y Ríos (Opcional)
    # NOTA: Estas líneas todavía usan Natural Earth por debajo. 
    # Si te tiran un error 404 nuevo, directamente comentalas (en el Golfo Nuevo no hay ríos grandes).
    ax.add_feature(cfeature.LAKES, color='lightcyan')
    ax.add_feature(cfeature.RIVERS, edgecolor='black')
    
    # 3. Grilla
    gl = ax.gridlines(crs=ccrs.PlateCarree(), draw_labels=True, linewidth=1, color='black', alpha=0.2, linestyle='--')
    gl.top_labels = False
    gl.right_labels = False
    gl.ylocator = mticker.FixedLocator([-42.7, -42.6, -42.5])
    gl.xlocator = mticker.FixedLocator([-64.5, -64.4, -64.3])
    gl.ylabel_style = {'size': 24, 'color': 'k'}
    gl.xlabel_style = {'size': 24, 'color': 'k'}
    
    return fig, ax


def agregar_isobatas_y_transectas(ax, ds_bati, proj=ccrs.PlateCarree()):
    """Agrega las isobatas fijas y las líneas de transectas al eje provisto."""
    # Isobatas
    ax.contour(ds_bati.lon, ds_bati.lat, np.round(ds_bati.elevation, 0), [-50], colors='k', transform=proj, linewidths=1.5, linestyles='dashed')
    # ax.contour(ds_bati.lon, ds_bati.lat, np.round(ds_bati.elevation, 0), [-80], colors='k', transform=proj, linewidths=2.5, linestyles='dashed')
    # ax.contour(ds_bati.lon, ds_bati.lat, np.round(ds_bati.elevation, 0), [-200], colors='k', transform=proj, linewidths=3.5, linestyles='dashed')
    
    # Transecta 1 (simplificado para el ejemplo)
    # coords_1, coords_2 = [-38.85, -55.61], [-38.53, -56.15]
    # ax.plot([coords_1[1], coords_2[1]], [coords_1[0], coords_2[0]], color='w', linewidth=2.5, transform=proj)
    # ... acá van el resto de tus plt.plot() de trayectorias ...

# ==========================================
# 2. FUNCIONES DE PLOTEO PRINCIPALES
# ==========================================

def plotear_mapa_satelital(ds, variable, ds_bati, cmap, levels, label_cbar, texto_recuadro="", path_logo=None):
    """Genera el mapa final dependiendo de la variable (SST o CHL)."""
    # 1. Llamamos a los ayudantes
    fig, ax = crear_mapa_base_con_features()
    proj = ccrs.PlateCarree()
    agregar_isobatas_y_transectas(ax, ds_bati, proj)
    
    # 2. Ploteamos la variable específica
    C = ax.contourf(ds.lon, ds.lat, ds[variable].values, levels=levels, cmap=cmap, 
                    transform=proj, alpha=1, extend='both', zorder=0)
    
    # Si ves líneas blancas al guardar el PNG, descomentá la siguiente línea:
    # C.set_edgecolor("face")
        
    # 3. MAPA DE UBICACIÓN (INSET MAP)

    # inset_axes toma [posición_x, posición_y, ancho, alto] en coordenadas relativas (0 a 1)
    # [0.02, 0.65] lo ubica arriba a la izquierda.
    ax_inset = ax.inset_axes([0.02, 0.65, 0.4, 0.4], projection=ccrs.Mercator())
    
    # Definimos la extensión de la "vista general" (ej. el Mar Argentino)
    ax_inset.set_extent([-65.1, -64.1, -43, -42.45], crs=ccrs.PlateCarree())
    
    # Le agregamos la costa al inset. Usamos la escala 'l' (low) para que cargue rapidísimo
    costa_inset = cfeature.GSHHSFeature(scale='i', levels=[1])
    ax_inset.add_feature(costa_inset, edgecolor='black', facecolor='lightgray', linewidth=0.5)
    
    # 3.1 Ploteamos la variable específica
    ax_inset.contourf(ds.lon, ds.lat, ds[variable].values, levels=levels, cmap=cmap, 
                    transform=proj, alpha=1, extend='both', zorder=0)
    
    # Dibujamos el rectángulo rojo señalando el Golfo Nuevo
    # Usamos los mismos límites que definiste por defecto en crear_mapa_base
    extremos_main = [-64.55, -64.2, -42.75, -42.48] 
    rect = mpatches.Rectangle(
        xy=(extremos_main[0], extremos_main[2]), 
        width=extremos_main[1] - extremos_main[0], 
        height=extremos_main[3] - extremos_main[2],
        linewidth=1.5, edgecolor='red', facecolor='none', 
        transform=ccrs.PlateCarree(), zorder=10
    )
    ax_inset.add_patch(rect)
    
    
    # Podés agregar la lógica del streamplot acá si hay datos de velocidad...
    
    # 4. Colorbar
    cbar = plt.colorbar(C, ax=ax, orientation='horizontal', pad=0.08, fraction=0.05, aspect=40, shrink=0.6)
    cbar.locator = mticker.MaxNLocator(nbins=6)
    cbar.update_ticks()
    cbar.ax.tick_params(labelsize=24)
    cbar.set_label(label_cbar, fontsize=20)
    # cbar.ax.set_ylabel(label_cbar, fontsize=20, rotation=0, loc='bottom')
    
    # 5. RECUADRO DE TEXTO (Sensor y Fecha)
    if texto_recuadro:
        # transform=ax.transAxes permite usar coordenadas relativas al recuadro del mapa (0 a 1)
        ax.text(0.02, 0.02, texto_recuadro, transform=ax.transAxes,
                fontsize=16, verticalalignment='bottom', horizontalalignment='left',
                bbox=dict(boxstyle='round,pad=0.5', facecolor='white', alpha=0.85, edgecolor='gray'),
                zorder=20)

    # 6. LOGO / MARCA DE AGUA
    if path_logo:
        try:
            logo = mpimg.imread(path_logo)
            # Posicionamos un nuevo inset arriba a la derecha para la imagen
            ax_logo = ax.inset_axes([0.80, 0.82, 0.18, 0.18])
            ax_logo.imshow(logo, alpha=0.5)
            ax_logo.axis('off') # Apagamos ejes y bordes
        except FileNotFoundError:
            print(f"⚠️ Alerta: No se encontró el logo en {path_logo}")
    
    return fig

def plotear_perfil_ctd(df_ctd, variables=['Temperature', 'Salinity']):
    """
    Función que no usa Cartopy. Genera un perfil vertical clásico de oceanografía.
    Asume que el dataframe df_ctd tiene 'Depth' como índice o columna.
    """
    fig, ax1 = plt.subplots(figsize=(6, 8))
    
    # Plot temperatura
    ax1.plot(df_ctd['Temperature'], df_ctd['Depth'], color='red', label='Temp (°C)')
    ax1.set_xlabel('Temperatura (°C)', color='red', fontsize=14)
    ax1.tick_params(axis='x', labelcolor='red')
    ax1.invert_yaxis() # Oceanografía: profundidad hacia abajo
    ax1.set_ylabel('Profundidad (m)', fontsize=14)
    
    # Eje gemelo para Salinidad
    ax2 = ax1.twiny()
    ax2.plot(df_ctd['Salinity'], df_ctd['Depth'], color='blue', label='Sal (PSU)')
    ax2.set_xlabel('Salinidad', color='blue', fontsize=14)
    ax2.tick_params(axis='x', labelcolor='blue')
    
    plt.title("Perfil CTD RBR")
    plt.grid(True, linestyle=':', alpha=0.6)
    
    return fig