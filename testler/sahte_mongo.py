"""Testler için bellekte çalışan minimal sahte MongoDB.

Yalnızca VeritabaniYoneticisi'nin kullandığı komutları taklit eder; böylece
testler MongoDB sunucusu çalışmadan da koşabilir.
Gerçek MongoDB'ye karşı test için:  GERCEK_MONGO=1 python testler/test_uygulama.py
"""
import copy
import re


class _Sonuc:
    def __init__(self, inserted_id=None):
        self.inserted_id = inserted_id


class SahteImlec:
    def __init__(self, belgeler):
        self.belgeler = belgeler

    def sort(self, anahtar, yon=1):
        kurallar = anahtar if isinstance(anahtar, list) else [(anahtar, yon)]
        for ad, y in reversed(kurallar):  # önce ikincil, sonra birincil anahtar (kararlı sıralama)
            self.belgeler.sort(key=lambda b: (b.get(ad) is None, b.get(ad)), reverse=(y == -1))
        return self

    def __iter__(self):
        return iter(self.belgeler)


class SahteKoleksiyon:
    def __init__(self):
        self.belgeler = []

    def _kosul(self, deger, kosul):
        if isinstance(kosul, dict):
            for islem, beklenen in kosul.items():
                if islem == "$in":
                    if deger not in beklenen:
                        return False
                elif islem == "$regex":
                    secenek = kosul.get("$options", "")
                    bayrak = re.IGNORECASE if "i" in secenek else 0
                    if deger is None or not re.search(beklenen, str(deger), bayrak):
                        return False
                elif islem == "$options":
                    continue
                else:
                    raise NotImplementedError(islem)
            return True
        return deger == kosul

    def _eslesir(self, belge, filtre):
        for anahtar, kosul in filtre.items():
            if anahtar == "$or":
                if not any(self._eslesir(belge, f) for f in kosul):
                    return False
            elif not self._kosul(belge.get(anahtar), kosul):
                return False
        return True

    def insert_one(self, belge):
        self.belgeler.append(copy.deepcopy(belge))
        return _Sonuc(belge.get("_id"))

    def find(self, filtre=None):
        return SahteImlec([copy.deepcopy(b) for b in self.belgeler
                           if self._eslesir(b, filtre or {})])

    def find_one(self, filtre=None):
        for b in self.find(filtre):
            return b
        return None

    def _guncelle(self, belge, guncelleme):
        for ad, deger in guncelleme.get("$set", {}).items():
            belge[ad] = deger
        for ad, deger in guncelleme.get("$inc", {}).items():
            belge[ad] = belge.get(ad, 0) + deger

    def update_one(self, filtre, guncelleme, upsert=False):
        for b in self.belgeler:
            if self._eslesir(b, filtre):
                self._guncelle(b, guncelleme)
                return
        if upsert:
            yeni = {k: v for k, v in filtre.items() if not k.startswith("$")}
            self._guncelle(yeni, guncelleme)
            self.belgeler.append(yeni)

    def find_one_and_update(self, filtre, guncelleme, upsert=False, return_document=None):
        self.update_one(filtre, guncelleme, upsert=upsert)
        return self.find_one(filtre)

    def delete_one(self, filtre):
        for i, b in enumerate(self.belgeler):
            if self._eslesir(b, filtre):
                del self.belgeler[i]
                return

    def delete_many(self, filtre):
        self.belgeler = [b for b in self.belgeler if not self._eslesir(b, filtre)]

    def count_documents(self, filtre):
        return len([b for b in self.belgeler if self._eslesir(b, filtre)])

    def distinct(self, alan):
        gorulen = []
        for b in self.belgeler:
            if alan in b and b[alan] not in gorulen:
                gorulen.append(b[alan])
        return gorulen

    def create_index(self, *args, **kwargs):
        return None


class SahteVeritabani:
    def __init__(self):
        self._koleksiyonlar = {}

    def __getattr__(self, ad):
        if ad.startswith("_"):
            raise AttributeError(ad)
        return self._koleksiyonlar.setdefault(ad, SahteKoleksiyon())


class SahteIstemci:
    def __init__(self):
        self._veritabanlari = {}

    def __getitem__(self, ad):
        return self._veritabanlari.setdefault(ad, SahteVeritabani())

    def close(self):
        pass
