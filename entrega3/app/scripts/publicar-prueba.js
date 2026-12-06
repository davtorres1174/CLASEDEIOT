/*
 * Publicador de PRUEBA para el modo MQTT: envía cada segundo una lectura simulada (temperatura y humedad) al tema
 * del .env, para comprobar la página sin un dispositivo. Ctrl+C para detenerlo.
 */
const path = require('path');
const mqtt = require('mqtt');

try { process.loadEnvFile(path.join(__dirname, '..', '.env')); } catch { /* sin .env */ }
const url = process.env.MQTT_URL || 'mqtt://broker.hivemq.com:1883';
const configurado = (process.env.MQTT_TOPIC || 'poli-iot-prueba/datos').trim();
// Tema exacto (como «poli-iot-equipo1/datos» del laboratorio): se publica ahí mismo.
// Tema con comodín («…/#», o «…/» si el # se perdió como comentario del .env): se publica en «…/simulador».
const tema = /[#+]|\/$/.test(configurado)
  ? `${configurado.replace(/\/?[#+]?$/, '').replace(/\/+$/, '')}/simulador`
  : configurado;

const cliente = mqtt.connect(url);
let t = 0;
cliente.on('connect', () => {
  console.log(`Publicando en «${tema}» cada segundo…`);
  setInterval(() => {
    t += 1;
    const lectura = { temperatura: +(24 + 3 * Math.sin(t / 5)).toFixed(2), humedad: +(60 + 8 * Math.cos(t / 7)).toFixed(2) };
    cliente.publish(tema, JSON.stringify(lectura));
  }, 1000);
});
