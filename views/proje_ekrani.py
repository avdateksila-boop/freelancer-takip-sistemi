from pathlib import Path

from PyQt6 import uic
from PyQt6.QtCore import QDate, Qt
from PyQt6.QtWidgets import QWidget, QTableWidgetItem, QMessageBox, QHeaderView

from models.proje import Proje, DURUMLAR
from services.veritabani_yoneticisi import VeritabaniHatasi
from views.odeme_dialog import OdemeDialog

# Qt Designer ile çizilen arayüz dosyası
UI_DOSYASI = Path(__file__).resolve().parent.parent / "ui" / "proje_takibi.ui"


class ProjeEkrani(QWidget):
    """Ekran 3: Proje ve İş Takibi (ekle, listele, güncelle, sil, filtrele, ödemeler)."""

    def __init__(self, db):
        super().__init__()
        self.db = db
        self.secili_id = None
        self.secili_butce = 0.0
        self.arayuzu_kur()
        self.yenile()

    # ---------- ARAYÜZÜ KURMA ----------

    def arayuzu_kur(self):
        uic.loadUi(UI_DOSYASI, self)

        # Seçenek listeleri koddan doldurulur (tek kaynak: models/proje.py)
        self.cmb_durum.addItems(DURUMLAR)
        self.cmb_filtre_durum.addItems(["Tümü"] + DURUMLAR)
        self.cmb_filtre_odeme.addItems(["Tümü", "Ödendi", "Ödenmedi"])
        self.dt_teslim.setDate(QDate.currentDate())
        self.tablo.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        self.btn_olustur.clicked.connect(self.proje_olustur)
        self.btn_guncelle.clicked.connect(self.proje_guncelle)
        self.btn_sil.clicked.connect(self.proje_sil)
        self.btn_odemeler.clicked.connect(self.odemeleri_ac)
        self.btn_temizle.clicked.connect(self.formu_temizle)
        self.txt_arama.textChanged.connect(self.tabloyu_yenile)
        self.cmb_filtre_durum.currentTextChanged.connect(self.tabloyu_yenile)
        self.cmb_filtre_odeme.currentTextChanged.connect(self.tabloyu_yenile)
        self.tablo.itemSelectionChanged.connect(self.satir_secildi)

    # ---------- YARDIMCI METOTLAR ----------

    def yenile(self):
        """Ekrana her geçildiğinde müşteri listesini ve tabloyu günceller."""
        self.musterileri_yukle()
        self.tabloyu_yenile()

    def musterileri_yukle(self):
        onceki = self.cmb_musteri.currentData()
        self.cmb_musteri.clear()
        for m in self.db.musterileri_listele():
            self.cmb_musteri.addItem(m.ad_soyad, m.musteri_id)
        indeks = self.cmb_musteri.findData(onceki)
        if indeks >= 0:
            self.cmb_musteri.setCurrentIndex(indeks)

    def formdan_proje(self):
        return Proje(
            self.cmb_musteri.currentData(),
            self.txt_proje_adi.text(),
            self.txt_butce.text().replace(",", ".").strip(),
            self.dt_teslim.date().toString("yyyy-MM-dd"),
            self.cmb_durum.currentText(),
            proje_id=self.secili_id,
        )

    def tabloyu_yenile(self):
        projeler = self.db.projeleri_listele(
            self.txt_arama.text(),
            self.cmb_filtre_durum.currentText(),
            self.cmb_filtre_odeme.currentText(),
        )
        self.tablo.setRowCount(len(projeler))
        for satir, p in enumerate(projeler):
            tarih = QDate.fromString(p["teslim_tarihi"], "yyyy-MM-dd").toString("dd.MM.yyyy")
            degerler = [p["proje_id"], p["proje_adi"], p["musteri_adi"],
                        f"{p['butce']:.2f}", f"{p['odenen']:.2f}",
                        tarih, p["durum"], p["odeme_durumu"]]
            for sutun, deger in enumerate(degerler):
                self.tablo.setItem(satir, sutun, QTableWidgetItem(str(deger)))
            # Müşteri id'sini ilk hücrede saklıyoruz (forma doldurmak için)
            self.tablo.item(satir, 0).setData(Qt.ItemDataRole.UserRole, p["musteri_id"])

    def satir_secildi(self):
        satir = self.tablo.currentRow()
        if satir < 0 or self.tablo.item(satir, 0) is None:
            return
        kimlik = self.tablo.item(satir, 0)
        self.secili_id = int(kimlik.text())
        self.secili_butce = float(self.tablo.item(satir, 3).text())
        self.txt_proje_adi.setText(self.tablo.item(satir, 1).text())
        indeks = self.cmb_musteri.findData(kimlik.data(Qt.ItemDataRole.UserRole))
        if indeks >= 0:
            self.cmb_musteri.setCurrentIndex(indeks)
        self.txt_butce.setText(self.tablo.item(satir, 3).text())
        self.dt_teslim.setDate(
            QDate.fromString(self.tablo.item(satir, 5).text(), "dd.MM.yyyy"))
        self.cmb_durum.setCurrentText(self.tablo.item(satir, 6).text())

    def formu_temizle(self):
        self.secili_id = None
        self.txt_proje_adi.clear()
        self.txt_butce.clear()
        self.dt_teslim.setDate(QDate.currentDate())
        self.cmb_durum.setCurrentIndex(0)
        self.tablo.clearSelection()

    def secim_var_mi(self):
        if self.secili_id is None:
            QMessageBox.information(self, "Proje Seçilmedi",
                                    "Önce tablodan bir proje seçin.")
            return False
        return True

    # ---------- BUTON İŞLEMLERİ ----------

    def proje_olustur(self):
        if self.cmb_musteri.count() == 0:
            QMessageBox.warning(self, "Müşteri Yok",
                                "Proje eklemeden önce Müşteriler ekranından müşteri ekleyin.")
            return
        proje = self.formdan_proje()
        proje.proje_id = None  # yeni kayıt
        hatalar = proje.dogrula()
        if hatalar:
            QMessageBox.warning(self, "Geçersiz Giriş", "\n".join(hatalar))
            return
        try:
            self.db.proje_ekle(proje)
        except VeritabaniHatasi as hata:
            QMessageBox.critical(self, "Veritabanı Hatası", str(hata))
            return
        self.formu_temizle()
        self.tabloyu_yenile()

    def proje_guncelle(self):
        if not self.secim_var_mi():
            return
        proje = self.formdan_proje()
        hatalar = proje.dogrula()
        if hatalar:
            QMessageBox.warning(self, "Geçersiz Giriş", "\n".join(hatalar))
            return
        try:
            self.db.proje_guncelle(proje)
        except VeritabaniHatasi as hata:
            QMessageBox.critical(self, "Veritabanı Hatası", str(hata))
            return
        self.formu_temizle()
        self.tabloyu_yenile()

    def proje_sil(self):
        if not self.secim_var_mi():
            return
        cevap = QMessageBox.question(
            self, "Silme Onayı",
            "Bu proje ve ona ait tüm ödemeler silinecek. Emin misiniz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if cevap != QMessageBox.StandardButton.Yes:
            return
        try:
            self.db.proje_sil(self.secili_id)
        except VeritabaniHatasi as hata:
            QMessageBox.critical(self, "Veritabanı Hatası", str(hata))
            return
        self.formu_temizle()
        self.tabloyu_yenile()

    def odemeleri_ac(self):
        if not self.secim_var_mi():
            return
        pencere = OdemeDialog(self.db, self.secili_id, self.txt_proje_adi.text(),
                              self.secili_butce, self)
        pencere.exec()
        self.tabloyu_yenile()
