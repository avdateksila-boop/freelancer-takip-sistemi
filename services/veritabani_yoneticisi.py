import re

from pymongo import MongoClient, ReturnDocument
from pymongo.errors import PyMongoError

from models.musteri import Musteri
from models.odeme import Odeme

# Ekranların yakaladığı ortak veritabanı hata türü (bağlantı kopması, yazma hatası vb.)
VeritabaniHatasi = PyMongoError

VARSAYILAN_ADRES = "mongodb://localhost:27017"
VARSAYILAN_AD = "freelancer_takip"


def _icerir(metin):
    """Büyük/küçük harfe bakmadan 'metin geçsin' filtresi (MongoDB $regex)."""
    return {"$regex": re.escape(metin), "$options": "i"}


class VeritabaniYoneticisi:
    """MongoDB bağlantısını kurar ve tüm veritabanı işlemlerini yürütür.

    Koleksiyonlar: musteri, proje, odeme (+ id üretmek için sayaclar).
    Belge kimlikleri (_id) ardışık tam sayılardır; ekranlar eskisi gibi
    musteri_id / proje_id / odeme_id sayılarıyla çalışır.
    """

    def __init__(self, adres=VARSAYILAN_ADRES, veritabani_adi=VARSAYILAN_AD, istemci=None):
        if istemci is None:
            istemci = MongoClient(adres, serverSelectionTimeoutMS=3000)
            istemci.admin.command("ping")  # sunucu çalışmıyorsa burada hata verir
        self.istemci = istemci
        self.db = istemci[veritabani_adi]
        self.koleksiyonlari_hazirla()

    def koleksiyonlari_hazirla(self):
        """Sık sorgulanan alanlara indeks açar (varsa dokunmaz)."""
        self.db.proje.create_index("musteri_id")
        self.db.odeme.create_index("proje_id")

    def _sonraki_id(self, koleksiyon):
        """Koleksiyon için bir sonraki ardışık tam sayı kimliğini üretir."""
        sayac = self.db.sayaclar.find_one_and_update(
            {"_id": koleksiyon}, {"$inc": {"deger": 1}},
            upsert=True, return_document=ReturnDocument.AFTER)
        return sayac["deger"]

    # ---------- MÜŞTERİ İŞLEMLERİ (CRUD) ----------

    def musteri_ekle(self, musteri):
        """Müşteriyi kaydeder, yeni id'sini döndürür."""
        musteri_id = self._sonraki_id("musteri")
        self.db.musteri.insert_one({
            "_id": musteri_id, "ad_soyad": musteri.ad_soyad, "sirket": musteri.sirket,
            "telefon": musteri.telefon, "eposta": musteri.eposta})
        return musteri_id

    def musterileri_listele(self, arama=""):
        """Tüm müşterileri (ya da ada göre arananları) Musteri listesi olarak verir."""
        filtre = {"ad_soyad": _icerir(arama)} if arama else {}
        belgeler = self.db.musteri.find(filtre).sort("ad_soyad", 1)
        return [Musteri(b["ad_soyad"], b.get("sirket", ""), b.get("telefon", ""),
                        b.get("eposta", ""), musteri_id=b["_id"]) for b in belgeler]

    def musteri_guncelle(self, musteri):
        self.db.musteri.update_one(
            {"_id": musteri.musteri_id},
            {"$set": {"ad_soyad": musteri.ad_soyad, "sirket": musteri.sirket,
                      "telefon": musteri.telefon, "eposta": musteri.eposta}})

    def musteri_sil(self, musteri_id):
        """Müşteriyi, projelerini ve o projelerin ödemelerini siler."""
        proje_idleri = [p["_id"] for p in self.db.proje.find({"musteri_id": musteri_id})]
        self.db.odeme.delete_many({"proje_id": {"$in": proje_idleri}})
        self.db.proje.delete_many({"musteri_id": musteri_id})
        self.db.musteri.delete_one({"_id": musteri_id})

    # ---------- PROJE İŞLEMLERİ (CRUD) ----------

    def proje_ekle(self, proje):
        """Projeyi kaydeder, yeni id'sini döndürür."""
        proje_id = self._sonraki_id("proje")
        self.db.proje.insert_one({
            "_id": proje_id, "musteri_id": proje.musteri_id, "proje_adi": proje.proje_adi,
            "butce": float(proje.butce), "teslim_tarihi": proje.teslim_tarihi,
            "durum": proje.durum})
        return proje_id

    def _odenen_toplamlari(self, proje_idleri):
        """{proje_id: 'Ödendi' durumundaki ödemelerin toplamı} sözlüğü."""
        toplamlar = {}
        for o in self.db.odeme.find({"proje_id": {"$in": proje_idleri},
                                     "odeme_durumu": "Ödendi"}):
            toplamlar[o["proje_id"]] = toplamlar.get(o["proje_id"], 0) + o["tutar"]
        return toplamlar

    def projeleri_listele(self, arama="", durum="Tümü", odeme="Tümü"):
        """Projeleri müşteri adıyla birlikte, teslim tarihine göre sıralı verir.

        arama: proje adı veya müşteri adında geçen metin
        durum: "Tümü" ya da proje durumu
        odeme: "Tümü", "Ödendi" ya da "Ödenmedi"
        Her proje bir sözlük olarak döner.
        """
        filtre = {}
        if durum != "Tümü":
            filtre["durum"] = durum
        if arama:
            eslesen_musteriler = [m["_id"] for m in
                                  self.db.musteri.find({"ad_soyad": _icerir(arama)})]
            filtre["$or"] = [{"proje_adi": _icerir(arama)},
                             {"musteri_id": {"$in": eslesen_musteriler}}]
        belgeler = list(self.db.proje.find(filtre).sort(
            [("teslim_tarihi", 1), ("_id", 1)]))

        musteri_idleri = list({b["musteri_id"] for b in belgeler})
        musteri_adlari = {m["_id"]: m["ad_soyad"]
                          for m in self.db.musteri.find({"_id": {"$in": musteri_idleri}})}
        odenenler = self._odenen_toplamlari([b["_id"] for b in belgeler])

        projeler = []
        for b in belgeler:
            odenen = odenenler.get(b["_id"], 0)
            odeme_durumu = "Ödendi" if odenen >= b["butce"] else "Ödenmedi"
            if odeme != "Tümü" and odeme != odeme_durumu:
                continue
            projeler.append({
                "proje_id": b["_id"], "musteri_id": b["musteri_id"],
                "musteri_adi": musteri_adlari.get(b["musteri_id"], "?"),
                "proje_adi": b["proje_adi"], "butce": b["butce"], "odenen": odenen,
                "teslim_tarihi": b["teslim_tarihi"], "durum": b["durum"],
                "odeme_durumu": odeme_durumu,
            })
        return projeler

    def proje_guncelle(self, proje):
        self.db.proje.update_one(
            {"_id": proje.proje_id},
            {"$set": {"musteri_id": proje.musteri_id, "proje_adi": proje.proje_adi,
                      "butce": float(proje.butce), "teslim_tarihi": proje.teslim_tarihi,
                      "durum": proje.durum}})

    def proje_sil(self, proje_id):
        """Projeyi ve ödemelerini siler."""
        self.db.odeme.delete_many({"proje_id": proje_id})
        self.db.proje.delete_one({"_id": proje_id})

    # ---------- ÖDEME İŞLEMLERİ ----------

    def odeme_ekle(self, odeme):
        odeme_id = self._sonraki_id("odeme")
        self.db.odeme.insert_one({
            "_id": odeme_id, "proje_id": odeme.proje_id, "tutar": float(odeme.tutar),
            "odeme_tarihi": odeme.odeme_tarihi, "odeme_durumu": odeme.odeme_durumu})
        return odeme_id

    def odemeleri_listele(self, proje_id):
        belgeler = self.db.odeme.find({"proje_id": proje_id}).sort(
            [("odeme_tarihi", 1), ("_id", 1)])
        return [Odeme(b["proje_id"], b["tutar"], b["odeme_tarihi"], b["odeme_durumu"],
                      odeme_id=b["_id"]) for b in belgeler]

    def odeme_durumu_guncelle(self, odeme_id, yeni_durum):
        self.db.odeme.update_one({"_id": odeme_id}, {"$set": {"odeme_durumu": yeni_durum}})

    def odeme_sil(self, odeme_id):
        self.db.odeme.delete_one({"_id": odeme_id})

    # ---------- İSTATİSTİK SORGULARI ----------

    def musteri_sayisi(self):
        return self.db.musteri.count_documents({})

    def proje_durum_sayilari(self):
        """{'Bekliyor': 2, 'Tamamlandı': 1, ...} biçiminde sözlük verir."""
        sayilar = {}
        for p in self.db.proje.find({}):
            sayilar[p["durum"]] = sayilar.get(p["durum"], 0) + 1
        return sayilar

    def odenen_toplam(self, yil=None, ay=None):
        """'Ödendi' durumundaki ödemelerin toplamı (isteğe bağlı yıl/ay filtresiyle)."""
        filtre = {"odeme_durumu": "Ödendi"}
        if yil is not None and ay is not None:
            filtre["odeme_tarihi"] = {"$regex": f"^{yil:04d}-{ay:02d}"}
        elif yil is not None:
            filtre["odeme_tarihi"] = {"$regex": f"^{yil:04d}-"}
        elif ay is not None:
            filtre["odeme_tarihi"] = {"$regex": rf"^\d{{4}}-{ay:02d}"}
        return sum(o["tutar"] for o in self.db.odeme.find(filtre))

    def aylik_odenen(self, yil):
        """12 elemanlı liste: her ayın 'Ödendi' toplamı."""
        aylar = [0.0] * 12
        for o in self.db.odeme.find({"odeme_durumu": "Ödendi",
                                     "odeme_tarihi": {"$regex": f"^{yil:04d}-"}}):
            aylar[int(o["odeme_tarihi"][5:7]) - 1] += o["tutar"]
        return aylar

    def odeme_yillari(self):
        tarihler = self.db.odeme.distinct("odeme_tarihi")
        return sorted({int(t[:4]) for t in tarihler if t and t[:4].isdigit()})

    def kapat(self):
        self.istemci.close()
