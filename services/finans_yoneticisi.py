import csv
from datetime import date

from models.proje import DURUMLAR

AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
         "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


class FinansYoneticisi:
    """Kazanç hesaplama, yaklaşan teslimler ve istatistik verilerini hazırlar."""

    def __init__(self, db):
        self.db = db

    def ozet(self):
        """Ana paneldeki kartlar için özet değerler."""
        bugun = date.today()
        durumlar = self.db.proje_durum_sayilari()
        return {
            "toplam_musteri": self.db.musteri_sayisi(),
            "aktif_proje": durumlar.get("Devam Ediyor", 0),
            "bu_ay_kazanc": self.db.odenen_toplam(bugun.year, bugun.month),
            "toplam_kazanc": self.db.odenen_toplam(),
            "yaklasan_teslim": len(self.yaklasan_teslimler()),
        }

    def yaklasan_teslimler(self, gun=3):
        """Teslimine `gun` ya da daha az kalan (veya geciken) bitmemiş projeler."""
        bugun = date.today()
        sonuc = []
        for p in self.db.projeleri_listele():
            if p["durum"] not in ("Bekliyor", "Devam Ediyor"):
                continue
            kalan = (date.fromisoformat(p["teslim_tarihi"]) - bugun).days
            if kalan <= gun:
                p["kalan_gun"] = kalan
                sonuc.append(p)
        return sorted(sonuc, key=lambda p: p["kalan_gun"])

    def son_projeler(self, adet=5):
        projeler = self.db.projeleri_listele()
        return sorted(projeler, key=lambda p: p["proje_id"], reverse=True)[:adet]

    def aylik_kazanc(self, yil):
        return self.db.aylik_odenen(yil)

    def durum_dagilimi(self):
        """Her proje durumu için proje sayısı (sıfır olanlar dahil)."""
        sayilar = self.db.proje_durum_sayilari()
        return {durum: sayilar.get(durum, 0) for durum in DURUMLAR}

    def yillar(self):
        """Dönem seçimi için yıl listesi (yeniden eskiye), bu yıl her zaman vardır."""
        return sorted(set(self.db.odeme_yillari()) | {date.today().year}, reverse=True)

    def csv_aktar(self, dosya_yolu, yil):
        """Aylık kazanç ve proje durum dağılımını Excel'de açılabilir CSV'ye yazar."""
        def tl(sayi):
            return f"{sayi:.2f}".replace(".", ",")

        aylik = self.aylik_kazanc(yil)
        with open(dosya_yolu, "w", newline="", encoding="utf-8-sig") as dosya:
            yazici = csv.writer(dosya, delimiter=";")
            yazici.writerow([f"Aylık Kazanç Raporu - {yil}"])
            yazici.writerow(["Ay", "Kazanç (TL)"])
            for ay_adi, tutar in zip(AYLAR, aylik):
                yazici.writerow([ay_adi, tl(tutar)])
            yazici.writerow(["Toplam", tl(sum(aylik))])
            yazici.writerow([])
            yazici.writerow(["Proje Durumu", "Proje Sayısı"])
            for durum, sayi in self.durum_dagilimi().items():
                yazici.writerow([durum, sayi])
