import network
import time
import dht
from machine import Pin, ADC
from umqtt.simple import MQTTClient

BROKER = "broker.hivemq.com"
ID = "esp32-mohamed-01207"
T_LIGHT = ID + "/light"
T_LED = ID + "/led"
T_TEMP = ID + "/temp"
T_HUM = ID + "/humidity"
T_FAN = ID + "/fan"

LIGHT_THRESHOLD = 2000
TEMP_THRESHOLD = 30      # fan ON above this (°C)

ldr = ADC(Pin(34))
ldr.atten(ADC.ATTN_11DB)
led = Pin(2, Pin.OUT)
fan = Pin(4, Pin.OUT)
sensor = dht.DHT22(Pin(15))

sta = network.WLAN(network.STA_IF)
sta.active(True)
sta.connect("Wokwi-GUEST", "")
while not sta.isconnected():
    time.sleep(0.1)
print("WiFi connected")

led_manual = False
fan_manual = False

def on_msg(topic, msg):
    global led_manual, fan_manual
    print(topic, msg)
    if topic == T_LED.encode():
        if msg == b"ON":
            led_manual = True
            led.value(1)
        elif msg == b"OFF":
            led_manual = True
            led.value(0)
        elif msg == b"AUTO":
            led_manual = False
    elif topic == T_FAN.encode():
        if msg == b"ON":
            fan_manual = True
            fan.value(1)
        elif msg == b"OFF":
            fan_manual = True
            fan.value(0)
        elif msg == b"AUTO":
            fan_manual = False

client = MQTTClient(ID, BROKER)
client.set_callback(on_msg)
client.connect()
client.subscribe(T_LED)
client.subscribe(T_FAN)
print("MQTT connected")

last = 0
while True:
    client.check_msg()
    now = time.ticks_ms()
    if time.ticks_diff(now, last) > 3000:
        # light
        v = ldr.read()
        client.publish(T_LIGHT, str(v))
        if not led_manual:
            led.value(1 if v > LIGHT_THRESHOLD else 0)

        # temperature and humidity
        try:
            sensor.measure()
            t = sensor.temperature()
            h = sensor.humidity()
            client.publish(T_TEMP, str(t))
            client.publish(T_HUM, str(h))
            if not fan_manual:
                fan.value(1 if t > TEMP_THRESHOLD else 0)
            print("light", v, "| temp", t, "| hum", h)
        except OSError:
            print("DHT22 read failed")

        last = now
    time.sleep(0.1)