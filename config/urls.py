from django.contrib import admin
from django.contrib.auth import views as auth
from django.urls import include, path

from accounts.views import inscription
from datasets.admin import tableau_de_bord

admin.site.site_header = "Administration Statlab"
admin.site.site_title = "Statlab"

urlpatterns = [
    path("admin/tableau-de-bord/", admin.site.admin_view(tableau_de_bord), name="tableau_de_bord"),
    path("admin/", admin.site.urls),
    path("comptes/inscription/", inscription, name="inscription"),
    path("comptes/connexion/", auth.LoginView.as_view(), name="login"),
    path("comptes/deconnexion/", auth.LogoutView.as_view(), name="logout"),
    path("comptes/mot-de-passe/", auth.PasswordResetView.as_view(), name="password_reset"),
    path("comptes/mot-de-passe/envoye/", auth.PasswordResetDoneView.as_view(), name="password_reset_done"),
    path("comptes/reinitialiser/<uidb64>/<token>/", auth.PasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("comptes/reinitialiser/termine/", auth.PasswordResetCompleteView.as_view(), name="password_reset_complete"),
    path("", include("datasets.urls")),
]
