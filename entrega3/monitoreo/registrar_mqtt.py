# -*- coding: utf-8 -*-
"""
Registra en CSV las lecturas que el ESP32 (Wokwi) publica en el broker MQTT, mientras la aplicación web
las muestra en vivo. No modifica la aplicación: se suscribe al mismo tema como un cliente más.

Además mide cada 10 s el tiempo de ida y vuelta (RTT) entre este equipo y el broker: publica un mensaje
de "ping" en <equipo>/ping y mide cuánto tarda en volver por la suscripción. La mitad del RTT es una
estimación del retraso broker -> equipo.

Uso:
  python registrar_mqtt.py --tema "julian-quintero/datos" --minutos 10
Salida en datos/: lecturas_mqtt.csv y rtt_broker.csv
"""
import argparse, csv, json, os, time, threading
from datetime import datetime
import paho.mqtt.client as mqtt

AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS = os.path.join(AQUI, 'datos')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tema', required=True, help='tema de datos, p. ej. "mi-equipo/datos"')
    ap.add_argument('--broker', default='broker.hivemq.com')
    ap.add_argument('--puerto', type=int, default=1883)
    ap.add_argument('--minutos', type=float, default=10)
    a = ap.parse_args()

    os.makedirs(DATOS, exist_ok=True)
    sello = datetime.now().strftime('%H%M%S')
    for nombre in ('lecturas_mqtt.csv', 'rtt_broker.csv'):
        ruta = os.path.join(DATOS, nombre)
        if os.path.exists(ruta):
            os.replace(ruta, ruta.replace('.csv', f'_anterior_{sello}.csv'))

    tema_ping = a.tema.rsplit('/', 1)[0] + '/ping'
    f_lec = open(os.path.join(DATOS, 'lecturas_mqtt.csv'), 'w', newline='', encoding='utf-8')
    f_rtt = open(os.path.join(DATOS, 'rtt_broker.csv'), 'w', newline='', encoding='utf-8')
    w_lec, w_rtt = csv.writer(f_lec), csv.writer(f_rtt)
    w_lec.writerow(['hora_recepcion', 'temperatura', 'humedad', 'aire', 'mensaje'])
    w_rtt.writerow(['hora', 'rtt_ms'])
    estado = {'lecturas': 0, 'ultima': '', 'pendientes': {}}
    candado = threading.Lock()

    def on_connect(cliente, userdata, flags, rc, props=None):
        print(f'Conectado a {a.broker}:{a.puerto}; suscrito a «{a.tema}» y «{tema_ping}»')
        cliente.subscribe([(a.tema, 0), (tema_ping, 0)])

    def on_message(cliente, userdata, msg):
        ahora = time.time()
        texto = msg.payload.decode('utf-8', errors='replace')
        with candado:
            if msg.topic == tema_ping:
                enviado = estado['pendientes'].pop(texto, None)
                if enviado is not None:
                    w_rtt.writerow([datetime.fromtimestamp(ahora).strftime('%Y-%m-%d %H:%M:%S.%f')[:-3],
                                    round((ahora - enviado) * 1000, 1)])
                    f_rtt.flush()
                return
            try:
                d = json.loads(texto)
            except Exception:
                d = {}
            aire = d.get('aire')
            w_lec.writerow([datetime.fromtimestamp(ahora).strftime('%Y-%m-%d %H:%M:%S.%f')[:-3],
                            d.get('temperatura', ''), d.get('humedad', ''),
                            '' if aire is None else int(bool(aire)), texto])
            f_lec.flush()
            estado['lecturas'] += 1
            estado['ultima'] = texto

    cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                          client_id=f'registro-{os.getpid()}-{int(time.time()) % 100000}')
    cliente.on_connect = on_connect
    cliente.on_message = on_message
    cliente.connect(a.broker, a.puerto, keepalive=30)
    cliente.loop_start()

    fin = time.time() + a.minutos * 60
    proximo_ping = time.time() + 2
    print(f'Registrando durante {a.minutos:g} min en {DATOS}  (Ctrl+C para detener antes)')
    try:
        while time.time() < fin:
            time.sleep(0.5)
            if time.time() >= proximo_ping:
                token = f'ping-{time.time():.6f}'
                with candado:
                    estado['pendientes'][token] = time.time()
                cliente.publish(tema_ping, token)
                proximo_ping += 10
            with candado:
                print(f'\r{datetime.now():%H:%M:%S}  lecturas={estado["lecturas"]}  última={estado["ultima"][:70]}   ',
                      end='', flush=True)
    except KeyboardInterrupt:
        pass
    cliente.loop_stop()
    cliente.disconnect()
    f_lec.close(); f_rtt.close()
    print(f'\nListo. Lecturas registradas: {estado["lecturas"]}')


if __name__ == '__main__':
    main()
