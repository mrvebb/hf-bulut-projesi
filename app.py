"""
Duygu Analizi Web Uygulaması
Hugging Face modeli: tabularisai/multilingual-emotion-classification
Kullanıcının yazdığı cümledeki duyguları (11 duygu, çok etiketli) gösterir.
"""

import gradio as gr
from transformers import pipeline

MODEL_ADI = "tabularisai/multilingual-emotion-classification"

# Bir duygunun "cümlede var" sayılması için gereken en düşük olasılık.
# Model sayfasında önerilen değer 0.5.
ESIK = 0.5

# Sonuç sadece "Nötr" çıktığında, eşiğin altında kalsa bile bu değeri geçen duyguyu
# "en yakın duygu" olarak göster. Model, duygu kelimesi geçmeyen cümlelerde
# (ör. "Köpeğim dün öldü.") doğru duyguyu düşük puanla bulabiliyor.
ZAYIF_ESIK = 0.15

TURKCE_KARAKTERLER = set("çğıöşüÇĞİÖŞÜ")

# Modelin İngilizce etiketlerini arayüzde Türkçe göstermek için sözlük
TURKCE_ETIKETLER = {
    "anger": "Öfke",
    "contempt": "Küçümseme",
    "disgust": "Tiksinti",
    "fear": "Korku",
    "frustration": "Hayal kırıklığı",
    "gratitude": "Minnet",
    "joy": "Sevinç",
    "love": "Sevgi",
    "neutral": "Nötr",
    "sadness": "Üzüntü",
    "surprise": "Şaşkınlık",
}

# Her duygu için emoji ve sonuç kartının arka planında kullanılacak açık (pastel) renk
DUYGU_STILI = {
    "Öfke":            ("😠", "#fde2e2"),
    "Küçümseme":       ("😒", "#ede7f6"),
    "Tiksinti":        ("🤢", "#e6f4d7"),
    "Korku":           ("😨", "#e3e8fd"),
    "Hayal kırıklığı": ("😞", "#fdebd9"),
    "Minnet":          ("🙏", "#fdf3d1"),
    "Sevinç":          ("😄", "#fff6cc"),
    "Sevgi":           ("🥰", "#fde4ef"),
    "Nötr":            ("😐", "#eef1f5"),
    "Üzüntü":          ("😢", "#dfeefc"),
    "Şaşkınlık":       ("😲", "#e0f6f4"),
}

# Model, uygulama açılırken BİR KEZ yüklenir (ilk çalıştırmada internetten indirilir,
# sonra önbellekten okunur). Her istekte yeniden yüklenseydi uygulama çok yavaş olurdu.
siniflandirici = pipeline(
    "text-classification",
    model=MODEL_ADI,
    function_to_apply="sigmoid",  # Çok etiketli model: her duygu bağımsız olarak 0-1 arası puanlanır
    top_k=None,                   # Sadece en yüksek duyguyu değil, 11 duygunun hepsini döndür
    device="cpu",                 # GPU yok; CPU'da çalıştır
)


def sonuc_karti(emojiler, baslik, notlar=(), renk="#eef1f5"):
    """Sonucu büyük emojili, renkli bir HTML kartı olarak hazırlar."""
    not_html = "".join(f'<div class="kart-not">{n}</div>' for n in notlar)
    return (
        f'<div class="sonuc-kart" style="background:{renk}">'
        f'<div class="kart-emoji">{" ".join(emojiler)}</div>'
        f'<div class="kart-baslik">{baslik}</div>{not_html}</div>'
    )


BOS_KART = sonuc_karti(["💬"], "Bir cümle yazın ve <b>Analiz Et</b>'e basın")


def duygulari_analiz_et(metin):
    """Arayüzden gelen cümleyi modele verir, sonuçları arayüzün beklediği biçimde döndürür."""
    if not metin or not metin.strip():
        return {}, BOS_KART

    # Model en fazla 192 token'ı dikkate alır; daha uzun metinler kesilir (hata vermemesi için)
    sonuclar = siniflandirici(metin, truncation=True, max_length=192)

    # Tek cümle verildiğinde bazı sürümler [[...]] (iç içe liste) döndürür; düzleştiriyoruz
    if sonuclar and isinstance(sonuclar[0], list):
        sonuclar = sonuclar[0]

    # {"Sevinç": 0.93, "Sevgi": 0.71, ...} biçimine çevir
    puanlar = {
        TURKCE_ETIKETLER.get(s["label"].lower(), s["label"]): float(s["score"])
        for s in sonuclar
    }

    # Grafikte duygu adlarının başında emoji görünsün: {"😄 Sevinç": 0.93, ...}
    grafik = {f"{DUYGU_STILI[d][0]} {d}": p for d, p in puanlar.items()}

    # Eşiği geçen, Nötr dışındaki duyguları yüksekten düşüğe sırala
    secilenler = sorted(
        [(d, p) for d, p in puanlar.items() if p >= ESIK and d != "Nötr"],
        key=lambda x: x[1],
        reverse=True,
    )

    if secilenler:
        # Bulunan her duygunun emojisi kartta büyük gösterilir; kartın rengi en güçlü duygudan gelir
        kart = sonuc_karti(
            emojiler=[DUYGU_STILI[d][0] for d, _ in secilenler],
            baslik=" · ".join(f"{d} %{p * 100:.0f}" for d, p in secilenler),
            renk=DUYGU_STILI[secilenler[0][0]][1],
        )
        return grafik, kart

    # Belirgin bir duygu yok (ya hiçbir şey eşiği geçmedi ya da sadece Nötr geçti)
    notlar = []

    # Nötr dışındaki en yüksek puanlı duyguyu bul; yeterince yüksekse "en yakın" olarak göster
    en_yakin, en_yakin_puan = max(
        ((d, p) for d, p in puanlar.items() if d != "Nötr"), key=lambda x: x[1]
    )
    if en_yakin_puan >= ZAYIF_ESIK:
        notlar.append(
            f"En yakın duygu: {DUYGU_STILI[en_yakin][0]} {en_yakin} "
            f"%{en_yakin_puan * 100:.0f} (zayıf sinyal)"
        )

    # Türkçe karakter kullanılmamışsa model kelimeleri tanıyamayabilir; kullanıcıyı uyar
    if not TURKCE_KARAKTERLER & set(metin):
        notlar.append(
            "💡 İpucu: Türkçe karakter (ç, ğ, ı, ö, ş, ü) kullanmak sonucu iyileştirir. "
            "Ör. \"uzgunum\" yerine \"üzgünüm\"."
        )

    kart = sonuc_karti(["😐"], "Belirgin bir duygu bulunamadı (Nötr)", notlar)
    return grafik, kart


# Arayüzde tıklanarak denenebilecek Türkçe örnek cümleler
ORNEK_CUMLELER = [
    "Sınavı geçtiğimi öğrenince çok mutlu oldum, herkese teşekkür ederim!",
    "Bu kadar beklememize rağmen kimse bize bir açıklama yapmadı, gerçekten sinir bozucu.",
    "Gece yarısı kapının çaldığını duyunca çok korktum.",
    "En yakın arkadaşım şehirden taşındı, onu çok özleyeceğim.",
    "Seni çok seviyorum, iyi ki hayatımdasın.",
    "Toplantı yarın saat onda başlayacak.",
    "Hiç beklemediğim bir anda karşımda eski öğretmenimi gördüm!",
]

# --- Görünüm ---
# Açık tonlu hazır tema: açık mavi ana renk, pembe ikincil renk
TEMA = gr.themes.Soft(primary_hue="sky", secondary_hue="pink", neutral_hue="slate")

# Sayfa arka planı için pastel geçiş ve sonuç kartının görünümü
CSS = """
.gradio-container { background: linear-gradient(135deg, #f0f7ff 0%, #fdf2f8 100%) !important; }
.sonuc-kart { border-radius: 16px; padding: 24px; text-align: center; color: #334155; }
.kart-emoji { font-size: 64px; line-height: 1.2; }
.kart-baslik { font-size: 20px; font-weight: 600; margin-top: 8px; }
.kart-not { font-size: 15px; margin-top: 10px; color: #475569; }
"""

# Bilgisayar koyu moddaysa Gradio da koyu açılır; adres çubuğuna ?__theme=light ekleyerek
# sayfanın her zaman açık modda açılmasını sağlıyoruz
ACIK_MOD_JS = """
() => {
    const url = new URL(window.location);
    if (url.searchParams.get('__theme') !== 'light') {
        url.searchParams.set('__theme', 'light');
        window.location.replace(url.href);
    }
}
"""

# --- Gradio arayüzü ---
with gr.Blocks(title="Duygu Analizi") as demo:
    gr.Markdown(
        "# 🎭 Duygu Analizi\n"
        "Bir cümle yazın, uygulama cümledeki duyguları göstersin. "
        f"Model: `{MODEL_ADI}` (11 duygu, çok dilli)."
    )

    with gr.Row():
        with gr.Column():
            giris = gr.Textbox(label="Cümle", placeholder="Bir cümle yazın...", lines=3)
            buton = gr.Button("Analiz Et", variant="primary")
            gr.Examples(examples=ORNEK_CUMLELER, inputs=giris, label="Örnek cümleler")
        with gr.Column():
            # Büyük emojili sonuç kartı
            kart_cikti = gr.HTML(BOS_KART)
            # gr.Label: duyguları olasılıklarıyla birlikte çubuk grafik gibi gösterir
            puan_cikti = gr.Label(label="Tüm duyguların olasılıkları", num_top_classes=11)

    # Butona basınca veya Enter'a basınca analiz fonksiyonu çalışır
    buton.click(duygulari_analiz_et, inputs=giris, outputs=[puan_cikti, kart_cikti])
    giris.submit(duygulari_analiz_et, inputs=giris, outputs=[puan_cikti, kart_cikti])


if __name__ == "__main__":
    # 0.0.0.0: sadece bu bilgisayardan değil, dışarıdan (Docker, sanal makine) gelen
    # bağlantıları da kabul et. 127.0.0.1 olsaydı Docker'da ve VM'de dışarıdan erişilemezdi.
    # Gradio 6'da tema, CSS ve JS ayarları launch() içine verilir.
    demo.launch(server_name="0.0.0.0", server_port=7860, theme=TEMA, css=CSS, js=ACIK_MOD_JS)
