import csv
import matplotlib.pyplot as plt


n = []
temp = []
hum = []
avg_temp = []
avg_hum = []

with open('result.csv', encoding='utf-8') as f:
    for row in csv.DictReader(f):
        n.append(int(row['n']))
        temp.append(float(row['temperature']))
        hum.append(float(row['humidity']))
        avg_temp.append(float(row['avg_temperature']))
        avg_hum.append(float(row['avg_humidity']))


fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 6))

ax1.plot(n, temp, marker='o', label='Сырые данные')
ax1.plot(n, avg_temp, marker='s', label='Скользящее среднее N=3')
ax1.set_title('Температура')
ax1.set_xlabel('Номер отсчёта')
ax1.set_ylabel('Температура, °C')
ax1.grid(True)
ax1.legend()

ax2.plot(n, hum, marker='o', label='Сырые данные')
ax2.plot(n, avg_hum, marker='s', label='Скользящее среднее N=3')
ax2.set_title('Влажность')
ax2.set_xlabel('Номер отсчёта')
ax2.set_ylabel('Влажность, %')
ax2.grid(True)
ax2.legend()

plt.tight_layout()
plt.savefig('grafik.png', dpi=150)
plt.show()