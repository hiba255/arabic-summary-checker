"""Creer les fichiers Excel a remplir a la main, et les relire ensuite."""

import random
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from src.donnees import decouper_phrases

COLONNES_PHRASES = [
    "code", "article", "n_phrase", "phrase",
    "erreur", "type_erreur", "type_erreur_2", "explication",
]
COLONNES_DEV = COLONNES_PHRASES + ["phrase_modifiee", "type_modification"]
COLONNES_FAITS = ["article", "fait_1", "fait_2", "fait_3", "fait_4", "fait_5"]
COLONNES_COUVERTURE = [
    "code", "article", "resume", "faits", "f1", "f2", "f3", "f4", "f5",
]
COLONNES_LARGES = [
    "phrase", "explication", "phrase_modifiee", "resume", "faits", "texte",
    "fait_1", "fait_2", "fait_3", "fait_4", "fait_5",
]
RESUME_VIDE = "(ملخص فارغ)"  # "resume vide" : tout a ete supprime par la correction


# ---------- Mise en forme Excel ----------

def regler_colonnes(feuille, colonnes):
    """Titres en gras, colonnes de texte larges, retour a la ligne automatique."""
    for rang, nom in enumerate(colonnes, start=1):
        largeur = 60 if nom in COLONNES_LARGES else 13
        feuille.column_dimensions[get_column_letter(rang)].width = largeur
        feuille.cell(1, rang).font = Font(bold=True)
        feuille.cell(1, rang).fill = PatternFill("solid", fgColor="DDE7F5")
    for ligne in feuille.iter_rows(min_row=2):
        for cellule in ligne:
            cellule.alignment = Alignment(wrap_text=True, vertical="top")
    feuille.freeze_panes = "A2"


def ajouter_liste(feuille, colonnes, nom_colonne, choix):
    """Ajoute une liste deroulante pour eviter les fautes de frappe."""
    lettre = get_column_letter(colonnes.index(nom_colonne) + 1)
    liste = DataValidation(type="list", formula1='"' + ",".join(choix) + '"')
    feuille.add_data_validation(liste)
    liste.add(lettre + "2:" + lettre + str(max(feuille.max_row, 2)))


def ajouter_feuille(classeur, nom, colonnes, lignes, listes=None):
    """Ajoute une feuille de droite a gauche, avec ses listes deroulantes."""
    feuille = classeur.create_sheet(nom)
    feuille.sheet_view.rightToLeft = True
    feuille.append(colonnes)
    for ligne in lignes:
        feuille.append(ligne)
    regler_colonnes(feuille, colonnes)
    for nom_colonne, choix in (listes or {}).items():
        ajouter_liste(feuille, colonnes, nom_colonne, choix)


def ajouter_consignes(classeur, consignes):
    """Ajoute la premiere feuille : ce qu'il faut faire."""
    feuille = classeur.create_sheet("consignes")
    feuille.column_dimensions["A"].width = 110
    for consigne in consignes:
        feuille.append([consigne])
        feuille.cell(feuille.max_row, 1).alignment = Alignment(wrap_text=True)


def nouveau_classeur(consignes):
    """Cree un fichier Excel qui commence par les consignes."""
    classeur = Workbook()
    classeur.remove(classeur.active)
    ajouter_consignes(classeur, consignes)
    return classeur


def enregistrer_sans_ecraser(classeur, chemin):
    """N'ecrase jamais un fichier existant : il contient peut-etre ton travail."""
    if Path(chemin).exists():
        print("Deja present, je n'y touche pas :", chemin)
        return
    Path(chemin).parent.mkdir(parents=True, exist_ok=True)
    classeur.save(chemin)
    print("Cree :", chemin)


# ---------- Consignes ----------

CONSIGNES_ERREURS = [
    "Lis l'article (feuille 'articles'), puis chaque phrase du résumé (feuille 'annotation').",
    "erreur = 1 si la phrase contient au moins une information que l'article contredit ou ne confirme pas. Sinon erreur = 0.",
    "L'article est la seule référence. Ne cherche pas sur Internet et n'utilise pas tes connaissances.",
    "type_erreur : nombre (nombre faux), nom (personne, lieu ou organisation), date, invention (information absente), sens (sens déformé).",
    "S'il y a une deuxième erreur dans la même phrase, utilise type_erreur_2.",
    "explication : une courte phrase, obligatoire quand erreur = 1.",
    "Une faute de style ou de grammaire n'est pas une erreur factuelle.",
    "Pour « (ملخص فارغ) », qui veut dire résumé vide, écris 0 : il ne contient aucune information.",
    "Ne modifie pas les colonnes code, article, n_phrase et phrase.",
]
CONSIGNES_DEV = CONSIGNES_ERREURS + [
    "EN PLUS, pour au moins 15 phrases correctes (erreur = 0) : recopie la phrase dans phrase_modifiee et change une seule information pour la rendre fausse.",
    "type_modification : dis ce que tu as changé. Varie les types : nombre, nom, date, invention, sens (par exemple ajouter ou enlever une négation).",
    "Ces erreurs inventées exprès servent seulement à régler le vérificateur. Elles ne sont jamais mélangées aux vrais résultats.",
    "Note le temps passé : il sert à prévoir la durée de l'annotation finale.",
]
CONSIGNES_FAITS = [
    "Pour chaque article (feuille 'articles'), écris 3 à 5 faits clés dans la feuille 'faits'.",
    "Un fait clé est une information sans laquelle le résumé serait incomplet : qui, quoi, où, quand, combien, conséquence.",
    "Un seul fait par case, en une courte phrase. Le fait doit être écrit dans l'article fourni.",
    "Fais ce travail AVANT de lire un seul résumé. Ne cherche pas le résumé de la BBC.",
    "Les cases fait_4 et fait_5 peuvent rester vides.",
]
CONSIGNES_COUVERTURE = [
    "Une ligne = un résumé. Les faits clés de l'article sont numérotés dans la colonne 'faits'.",
    "f1 à f5 : écris 1 si le résumé contient ce fait (même avec d'autres mots), sinon 0.",
    "Une case avec un tiret (-) veut dire que ce fait n'existe pas : laisse le tiret.",
    "Si le fait est présent mais faux (par exemple un mauvais nombre), écris 0.",
]


# ---------- Creation des fichiers ----------

def lignes_articles(articles):
    """Une ligne par phrase d'article, plus facile a lire dans Excel."""
    lignes = []
    for article in articles:
        for rang, phrase in enumerate(decouper_phrases(article["text"]), start=1):
            lignes.append([article["numero"], rang, phrase])
    return lignes


def lignes_phrases(resumes, nombre_cases_vides):
    """Une ligne par phrase de resume, avec des cases vides a remplir."""
    lignes = []
    for resume in resumes:
        phrases = resume["phrases"] or [RESUME_VIDE]
        for rang, phrase in enumerate(phrases, start=1):
            debut = [resume["code"], resume["article"], rang, phrase]
            lignes.append(debut + [None] * nombre_cases_vides)
    return lignes


def creer_fichier_erreurs(chemin, resumes, articles, types_erreur):
    """Fichier d'annotation des erreurs (test, repetitions, seconde personne)."""
    classeur = nouveau_classeur(CONSIGNES_ERREURS)
    listes = {"erreur": ["0", "1"], "type_erreur": types_erreur, "type_erreur_2": types_erreur}
    lignes = lignes_phrases(resumes, 4)
    ajouter_feuille(classeur, "annotation", COLONNES_PHRASES, lignes, listes)
    ajouter_feuille(classeur, "articles", ["article", "n", "texte"], lignes_articles(articles))
    enregistrer_sans_ecraser(classeur, chemin)


def creer_fichier_dev(chemin, resumes, articles, types_erreur):
    """Fichier des 10 articles de developpement, avec les erreurs a inserer."""
    classeur = nouveau_classeur(CONSIGNES_DEV)
    listes = {
        "erreur": ["0", "1"],
        "type_erreur": types_erreur,
        "type_erreur_2": types_erreur,
        "type_modification": types_erreur,
    }
    lignes = lignes_phrases(resumes, 6)
    ajouter_feuille(classeur, "annotation", COLONNES_DEV, lignes, listes)
    ajouter_feuille(classeur, "articles", ["article", "n", "texte"], lignes_articles(articles))
    enregistrer_sans_ecraser(classeur, chemin)


def creer_fichier_faits(chemin, articles):
    """Fichier des faits cles, a remplir avant de voir les resumes."""
    classeur = nouveau_classeur(CONSIGNES_FAITS)
    lignes = [[article["numero"]] + [None] * 5 for article in articles]
    ajouter_feuille(classeur, "faits", COLONNES_FAITS, lignes)
    ajouter_feuille(classeur, "articles", ["article", "n", "texte"], lignes_articles(articles))
    enregistrer_sans_ecraser(classeur, chemin)


def lignes_couverture(resumes, faits):
    """Une ligne par resume. Un tiret remplit les cases des faits inexistants."""
    lignes = []
    for resume in resumes:
        liste = faits[resume["article"]]
        numerotes = [str(n) + ") " + fait for n, fait in enumerate(liste, start=1)]
        cases = [None] * len(liste) + ["-"] * (5 - len(liste))
        texte = " ".join(resume["phrases"]) or RESUME_VIDE
        lignes.append([resume["code"], resume["article"], texte, "\n".join(numerotes)] + cases)
    return lignes


def creer_fichier_couverture(chemin, resumes, faits):
    """Fichier pour cocher les faits cles presents dans chaque resume."""
    classeur = nouveau_classeur(CONSIGNES_COUVERTURE)
    listes = {nom: ["0", "1", "-"] for nom in ["f1", "f2", "f3", "f4", "f5"]}
    lignes = lignes_couverture(resumes, faits)
    ajouter_feuille(classeur, "couverture", COLONNES_COUVERTURE, lignes, listes)
    enregistrer_sans_ecraser(classeur, chemin)


# ---------- Ordre melange et noms caches ----------

def melanger_resumes(resultats, systemes, prefixe, graine):
    """Melange les articles, puis les systemes dans chaque article, et donne un code.

    Les resumes d'un meme article restent cote a cote : on lit l'article une seule fois.
    """
    hasard = random.Random(graine)
    resultats = list(resultats)
    hasard.shuffle(resultats)
    resumes = []
    for resultat in resultats:
        ordre = list(systemes)
        hasard.shuffle(ordre)
        for systeme in ordre:
            resumes.append(
                {
                    "code": prefixe + str(len(resumes) + 1).zfill(3),
                    "article": resultat["numero"],
                    "systeme": systeme,
                    "graine": resultat["graine"],
                    "phrases": resultat["resumes"][systeme],
                }
            )
    return resumes


def enregistrer_cle(chemin, resumes):
    """Range le lien code-systeme dans un fichier separe, a ne pas ouvrir."""
    if Path(chemin).exists():
        print("Deja present, je n'y touche pas :", chemin)
        return
    Path(chemin).parent.mkdir(parents=True, exist_ok=True)
    cle = pd.DataFrame(resumes)[["code", "article", "systeme", "graine"]]
    cle.to_csv(chemin, index=False)
    print("Cree :", chemin)


def choisir_pour_seconde_personne(resumes, systemes, part, graine):
    """Tire le meme nombre de resumes par systeme, sur des articles differents."""
    hasard = random.Random(graine)
    par_systeme = round(len(resumes) * part / len(systemes))
    articles_pris = []
    choisis = []
    for systeme in systemes:
        candidats = [
            resume for resume in resumes
            if resume["systeme"] == systeme and resume["article"] not in articles_pris
        ]
        tires = hasard.sample(candidats, par_systeme)
        articles_pris.extend(resume["article"] for resume in tires)
        choisis.extend(tires)
    hasard.shuffle(choisis)
    return choisis


# ---------- Relecture des fichiers remplis ----------

def lire_feuille(chemin, feuille):
    """Lit une feuille sans transformer les textes en nombres."""
    return pd.read_excel(chemin, sheet_name=feuille, dtype=object)


def lire_zero_un(valeur):
    """Transforme 0, 1, '0', '1' ou 1.0 en entier. Tout le reste devient None."""
    if str(valeur).strip() in ["0", "0.0"]:
        return 0
    if str(valeur).strip() in ["1", "1.0"]:
        return 1
    return None


def est_vide(valeur):
    """Dit si une case Excel est vide."""
    return pd.isna(valeur) or str(valeur).strip() == ""


def lire_faits(chemin, numeros):
    """Lit les faits cles et s'arrete si un article en a moins de 3."""
    tableau = lire_feuille(chemin, "faits").set_index("article")
    faits = {}
    incomplets = []
    for numero in numeros:
        cases = tableau.loc[numero, COLONNES_FAITS[1:]]
        faits[numero] = [str(case).strip() for case in cases if not est_vide(case)]
        if len(faits[numero]) < 3:
            incomplets.append(numero)
    if incomplets:
        raise ValueError("Il faut 3 a 5 faits cles pour : " + ", ".join(incomplets))
    return faits


def lire_erreurs(chemin, types_erreur):
    """Lit un fichier d'annotation et s'arrete si une ligne est mal remplie."""
    tableau = lire_feuille(chemin, "annotation")
    problemes = []
    for position, ligne in tableau.iterrows():
        endroit = str(ligne["code"]) + " phrase " + str(ligne["n_phrase"])
        erreur = lire_zero_un(ligne["erreur"])
        if erreur is None:
            problemes.append(endroit + " : erreur doit valoir 0 ou 1")
        elif erreur == 1 and ligne["type_erreur"] not in types_erreur:
            problemes.append(endroit + " : type_erreur manquant ou inconnu")
        elif erreur == 1 and est_vide(ligne["explication"]):
            problemes.append(endroit + " : explication manquante")
        tableau.loc[position, "erreur"] = erreur
    arreter_si_problemes(chemin, problemes)
    tableau["erreur"] = tableau["erreur"].astype(int)
    tableau["n_phrase"] = tableau["n_phrase"].astype(int)
    return tableau


def lire_couverture(chemin):
    """Lit la couverture et calcule la part de faits presents par resume."""
    tableau = lire_feuille(chemin, "couverture")
    problemes = []
    parts = []
    for _, ligne in tableau.iterrows():
        cases = [ligne[nom] for nom in ["f1", "f2", "f3", "f4", "f5"]]
        valeurs = [lire_zero_un(case) for case in cases if str(case).strip() != "-"]
        if None in valeurs:
            problemes.append(str(ligne["code"]) + " : une case f1 a f5 est vide ou fausse")
            parts.append(None)
        else:
            parts.append(sum(valeurs) / len(valeurs))
    arreter_si_problemes(chemin, problemes)
    tableau["couverture"] = parts
    return tableau


def arreter_si_problemes(chemin, problemes):
    """Affiche les lignes a corriger et arrete le notebook."""
    if problemes:
        print("\n".join(problemes[:30]))
        raise ValueError(str(len(problemes)) + " ligne(s) a corriger dans " + str(chemin))


def trouver_contradictions(tableau):
    """Trouve les phrases identiques d'un meme article notees 0 une fois et 1 une autre."""
    contradictions = []
    for (article, phrase), groupe in tableau.groupby(["article", "phrase"]):
        if groupe["erreur"].nunique() > 1:
            codes = ", ".join(groupe["code"])
            contradictions.append({"article": article, "codes": codes, "phrase": phrase})
    return contradictions
