# -*- coding: utf-8 -*-
"""
Analiza el monitoreo MQTT de la entrega final.

Entradas (carpeta datos/):
  lecturas_mqtt.csv     lecturas registradas por registrar_mqtt.py
  rtt_broker.csv        tiempo de ida y vuelta equipo <-> broker
  eventos_capturas.csv  cambios que solo quedaron en las capturas de la página (antes o después del registrador)

Salida (carpeta graficas/):
  linea_tiempo.png           temperatura, humedad y aire, con los intervalos sin datos sombreados
  distribucion_intervalos.png  cuántas lecturas llegaron cada ~2 s y cuántos huecos hubo
  eventos.csv                cada cambio de estado, con su hora y su fuente (registrador o captura)
  resumen.txt                cifras para el artículo
"""
import os
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS = os.path.join(AQUI, 'datos')
SALIDA = os.path.join(AQUI, 'graficas')
os.makedirs(SALIDA, exist_ok=True)
HUECO_S = 5  # más de 5 s sin lecturas (el ESP32 publica cada 2 s)

plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 9, 'axes.grid': True, 'grid.alpha': 0.3,
                     'axes.spines.top': False, 'axes.spines.right': False})
NARANJA, AZUL, VERDE, GRIS = '#D9711C', '#1F5AA6', '#2E8B57', '#8C8C8C'

d = pd.read_csv(os.path.join(DATOS, 'lecturas_mqtt.csv'))
d['t'] = pd.to_datetime(d['hora_recepcion'])
d['intervalo'] = d['t'].diff().dt.total_seconds()
cap = pd.read_csv(os.path.join(DATOS, 'eventos_capturas.csv'))
cap['t'] = pd.to_datetime(cap['hora'])
rtt = pd.read_csv(os.path.join(DATOS, 'rtt_broker.csv'))

# ------------------------------------------------------------------ eventos (cambios de estado)
eventos, previo = [], None
for _, r in d.iterrows():
    estado = (r['temperatura'], r['humedad'], r['aire'])
    if estado != previo:
        eventos.append({'hora': r['t'], 'temperatura': r['temperatura'], 'humedad': r['humedad'],
                        'aire': int(r['aire']), 'fuente': 'registrador MQTT'})
    previo = estado
for _, r in cap.iterrows():
    eventos.append({'hora': r['t'], 'temperatura': r['temperatura'], 'humedad': r['humedad'],
                    'aire': int(r['aire']), 'fuente': r['fuente']})
ev = pd.DataFrame(eventos).sort_values('hora')
ev['hora'] = ev['hora'].dt.strftime('%H:%M:%S')
ev.to_csv(os.path.join(SALIDA, 'eventos.csv'), index=False, encoding='utf-8')

# ------------------------------------------------------------------ línea de tiempo
huecos = [(d['t'][i - 1], d['t'][i]) for i in d.index[d['intervalo'] > HUECO_S]]
fig, (a1, a2, a3) = plt.subplots(3, 1, figsize=(7.2, 5.4), sharex=True,
                                 gridspec_kw={'height_ratios': [2.2, 1.4, 0.9]})
for ax in (a1, a2, a3):
    for x0, x1 in huecos:
        ax.axvspan(x0, x1, color=GRIS, alpha=0.18, lw=0)
a1.step(d['t'], d['temperatura'], where='post', color=NARANJA, lw=1.2)
a1.plot(d['t'], d['temperatura'], 'o', color=NARANJA, ms=2.5, label='registrador MQTT')
a1.plot(cap['t'], cap['temperatura'], 's', mfc='none', color=NARANJA, ms=5, label='capturas de la página')
a1.axhline(30, color=GRIS, ls='--', lw=1)
a1.text(1.0, 30.3, 'umbral 30 °C', transform=a1.get_yaxis_transform(), ha='right', va='bottom', fontsize=8, color=GRIS)
a1.set_ylabel('Temperatura (°C)')
a1.legend(loc='lower left', fontsize=7.5, frameon=False, ncol=2)
a2.step(d['t'], d['humedad'], where='post', color=AZUL, lw=1.2)
a2.plot(d['t'], d['humedad'], 'o', color=AZUL, ms=2.5)
a2.plot(cap['t'], cap['humedad'], 's', mfc='none', color=AZUL, ms=5)
a2.set_ylabel('Humedad (%)')
a3.step(d['t'], d['aire'], where='post', color=VERDE, lw=1.2)
a3.plot(cap['t'], cap['aire'], 's', mfc='none', color=VERDE, ms=5)
a3.set_ylabel('Aire')
a3.set_yticks([0, 1])
a3.set_xlabel('Hora (6 de diciembre de 2026)')
a3.xaxis.set_major_locator(mdates.MinuteLocator(interval=2))
a3.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
fig.tight_layout()
fig.savefig(os.path.join(SALIDA, 'linea_tiempo.png'), dpi=220, facecolor='white')
plt.close(fig)

# ------------------------------------------------------------------ distribución de intervalos
bins = [0, 2.6, 5, 15, 60, 1e9]
etiquetas = ['≈2 s\n(normal)', '2,6–5 s', '5–15 s', '15–60 s', '>60 s']
conteo = pd.cut(d['intervalo'].dropna(), bins, labels=etiquetas).value_counts().reindex(etiquetas)
fig, ax = plt.subplots(figsize=(3.5, 2.4))
barras = ax.bar(range(len(conteo)), conteo.values, color=[VERDE] + [GRIS] * 4)
ax.set_xticks(range(len(conteo)))
ax.set_xticklabels(etiquetas, fontsize=7.5)
ax.set_ylabel('Intervalos')
for b, v in zip(barras, conteo.values):
    ax.text(b.get_x() + b.get_width() / 2, v + 0.6, str(v), ha='center', fontsize=8)
ax.grid(axis='x', visible=False)
fig.tight_layout()
fig.savefig(os.path.join(SALIDA, 'distribucion_intervalos.png'), dpi=220, facecolor='white')
plt.close(fig)

# ------------------------------------------------------------------ resumen
dur = (d['t'].max() - d['t'].min()).total_seconds()
normales = d['intervalo'][d['intervalo'] <= 2.6]
en_huecos = d['intervalo'][d['intervalo'] > HUECO_S]
lineas = [
    f'Registrador: {d["t"].min():%H:%M:%S} a {d["t"].max():%H:%M:%S} ({dur / 60:.1f} min), {len(d)} lecturas',
    f'Intervalos normales (<= 2,6 s): {len(normales)} de {d["intervalo"].notna().sum()}; '
    f'mediana {normales.median():.3f} s, promedio {normales.mean():.3f} s',
    f'Huecos (> {HUECO_S} s): {len(en_huecos)}, suman {en_huecos.sum():.0f} s ({100 * en_huecos.sum() / dur:.0f} % del tiempo); '
    f'mayor {en_huecos.max():.0f} s',
    f'Lecturas esperadas a {normales.median():.2f} s: {dur / normales.median():.0f}; recibidas: {len(d)}',
    f'RTT equipo <-> broker: {len(rtt)} mediciones, mediana {rtt["rtt_ms"].median():.0f} ms, '
    f'mín {rtt["rtt_ms"].min():.0f} ms, máx {rtt["rtt_ms"].max():.0f} ms',
    f'Temperatura registrada: {d["temperatura"].min():.1f} a {d["temperatura"].max():.1f} °C; '
    f'lecturas con aire encendido: {int(d["aire"].sum())} de {len(d)}',
    '',
    'Eventos (registrador + capturas):',
] + [f'  {r.hora}  T={r.temperatura}  H={r.humedad}  aire={r.aire}  [{r.fuente}]' for r in ev.itertuples()]
texto = '\n'.join(lineas)
open(os.path.join(SALIDA, 'resumen.txt'), 'w', encoding='utf-8').write(texto + '\n')
print(texto)
