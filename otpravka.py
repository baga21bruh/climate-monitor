import socket
import json
import time
import math
import random

HOST = '127.0.0.1'
PORT = 65432


def temperature(t):
    return 22 + 3 * math.sin(2 * math.pi * t / 60) + random.uniform(-0.3, 0.3)


def humidity(t):
    return 50 + 8 * math.sin(2 * math.pi * t / 90) + random.uniform(-1, 1)


client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
client.connect((HOST, PORT))

t = 0
while True:
    packet = {
        'temperature': round(temperature(t), 2),
        'humidity': round(humidity(t), 2),
        'timestamp': time.time()
    }

    if t >= 60 and t % 60 in (0, 5):
        packet['temperature'] = 32.0
        packet['humidity'] = 75.0

    client.sendall((json.dumps(packet) + '\n').encode('utf-8'))
    time.sleep(5)
    t += 5