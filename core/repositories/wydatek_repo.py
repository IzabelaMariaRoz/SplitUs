"""
Repozytorium wydatków i podziałów.
Cała komunikacja z tabelami core_wydatek i core_podzialwydatku przez ten plik.
"""
from decimal import Decimal

from core.models import Grupa, MenedzerRozliczen, PodzialWydatku, Uzytkownik, Wydatek


class WydatekRepository:

    @staticmethod
    def przelicz_rowny_podzial(wydatek: Wydatek) -> None:
        """Tworzy równy podział wydatku między wszystkich członków grupy (włącznie z płatnikiem)."""
        wydatek.podzial.all().delete()
        czlonkowie = list(wydatek.menedzer.grupa.czlonkowie.order_by("pk"))
        if not czlonkowie:
            return

        total_groszy = int((Decimal(str(wydatek.kwota)) * 100).to_integral_value())
        base_groszy, remainder = divmod(total_groszy, len(czlonkowie))

        for idx, czlonek in enumerate(czlonkowie):
            share_groszy = base_groszy + (1 if idx < remainder else 0)
            PodzialWydatku.objects.create(
                wydatek=wydatek,
                uzytkownik=czlonek,
                kwota_do_oddania=Decimal(share_groszy) / Decimal("100"),
            )

    @staticmethod
    def stworz(
        grupa: Grupa,
        tytul: str,
        kwota: Decimal,
        platnik: Uzytkownik,
    ) -> Wydatek:
        """Tworzy wydatek i automatycznie dzieli go równo między wszystkich członków grupy."""
        wydatek = Wydatek.objects.create(
            menedzer=grupa.menedzer,
            tytul=tytul,
            kwota=kwota,
            platnik=platnik,
        )
        WydatekRepository.przelicz_rowny_podzial(wydatek)
        return wydatek

    @staticmethod
    def pobierz_po_id(pk: int) -> Wydatek | None:
        """Zwraca wydatek po ID lub None."""
        return Wydatek.objects.select_related("platnik", "menedzer__grupa").filter(pk=pk).first()

    @staticmethod
    def pobierz_ostatnie(grupa: Grupa, ile: int = 10):
        """Zwraca ostatnie wydatki grupy."""
        return (
            grupa.menedzer.wydatki
            .select_related("platnik")
            .order_by("-data")[:ile]
        )

    @staticmethod
    def edytuj(
        wydatek: Wydatek,
        tytul: str = None,
        kwota: Decimal = None,
        platnik: Uzytkownik = None,
    ) -> None:
        """Aktualizuje dane wydatku i przelicza podział przy zmianie kwoty."""
        kwota_zmieniona = kwota is not None and Decimal(str(kwota)) != wydatek.kwota
        if platnik is not None:
            wydatek.platnik = platnik
        wydatek.edytuj_wydatek(tytul=tytul, kwota=kwota)
        if kwota_zmieniona or not wydatek.podzial.exists():
            WydatekRepository.przelicz_rowny_podzial(wydatek)

    @staticmethod
    def usun(wydatek: Wydatek) -> None:
        """Usuwa wydatek i jego podziały (CASCADE)."""
        wydatek.delete()
