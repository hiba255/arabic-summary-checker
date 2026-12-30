"""Telecharger, lire, nettoyer et choisir les articles."""

import hashlib
import json
import random
import re
import tarfile
from pathlib import Path

from huggingface_hub import hf_hub_download

# Phrase ajoutee par le site de la BBC au milieu des articles : ce n'est pas du contenu.
TEXTE_DU_SITE = "مواضيع قد تهمك نهاية"

CHIFFRES_ARABES = "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹"
CHIFFRES_LATINS = "01234567890123456789"


# ---------- Telechargement ----------

def telecharger_archive(reglages):
    """Telecharge l'archive arabe de XL-Sum et verifie qu'elle est intacte."""
    donnees = reglages["donnees"]
    chemin = hf_hub_download(
        repo_id=donnees["depot"],
        filename=donnees["fichier"],
        repo_type="dataset",
        revision=donnees["revision"],
    )
    empreinte = hashlib.sha256(Path(chemin).read_bytes()).hexdigest()
    if empreinte != donnees["sha256"]:
        raise ValueError("Le fichier telecharge est different de celui attendu.")
    return chemin


def extraire_archive(chemin_archive, dossier):
    """Ouvre l'archive. Le filtre 'data' refuse les fichiers dangereux."""
    Path(dossier).mkdir(parents=True, exist_ok=True)
    with tarfile.open(chemin_archive) as archive:
        archive.extractall(dossier, filter="data")


def lire_articles(dossier, partie):
    """Lit une partie : 'train', 'val' ou 'test'. Une ligne = un article."""
    nom = "arabic_" + partie + ".jsonl"
    chemins = list(Path(dossier).rglob(nom))
    if len(chemins) != 1:
        raise FileNotFoundError("Un seul fichier attendu pour " + nom + " : " + str(chemins))
    articles = []
    with open(chemins[0], encoding="utf-8") as fichier:
        for ligne in fichier:
            articles.append(json.loads(ligne))
    return articles


# ---------- Nettoyage ----------

def nettoyer_texte(texte):
    """Enleve les caracteres invisibles, la phrase du site et les espaces en trop.

    On ne touche ni aux mots vides, ni a la negation, ni aux chiffres :
    les modeles doivent lire le texte original.
    """
    texte = re.sub(r"[\u200b-\u200f\u202a-\u202e\ufeff]", "", texte)
    texte = re.sub(r"[\x00-\x08\x0b-\x1f]", " ", texte)
    texte = texte.replace(TEXTE_DU_SITE, " ")
    texte = re.sub(r"[ \t\u00a0]+", " ", texte)
    return texte.strip()


def decouper_phrases(texte):
    """Coupe un texte apres . ! ? ؟ ou a la ligne.

    On ne coupe pas apres une lettre seule, car c'est une abreviation :
    'د. محمد' veut dire 'Dr Mohamed'.
    """
    coupure = r"(?<!\s\w\.)(?<=[.!?؟])\s+|(?<=[.!?؟][\"»”])\s+|\n+"
    phrases = []
    for morceau in re.split(coupure, texte):
        morceau = morceau.strip()
        # Un morceau sans aucune lettre ni chiffre (juste un point) est ignore.
        if re.search(r"\w", morceau):
            phrases.append(morceau)
    return phrases


def normaliser_nombres(texte):
    """Ecrit tous les nombres de la meme facon : ١٢ devient 12, 1,000 devient 1000."""
    table = str.maketrans(CHIFFRES_ARABES, CHIFFRES_LATINS)
    texte = texte.translate(table)
    texte = texte.replace("٫", ".")  # virgule decimale arabe
    texte = texte.replace("٬", "")   # separateur arabe des milliers
    # Une virgule suivie d'exactement trois chiffres separe les milliers.
    return re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", texte)


def simplifier_lettres(texte):
    """Unifie des lettres proches. Sert a CHERCHER et a ROUGE, jamais aux modeles."""
    texte = re.sub(r"[\u064b-\u0652\u0670\u0640]", "", texte)  # voyelles courtes, tatweel
    texte = re.sub(r"[أإآٱ]", "ا", texte)
    return normaliser_nombres(texte)


# ---------- Exploration ----------

def compter_mots(texte):
    """Nombre de mots separes par des espaces."""
    return len(texte.split())


def trouver_theme(url):
    """Le theme est ecrit dans l'adresse : bbc.com/arabic/THEME/..."""
    fin = url.split("/arabic/")[-1]
    theme = fin.split("/")[0]
    return re.sub(r"-\d+$", "", theme)


def decrire_article(article):
    """Resume un article en quelques mesures simples."""
    texte = article["text"]
    return {
        "id": article["id"],
        "theme": trouver_theme(article["url"]),
        "mots": compter_mots(texte),
        "phrases": len(decouper_phrases(texte)),
        "nombres": len(re.findall(r"\d+", normaliser_nombres(texte))),
        "annees": len(re.findall(r"\b(?:19|20)\d\d\b", normaliser_nombres(texte))),
    }


# ---------- Choix de l'echantillon ----------

def supprimer_doublons(articles, textes_interdits):
    """Garde une seule copie de chaque texte, absent de textes_interdits."""
    deja_vus = set(textes_interdits)
    uniques = []
    for article in articles:
        if article["text"] not in deja_vus:
            deja_vus.add(article["text"])
            uniques.append(article)
    return uniques


def filtrer_longueur(articles, mots_min, mots_max):
    """Garde les articles ni trop courts ni trop longs."""
    gardes = []
    for article in articles:
        if mots_min <= compter_mots(article["text"]) <= mots_max:
            gardes.append(article)
    return gardes


def ressemblance(texte1, texte2):
    """Part des mots communs a deux textes, entre 0 et 1 (indice de Jaccard)."""
    mots1 = set(texte1.split())
    mots2 = set(texte2.split())
    return len(mots1 & mots2) / len(mots1 | mots2)


def ressemble_a_un_autre(article, autres, seuil):
    """Dit si l'article est presque le meme qu'un article deja choisi."""
    for autre in autres:
        if ressemblance(article["text"], autre["text"]) > seuil:
            return True
    return False


def tirer_articles(articles, nombre, deja_choisis, graine, seuil):
    """Tire des articles au hasard en evitant les quasi-doublons."""
    melange = list(articles)
    random.Random(graine).shuffle(melange)
    choisis = []
    for article in melange:
        if len(choisis) == nombre:
            break
        if not ressemble_a_un_autre(article, deja_choisis + choisis, seuil):
            choisis.append(article)
    return choisis


def numeroter(articles, lettre):
    """Donne un numero court : D01, D02... (dev) ou T01, T02... (test)."""
    for rang, article in enumerate(articles, start=1):
        article["numero"] = lettre + str(rang).zfill(2)
    return articles
