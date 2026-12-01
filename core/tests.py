from decimal import Decimal

from django.test import TestCase

from core.models import PodzialWydatku, Uzytkownik
from core.repositories import GrupaRepository, WydatekRepository


class RozliczeniaWydatkowTests(TestCase):
    def setUp(self):
        self.gienia = Uzytkownik.objects.create_user(
            adres_email="gienia@example.com",
            imie="Gienia",
            password="sekret123",
        )
        self.jan = Uzytkownik.objects.create_user(
            adres_email="jan@example.com",
            imie="jan",
            password="sekret123",
        )
        self.grupa = GrupaRepository.stworz(nazwa="ddddd", tworca=self.gienia)
        self.grupa.dodaj_uzytkownika(self.jan)

    def test_trzy_rachunki_po_rowno_w_dwie_osoby(self):
        w1 = WydatekRepository.stworz(
            grupa=self.grupa,
            tytul="a",
            kwota=Decimal("100.00"),
            platnik=self.gienia,
        )
        WydatekRepository.stworz(
            grupa=self.grupa,
            tytul="s",
            kwota=Decimal("100.00"),
            platnik=self.jan,
        )
        w3 = WydatekRepository.stworz(
            grupa=self.grupa,
            tytul="na wersalkę",
            kwota=Decimal("200.00"),
            platnik=self.gienia,
        )

        # Podział obejmuje wszystkich uczestników (łącznie z płatnikiem)
        self.assertEqual(w1.podzial.count(), 2)
        self.assertEqual(w3.podzial.count(), 2)
        self.assertEqual(
            w3.podzial.get(uzytkownik=self.gienia).kwota_do_oddania,
            Decimal("100.00"),
        )
        self.assertEqual(
            w3.podzial.get(uzytkownik=self.jan).kwota_do_oddania,
            Decimal("100.00"),
        )

        bilans = self.grupa.menedzer.przelicz_bilans()
        self.assertEqual(bilans[self.gienia.adres_email]["saldo"], 100.0)
        self.assertEqual(bilans[self.jan.adres_email]["saldo"], -100.0)

        szczegoly = {
            row["email"]: row
            for row in self.grupa.menedzer.pobierz_szczegolowy_bilans()
        }
        self.assertEqual(szczegoly[self.gienia.adres_email]["total_paid"], Decimal("300.00"))
        self.assertEqual(szczegoly[self.gienia.adres_email]["total_share"], Decimal("200.00"))
        self.assertEqual(szczegoly[self.gienia.adres_email]["net_balance"], Decimal("100.00"))
        self.assertEqual(szczegoly[self.jan.adres_email]["total_paid"], Decimal("100.00"))
        self.assertEqual(szczegoly[self.jan.adres_email]["total_share"], Decimal("200.00"))
        self.assertEqual(szczegoly[self.jan.adres_email]["net_balance"], Decimal("-100.00"))

        transakcje = self.grupa.menedzer.optymalizuj_dlugi()
        self.assertEqual(len(transakcje), 1)
        self.assertEqual(transakcje[0]["od_imie"], "jan")
        self.assertEqual(transakcje[0]["do_imie"], "Gienia")
        self.assertEqual(transakcje[0]["kwota"], 100.0)

    def test_podzial_niepodzielnej_kwoty_zachowuje_sume(self):
        ala = Uzytkownik.objects.create_user(
            adres_email="ala@example.com",
            imie="Ala",
            password="sekret123",
        )
        self.grupa.dodaj_uzytkownika(ala)

        wydatek = WydatekRepository.stworz(
            grupa=self.grupa,
            tytul="zakupy",
            kwota=Decimal("100.00"),
            platnik=self.gienia,
        )
        udzialy = list(wydatek.podzial.values_list("kwota_do_oddania", flat=True))
        self.assertEqual(len(udzialy), 3)
        self.assertEqual(sum(udzialy), Decimal("100.00"))

        bilans = self.grupa.menedzer.przelicz_bilans()
        self.assertAlmostEqual(sum(d["saldo"] for d in bilans.values()), 0.0, places=2)

    def test_kompatybilnosc_wsteczna_bez_rekordu_platnika(self):
        wydatek = WydatekRepository.stworz(
            grupa=self.grupa,
            tytul="stary wydatek",
            kwota=Decimal("200.00"),
            platnik=self.gienia,
        )
        # Symulacja starego zapisu sprzed poprawki: brak PodzialWydatku dla płatnika
        PodzialWydatku.objects.filter(wydatek=wydatek, uzytkownik=self.gienia).delete()

        bilans = self.grupa.menedzer.przelicz_bilans()
        self.assertEqual(bilans[self.gienia.adres_email]["saldo"], 100.0)
        self.assertEqual(bilans[self.jan.adres_email]["saldo"], -100.0)

        transakcje = self.grupa.menedzer.optymalizuj_dlugi()
        self.assertEqual(len(transakcje), 1)
        self.assertEqual(transakcje[0]["kwota"], 100.0)

    def test_edycja_kwoty_przelicza_podzial(self):
        wydatek = WydatekRepository.stworz(
            grupa=self.grupa,
            tytul="obiad",
            kwota=Decimal("100.00"),
            platnik=self.gienia,
        )
        WydatekRepository.edytuj(wydatek, kwota=Decimal("150.00"))

        self.assertEqual(
            wydatek.podzial.get(uzytkownik=self.gienia).kwota_do_oddania,
            Decimal("75.00"),
        )
        self.assertEqual(
            wydatek.podzial.get(uzytkownik=self.jan).kwota_do_oddania,
            Decimal("75.00"),
        )

    def test_migracja_uzupelnia_brakujacy_podzial_platnika(self):
        from importlib import import_module
        from django.apps import apps

        migracja = import_module("core.migrations.0002_uzupelnij_podzial_platnika")
        wydatek = WydatekRepository.stworz(
            grupa=self.grupa,
            tytul="stary",
            kwota=Decimal("200.00"),
            platnik=self.gienia,
        )
        PodzialWydatku.objects.filter(wydatek=wydatek, uzytkownik=self.gienia).delete()

        migracja.uzupelnij_udzial_platnika(apps, None)

        self.assertEqual(wydatek.podzial.count(), 2)
        self.assertEqual(
            wydatek.podzial.get(uzytkownik=self.gienia).kwota_do_oddania,
            Decimal("100.00"),
        )

    def test_zaproszenia_api_zwraca_oczekujace_zaproszenia(self):
        from unittest.mock import patch
        from django.test import RequestFactory
        from core.repositories import ZaproszenieRepository
        from core.views import zaproszenia_api

        ala = Uzytkownik.objects.create_user(
            adres_email="ala@example.com",
            imie="Ala",
            password="sekret123",
        )
        zap = ZaproszenieRepository.wyslij(
            grupa=self.grupa,
            zapraszajacy=self.gienia,
            zaproszony=ala,
        )

        req = RequestFactory().get("/api/zaproszenia/")
        req.user = ala
        with patch("core.views.reverse", side_effect=lambda name, kwargs=None: f"/mock/{name}/{kwargs['pk']}/"):
            resp = zaproszenia_api(req)

        self.assertEqual(resp.status_code, 200)
        import json
        payload = json.loads(resp.content)
        self.assertEqual(payload["count"], 1)
        self.assertEqual(len(payload["items"]), 1)
        self.assertEqual(payload["items"][0]["id"], str(zap.pk))
        self.assertEqual(payload["items"][0]["grupa_nazwa"], "ddddd")
        self.assertEqual(payload["items"][0]["zapraszajacy_imie"], "Gienia")
