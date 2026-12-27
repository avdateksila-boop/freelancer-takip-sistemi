"""Qt gerektirmeyen otomatik testler (modeller, veritabanı, finans hesapları).

Çalıştırma:  python testler/test_uygulama.py   (ya da VS Code'da ▶)
Varsayılan olarak bellekte çalışan sahte MongoDB kullanılır (sunucu gerekmez).
Gerçek MongoDB'ye karşı:  GERCEK_MONGO=1 python testler/test_uygulama.py
"""
import csv
import os
import sys
import tempfile
import uuid
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from models.musteri import Musteri
from models.proje import Proje
from models.odeme import Odeme
from services.veritabani_yoneticisi import VeritabaniYoneticisi
from services.finans_yoneticisi import FinansYoneticisi
from testler.sahte_mongo import SahteIstemci


def gun(fark):
    return (date.today() + timedelta(days=fark)).isoformat()


class TestModeller(unittest.TestCase):
    def test_gecerli_musteri(self):
        self.assertEqual(Musteri("Ali Veli", "", "0555 111 22 33", "a@b.com").dogrula(), [])

    def test_gecersiz_musteri(self):
        self.assertEqual(len(Musteri("", "", "abc", "xyz").dogrula()), 3)

    def test_proje_dogrulama(self):
        self.assertEqual(Proje(1, "Site", "1000", gun(5)).dogrula(), [])
        self.assertTrue(Proje(1, "", "abc", "2026-13-45", "Yok").dogrula())
        self.assertTrue(Proje(1, "Site", "-5", gun(5)).dogrula())

    def test_kalan_gun(self):
        self.assertEqual(Proje(1, "Site", "1000", gun(3)).kalan_gun(), 3)
        self.assertEqual(Proje(1, "Site", "1000", gun(-2)).kalan_gun(), -2)

    def test_odeme_dogrulama(self):
        self.assertEqual(Odeme(1, "500", gun(0), "Ödendi").dogrula(), [])
        self.assertTrue(Odeme(1, "0", "bozuk", "Belki").dogrula())


class VeritabaniTabani(unittest.TestCase):
    def setUp(self):
        if os.environ.get("GERCEK_MONGO"):
            self.ad = "freelancer_test_" + uuid.uuid4().hex[:8]   # her test temiz bir veritabanı kullanır
            self.db = VeritabaniYoneticisi(veritabani_adi=self.ad)
        else:
            self.ad = None
            self.db = VeritabaniYoneticisi(istemci=SahteIstemci())
        self.klasor = tempfile.TemporaryDirectory()

    def tearDown(self):
        if self.ad:
            self.db.istemci.drop_database(self.ad)
        self.db.kapat()
        self.klasor.cleanup()


class TestVeritabani(VeritabaniTabani):
    def test_musteri_crud(self):
        mid = self.db.musteri_ekle(Musteri("Ali Veli", "Acme"))
        self.assertEqual(self.db.musterileri_listele()[0].ad_soyad, "Ali Veli")
        m = self.db.musterileri_listele()[0]
        m.sirket = "Yeni"
        self.db.musteri_guncelle(m)
        self.assertEqual(self.db.musterileri_listele("Ali")[0].sirket, "Yeni")
        self.assertEqual(self.db.musterileri_listele("xyz"), [])
        self.db.musteri_sil(mid)
        self.assertEqual(self.db.musteri_sayisi(), 0)

    def test_proje_filtre_ve_siralama(self):
        a = self.db.musteri_ekle(Musteri("Ahmet"))
        self.db.proje_ekle(Proje(a, "Geç", "1000", gun(20), "Bekliyor"))
        self.db.proje_ekle(Proje(a, "Erken", "1000", gun(2), "Devam Ediyor"))
        sirali = [p["proje_adi"] for p in self.db.projeleri_listele()]
        self.assertEqual(sirali, ["Erken", "Geç"])
        self.assertEqual(len(self.db.projeleri_listele(durum="Bekliyor")), 1)
        self.assertEqual(len(self.db.projeleri_listele(arama="ahm")), 2)

    def test_odeme_durumu_ve_filtre(self):
        a = self.db.musteri_ekle(Musteri("Ahmet"))
        p = self.db.proje_ekle(Proje(a, "Site", "1000", gun(5)))
        self.db.odeme_ekle(Odeme(p, "400", gun(0), "Ödendi"))
        self.assertEqual(self.db.projeleri_listele()[0]["odeme_durumu"], "Ödenmedi")
        self.db.odeme_ekle(Odeme(p, "600", gun(0), "Ödenmedi"))
        o = self.db.odemeleri_listele(p)[1]
        self.db.odeme_durumu_guncelle(o.odeme_id, "Ödendi")
        self.assertEqual(len(self.db.projeleri_listele(odeme="Ödendi")), 1)
        self.assertEqual(self.db.projeleri_listele(odeme="Ödenmedi"), [])

    def test_musteri_silinince_projeleri_de_silinir(self):
        a = self.db.musteri_ekle(Musteri("Ahmet"))
        p = self.db.proje_ekle(Proje(a, "Site", "1000", gun(5)))
        self.db.odeme_ekle(Odeme(p, "400", gun(0), "Ödendi"))
        self.db.musteri_sil(a)
        self.assertEqual(self.db.projeleri_listele(), [])
        self.assertEqual(self.db.odemeleri_listele(p), [])


class TestFinans(VeritabaniTabani):
    def hazirla(self):
        a = self.db.musteri_ekle(Musteri("Ahmet"))
        p1 = self.db.proje_ekle(Proje(a, "Yakın", "1000", gun(2), "Devam Ediyor"))
        p2 = self.db.proje_ekle(Proje(a, "Geciken", "1000", gun(-1), "Bekliyor"))
        p3 = self.db.proje_ekle(Proje(a, "Biten", "1000", gun(1), "Tamamlandı"))
        self.db.proje_ekle(Proje(a, "Uzak", "1000", gun(30), "Devam Ediyor"))
        self.db.odeme_ekle(Odeme(p1, "300", date.today().isoformat(), "Ödendi"))
        self.db.odeme_ekle(Odeme(p3, "700", date.today().isoformat(), "Ödenmedi"))
        return FinansYoneticisi(self.db)

    def test_ozet(self):
        o = self.hazirla().ozet()
        self.assertEqual(o["toplam_musteri"], 1)
        self.assertEqual(o["aktif_proje"], 2)
        self.assertEqual(o["toplam_kazanc"], 300)
        self.assertEqual(o["bu_ay_kazanc"], 300)

    def test_yaklasan_teslimler(self):
        adlar = [p["proje_adi"] for p in self.hazirla().yaklasan_teslimler(3)]
        self.assertEqual(adlar, ["Geciken", "Yakın"])  # bitmiş ve uzak olanlar yok

    def test_csv(self):
        f = self.hazirla()
        yol = os.path.join(self.klasor.name, "rapor.csv")
        f.csv_aktar(yol, date.today().year)
        with open(yol, encoding="utf-8-sig") as dosya:
            satirlar = list(csv.reader(dosya, delimiter=";"))
        self.assertIn(["Toplam", "300,00"], satirlar)
        self.assertIn(["Devam Ediyor", "2"], satirlar)


if __name__ == "__main__":
    unittest.main(verbosity=2)
