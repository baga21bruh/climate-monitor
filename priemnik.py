import socket
import json
import time
import threading
import csv
from collections import deque

HOST = '127.0.0.1'
PORT = 65432
BUFFER_SIZE = 10
F = 0.1
T = 1 / F
WINDOW = 3
STEP = 0.1
TEMP_MIN, TEMP_MAX = 18, 27
HUM_MIN, HUM_MAX = 40, 60
REQUIRED = ('temperature', 'humidity', 'timestamp')

buffer = deque(maxlen=BUFFER_SIZE)
samples = []
records = []
rejected = 0
overwritten = 0
received = 0
lock = threading.Lock()


def is_valid(packet):
    if not isinstance(packet, dict):
        return False
    if any(key not in packet for key in REQUIRED):
        return False
    try:
        temp = float(packet['temperature'])
        hum = float(packet['humidity'])
    except (TypeError, ValueError):
        return False
    return -40 <= temp <= 80 and 0 <= hum <= 100


def receive(conn):
    global rejected, overwritten, received
    text = ''
    while True:
        data = conn.recv(1024).decode('utf-8')
        if not data:
            break
        text += data
        while '\n' in text:
            line, text = text.split('\n', 1)
            if not line.strip():
                continue
            try:
                packet = json.loads(line)
            except json.JSONDecodeError:
                packet = None
            with lock:
                if is_valid(packet):
                    received += 1
                    if len(buffer) == buffer.maxlen:
                        overwritten += 1
                    buffer.append(packet)
                else:
                    rejected += 1
                    print(f'Пакет отброшен: {line}')


def moving_average(values, n):
    window = values[-n:]
    if not window:
        return 0.0
    return round(sum(window) / len(window), 2)


def quantize(value, step=STEP):
    return round(round(value / step) * step, 1)


def check_thresholds(avg_t, avg_h):
    warnings = []
    if not (TEMP_MIN <= avg_t <= TEMP_MAX):
        warnings.append(f'температура {avg_t} °C вне нормы {TEMP_MIN}-{TEMP_MAX} °C')
    if not (HUM_MIN <= avg_h <= HUM_MAX):
        warnings.append(f'влажность {avg_h} % вне нормы {HUM_MIN}-{HUM_MAX} %')
    return warnings


server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind((HOST, PORT))
server.listen(1)

print(f'Сервер слушает {HOST}:{PORT}')
conn, addr = server.accept()
print(f'Подключение: {addr}')
print(f'F = {F} Гц, T = {T} с, шаг квантования = {STEP}, окно N = {WINDOW}, буфер = {BUFFER_SIZE}')

thread = threading.Thread(target=receive, args=(conn,), daemon=True)
thread.start()

start = time.monotonic()
last_sample = None
prev_received = 0
k = 0

try:
    while thread.is_alive():
        k += 1
        deadline = start + k * T
        now = time.monotonic()
        if deadline > now:
            time.sleep(deadline - now)
        sample_time = time.monotonic()

        with lock:
            last = buffer[-1] if buffer else None
            bad = rejected
            fill = len(buffer)
            lost = overwritten
            got = received

        if last is None:
            last_sample = sample_time
            prev_received = got
            print(f'Отсчёт №{k}: данных нет')
            continue

        dt = sample_time - last_sample if last_sample is not None else 0.0
        deviation = dt - T if last_sample is not None else 0.0
        new_packets = got - prev_received
        age = time.time() - last['timestamp']

        q_t = quantize(last['temperature'])
        q_h = quantize(last['humidity'])

        samples.append({'temperature': q_t, 'humidity': q_h})
        temps = [s['temperature'] for s in samples]
        hums = [s['humidity'] for s in samples]
        avg_t = moving_average(temps, WINDOW)
        avg_h = moving_average(hums, WINDOW)

        records.append({
            'n': k,
            'temperature': last['temperature'],
            'humidity': last['humidity'],
            'q_temperature': q_t,
            'q_humidity': q_h,
            'avg_temperature': avg_t,
            'avg_humidity': avg_h,
            'interval': round(dt, 3),
            'deviation': round(deviation, 3),
            'age': round(age, 3),
        })

        print(
            f'Отсчёт №{k}: T = {last["temperature"]} -> {q_t} -> {avg_t} °C | '
            f'H = {last["humidity"]} -> {q_h} -> {avg_h} % | '
            f'интервал: {dt:.3f} с | новых пакетов: {new_packets} | '
            f'буфер: {fill}/{BUFFER_SIZE}, вытеснено: {lost}, отброшено: {bad}'
        )

        for w in check_thresholds(avg_t, avg_h):
            print(f'  ВНИМАНИЕ: {w}')

        last_sample = sample_time
        prev_received = got

except KeyboardInterrupt:
    print('\nОстановка приёма')

finally:
    conn.close()
    with open('result.csv', 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=[
            'n', 'temperature', 'humidity',
            'q_temperature', 'q_humidity',
            'avg_temperature', 'avg_humidity',
            'interval', 'deviation', 'age'
        ])
        writer.writeheader()
        writer.writerows(records)
    print(f'Сохранено {len(records)} отсчётов в result.csv')