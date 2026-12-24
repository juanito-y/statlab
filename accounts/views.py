from django import forms
from django.contrib.auth import login
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.shortcuts import redirect, render


class InscriptionForm(UserCreationForm):
    email = forms.EmailField(label="Adresse e-mail", help_text="Sert à réinitialiser le mot de passe.")

    class Meta:
        model = User
        fields = ("username", "email")


def inscription(request):
    form = InscriptionForm(request.POST or None)
    if form.is_valid():
        login(request, form.save())
        return redirect("accueil")
    return render(request, "registration/signup.html", {"form": form})
