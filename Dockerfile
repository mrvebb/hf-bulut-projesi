# Temel imaj: Python 3.12'nin küçültülmüş (slim) Debian sürümü.
# Lokalde de Python 3.12 kullandığımız için aynı sürümü seçtik.
FROM python:3.12-slim

# PYTHONUNBUFFERED: Logları beklemeden ekrana yaz (docker logs ile anında görmek için)
# PIP_NO_CACHE_DIR: pip'in indirme önbelleğini imajda tutma (imaj küçülür)
ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

# Güvenlik için uygulamayı root olmayan bir kullanıcıyla çalıştıracağız
RUN useradd --create-home kullanici
WORKDIR /home/kullanici/app

# Önce SADECE requirements.txt'yi kopyalayıp paketleri kuruyoruz.
# Docker her adımı katman olarak önbelleğe alır: app.py değişince paketler
# yeniden kurulmaz, sadece requirements.txt değişirse kurulur (build çok hızlanır).
COPY requirements.txt .
RUN pip install -r requirements.txt

USER kullanici

# Modeli imaj oluşturulurken (build) indiriyoruz. Böylece:
# - Konteyner her başladığında 1 GB'lık modeli tekrar indirmez, hızlı açılır
# - Sunum sırasında internet yavaş olsa bile uygulama çalışır
RUN python -c "from huggingface_hub import snapshot_download; \
snapshot_download('tabularisai/multilingual-emotion-classification')"

# Model artık imajın içinde: çalışırken Hugging Face'e bağlanıp güncelleme kontrolü yapma.
# Konteyner internete ihtiyaç duymadan, daha hızlı açılır.
ENV HF_HUB_OFFLINE=1

# Uygulama kodunu en son kopyalıyoruz (en sık değişen dosya bu)
COPY --chown=kullanici app.py .

# Uygulamanın dinlediği port (bilgi amaçlı; asıl yönlendirme docker run -p ile yapılır)
EXPOSE 7860

# Konteyner başladığında çalışacak komut
CMD ["python", "app.py"]
