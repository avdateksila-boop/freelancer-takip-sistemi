from pathlib import Path

from PyQt6 import uic
from PyQt6.QtWidgets import (
    QWidget, QTableWidgetItem, QMessageBox, QHeaderView,
)

from models.musteri import Musteri
from services.veritabani_yoneticisi import VeritabaniHatasi

# Qt Designer ile çizilen arayüz dosyası
UI_DOSYASI = Path(__file__).resolve().parent.parent / "ui" / "musteri_yonetimi.ui"


class MusteriEkrani(QWidget):
    """Ekran 2: Müşteri Yönetimi (ekle, listele, güncelle, sil, ara)."""

    def __init__(self, db):
        super().__init__()
        self.db = db
        self.secili_id = None  # tablodan seçilen müşterinin id'si
        self.arayuzu_kur()
        self.tabloyu_yenile()

    # ---------- ARAYÜZÜ KURMA ----------

    def arayuzu_kur(self):
        # Pencere ve bileşenler .ui dosyasından yüklenir;
        # her bileşen, Designer'daki objectName ile self üzerinde erişilebilir olur.
        uic.loadUi(UI_DOSYASI, self)
        self.tablo.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        self.txt_arama.textChanged.connect(self.tabloyu_yenile)
        self.btn_ekle.clicked.connect(self.musteri_ekle)
        self.btn_guncelle.clicked.connect(self.musteri_guncelle)
        self.btn_sil.clicked.connect(self.musteri_sil)
        self.btn_temizle.clicked.connect(self.formu_temizle)
        self.tablo.itemSelectionChanged.connect(self.satir_secildi)

    # ---------- YARDIMCI METOTLAR ----------

    def formdan_musteri(self):
        """Formdaki bilgilerle bir Musteri nesnesi üretir."""
        return Musteri(
            self.txt_ad_soyad.text(),
            self.txt_sirket.text(),
            self.txt_telefon.text(),
            self.txt_eposta.text(),
            musteri_id=self.secili_id,
        )

    def hatalari_goster(self, hatalar):
        QMessageBox.warning(self, "Geçersiz Giriş", "\n".join(hatalar))

    def tabloyu_yenile(self):
        musteriler = self.db.musterileri_listele(self.txt_arama.text())
        self.tablo.setRowCount(len(musteriler))
        for satir, m in enumerate(musteriler):
            degerler = [m.musteri_id, m.ad_soyad, m.sirket, m.telefon, m.eposta]
            for sutun, deger in enumerate(degerler):
                self.tablo.setItem(satir, sutun, QTableWidgetItem(str(deger)))

    def yenile(self):
        self.tabloyu_yenile()

    def satir_secildi(self):
        """Tablodan satır seçilince bilgileri forma doldurur."""
        satir = self.tablo.currentRow()
        if satir < 0 or self.tablo.item(satir, 0) is None:
            return
        self.secili_id = int(self.tablo.item(satir, 0).text())
        self.txt_ad_soyad.setText(self.tablo.item(satir, 1).text())
        self.txt_sirket.setText(self.tablo.item(satir, 2).text())
        self.txt_telefon.setText(self.tablo.item(satir, 3).text())
        self.txt_eposta.setText(self.tablo.item(satir, 4).text())

    def formu_temizle(self):
        self.secili_id = None
        for kutu in (self.txt_ad_soyad, self.txt_sirket, self.txt_telefon, self.txt_eposta):
            kutu.clear()
        self.tablo.clearSelection()

    # ---------- BUTON İŞLEMLERİ ----------

    def musteri_ekle(self):
        musteri = self.formdan_musteri()
        musteri.musteri_id = None  # yeni kayıt
        hatalar = musteri.dogrula()
        if hatalar:
            self.hatalari_goster(hatalar)
            return
        try:
            self.db.musteri_ekle(musteri)
        except VeritabaniHatasi as hata:
            QMessageBox.critical(self, "Veritabanı Hatası", str(hata))
            return
        self.formu_temizle()
        self.tabloyu_yenile()

    def musteri_guncelle(self):
        if self.secili_id is None:
            QMessageBox.information(self, "Müşteri Seçilmedi",
                                    "Önce tablodan güncellenecek müşteriyi seçin.")
            return
        musteri = self.formdan_musteri()
        hatalar = musteri.dogrula()
        if hatalar:
            self.hatalari_goster(hatalar)
            return
        try:
            self.db.musteri_guncelle(musteri)
        except VeritabaniHatasi as hata:
            QMessageBox.critical(self, "Veritabanı Hatası", str(hata))
            return
        self.formu_temizle()
        self.tabloyu_yenile()

    def musteri_sil(self):
        if self.secili_id is None:
            QMessageBox.information(self, "Müşteri Seçilmedi",
                                    "Önce tablodan silinecek müşteriyi seçin.")
            return
        cevap = QMessageBox.question(
            self, "Silme Onayı",
            "Bu müşteri ve ona ait tüm projeler silinecek. Emin misiniz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if cevap != QMessageBox.StandardButton.Yes:
            return
        try:
            self.db.musteri_sil(self.secili_id)
        except VeritabaniHatasi as hata:
            QMessageBox.critical(self, "Veritabanı Hatası", str(hata))
            return
        self.formu_temizle()
        self.tabloyu_yenile()
