/*
 * Lector de Azure IoT Hub: el del ejemplo original de Microsoft (event-hub-reader.js, licencia MIT).
 * Variables .env: IotHubConnectionString y EventHubConsumerGroup (ver el tutorial de Microsoft).
 */
const EventHubReader = require('./event-hub-reader.js');

async function iniciar(publicar) {
  const cs = process.env.IotHubConnectionString;
  const cg = process.env.EventHubConsumerGroup;
  if (!cs || !cg) throw new Error('Faltan IotHubConnectionString y EventHubConsumerGroup en el archivo .env');
  const lector = new EventHubReader(cs, cg);
  await lector.startReadMessage((mensaje, fecha, dispositivo) => {
    const datos = typeof mensaje === 'object' ? mensaje : JSON.parse(String(mensaje));
    const IotData = Object.fromEntries(Object.entries(datos).filter(([, v]) => typeof v === 'number'));
    publicar({ IotData, MessageDate: fecha || new Date().toISOString(), DeviceId: dispositivo });
  });
}

module.exports = { iniciar };
