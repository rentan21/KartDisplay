# ============================================
# KartDisplay – WLAN Datenserver
# Erreichbar unter http://192.168.0.237:5000
# ============================================
from flask import Flask, jsonify, render_template_string
import threading
from config.settings import SERVER_PORT

app = Flask(__name__)
_sensor_manager = None

HTML_SEITE = '''
<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>KartDisplay Live</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            background: #080810;
            color: #eee;
            font-family: 'Courier New', monospace;
            padding: 20px;
        }
        h1 {
            color: #ff5500;
            font-size: 24px;
            margin-bottom: 20px;
            letter-spacing: 4px;
        }
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 12px;
        }
        .karte {
            background: rgba(12,12,28,0.9);
            border: 1px solid rgba(255,255,255,0.08);
            border-radius: 8px;
            padding: 12px;
            position: relative;
            overflow: hidden;
        }
        .karte::before {
            content: '';
            position: absolute;
            left: 0; top: 0; bottom: 0;
            width: 3px;
        }
        .karte.orange::before { background: #ff5500; }
        .karte.blau::before   { background: #1199ff; }
        .karte.gruen::before  { background: #00ff99; }
        .karte.lila::before   { background: #bb55ff; }
        .karte.rot::before    { background: #ff0000; }
        .label {
            font-size: 10px;
            color: #555;
            letter-spacing: 2px;
            text-transform: uppercase;
            margin-bottom: 4px;
        }
        .wert {
            font-size: 28px;
            font-weight: bold;
            color: #fff;
        }
        .einheit {
            font-size: 12px;
            color: #666;
            margin-left: 4px;
        }
        .warn { color: #ff2200 !important; }
        .ok   { color: #00ff99 !important; }
        #status {
            margin-bottom: 16px;
            font-size: 12px;
            color: #555;
        }
        .rundenzeiten {
            margin-top: 20px;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            font-size: 13px;
        }
        th {
            color: #ff5500;
            text-align: left;
            padding: 6px;
            border-bottom: 1px solid #333;
        }
        td {
            padding: 6px;
            border-bottom: 1px solid #1a1a2e;
            color: #aaa;
        }
        td.best { color: #00ff99; font-weight: bold; }
    </style>
    <script>
        async function aktualisieren() {
            try {
                const r = await fetch('/api/daten');
                const d = await r.json();

                document.getElementById('rpm').textContent =
                    d.rpm;
                document.getElementById('speed').textContent =
                    d.geschwindigkeit.toFixed(0);
                document.getElementById('wasser').textContent =
                    d.wasser_temp.toFixed(0);
                document.getElementById('oel').textContent =
                    d.oel_temp.toFixed(0);
                document.getElementById('oeldruck').textContent =
                    d.oeldruck.toFixed(1);
                document.getElementById('aussen').textContent =
                    d.aussen_temp.toFixed(0);
                document.getElementById('g_lat').textContent =
                    d.g_lateral.toFixed(2);
                document.getElementById('g_lon').textContent =
                    d.g_longitudinal.toFixed(2);
                document.getElementById('runde').textContent =
                    d.aktuelle_runde;

                // Rundenzeit
                const rz = d.rundenzeit;
                const rzStr = Math.floor(rz/60) + ':' +
                    String(Math.floor(rz%60)).padStart(2,'0') + '.' +
                    String(Math.floor((rz%1)*1000)).padStart(3,'0');
                document.getElementById('rundenzeit').textContent = rzStr;

                // Bestzeit
                if (d.beste_zeit) {
                    const bz = d.beste_zeit;
                    const bzStr = Math.floor(bz/60) + ':' +
                        String(Math.floor(bz%60)).padStart(2,'0') + '.' +
                        String(Math.floor((bz%1)*1000)).padStart(3,'0');
                    document.getElementById('bestzeit').textContent = bzStr;
                }

                // GPS Status
                const gps = document.getElementById('gps');
                gps.textContent = d.gps_fix ? 'FIX' : 'NO FIX';
                gps.className   = 'wert ' + (d.gps_fix ? 'ok' : 'warn');

                // Warnungen
                const warnDiv = document.getElementById('warnungen');
                if (d.warnungen && d.warnungen.length > 0) {
                    warnDiv.textContent = '⚠ ' + d.warnungen.join(' | ');
                    warnDiv.style.color = '#ff2200';
                } else {
                    warnDiv.textContent = 'Alle Werte im grünen Bereich';
                    warnDiv.style.color = '#00ff99';
                }

                document.getElementById('status').textContent =
                    'Letztes Update: ' + new Date().toLocaleTimeString();

            } catch(e) {
                document.getElementById('status').textContent =
                    'Verbindung unterbrochen...';
            }
        }
        // Alle 500ms aktualisieren
        setInterval(aktualisieren, 500);
        aktualisieren();
    </script>
</head>
<body>
    <h1>KART DISPLAY LIVE</h1>
    <div id="status">Verbinde...</div>
    <div id="warnungen" style="margin-bottom:16px;font-size:13px;"></div>

    <div class="grid">
        <div class="karte orange">
            <div class="label">Drehzahl</div>
            <div><span class="wert" id="rpm">0</span>
            <span class="einheit">RPM</span></div>
        </div>
        <div class="karte blau">
            <div class="label">Geschwindigkeit</div>
            <div><span class="wert" id="speed">0</span>
            <span class="einheit">km/h</span></div>
        </div>
        <div class="karte orange">
            <div class="label">Wassertemperatur</div>
            <div><span class="wert" id="wasser">0</span>
            <span class="einheit">°C</span></div>
        </div>
        <div class="karte orange">
            <div class="label">Öltemperatur</div>
            <div><span class="wert" id="oel">0</span>
            <span class="einheit">°C</span></div>
        </div>
        <div class="karte gruen">
            <div class="label">Öldruck</div>
            <div><span class="wert" id="oeldruck">0.0</span>
            <span class="einheit">bar</span></div>
        </div>
        <div class="karte blau">
            <div class="label">Außentemperatur</div>
            <div><span class="wert" id="aussen">0</span>
            <span class="einheit">°C</span></div>
        </div>
        <div class="karte lila">
            <div class="label">G-Kraft Lateral</div>
            <div><span class="wert" id="g_lat">0.00</span>
            <span class="einheit">G</span></div>
        </div>
        <div class="karte lila">
            <div class="label">G-Kraft Longitudinal</div>
            <div><span class="wert" id="g_lon">0.00</span>
            <span class="einheit">G</span></div>
        </div>
        <div class="karte blau">
            <div class="label">Aktuelle Runde</div>
            <div><span class="wert" id="runde">1</span></div>
        </div>
        <div class="karte orange">
            <div class="label">Rundenzeit</div>
            <div><span class="wert" id="rundenzeit">0:00.000</span></div>
        </div>
        <div class="karte gruen">
            <div class="label">Bestzeit</div>
            <div><span class="wert" id="bestzeit">–:––.–––</span></div>
        </div>
        <div class="karte blau">
            <div class="label">GPS</div>
            <div><span class="wert" id="gps">–</span></div>
        </div>
    </div>
</body>
</html>
'''

@app.route('/')
def index():
    return render_template_string(HTML_SEITE)

@app.route('/api/daten')
def api_daten():
    if _sensor_manager is None:
        return jsonify({'fehler': 'Sensor Manager nicht bereit'}), 503
    return jsonify(_sensor_manager.get_daten())

@app.route('/api/neue_runde', methods=['POST'])
def api_neue_runde():
    if _sensor_manager:
        zeit = _sensor_manager.neue_runde()
        return jsonify({'rundenzeit': zeit})
    return jsonify({'fehler': 'Nicht verfügbar'}), 503

def starte_server(sensor_manager):
    global _sensor_manager
    _sensor_manager = sensor_manager
    thread = threading.Thread(
        target=lambda: app.run(
            host='0.0.0.0',
            port=SERVER_PORT,
            debug=False,
            use_reloader=False
        ),
        daemon=True
    )
    thread.start()
    print(f"Webserver gestartet auf http://192.168.0.237:{SERVER_PORT}")
