# Freelancer Müşteri ve İş Takip Sistemi

Kütahya Dumlupınar Üniversitesi – Yazılım Mühendisliği – Görsel Programlama Dönem Projesi
**Öğrenci:** Sıla Avdatek (112513211045) · **Öğretim elemanı:** Dr. Naciye Nur Arslan

## Amaç
Bağımsız çalışan (freelancer) kişilerin müşterilerini, projelerini, ödemelerini ve teslim
tarihlerini tek bir masaüstü uygulamasından takip etmesini sağlar. Veriler MongoDB veritabanında
MongoDB'de kalıcı olarak saklanır.

## Özellikler
- **Müşteri yönetimi:** ekleme, listeleme, güncelleme, silme, ada göre arama
- **Proje takibi:** müşteriye bağlı projeler; bütçe, teslim tarihi ve durum (Bekliyor, Devam Ediyor,
  Tamamlandı, İptal); proje/müşteri adına göre arama; duruma ve ödeme durumuna göre filtreleme;
  teslim tarihine göre sıralama
- **Ödeme takibi:** her proje için ödeme kayıtları; ödenen/kalan tutar; Ödendi/Ödenmedi durumu
- **Ana panel:** toplam müşteri, aktif proje, bu ay ve toplam kazanç, yaklaşan teslim özeti,
  son eklenen projeler
- **Raporlama:** aylık kazanç çubuk grafiği, proje durum dağılımı pasta grafiği (Matplotlib),
  yıl seçimi
- **Gelişmiş özellikler:** teslimine 3 gün veya daha az kalan (ya da geciken) projeler için açılışta
  otomatik uyarı penceresi; kazanç raporunun CSV olarak dışa aktarılması
- **Doğrulama:** boş alan, geçersiz sayı/tarih/e-posta/telefon girişleri uyarı penceresiyle bildirilir

## Kurulum ve çalıştırma
1. Python 3.10 veya üzeri kurulu olmalıdır.
2. **MongoDB Community Server** kurulu ve çalışıyor olmalıdır
   (Windows'ta kurulumda "Install MongoDB as a Service" seçeneği işaretli olursa otomatik çalışır).
   Varsayılan adres: `mongodb://localhost:27017`, veritabanı adı: `freelancer_takip`.
3. Gerekli kütüphaneleri kurun:
   ```
   python -m pip install -r requirements.txt
   ```
4. (İsteğe bağlı) Örnek veri eklemek için:
   ```
   python ornek_veri.py
   ```
5. Uygulamayı başlatın:
   ```
   python main.py
   ```
Veritabanı ve koleksiyonlar ilk veri eklenince MongoDB tarafından otomatik oluşturulur.
MongoDB'ye bağlanılamazsa uygulama bir uyarı penceresi gösterip kapanır.
Testleri çalıştırmak için: `python testler/test_uygulama.py` (sunucu gerekmez, bellekte sahte MongoDB kullanır).

## Proje yapısı
```
main.py                      Ana pencere ve ekranlar arası geçiş
models/                      Veri sınıfları: Musteri, Proje, Odeme (doğrulama kuralları)
services/
  veritabani_yoneticisi.py   VeritabaniYoneticisi: MongoDB bağlantısı ve tüm veritabanı sorguları
  finans_yoneticisi.py       FinansYoneticisi: kazanç hesapları, yaklaşan teslimler, CSV raporu
ui/                          Qt Designer ile çizilen arayüz dosyaları (.ui): ana_panel, musteri_yonetimi,
                             proje_takibi, odemeler, raporlar; ortak tema dosyası stil.qss
views/                       Her .ui dosyasını yükleyen ve olayları bağlayan sınıflar:
                             ana_panel, musteri_ekrani, proje_ekrani, odeme_dialog, rapor_ekrani,
                             grafikler (matplotlib çizimi)
testler/                     Otomatik testler (sahte_mongo.py: sunucusuz test için)
ornek_veri.py                Örnek veri ekleme betiği
```
Arayüzler Qt Designer ile tasarlanmış, `uic.loadUi` ile yüklenir. Ana pencere (menü ve ekranlar arası geçiş) kodla kurulur.
Arayüz kodu veritabanı sorgusu içermez; veritabanı işlemleri yalnızca `VeritabaniYoneticisi` üzerinden yapılır.

## Veritabanı (MongoDB)
Üç koleksiyon kullanılır; belge kimlikleri (`_id`) ardışık tam sayılardır (`sayaclar` koleksiyonu üretir).

| Koleksiyon | Belge alanları |
|---|---|
| musteri | _id (musteri_id), ad_soyad, sirket, telefon, eposta |
| proje | _id (proje_id), musteri_id (müşteriye referans), proje_adi, butce, teslim_tarihi, durum |
| odeme | _id (odeme_id), proje_id (projeye referans), tutar, odeme_tarihi, odeme_durumu |

MongoDB'de yabancı anahtar kısıtı olmadığı için müşteri silinince projeleri, proje silinince
ödemeleri de `VeritabaniYoneticisi` içinde kodla silinir. Tarihler `YYYY-AA-GG` metni olarak
saklanır (sıralama ve ay/yıl filtreleri için).

## Kullanılan teknolojiler
Python 3, PyQt6, Qt Designer, MongoDB (`pymongo`), Matplotlib. Örnek veriler uydurmadır; gerçek kişi verisi
kullanılmamıştır.
