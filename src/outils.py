"""Petites fonctions communes : reglages, fichiers, reprise apres un arret."""

import hashlib
import json
import os
from pathlib import Path

import yaml

FICHIER_CONFIG = Path("config.yaml")
FICHIER_GELE = Path("results/config_gelee.yaml")


def lire_yaml(chemin):
    """Lit un fichier de reglages."""
    with open(chemin, encoding="utf-8") as fichier:
        return yaml.safe_load(fichier)


def ecrire_yaml(chemin, contenu):
    """Ecrit un fichier de reglages lisible par un humain."""
    with open(chemin, "w", encoding="utf-8") as fichier:
        yaml.safe_dump(contenu, fichier, allow_unicode=True, sort_keys=False)


def lire_prompts():
    """Lit les trois prompts depuis le dossier prompts/."""
    prompts = {}
    for systeme in ["b", "c", "d"]:
        chemin = Path("prompts") / ("prompt_" + systeme + ".txt")
        prompts[systeme.upper()] = chemin.read_text(encoding="utf-8")
    return prompts


def charger_reglages():
    """Reglages modifiables, utilises dans les notebooks 01 et 02."""
    reglages = lire_yaml(FICHIER_CONFIG)
    reglages["prompts"] = lire_prompts()
    return reglages


def charger_reglages_geles():
    """Reglages definitifs, utilises dans les notebooks 03, 04 et 05."""
    if not FICHIER_GELE.exists():
        raise FileNotFoundError(
            "Les reglages ne sont pas encore geles. Termine d'abord le notebook 02."
        )
    return lire_yaml(FICHIER_GELE)


def calculer_empreinte(contenu):
    """Donne un code court qui change des que le contenu change.

    Il permet de savoir si un resultat a ete produit avec les reglages actuels.
    """
    texte = json.dumps(contenu, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(texte.encode("utf-8")).hexdigest()[:12]


def lire_json(chemin):
    """Lit un fichier JSON."""
    with open(chemin, encoding="utf-8") as fichier:
        return json.load(fichier)


def ecrire_json(chemin, contenu):
    """Ecrit un fichier JSON sans risque de fichier a moitie ecrit."""
    chemin = Path(chemin)
    chemin.parent.mkdir(parents=True, exist_ok=True)
    provisoire = chemin.with_suffix(".tmp")
    with open(provisoire, "w", encoding="utf-8") as fichier:
        json.dump(contenu, fichier, ensure_ascii=False, indent=2)
    # Le vrai nom n'apparait que lorsque l'ecriture est terminee.
    # Si Colab s'arrete avant, l'article sera simplement refait.
    os.replace(provisoire, chemin)


def deja_fait(chemin, empreinte):
    """Dit si ce resultat existe deja avec exactement les memes reglages."""
    if not Path(chemin).exists():
        return False
    return lire_json(chemin)["empreinte"] == empreinte


def lister_fichiers(chemins):
    """Affiche les fichiers crees et comment les telecharger."""
    print("FICHIERS CREES (dans ton Drive : MyDrive/projet_nlp/)")
    for chemin in chemins:
        chemin = Path(chemin)
        if chemin.exists():
            taille = chemin.stat().st_size / 1024
            print("  -", chemin, "(" + str(round(taille, 1)) + " Ko)")
        else:
            print("  - ABSENT :", chemin)
    print("Pour telecharger : drive.google.com > projet_nlp > clic droit > Telecharger")
