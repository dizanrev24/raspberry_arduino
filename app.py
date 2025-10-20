#!/usr/bin/env python3

from flask import Flask, render_template, jsonify, request
import paho.mqtt.client as mqtt
import json
from datetime import datetime

app = Flask(__name__)

# Configuración MQTT
MQTT_BROKER = "b185a6463a5644f4bce2ebf37879b755.s1.eu.hivemq.cloud"
MQTT_PORT = 8883
MQTT_USERNAME = "useer"
MQTT_PASSWORD = "User1234"
MQTT_TOPIC_SENSOR = "casa/sensor/distancia"
MQTT_TOPIC_LED_CONTROL = "casa/led/control"
MQTT_TOPIC_LED_STATUS = "casa/led/estado"

# Variables globales
client = None
ultima_distancia = 0
estado_led = "OFF"

def on_connect(client, userdata, flags, rc):
    """Callback cuando se conecta al broker MQTT"""
    if rc == 0:
        print("[INFO] Conectado al broker MQTT desde Flask")
        client.subscribe(MQTT_TOPIC_SENSOR)
        client.subscribe(MQTT_TOPIC_LED_STATUS)
    else:
        print(f"[ERROR] Error de conexión MQTT, código: {rc}")

def on_message(client, userdata, msg):
    """Callback cuando llega un mensaje MQTT"""
    global ultima_distancia, estado_led
    
    try:
        payload = msg.payload.decode()
        datos = json.loads(payload)
        
        if msg.topic == MQTT_TOPIC_SENSOR:
            if 'distancia' in datos:
                ultima_distancia = datos['distancia']
                print(f"[SENSOR] Distancia actualizada: {ultima_distancia} cm")
        
        elif msg.topic == MQTT_TOPIC_LED_STATUS:
            if 'estado' in datos:
                estado_led = datos['estado']
                print(f"[LED] Estado actualizado: {estado_led}")
    except Exception as e:
        print(f"[ERROR] Error procesando mensaje MQTT: {e}")

def conectar_mqtt():
    """Conectar con el broker MQTT"""
    global client
    try:
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION1)
        client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
        client.on_connect = on_connect
        client.on_message = on_message
        
        # Configurar SSL/TLS para HiveMQ
        client.tls_set(tls_version=mqtt.ssl.PROTOCOL_TLSv1_2)
        client.tls_insecure_set(False)
        
        client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
        client.loop_start()
        print("[INFO] MQTT iniciado con SSL/TLS")
        return True
    except Exception as e:
        print(f"[ERROR] No se pudo conectar a MQTT: {e}")
        return False

# Rutas API
@app.route('/api/sensor', methods=['GET'])
def obtener_sensor():
    """Obtener última lectura del sensor"""
    return jsonify({
        'distancia': ultima_distancia,
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/led/estado', methods=['GET'])
def obtener_estado_led():
    """Obtener estado del LED"""
    return jsonify({
        'estado': estado_led,
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/led/control', methods=['POST'])
def controlar_led():
    """Controlar LED (encender/apagar)"""
    try:
        datos = request.get_json()
        accion = datos.get('accion', '').upper()
        
        if accion not in ['ON', 'OFF']:
            return jsonify({'error': 'Acción inválida. Use ON u OFF'}), 400
        
        # Publicar comando a través de MQTT
        if client:
            client.publish(MQTT_TOPIC_LED_CONTROL, accion)
            return jsonify({
                'mensaje': f'LED {accion}',
                'accion': accion,
                'timestamp': datetime.now().isoformat()
            })
        else:
            return jsonify({'error': 'No conectado a MQTT'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/')
def index():
    """Página principal con interfaz HTML"""
    return render_template('index.html')

@app.route('/api/status', methods=['GET'])
def estado_general():
    """Obtener estado general del sistema"""
    return jsonify({
        'distancia': ultima_distancia,
        'estado_led': estado_led,
        'mqtt_conectado': client is not None,
        'timestamp': datetime.now().isoformat()
    })

if __name__ == '__main__':
    print("[INICIO] Iniciando servidor Flask...")
    
    # Conectar a MQTT
    if conectar_mqtt():
        # Ejecutar Flask
        app.run(host='0.0.0.0', port=5000, debug=False)
    else:
        print("[FATAL] No se pudo conectar a MQTT")