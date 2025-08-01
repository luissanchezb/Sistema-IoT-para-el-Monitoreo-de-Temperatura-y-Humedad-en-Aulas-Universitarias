import network
import time
import json
import dht
import machine
from machine import Pin, WDT
from umqtt.simple import MQTTClient
from ubinascii import hexlify
import utime
import neopixel

# === LED NEOPIXEL INTEGRADO ===
led = neopixel.NeoPixel(machine.Pin(48), 1)

def led_on(color=(0, 255, 0)):  # Verde por defecto
    led.fill(color)
    led.write()

def led_off():
    led.fill((0, 0, 0))
    led.write()

# === CONFIGURACIÓN WIFI === DEBE REEMPLAZAR CON SUS DATOS
SSID = 'SU RED WIFI'
PASSWORD = 'SU CONTRASEÑA WIFI'

# === CONFIGURACIÓN MQTT ===
BROKER = '10.150.253.2'
PORT = 1883
USERNAME = 'mqtt-uleam'
PASSWORD_MQTT = 'Mqtt-Uleam2025$'
CLIENT_ID = b'esp32-' + hexlify(machine.unique_id())

# === CONFIGURACIÓN DEL DISPOSITIVO ===
DEVICE_SERIAL = "MAINDEVICE"  # Serial del dispositivo
LOCATION_SLUG = "uleam"  # Slug de la ubicación

TOPIC_DATA = f"iot_uleam/{LOCATION_SLUG}"

# === SENSOR ===
sensor = dht.DHT22(Pin(7))

# === WATCHDOG (reinicio si se cuelga más de 120 segundos) ===
wdt = WDT(timeout=120000)  # 120 segundos

# === CONEXIÓN WIFI ===
def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    attempt = 0
    if not wlan.isconnected():
        print('🔌 Conectando a la red WiFi...')
        led_on((0, 0, 255))  # 🔵 Azul mientras conecta WiFi
        wlan.connect(SSID, PASSWORD)
        while not wlan.isconnected():
            attempt += 1
            print(f"⏳ Esperando conexión WiFi... Intento {attempt}")
            time.sleep(1)
    led_off()
    print('✅ Conectado a WiFi:', wlan.ifconfig())
    return wlan

# === CONEXIÓN MQTT ===
def connect_mqtt():
    client = MQTTClient(
        client_id=CLIENT_ID,
        server=BROKER,
        port=PORT,
        user=USERNAME,
        password=PASSWORD_MQTT,
        keepalive=60
    )
    try:
        print('🔌 Conectando al broker MQTT...')
        led_on((255, 255, 0))  # 🟡 Amarillo mientras conecta MQTT
        client.connect()
        print('✅ Conectado al broker MQTT')
        led_off()
        return client
    except Exception as e:
        print('❌ Error al conectar al broker MQTT:', e)
        led_on((255, 0, 0))  # 🔴 Rojo: Error
        time.sleep(5)
        return None

# === CONSTRUIR MENSAJE JSON ===
def build_message():
    try:
        sensor.measure()
        temp = sensor.temperature()
        hum = sensor.humidity()

        date_time = utime.localtime()
        date_str = "{:02d}/{:02d}/{:04d} {:02d}:{:02d}:{:02d}".format(
            date_time[2], date_time[1], date_time[0],
            date_time[3], date_time[4], date_time[5]
        )

        message = {
            "Sensor": DEVICE_SERIAL,
            "temperatura": temp,
            "humedad": hum,
            "timestamp": utime.time(),
            "dateTime": date_str
        }
        return json.dumps(message)

    except OSError as e:
        print('❌ Error al leer el sensor:', e)
        return None

# === PUBLICAR MENSAJE ===
def publish(client, topic, message):
    try:
        led_on((0, 255, 0))  # 🟢 Verde mientras publica
        client.publish(topic, message)
        print(f"📨 Publicado en {topic}")
    except Exception as e:
        print(f"❌ Error al publicar en {topic}:", e)
        led_on((255, 0, 0))  # 🔴 Rojo: Error
        time.sleep(3)
        raise e
    finally:
        led_off()

# === PROGRAMA PRINCIPAL ===
def main():
    wlan = connect_wifi()
    client = connect_mqtt()

    while True:
        try:
            wdt.feed()  # 🐶 Alimenta el watchdog en cada ciclo

            # Verificar WiFi
            if not wlan.isconnected():
                print("⚠️ WiFi desconectado, intentando reconectar...")
                wlan = connect_wifi()

            # Verificar MQTT
            if client is None:
                client = connect_mqtt()

            data_message = build_message()
            if data_message:
                print(f"📦 {data_message}")
                publish(client, TOPIC_DATA, data_message)
            else:
                print('⚠️  Lectura fallida del sensor.')

            time.sleep(30)  # Intervalo de publicación

        except Exception as e:
            print(f"💥 Error inesperado: {e}")
            try:
                client.disconnect()
            except:
                pass
            client = None
            led_on((255, 0, 0))  # 🔴 Rojo: Error
            time.sleep(5)

# === EJECUTAR ===
if __name__ == '__main__':
    main()

