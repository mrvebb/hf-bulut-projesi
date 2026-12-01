# 🎭 Duygu Analizi: Hugging Face Modelleriyle Bulut Tabanlı Yapay Zekâ Uygulaması

Kullanıcının yazdığı cümledeki duyguları gösteren bir web uygulaması. Uygulama, Hugging Face'ten alınan hazır bir yapay zekâ modelini kullanır, Docker ile paketlenir ve **Microsoft Azure** bulutundaki bir Ubuntu sanal makinesinde çalıştırılır.

*Bulut Bilişim dersi projesi*

---

## Proje Hakkında

### Ne yapıyor?
Kullanıcı bir cümle yazar. Uygulama, cümledeki duyguları 11 duygu arasından tespit eder ve bunları emojiler ve olasılık grafiğiyle gösterir. Model **çok etiketlidir**, yani bir cümlede birden fazla duygu bulabilir:

> "Sınavı geçtiğimi öğrenince çok mutlu oldum, herkese teşekkür ederim!"
> → 😄 **Sevinç %99** · 🙏 **Minnet %94**

**Duygular:** 😠 Öfke · 😒 Küçümseme · 🤢 Tiksinti · 😨 Korku · 😞 Hayal kırıklığı · 🙏 Minnet · 😄 Sevinç · 🥰 Sevgi · 😐 Nötr · 😢 Üzüntü · 😲 Şaşkınlık

### Mimari

```
 Hugging Face Hub                Docker imajı                    Azure Sanal Makinesi (Ubuntu)
┌──────────────────┐   build   ┌───────────────────────┐   run   ┌──────────────────────────┐
│ tabularisai/     │ ────────▶ │ Python 3.12 + torch   │ ──────▶ │  Konteyner  :7860        │
│ multilingual-    │  (model   │ (CPU) + transformers  │         │  (Gradio web sunucusu)   │
│ emotion-         │  imaja    │ + gradio + app.py     │         └────────────┬─────────────┘
│ classification   │  gömülür) │ + model               │                      │ NSG: 7860 açık
└──────────────────┘           └───────────────────────┘                      ▼
                                                                 🌐 Kullanıcı: http://<IP>:7860
```

### Bulut bilişimle ilişkisi

| Kavram | Projedeki karşılığı |
|---|---|
| **IaaS (Hizmet olarak altyapı)** | Sunucu satın alınmadı; Azure'dan sanal makine kiralandı |
| **Sanallaştırma** | Uygulama, fiziksel bir sunucuda değil Azure sanal makinesinde çalışıyor |
| **Konteynerleştirme** | Docker ile uygulama ve tüm bağımlılıkları tek bir pakette; her ortamda aynı şekilde çalışıyor |
| **Ölçeklenebilirlik** | Sanal makinenin CPU/RAM'i ihtiyaca göre birkaç tıkla büyütülüp küçültülebilir |
| **Kullandığın kadar öde** | Sanal makine sadece çalıştığı süre için ücretlendirilir |
| **Bulut model deposu** | Model, Hugging Face Hub'dan hazır olarak alındı (eğitim gerekmedi) |
| **Ağ güvenliği** | Azure Network Security Group (NSG) ile sadece gerekli portlar açık |

### Kullanılan teknolojiler

| Teknoloji | Görevi |
|---|---|
| [tabularisai/multilingual-emotion-classification](https://huggingface.co/tabularisai/multilingual-emotion-classification) | Duygu modeli (XLM-RoBERTa tabanlı, 0,3 milyar parametre, 23 dil, Türkçe dahil) |
| Hugging Face `transformers` | Modeli indirip `pipeline` ile çalıştırmak |
| PyTorch (CPU sürümü) | Modelin hesaplamalarını yapan motor. GPU gerekmez, imaj küçük kalır. |
| Gradio | Web arayüzü |
| Docker | Uygulamayı paketleme ve çalıştırma |
| Microsoft Azure (Ubuntu VM) | Bulut sunucusu |

### Proje yapısı

```
hf-bulut-projesi/
├── app.py             # Model ve Gradio arayüzü
├── requirements.txt   # Python paketleri (sürümler sabit)
├── Dockerfile         # Docker imajının tarifi
├── .dockerignore      # Docker imajına girmeyecek dosyalar
├── .gitignore         # GitHub'a gitmeyecek dosyalar
└── README.md          # Bu dosya
```

### Model ayarları
- `function_to_apply="sigmoid"`: Her duygu diğerlerinden bağımsız olarak 0 ile 1 arasında puanlanır (çok etiketli sınıflandırma).
- `top_k=None`: 11 duygunun hepsinin puanı döndürülür.
- **Eşik 0,5:** Puanı %50'yi geçen duygular "tespit edildi" sayılır. Bu, model sayfasında önerilen değerdir.
- **Zayıf sinyal (%15):** Sonuç Nötr çıktığında, puanı %15'i geçen en güçlü duygu "en yakın duygu" olarak gösterilir.

---

## 1. Lokal Çalıştırma (Windows)

```powershell
git clone https://github.com/mrvebb/hf-bulut-projesi.git
cd hf-bulut-projesi

python -m venv venv
venv\Scripts\activate          # "running scripts is disabled" hatası alırsanız aşağıdaki nota bakın
pip install -r requirements.txt

python app.py
```
Tarayıcıda **http://localhost:7860** adresini açın. İlk çalıştırmada model (yaklaşık 1,1 GB) indirileceği için açılış birkaç dakika sürer.

> **Not:** PowerShell betik çalıştırmayı engelliyorsa, önce şu komutu bir kez çalıştırın:
> `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`

## 2. Docker ile Lokal Çalıştırma

```powershell
docker build -t duygu-analizi .
docker run -d --name duygu -p 7860:7860 duygu-analizi
```
Tarayıcıda **http://localhost:7860** adresini açın.

| Komut | Açıklama |
|---|---|
| `docker logs duygu` | Uygulamanın loglarını gösterir |
| `docker stop duygu` | Konteyneri durdurur |
| `docker rm duygu` | Konteyneri siler |

---

## 3. Azure Sanal Makinesine Kurulum (Ubuntu)

### Gereksinimler

| Kaynak | En az | Önerilen |
|---|---|---|
| RAM | 2 GB (örn. B1ms; ayrıca swap gerekir, bkz. Adım 3) | **4 GB (örn. B2s)** |
| Disk | 15 GB boş alan | Varsayılan 30 GB disk yeterli |
| İşletim sistemi | Ubuntu 22.04 / 24.04 | |

> Ölçüm: Konteyner çalışırken yaklaşık **700 MB RAM** kullanır. Ubuntu ve Docker da yaklaşık 400–500 MB kullanır. 1 GB RAM'li sanal makineler (B1s) yeterli değildir.

### Adım 1: Azure'da 7860 portunu açın

Azure, sanal makineye dışarıdan gelen bağlantıları varsayılan olarak engeller. Uygulamaya tarayıcıdan erişebilmek için 7860 portuna izin veren bir kural eklemeniz gerekir.

**Azure Portal ile:**
1. Azure Portal'da sanal makinenizi açın.
2. Sol menüden **Ağ / Networking** (yeni arayüzde **Network settings**) bölümüne gidin.
3. **Gelen bağlantı noktası kuralı ekle / Add inbound port rule** (veya **Create port rule → Inbound port rule**) seçeneğine tıklayın.
4. Kuralı şu ayarlarla oluşturun:
   - **Destination port ranges:** `7860`
   - **Protocol:** `TCP`
   - **Action:** `Allow`
   - **Name:** `gradio-7860`
5. **Add / Ekle** düğmesine basın.

**Alternatif: Azure CLI ile:**
```bash
az vm open-port --resource-group <KAYNAK_GRUBU> --name <VM_ADI> --port 7860 --priority 1010
```

### Adım 2: Sanal makineye bağlanın

```bash
ssh <kullanici_adi>@<VM_GENEL_IP_ADRESI>
```
Genel IP adresini Azure Portal'da sanal makinenin **Genel Bakış / Overview** sayfasında bulabilirsiniz.

### Adım 3: (Sadece 2 GB RAM veya daha azsa) Swap alanı ekleyin

Swap, RAM yetmediğinde diskin bir kısmını yedek bellek olarak kullanır. Böylece uygulama bellek yetersizliğinden çökmez.
```bash
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab   # Yeniden başlatınca da kalıcı olsun
free -h                                                     # Swap satırında 2.0Gi görünmeli
```

### Adım 4: Docker ve Git'i kurun

```bash
sudo apt update
sudo apt install -y docker.io git
sudo systemctl enable --now docker      # Docker'ı başlat ve sanal makine açılınca otomatik başlasın
sudo docker --version                   # Kurulumu doğrula
```

### Adım 5: Projeyi indirin ve imajı oluşturun

```bash
git clone https://github.com/mrvebb/hf-bulut-projesi.git
cd hf-bulut-projesi
sudo docker build -t duygu-analizi .
```
Build işlemi paketleri ve modeli indirdiği için birkaç dakika sürer.

### Adım 6: Uygulamayı başlatın

```bash
sudo docker run -d --name duygu -p 7860:7860 --restart unless-stopped duygu-analizi
```
| Parametre | Anlamı |
|---|---|
| `-d` | Arka planda çalıştır; SSH bağlantısını kapatsanız da uygulama çalışmaya devam eder |
| `-p 7860:7860` | Sanal makinenin 7860 portunu konteynerin 7860 portuna bağla |
| `--restart unless-stopped` | Sanal makine yeniden başlarsa veya uygulama çökerse konteyneri otomatik yeniden başlat |

Uygulamanın hazır olduğunu kontrol edin (yaklaşık 15–30 saniye sürer):
```bash
sudo docker logs duygu          # "Running on local URL: http://0.0.0.0:7860" satırı görünmeli
curl -I http://localhost:7860   # "HTTP/1.1 200 OK" dönmeli
```

### Adım 7: Tarayıcıdan erişin 🎉

Herhangi bir cihazdan (bilgisayar, telefon) şu adresi açın:
```
http://<VM_GENEL_IP_ADRESI>:7860
```

### Kod değiştiğinde güncelleme

```bash
cd ~/hf-bulut-projesi
git pull
sudo docker build -t duygu-analizi .
sudo docker rm -f duygu
sudo docker run -d --name duygu -p 7860:7860 --restart unless-stopped duygu-analizi
```

### Sorun giderme

| Sorun | Çözüm |
|---|---|
| Tarayıcıda sayfa açılmıyor | Adım 1'deki NSG kuralını kontrol edin. Adreste `https` değil `http` kullandığınızdan emin olun. |
| `sudo docker ps` listesinde konteyner yok | `sudo docker logs duygu` ile hatayı inceleyin |
| Loglarda `Killed` yazıyor veya konteyner sürekli yeniden başlıyor | RAM yetmiyor. Adım 3'teki swap alanını ekleyin veya sanal makinenin boyutunu büyütün. |
| Build sırasında `no space left on device` hatası | `sudo docker system prune -a` ile eski imajları silin. Gerekirse diski büyütün. |

> 💰 **Maliyet:** Sunumdan sonra Azure Portal'dan sanal makineyi **Durdur / Stop** ile kapatın (durumu "Stopped (deallocated)" olmalı). Böylece işlem ücreti işlemez. İşletim sisteminin içinden `shutdown` komutuyla kapatmak ücretlendirmeyi durdurmaz.

---

## Modelin Sınırlamaları

Model, duygunun açıkça ifade edildiği cümlelerde başarılıdır. Duygunun sadece durumdan anlaşıldığı cümlelerde ise genellikle "Nötr" der:

| Cümle | Sonuç | Değerlendirme |
|---|---|---|
| Gece yarısı kapının çaldığını duyunca çok korktum. | 😨 Korku %100 | ✅ Duygu açıkça yazılmış |
| Bütün gece yalnız başıma ağladım. | 😢 Üzüntü %100 | ✅ "Ağladım" güçlü bir ipucu |
| Köpeğim dün öldü. | 😐 Nötr (en yakın: Üzüntü %27) | ⚠️ Çıkarım gerekiyor |
| Sınavdan 20 aldım. | 😐 Nötr %99 | ❌ Dünya bilgisi gerekiyor |
| uzgunum *(Türkçe karakter olmadan)* | 😐 Nötr | ❌ "üzgünüm" yazılınca Üzüntü %99 |

**Nedenleri:**
- Model, cümleyi anlamaktan çok duygu bildiren kelimelere ("mutlu", "korktum", "teşekkür") dayanır. "Ölüm üzücüdür" gibi bir çıkarım için dünya bilgisi gerekir; bu boyuttaki bir sınıflandırma modelinde bu yetenek zayıftır.
- Model, büyük dil modellerinin ürettiği **sentetik** verilerle eğitilmiştir. Bu verilerde duygular genellikle açıkça ifade edilir.
- Model sayfasında dillere göre ayrı sonuç verilmemiştir; Türkçedeki başarısı ayrıca ölçülmemiştir.

Model sayfasının da belirttiği gibi, sonuçlar bir kişinin gerçek duygusu hakkında kesin bilgi olarak değil, **olasılıksal bir tahmin** olarak değerlendirilmelidir.
