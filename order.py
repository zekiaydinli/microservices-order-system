from flask import Flask, jsonify, render_template_string
import requests

app = Flask(__name__)

# İŞTE FRONTEND (GÖRSEL ARAYÜZ) BURASI
html_sayfasi = """
<!DOCTYPE html>
<html>
<head>
    <title>Mikroservis Magaza</title>
    <style>
        body { font-family: Arial, sans-serif; text-align: center; margin-top: 50px; background-color: #f4f4f9; }
        .kutu { border: 1px solid #ccc; padding: 30px; width: 400px; margin: 0 auto; background-color: white; border-radius: 10px; box-shadow: 0 4px 8px rgba(0,0,0,0.1); }
        button { padding: 15px 30px; font-size: 16px; cursor: pointer; background-color: #28a745; color: white; border: none; border-radius: 5px; font-weight: bold; transition: background-color 0.3s;}
        button:disabled { background-color: #6c757d; cursor: not-allowed; }
        #sonuc { margin-top: 25px; font-weight: bold; font-size: 18px; padding: 15px; border-radius: 5px;}
        .adim { margin-bottom: 10px; font-size: 16px; }
    </style>
</head>
<body>
    <div class="kutu">
        <h2>📱 Yeni Nesil Akıllı Telefon</h2>
        <p>Mikroservis mimarisi ile anında sipariş verin.</p>
        <button id="satinAlButonu" onclick="siparisVer()">Sepete Ekle ve Satın Al</button>
        <div id="sonuc"></div>
    </div>

    <script>
        function siparisVer() {
            const sonucDiv = document.getElementById('sonuc');
            const buton = document.getElementById('satinAlButonu');
            
            // Butonu kilitle ki arka arkaya basılmasın
            buton.disabled = true;
            buton.innerText = "İşlem Yapılıyor...";
            
            // 1. Adım Animasyonu
            sonucDiv.style.backgroundColor = "#e9ecef";
            sonucDiv.style.color = "#000";
            sonucDiv.innerHTML = '<div class="adim">⏳ 1/3: Sipariş alındı, Stok Servisine soruluyor...</div>';

            // Bilgisayar çok hızlı olduğu için sunumda anlaşılsın diye bilerek 1.5 saniye bekletiyoruz
            setTimeout(() => {
                // 2. Adım Animasyonu
                sonucDiv.innerHTML += '<div class="adim" style="color: #d39e00;">📦 2/3: Stok ayrıldı, Ödeme Servisine bağlanılıyor...</div>';
                
                setTimeout(() => {
                    // 3. Adım: Gerçek Arka Plan İsteği
                    fetch('/siparis-ver/1')
                        .then(response => response.json())
                        .then(data => {
                            sonucDiv.innerHTML = ""; // Ekranı temizle
                            
                            if(data.sonuc.includes("HARIKA")) {
                                sonucDiv.style.backgroundColor = "#d4edda";
                                sonucDiv.style.color = "#155724";
                                sonucDiv.innerHTML = '✅ 3/3: ' + data.sonuc + '<br><br><span style="font-size:14px; font-weight:normal;">' + data.detay + '</span>';
                            } else {
                                sonucDiv.style.backgroundColor = "#f8d7da";
                                sonucDiv.style.color = "#721c24";
                                sonucDiv.innerHTML = '❌ HATA: ' + data.sonuc + '<br><br><span style="font-size:14px; font-weight:normal;">' + data.detay + '</span>';
                            }
                            
                            // Butonu eski haline getir
                            buton.disabled = false;
                            buton.innerText = "Tekrar Satın Al";
                        });
                }, 1500); // 1.5 saniye daha bekle
            }, 1500); // 1.5 saniye bekle
        }
    </script>
</body>
</html>
"""

@app.route('/')
def ana_sayfa():
    # BURASI DÜZELTİLDİ: HTML_SAYFASI yerine html_sayfasi yazıldı.
    return render_template_string(html_sayfasi)

@app.route('/siparis-ver/<urun_id>')
def siparis_ver(urun_id):
    try:
        stok_cevap = requests.get(f'http://inventory:5001/stok-kontrol/{urun_id}').json()
        
        if stok_cevap['durum'] == 'basarili':
            odeme_cevap = requests.get('http://payment:5002/odeme-yap').json()
            if odeme_cevap['durum'] == 'basarili':
                return jsonify({"sonuc": "HARIKA! Siparis Tamamlandi", "detay": stok_cevap['mesaj']})
            else:
                return jsonify({"sonuc": "ODEME HATASI", "detay": "Siparis alindi ama odeme servisi arizali."})
        else:
            return jsonify({"sonuc": "STOK HATASI", "detay": "Maalesef bu urun tukendi!"})
            
    except Exception as hata:
        return jsonify({"sonuc": "SİSTEM ÇÖKTÜ", "detay": "Arka plandaki servislerden birine ulaşılamıyor!"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)