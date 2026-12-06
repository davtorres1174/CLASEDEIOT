# Datos IoT en tiempo real (Node.js)

Adaptación del ejemplo de Microsoft «web-apps-node-iot-hub-data-visualization» (licencia MIT, ver LICENSE-microsoft.txt).
La misma aplicación web del tutorial «Visualización de datos en tiempo real desde Azure IoT Hub», con dos fuentes de datos:

- `FUENTE=mqtt`: el ESP32 del laboratorio de Wokwi publicando en el broker público de HiveMQ (sin cuentas ni llaves).
- `FUENTE=azure`: Azure IoT Hub, como en el tutorial original de Microsoft.

## Uso
1. Instala Node.js 20.12 o superior (https://nodejs.org, versión LTS).
2. En esta carpeta: `npm install`
3. Copia `.env.example` como `.env` y llena la fuente que vas a usar (el tema MQTT va entre comillas).
4. `npm start` y abre http://localhost:3000
5. Sin dispositivo, para probar la página: en otra terminal, `npm run prueba-mqtt`.
6. El código del ESP32 para Wokwi está en `esp32/main.py` (cópielo desde el archivo, no desde el PDF).

La página dibuja todas las variables numéricas que lleguen (una línea por variable, últimos 50 puntos).
