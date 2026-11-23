# -*- coding: utf-8 -*-
"""
Genera gráficas y un resumen estadístico a partir de datos/telemetria_celular.csv.

Uso:  python graficas_celular.py
Salida en graficas/:
  telemetria_movimiento.png  acelerómetro, giroscopio y magnetómetro (ejes x, y, z y magnitud)
  bateria.png                nivel de batería en el tiempo
  resumen.txt                estadísticas por variable y frecuencia de mensajes por sensor
Y en datos/: telemetria_celular_publica.csv (los mismos datos sin latitud ni longitud).

Por privacidad, la latitud y la longitud no se grafican ni se incluyen en el resumen.
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS = os.path.join(AQUI, 'datos', 'telemetria_celular.csv')
SALIDA = os.path.join(AQUI, 'graficas')
os.makedirs(SALIDA, exist_ok=True)

plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 9, 'axes.grid': True, 'grid.alpha': 0.3,
                     'axes.spines.top': False, 'axes.spines.right': False})
COLORES = {'x': '#1F5AA6', 'y': '#D9711C', 'z': '#2E8B57', 'mag': '#444444'}
SENSORES = [('accelerometer', 'Acelerómetro (m/s²)'), ('gyroscope', 'Giroscopio (rad/s)'),
            ('magnetometer', 'Magnetómetro (µT)')]
PRIVADAS = {'geolocation_lat', 'geolocation_lon'}

d = pd.read_csv(DATOS)
d = d[~d['variable'].isin(PRIVADAS)].copy()
# copia publicable de los datos, sin latitud ni longitud
d.to_csv(os.path.join(AQUI, 'datos', 'telemetria_celular_publica.csv'), index=False)
d['t'] = pd.to_datetime(d['hora_encolado'].where(d['hora_encolado'].notna(), d['hora_recepcion']))
d['valor'] = pd.to_numeric(d['valor'], errors='coerce')
d['sensor'] = d['variable'].str.split('_').str[0]

# ------------------------------------------------------------------ movimiento: x, y, z y magnitud
fig, ejes = plt.subplots(len(SENSORES), 1, figsize=(7, 6.5), sharex=True)
for ax, (sensor, titulo) in zip(ejes, SENSORES):
    s = d[d['sensor'] == sensor].pivot_table(index='t', columns='variable', values='valor')
    if s.empty:
        ax.set_title(f'{titulo}: sin datos', fontsize=9)
        continue
    for eje in 'xyz':
        col = f'{sensor}_{eje}'
        if col in s:
            ax.plot(s.index, s[col], color=COLORES[eje], lw=0.9, label=eje)
    cols = [f'{sensor}_{e}' for e in 'xyz' if f'{sensor}_{e}' in s]
    mag = np.sqrt((s[cols] ** 2).sum(axis=1))
    ax.plot(s.index, mag, color=COLORES['mag'], lw=1.3, label='magnitud')
    ax.set_ylabel(titulo)
ejes[0].legend(loc='lower left', bbox_to_anchor=(0, 1.02), fontsize=8, ncol=4, frameon=False)
ejes[-1].set_xlabel('Hora')
ejes[-1].xaxis.set_major_locator(mdates.MinuteLocator())
ejes[-1].xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
fig.tight_layout()
fig.savefig(os.path.join(SALIDA, 'telemetria_movimiento.png'), dpi=200, facecolor='white')
plt.close(fig)

# ------------------------------------------------------------------ batería
b = d[d['variable'] == 'battery'].sort_values('t')
if not b.empty:
    fig, ax = plt.subplots(figsize=(7, 2.4))
    ax.plot(b['t'], b['valor'], color='#7B2CBF', lw=1.4, marker='o', ms=2.5)
    ax.set_ylabel('Batería (%)')
    ax.set_xlabel('Hora')
    ax.xaxis.set_major_locator(mdates.MinuteLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
    ax.yaxis.set_major_locator(plt.MaxNLocator(integer=True))
    fig.tight_layout()
    fig.savefig(os.path.join(SALIDA, 'bateria.png'), dpi=200, facecolor='white')
    plt.close(fig)

# ------------------------------------------------------------------ resumen
lineas = []
mensajes = d.drop_duplicates(['hora_encolado', 'sensor'])
dur = (d['t'].max() - d['t'].min()).total_seconds()
lineas.append(f'Captura: {d["t"].min():%Y-%m-%d %H:%M:%S} a {d["t"].max():%H:%M:%S} ({dur/60:.1f} min)')
lineas.append(f'Mensajes recibidos: {len(mensajes)}')
lineas.append('')
lineas.append('Mensajes y periodo mediano por sensor:')
for sensor, g in mensajes.groupby('sensor'):
    periodo = g['t'].sort_values().diff().dt.total_seconds().median()
    lineas.append(f'  {sensor:14s} {len(g):5d} mensajes   periodo mediano {periodo:.1f} s')
lat = (pd.to_datetime(d['hora_recepcion']) - d['t']).dt.total_seconds()
lineas.append(f'Retraso IoT Hub -> equipo: promedio {lat.mean():.2f} s, máximo {lat.max():.2f} s')
lineas.append('')
lineas.append('Estadísticas por variable (mín | máx | promedio | desv. estándar):')
for var, g in d.groupby('variable'):
    v = g['valor']
    lineas.append(f'  {var:18s} {v.min():10.3f} {v.max():10.3f} {v.mean():10.3f} {v.std():10.3f}')
texto = '\n'.join(lineas)
open(os.path.join(SALIDA, 'resumen.txt'), 'w', encoding='utf-8').write(texto + '\n')
print(texto)
print('\nGráficas en', SALIDA)
