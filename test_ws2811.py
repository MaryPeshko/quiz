import time
from pi5neo import Pi5Neo

# Параметри: (SPI-пристрій, кількість діодів, швидкість SPI в кГц)
NUM_LEDS = 50  # вкажи свою кількість діодів/пікселів
neo = Pi5Neo('/dev/spidev0.0', NUM_LEDS, 800)

# Для WS2811 іноді порядок каналів GRB — якщо колір не той, просто зміни місцями

# Увімкнути всі 
neo.fill_strip(100, 255, 0)
neo.update_strip()
time.sleep(2)

# Увімкнути всі червоним
neo.fill_strip(0, 255, 0)
neo.update_strip()
time.sleep(2)

# Увімкнути всі синім
neo.fill_strip(0, 0, 255)
neo.update_strip()
time.sleep(2)

# Вимкнути
neo.clear_strip()
neo.update_strip()

