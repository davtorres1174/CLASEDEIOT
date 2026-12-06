/*
 * Visualización de datos IoT en tiempo real con Node.js.
 * Basado en el ejemplo de Microsoft «web-apps-node-iot-hub-data-visualization» (Copyright (c) Microsoft, licencia MIT).
 * Cambio principal: la fuente de datos se elige con FUENTE=mqtt | azure (archivo .env).
 *   - mqtt:    se suscribe a un tema de un broker MQTT (por defecto el broker público de HiveMQ).
 *   - azure:   el lector original del ejemplo (IoT Hub → punto de conexión compatible con Event Hubs).
 * El servidor reenvía cada lectura por WebSocket a la página, que dibuja las variables numéricas que lleguen.
 */
const express = require('express');
const http = require('http');
const path = require('path');
const WebSocket = require('ws');

try { process.loadEnvFile(path.join(__dirname, '.env')); } catch { /* sin .env: se usan las variables del sistema */ }

const FUENTE = (process.env.FUENTE || 'mqtt').toLowerCase();
const app = express();
app.use(express.static(path.join(__dirname, 'public')));
app.get('/config', (req, res) => res.json({ fuente: FUENTE }));
app.use((req, res) => res.redirect('/'));

const server = http.createServer(app);
const wss = new WebSocket.Server({ server });
wss.broadcast = (data) => {
  wss.clients.forEach((client) => {
    if (client.readyState === WebSocket.OPEN) client.send(data);
  });
};

// Cada lector llama a esta función con { IotData: {variable: valor, ...}, MessageDate, DeviceId }
function publicar(payload) {
  console.log(`[${payload.DeviceId}] ${JSON.stringify(payload.IotData)}`);
  wss.broadcast(JSON.stringify(payload));
}

server.listen(process.env.PORT || 3000, () => {
  console.log(`Abre http://localhost:${server.address().port}  (fuente de datos: ${FUENTE})`);
});

(async () => {
  if (FUENTE === 'mqtt') await require('./scripts/mqtt-reader.js').iniciar(publicar);
  else if (FUENTE === 'azure') await require('./scripts/azure-reader.js').iniciar(publicar);
  else throw new Error(`FUENTE desconocida: ${FUENTE} (usa mqtt o azure)`);
})().catch((err) => {
  console.error(`No se pudo iniciar la fuente «${FUENTE}»: ${err.message}`);
  process.exitCode = 1;
});
