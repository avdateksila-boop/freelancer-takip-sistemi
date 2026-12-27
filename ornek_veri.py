"""Uygulamayı denemek için örnek (uydurma) veri ekler.

Çalıştırma:  python ornek_veri.py
MongoDB çalışıyor olmalıdır. Veritabanında zaten müşteri varsa hiçbir şey eklemez.
Tarihler bugüne göre hesaplanır, böylece grafikler ve yaklaşan teslim uyarısı doludur.
"""
from datetime import date, timedelta

from models.musteri import Musteri
from models.proje import Proje
from models.odeme import Odeme
from services.veritabani_yoneticisi import VeritabaniYoneticisi


def gun(fark):
    """Bugünden `fark` gün sonrasının (ya da öncesinin) tarihini YYYY-AA-GG verir."""
    return (date.today() + timedelta(days=fark)).isoformat()


def main():
    db = VeritabaniYoneticisi()
    if db.musteri_sayisi() > 0:
        print("Veritabanında zaten kayıt var, örnek veri eklenmedi.")
        db.kapat()
        return

    musteriler = [
        ("Ahmet Yılmaz", "", "0552 000 00 00", "ahmet@ornek.com"),
        ("Ayşe Demir", "TechnoSoft", "0555 123 45 67", "ayse@ornek.com"),
        ("Mehmet Kaya", "Kaya Dijital", "0532 111 22 33", "mehmet@ornek.com"),
        ("Zeynep Arslan", "Arslan Danışmanlık", "0544 222 33 44", "zeynep@ornek.com"),
        ("Can Öztürk", "", "0506 333 44 55", "can@ornek.com"),
    ]
    mid = [db.musteri_ekle(Musteri(*m)) for m in musteriler]

    # (müşteri sırası, proje adı, bütçe, teslim, durum)
    projeler = [
        (0, "E-ticaret Sitesi", 15000, gun(2), "Devam Ediyor"),
        (1, "Mobil Arayüz", 8000, gun(25), "Bekliyor"),
        (1, "Logo Tasarımı", 2000, gun(-20), "Tamamlandı"),
        (2, "Kurumsal Web Sitesi", 12000, gun(10), "Devam Ediyor"),
        (2, "SEO Danışmanlığı", 3500, gun(-45), "Tamamlandı"),
        (3, "Marka Kimliği", 6000, gun(1), "Devam Ediyor"),
        (3, "Sosyal Medya Paketi", 2500, gun(-70), "Tamamlandı"),
        (4, "Mobil Uygulama", 20000, gun(60), "Bekliyor"),
        (0, "Blog Tasarımı", 3000, gun(-90), "İptal"),
    ]
    pid = {}
    for sira, ad, butce, teslim, durum in projeler:
        pid[ad] = db.proje_ekle(Proje(mid[sira], ad, butce, teslim, durum))

    # (proje adı, tutar, tarih, durum)
    odemeler = [
        ("E-ticaret Sitesi", 5000, gun(-15), "Ödendi"),
        ("E-ticaret Sitesi", 5000, gun(5), "Ödenmedi"),
        ("Kurumsal Web Sitesi", 4000, gun(-5), "Ödendi"),
        ("Marka Kimliği", 3000, gun(-30), "Ödendi"),
        ("Logo Tasarımı", 2000, gun(-18), "Ödendi"),
        ("SEO Danışmanlığı", 3500, gun(-40), "Ödendi"),
        ("Sosyal Medya Paketi", 1250, gun(-75), "Ödendi"),
        ("Sosyal Medya Paketi", 1250, gun(-65), "Ödendi"),
        ("Blog Tasarımı", 1000, gun(-85), "Ödendi"),
    ]
    for ad, tutar, tarih, durum in odemeler:
        db.odeme_ekle(Odeme(pid[ad], tutar, tarih, durum))

    print(f"{len(musteriler)} müşteri, {len(projeler)} proje, {len(odemeler)} ödeme eklendi.")
    db.kapat()


if __name__ == "__main__":
    main()
