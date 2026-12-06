/*
 * Basado en el ejemplo de Microsoft «web-apps-node-iot-hub-data-visualization» (licencia MIT).
 * Cambio: en lugar de solo temperatura y humedad, dibuja TODAS las variables numéricas que lleguen en IotData
 * (por ejemplo el acelerómetro del celular desde Arduino Cloud). Una línea por variable, últimos 50 puntos.
 */
/* eslint-disable no-undef */
$(document).ready(() => {
  const protocol = document.location.protocol.startsWith('https') ? 'wss://' : 'ws://';
  const webSocket = new WebSocket(protocol + location.host);
  fetch('/config').then((r) => r.json()).then((c) => { document.getElementById('fuente').innerText = `· fuente: ${c.fuente}`; });

  const COLORES = ['255, 159, 64', '54, 162, 235', '75, 192, 75', '255, 99, 132', '153, 102, 255', '201, 203, 207', '255, 205, 86'];
  const MAX = 50;

  class DeviceData {
    constructor(deviceId) {
      this.deviceId = deviceId;
      this.timeData = [];
      this.series = {}; // variable -> [valores]
    }

    addData(time, valores) {
      this.timeData.push(new Date(time).toLocaleTimeString());
      Object.keys(valores).forEach((k) => {
        if (!this.series[k]) this.series[k] = new Array(this.timeData.length - 1).fill(null);
      });
      Object.keys(this.series).forEach((k) => this.series[k].push(k in valores ? valores[k] : null));
      if (this.timeData.length > MAX) {
        this.timeData.shift();
        Object.values(this.series).forEach((s) => s.shift());
      }
    }
  }

  const devices = [];
  const chartData = { labels: [], datasets: [] };
  const myLineChart = new Chart(document.getElementById('iotChart').getContext('2d'), {
    type: 'line',
    data: chartData,
    options: { animation: false, scales: { yAxes: [{ type: 'linear', position: 'left' }] } },
  });

  const listOfDevices = document.getElementById('listOfDevices');
  const deviceCount = document.getElementById('deviceCount');
  let seleccionado = null;

  function pintar() {
    if (!seleccionado) return;
    chartData.labels = seleccionado.timeData;
    chartData.datasets = Object.keys(seleccionado.series).map((k, i) => {
      const c = COLORES[i % COLORES.length];
      return {
        label: k, data: seleccionado.series[k], fill: false, spanGaps: true,
        borderColor: `rgba(${c}, 1)`, backgroundColor: `rgba(${c}, 0.4)`, pointRadius: 2,
      };
    });
    myLineChart.update();
  }

  listOfDevices.addEventListener('change', () => {
    seleccionado = devices.find((d) => d.deviceId === listOfDevices.value);
    pintar();
  });

  webSocket.onmessage = (message) => {
    try {
      const m = JSON.parse(message.data);
      if (!m.MessageDate || !m.IotData || !Object.keys(m.IotData).length) return;
      let d = devices.find((x) => x.deviceId === m.DeviceId);
      if (!d) {
        d = new DeviceData(m.DeviceId);
        devices.push(d);
        const op = document.createElement('option');
        op.text = m.DeviceId; op.value = m.DeviceId;
        listOfDevices.appendChild(op);
        deviceCount.innerText = devices.length === 1 ? '1 dispositivo' : `${devices.length} dispositivos`;
        if (!seleccionado) { seleccionado = d; listOfDevices.value = d.deviceId; }
      }
      d.addData(m.MessageDate, m.IotData);
      if (d === seleccionado) {
        document.getElementById('ultimo').innerText = `${new Date(m.MessageDate).toLocaleTimeString()}  ${JSON.stringify(m.IotData)}`;
        pintar();
      }
    } catch (err) {
      console.error(err);
    }
  };
});
