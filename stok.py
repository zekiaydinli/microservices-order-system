from flask import Flask, jsonify

app = Flask(__name__)

# Veritabanı yerine basit bir değişken kullanıyoruz (Başlangıçta 10 adet var)
stok_miktari = 10

@app.route('/stok-kontrol/<urun_id>')
def stok_kontrol(urun_id):
    global stok_miktari
    
    if stok_miktari > 0:
        stok_miktari -= 1 # Her siparişte 1 düşer
        return jsonify({"durum": "basarili", "mesaj": f"Stok var. Kalan: {stok_miktari}"})
    else:
        return jsonify({"durum": "hata", "mesaj": "Stok tukendi!"}), 404

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001)