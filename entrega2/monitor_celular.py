# -*- coding: utf-8 -*-
"""
Registra la telemetría que el celular (app IoT Plug and Play) envía a Azure IoT Hub.

Uso:
  python monitor_celular.py                 # 10 minutos (por defecto)
  python monitor_celular.py --minutos 15

La cadena del endpoint compatible con Event Hubs se lee de la variable de entorno
IOTHUB_EVENTHUB_CS o del archivo .env de esta carpeta (ver .env.ejemplo).

La app envía mensajes JSON cuyo contenido depende de los sensores disponibles
(acelerómetro, giroscopio, magnetómetro, ubicación, batería...). Por eso los datos se
guardan en formato "largo": una fila por variable y mensaje.

Salida en datos/:
  telemetria_celular.csv   hora_recepcion, hora_encolado, dispositivo, componente, variable, valor
  mensajes_crudos.jsonl    cada mensaje completo, tal como llegó (cuerpo + propiedades)
"""
import argparse, csv, json, os, sys, threading, time
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
DATOS = os.path.join(AQUI, 'datos')
parar = threading.Event()


def leer_cadena_conexion():
    cs = os.environ.get('IOTHUB_EVENTHUB_CS')
    ruta = os.path.join(AQUI, '.env')
    if not cs and os.path.exists(ruta):
        with open(ruta, encoding='utf-8-sig') as f:
            for linea in f:
                linea = linea.strip()
                if linea.startswith('IOTHUB_EVENTHUB_CS='):
                    cs = linea.split('=', 1)[1].strip().strip('"').strip("'")
    if not cs:
        sys.exit('Falta la cadena de conexión. Crea el archivo .env (ver .env.ejemplo).')
    if cs.startswith('HostName='):
        sys.exit('El .env tiene la cadena de un DISPOSITIVO (HostName=...). Aquí va la del endpoint '
                 'compatible con Event Hubs (Endpoint=sb://...).')
    if not cs.startswith('Endpoint=sb://'):
        sys.exit('La cadena del .env no empieza por Endpoint=sb://.')
    return cs


def aplanar(valor, prefijo=''):
    """{'accelerometer': {'x': 1}} -> [('accelerometer_x', 1)]"""
    if isinstance(valor, dict):
        filas = []
        for k, v in valor.items():
            filas += aplanar(v, f'{prefijo}_{k}' if prefijo else str(k))
        return filas
    return [(prefijo or 'valor', valor)]


def texto(v):
    return v.decode() if isinstance(v, bytes) else ('' if v is None else str(v))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--minutos', type=float, default=10)
    a = ap.parse_args()
    cs = leer_cadena_conexion()

    os.makedirs(DATOS, exist_ok=True)
    sello = datetime.now().strftime('%H%M%S')
    for nombre in ('telemetria_celular.csv', 'mensajes_crudos.jsonl'):
        ruta = os.path.join(DATOS, nombre)
        if os.path.exists(ruta):
            base, ext = os.path.splitext(nombre)
            os.replace(ruta, os.path.join(DATOS, f'{base}_anterior_{sello}{ext}'))

    f_csv = open(os.path.join(DATOS, 'telemetria_celular.csv'), 'w', newline='', encoding='utf-8')
    w = csv.writer(f_csv)
    w.writerow(['hora_recepcion', 'hora_encolado', 'dispositivo', 'componente', 'variable', 'valor'])
    f_raw = open(os.path.join(DATOS, 'mensajes_crudos.jsonl'), 'w', encoding='utf-8')
    estado = {'mensajes': 0, 'ultimas': {}}
    candado = threading.Lock()

    def on_event(contexto, evento):
        if evento is None:
            return
        try:
            cuerpo = json.loads(evento.body_as_str())
        except Exception:
            cuerpo = {'texto': evento.body_as_str()}
        sp = {texto(k): texto(v) for k, v in (evento.system_properties or {}).items()}
        pr = {texto(k): texto(v) for k, v in (evento.properties or {}).items()}
        disp = sp.get('iothub-connection-device-id', '')
        comp = sp.get('dt-subject', '') or pr.get('$.sub', '')
        recep = datetime.now().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
        enc = evento.enqueued_time.astimezone().strftime('%Y-%m-%d %H:%M:%S.%f')[:-3] if evento.enqueued_time else ''
        with candado:
            for var, val in aplanar(cuerpo):
                w.writerow([recep, enc, disp, comp, var, val])
                estado['ultimas'][var] = val
            f_raw.write(json.dumps({'hora_recepcion': recep, 'hora_encolado': enc, 'dispositivo': disp,
                                    'componente': comp, 'cuerpo': cuerpo, 'propiedades': pr,
                                    'propiedades_sistema': sp}, ensure_ascii=False) + '\n')
            f_csv.flush(); f_raw.flush()
            estado['mensajes'] += 1

    from azure.eventhub import EventHubConsumerClient
    cliente = EventHubConsumerClient.from_connection_string(cs, consumer_group='$Default')
    hilo = threading.Thread(target=lambda: cliente.receive(on_event=on_event, starting_position='@latest',
                                                           max_wait_time=5), daemon=True)
    hilo.start()

    fin = time.time() + a.minutos * 60
    print(f'Registrando durante {a.minutos:g} min en {DATOS}  (Ctrl+C para detener antes)')
    try:
        while time.time() < fin:
            time.sleep(2)
            with candado:
                ult = estado['ultimas']
                resumen = ', '.join(f'{k}={v}' for k, v in list(ult.items())[:4])
                print(f'\r{datetime.now():%H:%M:%S}  mensajes={estado["mensajes"]}  {resumen[:90]}   ',
                      end='', flush=True)
    except KeyboardInterrupt:
        pass
    parar.set()
    cliente.close()
    f_csv.close(); f_raw.close()
    print(f'\nListo. Mensajes recibidos: {estado["mensajes"]}')


if __name__ == '__main__':
    main()
