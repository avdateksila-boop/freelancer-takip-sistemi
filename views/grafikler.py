AY_KISA = ["Oca", "Şub", "Mar", "Nis", "May", "Haz",
           "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]


def grafikleri_ciz(figure, aylik_kazanc, durum_dagilimi, yil):
    """Verilen matplotlib Figure üzerine çubuk ve pasta grafiğini çizer."""
    figure.clear()

    # Aylık kazanç - çubuk grafik
    ax1 = figure.add_subplot(1, 2, 1)
    ax1.bar(AY_KISA, aylik_kazanc, color="#3b82f6")
    ax1.set_title(f"{yil} Aylık Kazanç (TL)")
    ax1.tick_params(axis="x", labelsize=8)
    for i, deger in enumerate(aylik_kazanc):
        if deger > 0:
            ax1.text(i, deger, f"{deger:.0f}", ha="center", va="bottom", fontsize=7)

    # Proje durum dağılımı - pasta grafik
    ax2 = figure.add_subplot(1, 2, 2)
    etiketler = [d for d, sayi in durum_dagilimi.items() if sayi > 0]
    sayilar = [durum_dagilimi[d] for d in etiketler]
    if sayilar:
        ax2.pie(sayilar, labels=etiketler, autopct="%1.0f%%", startangle=90)
    else:
        ax2.text(0.5, 0.5, "Henüz proje yok", ha="center", va="center")
        ax2.axis("off")
    ax2.set_title("Proje Durum Dağılımı")

    figure.tight_layout()
