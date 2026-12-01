from django.urls import path
from . import views

app_name = "core"

urlpatterns = [
    # Auth
    path("", views.index, name="index"),
    path("rejestracja/", views.rejestracja, name="rejestracja"),
    path("logowanie/", views.logowanie, name="logowanie"),
    path("wylogowanie/", views.wylogowanie, name="wylogowanie"),

    # Grupy
    path("grupy/", views.lista_grup, name="lista_grup"),
    path("grupy/nowa/", views.nowa_grupa, name="nowa_grupa"),
    path("grupy/<object_id:pk>/", views.szczegoly_grupy, name="szczegoly_grupy"),
    path("grupy/<object_id:pk>/edytuj/", views.edytuj_grupe, name="edytuj_grupe"),
    path("grupy/<object_id:pk>/usun/", views.usun_grupe, name="usun_grupe"),
    path("grupy/<object_id:pk>/dodaj-czlonka/", views.dodaj_czlonka, name="dodaj_czlonka"),
    path("grupy/<object_id:pk>/usun-czlonka/<object_id:user_pk>/", views.usun_czlonka, name="usun_czlonka"),

    # Wydatki
    path("grupy/<object_id:pk>/wydatki/nowy/", views.nowy_wydatek, name="nowy_wydatek"),
    path("wydatki/<object_id:pk>/edytuj/", views.edytuj_wydatek, name="edytuj_wydatek"),
    path("wydatki/<object_id:pk>/usun/", views.usun_wydatek, name="usun_wydatek"),

    # Rozliczenia
    path("grupy/<object_id:pk>/bilans/", views.bilans_grupy, name="bilans_grupy"),
    path("grupy/<object_id:pk>/historia/", views.historia_grupy, name="historia_grupy"),
    path("grupy/<object_id:pk>/splata/", views.nowa_splata, name="nowa_splata"),
    path("grupy/<object_id:pk>/szybka-splata/", views.szybka_splata, name="szybka_splata"),
    path("splaty/<object_id:pk>/usun/", views.usun_splate, name="usun_splate"),
    path("splaty/<object_id:pk>/ureguluj/", views.ureguluj_splate, name="ureguluj_splate"),
    # Zaproszenia
    path("zaproszenia/", views.lista_zaproszen, name="lista_zaproszen"),
    path("api/zaproszenia/", views.zaproszenia_api, name="zaproszenia_api"),
    path("zaproszenia/<object_id:pk>/akceptuj/", views.akceptuj_zaproszenie, name="akceptuj_zaproszenie"),
    path("zaproszenia/<object_id:pk>/odrzuc/", views.odrzuc_zaproszenie, name="odrzuc_zaproszenie"),
]
