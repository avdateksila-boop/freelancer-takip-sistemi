import sys
from pathlib import Path

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QStackedWidget, QMessageBox, QButtonGroup,
)

from services.veritabani_yoneticisi import VeritabaniYoneticisi, VeritabaniHatasi
from services.finans_yoneticisi import FinansYoneticisi
from views.ana_panel import AnaPanel
from views.musteri_ekrani import MusteriEkrani
from views.proje_ekrani import ProjeEkrani
from views.rapor_ekrani import RaporEkrani

# Tüm ekranlara uygulanan ortak tema dosyası
STIL_DOSYASI = Path(__file__).resolve().parent / "ui" / "stil.qss"


class AnaPencere(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Freelancer Müşteri ve İş Takip Sistemi")
        self.resize(1000, 650)
        self.db = VeritabaniYoneticisi()
        self.finans = FinansYoneticisi(self.db)

        # Ekranlar
        self.ana_panel = AnaPanel(self.db)
        self.musteri_ekrani = MusteriEkrani(self.db)
        self.proje_ekrani = ProjeEkrani(self.db)
        self.rapor_ekrani = RaporEkrani(self.db)
        self.sayfalar = QStackedWidget()
        menu = QHBoxLayout()
        self.menu_grubu = QButtonGroup(self)   # aynı anda tek menü düğmesi seçili olsun
        self.menu_butonlari = {}
        for ad, ekran in [("Ana Panel", self.ana_panel),
                          ("Müşteriler", self.musteri_ekrani),
                          ("Projeler", self.proje_ekrani),
                          ("Raporlar", self.rapor_ekrani)]:
            self.sayfalar.addWidget(ekran)
            buton = QPushButton(ad)
            buton.setProperty("rol", "menu")   # stil.qss'teki menü görünümü
            buton.setCheckable(True)
            self.menu_grubu.addButton(buton)
            self.menu_butonlari[ekran] = buton
            buton.clicked.connect(lambda _=False, e=ekran: self.ekrana_git(e))
            menu.addWidget(buton)
        menu.addStretch()
        self.menu_butonlari[self.ana_panel].setChecked(True)

        merkez = QWidget()
        duzen = QVBoxLayout(merkez)
        duzen.setContentsMargins(12, 12, 12, 0)
        duzen.addLayout(menu)
        duzen.addWidget(self.sayfalar)
        self.setCentralWidget(merkez)

        # Açılışta yaklaşan teslim uyarısı
        QTimer.singleShot(400, self.teslim_uyarisi)

    def ekrana_git(self, ekran):
        """Ekranı gösterir; gösterilmeden önce verisini tazeler."""
        ekran.yenile()
        self.sayfalar.setCurrentWidget(ekran)
        self.menu_butonlari[ekran].setChecked(True)

    def teslim_uyarisi(self):
        """Teslimine 3 günden az kalan (ya da geciken) projeler için uyarı penceresi."""
        projeler = self.finans.yaklasan_teslimler(3)
        if not projeler:
            return
        satirlar = []
        for p in projeler:
            kalan = p["kalan_gun"]
            if kalan < 0:
                durum = f"{-kalan} gün GECİKTİ"
            elif kalan == 0:
                durum = "bugün teslim"
            else:
                durum = f"{kalan} gün kaldı"
            satirlar.append(f"• {p['proje_adi']} ({p['musteri_adi']}) - {durum}")
        QMessageBox.warning(self, "Yaklaşan Teslimler",
                            "Teslim tarihi yaklaşan projeler:\n\n" + "\n".join(satirlar))

    def closeEvent(self, olay):
        self.db.kapat()
        super().closeEvent(olay)


if __name__ == "__main__":
    uygulama = QApplication(sys.argv)
    uygulama.setStyle("Fusion")  # her bilgisayarda aynı görünüm için
    if STIL_DOSYASI.exists():
        uygulama.setStyleSheet(STIL_DOSYASI.read_text(encoding="utf-8"))
    try:
        pencere = AnaPencere()
    except VeritabaniHatasi as hata:
        QMessageBox.critical(
            None, "Veritabanı Bağlantı Hatası",
            "MongoDB sunucusuna bağlanılamadı.\n\n"
            "MongoDB'nin kurulu ve çalışıyor olduğundan emin olun "
            "(Windows'ta 'MongoDB Server' hizmeti).\n\nAyrıntı: " + str(hata)[:300])
        sys.exit(1)
    pencere.show()
    sys.exit(uygulama.exec())
