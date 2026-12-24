from calculations.tools import MODULES


def menu(request):
    contexte = {"menu_modules": [(cle, m[0]) for cle, m in MODULES.items()]}
    if request.user.is_authenticated:
        jeu = request.user.jeux.filter(pk=request.session.get("jeu_actif") or 0).first()
        contexte["jeu_actif"] = jeu
    return contexte
