class Musteri:
    """Bir müşteriyi temsil eder."""

    def __init__(self, ad_soyad, sirket="", telefon="", eposta="", musteri_id=None):
        self.musteri_id = musteri_id
        self.ad_soyad = ad_soyad.strip()
        self.sirket = sirket.strip()
        self.telefon = telefon.strip()
        self.eposta = eposta.strip()

    def dogrula(self):
        """Hata mesajlarının listesini döndürür. Liste boşsa veri geçerlidir."""
        hatalar = []
        if not self.ad_soyad:
            hatalar.append("Ad soyad boş olamaz.")
        if self.eposta and "@" not in self.eposta:
            hatalar.append("E-posta adresi geçerli değil.")
        if self.telefon:
            sadece_rakam = self.telefon.replace(" ", "").replace("+", "")
            if not sadece_rakam.isdigit():
                hatalar.append("Telefon sadece rakamlardan oluşmalı.")
        return hatalar

    def __str__(self):
        return f"{self.ad_soyad} ({self.sirket or 'Bireysel'})"
