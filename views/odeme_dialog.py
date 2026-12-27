from pathlib import Path

from PyQt6 import uic
from PyQt6.QtCore import QDate
from PyQt6.QtWidgets import QDialog, QTableWidgetItem, QMessageBox, QHeaderView

from models.odeme import Odeme, ODEME_DURUMLARI
from services.veritabani_yoneticisi import VeritabaniHatasi

# Qt Designer ile çizilen arayüz dosyası
UI_DOSYASI = Path(__file__).resolve().parent.parent / "ui" / "odemeler.ui"


class OdemeDialog(QDialog):
    """Seçili projenin ödemelerini gösteren ve yöneten pencere."""

    def __init__(self, db, proje_id, proje_adi, butce, parent=None):
        super().__init__(parent)
        self.db = db
        self.proje_id = proje_id
        self.butce = butce
        uic.loadUi(UI_DOSYASI, self)
        self.setWindowTitle(f"Ödemeler - {proje_adi}")

        self.cmb_durum.addItems(ODEME_DURUMLARI)
        self.dt_tarih.setDate(QDate.currentDate())
        self.tablo.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        self.btn_ekle.clicked.connect(self.odeme_ekle)
        self.btn_odendi.clicked.connect(self.odendi_isaretle)
        self.btn_sil.clicked.connect(self.odeme_sil)
        self.btn_kapat.clicked.connect(self.accept)
        self.tabloyu_yenile()

    def tabloyu_yenile(self):
        odemeler = self.db.odemeleri_listele(self.proje_id)
        self.tablo.setRowCount(len(odemeler))
        odenen = 0.0
        for satir, o in enumerate(odemeler):
            tarih = QDate.fromString(o.odeme_tarihi, "yyyy-MM-dd").toString("dd.MM.yyyy")
            degerler = [o.odeme_id, f"{o.tutar:.2f}", tarih, o.odeme_durumu]
            for sutun, deger in enumerate(degerler):
                self.tablo.setItem(satir, sutun, QTableWidgetItem(str(deger)))
            if o.odeme_durumu == "Ödendi":
                odenen += o.tutar
        kalan = self.butce - odenen
        self.lbl_ozet.setText(
            f"Bütçe: {self.butce:.2f} TL   |   Ödenen: {odenen:.2f} TL   |   Kalan: {kalan:.2f} TL"
        )

    def secili_odeme_id(self):
        satir = self.tablo.currentRow()
        if satir < 0 or self.tablo.item(satir, 0) is None:
            QMessageBox.information(self, "Ödeme Seçilmedi", "Önce tablodan bir ödeme seçin.")
            return None
        return int(self.tablo.item(satir, 0).text())

    def odeme_ekle(self):
        odeme = Odeme(
            self.proje_id,
            self.txt_tutar.text().replace(",", ".").strip(),
            self.dt_tarih.date().toString("yyyy-MM-dd"),
            self.cmb_durum.currentText(),
        )
        hatalar = odeme.dogrula()
        if hatalar:
            QMessageBox.warning(self, "Geçersiz Giriş", "\n".join(hatalar))
            return
        try:
            self.db.odeme_ekle(odeme)
        except VeritabaniHatasi as hata:
            QMessageBox.critical(self, "Veritabanı Hatası", str(hata))
            return
        self.txt_tutar.clear()
        self.tabloyu_yenile()

    def odendi_isaretle(self):
        odeme_id = self.secili_odeme_id()
        if odeme_id is None:
            return
        try:
            self.db.odeme_durumu_guncelle(odeme_id, "Ödendi")
        except VeritabaniHatasi as hata:
            QMessageBox.critical(self, "Veritabanı Hatası", str(hata))
            return
        self.tabloyu_yenile()

    def odeme_sil(self):
        odeme_id = self.secili_odeme_id()
        if odeme_id is None:
            return
        cevap = QMessageBox.question(
            self, "Silme Onayı", "Seçili ödeme silinecek. Emin misiniz?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if cevap != QMessageBox.StandardButton.Yes:
            return
        try:
            self.db.odeme_sil(odeme_id)
        except VeritabaniHatasi as hata:
            QMessageBox.critical(self, "Veritabanı Hatası", str(hata))
            return
        self.tabloyu_yenile()
