# Código del ESP32 para Wokwi (MicroPython). Cópielo completo en main.py del proyecto de Wokwi:
# https://wokwi.com/projects/322577683855704658  (ESP32 + sensor DHT22 en el pin 15)
# Cambie EQUIPO por el nombre de su equipo: debe coincidir con MQTT_TOPIC del .env (sin «/datos»).
import network, time, ujson, dht
from machine import Pin
from umqtt.simple import MQTTClient

EQUIPO = "julian-quintero"           # el mismo nombre del .env
TOPICO_DATOS = EQUIPO + "/datos"
UMBRAL = 30                        # grados Celsius
sensor = dht.DHT22(Pin(15))
aire = Pin(2, Pin.OUT)             # «aire acondicionado» (LED en el pin 2, si lo agregó)

print("Conectando al WiFi...")
wifi = network.WLAN(network.STA_IF)
wifi.active(True)
wifi.connect("Wokwi-GUEST", "")
while not wifi.isconnected():
    time.sleep(0.1)
print("Conectando al broker MQTT...")
# Id. de cliente único: si dos simulaciones usan el mismo id., el broker desconecta una de ellas
ID_CLIENTE = EQUIPO + "-esp32-" + str(time.ticks_ms() % 100000)

def conectar():
    # Reintenta: el broker público a veces cierra la conexión
    # (en Wokwi aparece como «IndexError: bytes index out of range» u «OSError ECONNRESET»)
    intento = 0
    while True:
        intento += 1
        try:
            c = MQTTClient(ID_CLIENTE, "broker.hivemq.com", keepalive=60)
            c.connect()
            return c
        except Exception as e:
            print("Intento", intento, "fallido:", e)
            time.sleep(3)

cliente = conectar()
print("Listo")
while True:
    sensor.measure()
    t, hum = sensor.temperature(), sensor.humidity()
    encendido = t > UMBRAL
    aire.value(1 if encendido else 0)
    try:
        cliente.publish(TOPICO_DATOS, ujson.dumps({"temperatura": t, "humedad": hum, "aire": encendido}))
    except Exception as e:
        print("Conexión perdida:", e, "- reconectando...")
        cliente = conectar()
        print("Reconectado")
    print(t, hum, encendido)
    time.sleep(2)
