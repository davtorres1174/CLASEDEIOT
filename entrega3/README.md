# Entrega final: visualización web en tiempo real (Node.js + MQTT)

Entrega final (semana 7) del módulo **Internet de las cosas**, Politécnico Grancolombiano.

Un ESP32 simulado en [Wokwi](https://wokwi.com/projects/322577683855704658), con un sensor DHT22, publica cada 2 s la temperatura, la humedad y el estado de un "aire acondicionado" en el broker MQTT público de HiveMQ. Una aplicación web en Node.js se suscribe al tema y reenvía cada lectura al navegador por WebSocket, donde se grafica en vivo.

```
ESP32 (Wokwi) --MQTT--> broker.hivemq.com --MQTT--> servidor Node.js --WebSocket--> navegador
```

## Estructura

| Ruta | Contenido |
|---|---|
| `app/` | La aplicación web del curso, basada en el ejemplo de Microsoft [web-apps-node-iot-hub-data-visualization](https://github.com/Azure-Samples/web-apps-node-iot-hub-data-visualization) (licencia MIT, ver `app/LICENSE-microsoft.txt`). Admite dos fuentes de datos: `FUENTE=mqtt` o `FUENTE=azure`. |
| `app/esp32/main.py` | Código MicroPython del ESP32. Respecto al original (`main_original_profesor.py`), reintenta la conexión, usa un identificador de cliente único y se reconecta si el broker corta la sesión. |
| `monitoreo/registrar_mqtt.py` | Se suscribe al mismo tema como un cliente más y guarda cada lectura en CSV. Cada 10 s mide el tiempo de ida y vuelta al broker. |
| `monitoreo/graficas_mqtt.py` | Genera la línea de tiempo, la distribución de intervalos y el resumen. |
| `monitoreo/datos/`, `monitoreo/graficas/` | Datos y resultados del monitoreo del 6 de diciembre de 2026. |

## Uso

Requiere Node.js 20.12 o superior y Python 3.10 o superior.

```bash
cd app
npm install
cp .env.example .env        # en .env: FUENTE=mqtt y MQTT_TOPIC="<equipo>/datos" (entre comillas)
npm start                   # abre http://localhost:3000
npm run prueba-mqtt         # opcional, en otra terminal: lecturas simuladas para probar sin dispositivo
```

En Wokwi, pega `app/esp32/main.py` en `main.py`, cambia `EQUIPO` por el mismo nombre del tema (sin `/datos`) e inicia la simulación.

Para registrar y analizar el monitoreo:

```bash
pip install paho-mqtt pandas matplotlib
cd monitoreo
python registrar_mqtt.py --tema "<equipo>/datos" --minutos 10
python graficas_mqtt.py
```

## Resultados

- Lecturas cada **2,28 s** mientras la simulación estuvo visible (52 de 66 intervalos).
- Tiempo de ida y vuelta al broker: **170 ms** (mediana de 60 mediciones).
- Cada cambio del sensor en Wokwi llegó a la página en el siguiente envío. El aire se encendió al superar 30 °C y se apagó al bajar.
- Los huecos en los datos coinciden con los momentos en que la pestaña de Wokwi quedó en segundo plano: el navegador frena la simulación. No hubo pérdidas en la red.

![Línea de tiempo del monitoreo](monitoreo/graficas/linea_tiempo.png)

## Seguridad

- El archivo `.env` no se versiona (está en `.gitignore`). `.env.example` solo trae valores de ejemplo.
- El broker de HiveMQ es **público**: cualquiera que conozca el tema puede leer o publicar mensajes. No se envían datos personales.
