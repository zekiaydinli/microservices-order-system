# Python'un hafif bir sürümünü indir
FROM python:3.9-slim

# Çalışma klasörümüzü belirle
WORKDIR /app

# Bilgisayardaki tüm dosyaları Docker'ın içine kopyala
COPY . /app

# Gerekli paketleri kur
RUN pip install -r requirements.txt