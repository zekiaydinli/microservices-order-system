import requests
import time
import random

print("🐒 Chaos Monkey kafesinden cikti ve sistemi izliyor...")

while True:
    time.sleep(3) # Her 3 saniyede bir hamle yapar
    zar = random.randint(1, 10)
    
    if zar > 7: # %30 ihtimalle saldırı yapar
        print("💥 Chaos Monkey saldiriyor: Odeme servisinin fisini cekiyor!")
        try:
            requests.get('http://127.0.0.1:5002/cokert')
        except:
            print("🐒 Odeme servisi zaten cokmus durumda, maymun guluyor.")
    else:
        print("🐵 Her sey yolunda, maymun muz yiyor...")