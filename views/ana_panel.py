from pathlib import Path

from PyQt6 import uic
from PyQt6.QtCore import QDate
from PyQt6.QtWidgets import QWidget, QTableWidgetItem, QHeaderView

from services.finans_yoneticisi import FinansYoneticisi

# Qt Designer ile çizilen arayüz dosyası
UI_DOSYASI = Path(__file__).resolve().parent.parent / "ui" / "ana_panel.ui"

KART_ANAHTARLARI = ("toplam_musteri", "aktif_proje", "bu_ay_kazanc",
                    "toplam_kazanc", "yaklasan_teslim")


class AnaPanel(QWidget):
    """Ekran 1: Özet kartları ve son eklenen projeler."""

    def __init__(self, db):
        super().__init__()
        self.finans = FinansYoneticisi(db)
        uic.loadUi(UI_DOSYASI, self)
        self.tablo.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        # Kart değerlerini gösteren etiketler: lbl_toplam_musteri, lbl_aktif_proje, ...
        self.degerler = {anahtar: getattr(self, f"lbl_{anahtar}") for anahtar in KART_ANAHTARLARI}
        self.yenile()

    def yenile(self):
        ozet = self.finans.ozet()
        self.degerler["toplam_musteri"].setText(str(ozet["toplam_musteri"]))
        self.degerler["aktif_proje"].setText(str(ozet["aktif_proje"]))
        self.degerler["bu_ay_kazanc"].setText(f"{ozet['bu_ay_kazanc']:.2f} TL")
        self.degerler["toplam_kazanc"].setText(f"{ozet['toplam_kazanc']:.2f} TL")
        self.degerler["yaklasan_teslim"].setText(f"{ozet['yaklasan_teslim']} iş")

        projeler = self.finans.son_projeler()
        self.tablo.setRowCount(len(projeler))
        for satir, p in enumerate(projeler):
            tarih = QDate.fromString(p["teslim_tarihi"], "yyyy-MM-dd").toString("dd.MM.yyyy")
            for sutun, deger in enumerate([p["proje_adi"], p["musteri_adi"], tarih, p["durum"]]):
                self.tablo.setItem(satir, sutun, QTableWidgetItem(str(deger)))
