import socket
import json
import time
import threading
from collections import deque

HOST = '127.0.0.1'
PORT = 65432
BUFFER_SIZE = 10
F = 0.1
T = 1 / F
WINDOW = 3

buffer = deque(maxlen=BUFFER_SIZE)
samples = []
smoothed = []
lock = threading.Lock()


def receive(conn):
    text = ''
    while True:
        data = conn.recv(1024).decode('utf-8')
        if not data:
            break
        text += data
        while '\n' in text:
            line, text = text.split('\n', 1)
            if line.strip():
                packet = json.loads(line)
                with lock:
                    buffer.append(packet)


def moving_average(values, n):
    window = values[-n:]
    return round(sum(window) / len(window), 2)


server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind((HOST, PORT))
server.listen(1)

print(f'Сервер слушает {HOST}:{PORT}')
conn, addr = server.accept()
print(f'Подключение: {addr}')
print(f'F = {F} Гц, T = {T} с, окно скользящего среднего N = {WINDOW}')

thread = threading.Thread(target=receive, args=(conn,), daemon=True)
thread.start()

next_time = time.time() + T
while thread.is_alive():
    time.sleep(max(0, next_time - time.time()))
    next_time += T
    with lock:
        last = buffer[-1] if buffer else None
    if last is None:
        continue
    samples.append(last)
    temps = [s['temperature'] for s in samples]
    hums = [s['humidity'] for s in samples]
    avg_t = moving_average(temps, WINDOW)
    avg_h = moving_average(hums, WINDOW)
    smoothed.append({'temperature': avg_t, 'humidity': avg_h})
    print(f'Отсчёт №{len(samples)}: T = {last["temperature"]} °C -> {avg_t} °C | H = {last["humidity"]} % -> {avg_h} %')

conn.close()