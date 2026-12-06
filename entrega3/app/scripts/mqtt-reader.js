/*
 * Lector MQTT: se suscribe a un tema de un broker MQTT (por defecto el broker público de HiveMQ) y reenvía las
 * lecturas. Acepta mensajes JSON ({"temperatura": 25.1, "humedad": 60}) o un número solo.
 * Variables .env: MQTT_URL (mqtt://broker.hivemq.com:1883) y MQTT_TOPIC (por ejemplo poli/iot/equipo1/#).
 * Ojo: el broker público lo ve cualquiera; usen un tema propio y no publiquen datos personales.
 */
const mqtt = require('mqtt');

function numeros(obj, prefijo = '', out = {}) {
  Object.entries(obj).forEach(([k, v]) => {
    const clave = prefijo ? `${prefijo}_${k}` : k;
    if (typeof v === 'number') out[clave] = v;
    else if (typeof v === 'boolean') out[clave] = v ? 1 : 0; // p. ej. "aire": true del laboratorio de Wokwi
    else if (typeof v === 'string' && v.trim() !== '' && !Number.isNaN(Number(v))) out[clave] = Number(v);
    else if (v && typeof v === 'object') numeros(v, clave, out);
  });
  return out;
}

async function iniciar(publicar) {
  const url = process.env.MQTT_URL || 'mqtt://broker.hivemq.com:1883';
  let tema = (process.env.MQTT_TOPIC || '').trim();
  if (!tema) throw new Error('Falta MQTT_TOPIC en el archivo .env (por ejemplo "poli/iot/equipo1/#", con comillas)');
  // en un .env, «#» sin comillas se toma como comentario: «poli/iot/equipo1/#» llega como «poli/iot/equipo1/»
  if (tema.endsWith('/')) tema += '#';
  const cliente = mqtt.connect(url, { clientId: `poli-web-${Math.random().toString(16).slice(2, 8)}` });
  cliente.on('connect', () => {
    console.log(`Conectado a ${url}; suscrito a «${tema}»`);
    cliente.subscribe(tema);
  });
  cliente.on('error', (err) => console.error('Error MQTT:', err.message));
  cliente.on('message', (topic, mensaje) => {
    const texto = mensaje.toString();
    let datos;
    try { datos = JSON.parse(texto); } catch { datos = texto; }
    const IotData = typeof datos === 'object' && datos !== null ? numeros(datos)
      : (Number.isNaN(Number(datos)) ? {} : { [topic.split('/').pop()]: Number(datos) });
    if (Object.keys(IotData).length) publicar({ IotData, MessageDate: new Date().toISOString(), DeviceId: topic });
  });
}

module.exports = { iniciar };
