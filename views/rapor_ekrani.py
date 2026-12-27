from pathlib import Path

from PyQt6 import uic
from PyQt6.QtWidgets import QWidget, QLabel, QFileDialog, QMessageBox

from services.finans_yoneticisi import FinansYoneticisi
from views.grafikler import grafikleri_ciz

try:
    from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
    from matplotlib.figure import Figure
    MATPLOTLIB_VAR = True
except ImportError:
    MATPLOTLIB_VAR = False

# Qt Designer ile çizilen arayüz dosyası
UI_DOSYASI = Path(__file__).resolve().parent.parent / "ui" / "raporlar.ui"


class RaporEkrani(QWidget):
    """Ekran 4: Aylık kazanç grafiği, proje durum dağılımı ve CSV dışa aktarma."""

    def __init__(self, db):
        super().__init__()
        self.finans = FinansYoneticisi(db)
        self.arayuzu_kur()
        self.yenile()

    def arayuzu_kur(self):
        uic.loadUi(UI_DOSYASI, self)
        self.btn_indir.clicked.connect(self.raporu_indir)
        self.cmb_yil.currentTextChanged.connect(self.grafikleri_guncelle)

        # Designer'daki boş "grafik_alani" kutusunun içine matplotlib grafiğini yerleştiriyoruz
        duzen = self.grafik_duzeni
        if MATPLOTLIB_VAR:
            self.figure = Figure(figsize=(9, 4))
            self.canvas = FigureCanvasQTAgg(self.figure)
            duzen.addWidget(self.canvas)
        else:
            duzen.addWidget(QLabel(
                "Grafikler için matplotlib kurulu olmalı.\n"
                "Terminalde şunu çalıştırın:  python -m pip install matplotlib"))

    def secili_yil(self):
        metin = self.cmb_yil.currentText()
        return int(metin) if metin else None

    def yenile(self):
        """Yıl listesini tazeler (seçimi korur) ve grafikleri çizer."""
        onceki = self.cmb_yil.currentText()
        self.cmb_yil.blockSignals(True)
        self.cmb_yil.clear()
        self.cmb_yil.addItems([str(y) for y in self.finans.yillar()])
        indeks = self.cmb_yil.findText(onceki)
        self.cmb_yil.setCurrentIndex(indeks if indeks >= 0 else 0)
        self.cmb_yil.blockSignals(False)
        self.grafikleri_guncelle()

    def grafikleri_guncelle(self):
        yil = self.secili_yil()
        if not MATPLOTLIB_VAR or yil is None:
            return
        grafikleri_ciz(self.figure, self.finans.aylik_kazanc(yil),
                       self.finans.durum_dagilimi(), yil)
        self.canvas.draw()

    def raporu_indir(self):
        yil = self.secili_yil()
        dosya_yolu, _ = QFileDialog.getSaveFileName(
            self, "Raporu Kaydet", f"kazanc_raporu_{yil}.csv", "CSV Dosyaları (*.csv)")
        if not dosya_yolu:
            return
        try:
            self.finans.csv_aktar(dosya_yolu, yil)
        except OSError as hata:
            QMessageBox.critical(self, "Dosya Hatası",
                                 f"Rapor kaydedilemedi:\n{hata}")
            return
        QMessageBox.information(self, "Rapor Kaydedildi",
                                f"Rapor şuraya kaydedildi:\n{dosya_yolu}")
