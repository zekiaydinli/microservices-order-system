from flask import Flask, jsonify

app = Flask(__name__)
salter_acik = True

@app.route('/odeme-yap')
def odeme_yap():
    if salter_acik:
        return jsonify({"durum": "basarili", "mesaj": "Odeme basariyla alindi."})
    else:
        return jsonify({"durum": "hata", "mesaj": "Odeme servisi su an calismiyor!"}), 500

@app.route('/cokert')
def cokert():
    global salter_acik
    salter_acik = False
    return "Salter indirildi."

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5002)