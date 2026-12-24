"""Prépare la base et lance le site (appelé par start.bat ou par VS Code)."""
import os
import secrets
import sys
import threading
import webbrowser
from pathlib import Path

racine = Path(__file__).resolve().parent
env = racine / ".env"
if not env.exists():
    env.write_text(f"SECRET_KEY={secrets.token_urlsafe(50)}\nDEBUG=1\n", encoding="utf-8")

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
from django.core.management import call_command

django.setup()
call_command("migrate", verbosity=0)

from django.contrib.auth.models import User

if not User.objects.filter(is_superuser=True).exists() and sys.stdin.isatty():
    print("\nPremier démarrage : crée ton compte administrateur.")
    try:
        call_command("createsuperuser")
    except KeyboardInterrupt:
        print("\nPas de compte administrateur pour cette fois.")

adresse = "http://127.0.0.1:8000/"
print(f"\nStatlab tourne sur {adresse}  (Ctrl+C ou fermer la fenêtre pour arrêter)\n")
threading.Timer(1.5, webbrowser.open, [adresse]).start()
call_command("runserver", "127.0.0.1:8000", use_reloader=False)
