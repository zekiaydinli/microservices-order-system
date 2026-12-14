import os
import time

print("🛡️ Security Monkey Uykudan Uyandi ve Taramaya Basliyor...\n")
time.sleep(1)

# Tarayacağımız servis dosyaları
dosyalar = ["order.py", "inventory.py", "payment.py"]

for dosya in dosyalar:
    try:
        with open(dosya, "r", encoding="utf-8") as f:
            kodlar = f.read()
            
            print(f"🔍 {dosya} dosyasi inceleniyor...")
            time.sleep(1)
            
            # 1. Güvenlik Açığı: Şifresiz İletişim (HTTP) kontrolü
            if "http://" in kodlar:
                print("  ❌ KRİTİK AÇIK: Servisler arasi sifresiz iletisim (HTTP) tespit edildi! (Bilgisayar korsanlari araya girebilir, HTTPS kullanilmali)")
                
            # 2. Güvenlik Açığı: Canlı ortamda test sunucusu kullanımı
            if "app.run" in kodlar:
                print("  ⚠️ UYARI: Flask gelistirici sunucusu tespit edildi. Bu sunucu canli (production) ortamda kullanilmamalidir!")
                
            print("-" * 40)
    except FileNotFoundError:
        print(f"  ❌ {dosya} bulunamadi, atliyor...")

print("📋 Security Monkey Raporu Tamamladi. Lutfen aciklari kapatin!")