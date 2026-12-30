# Détection et correction des erreurs factuelles dans les résumés arabes

Projet semestriel NLP 2026-2027. Hiba Ben Selma, DS G2. Enseignant : Dr Nizar Omheni.

**Question :** vérifier chaque phrase d'un résumé, puis corriger seulement les phrases douteuses,
réduit-il les erreurs factuelles sans perdre les informations importantes ?

## Les quatre systèmes comparés

| Système | Fonctionnement |
|---|---|
| A. Lead-3 | Les 3 premières phrases de l'article |
| B. Direct | Fanar-1-9B-Instruct résume l'article (baseline) |
| C. Relecture | Fanar relit B avec l'article, sans aide |
| D. Proposé | Le vérificateur signale les phrases douteuses de B, Fanar corrige seulement celles-ci |

Le vérificateur a trois étapes : TF-IDF pour retrouver 3 passages, règle des nombres, modèle NLI mDeBERTa-v3.

## Installation et exécution

Matériel : Google Colab gratuit avec un GPU T4 (15 Go). Python 3.13, versions dans `requirements.txt`.

1. Copier le dossier dans Google Drive : `MyDrive/projet_nlp`.
2. Ouvrir les notebooks dans Colab, dans l'ordre, et choisir « Tout exécuter ».

| Notebook | GPU | Entrée | Sortie |
|---|---|---|---|
| `01_donnees` | oui | XL-Sum (téléchargé) | `data/identifiants.csv`, fichiers à remplir |
| `02_reglages` | oui | `annotation_dev.xlsx` rempli | `results/config_gelee.yaml` |
| `03_execution_finale` | oui | configuration gelée, faits clés | `results/brut/`, fichiers à annoter |
| `04_resultats` | non | annotations remplies | `results/tableaux/`, `results/figures/` |
| `05_demo` | oui | configuration gelée | page Gradio |

Pour retrouver les chiffres du rapport sans GPU et sans nouvelle annotation, seul le notebook 04 est
nécessaire. Il faut pour cela les fichiers de `results/brut/`, `results/cle_secrete/`,
`results/annotations/` et `data/articles_test.json`.

## Données

- XL-Sum, partie arabe (Hasan et al., 2021), articles de BBC Arabic, licence CC BY-NC-SA 4.0.
- Téléchargement automatique : `huggingface.co/datasets/csebuetnlp/xlsum`, révision et empreinte SHA-256 dans `config.yaml`.
- L'ancien script de chargement n'est plus accepté par `datasets` : l'archive est lue directement.
- Les articles complets ne sont pas redistribués. `data/identifiants.csv` donne les identifiants et les adresses.

## Modèles

| Modèle | Rôle | Licence |
|---|---|---|
| `QCRI/Fanar-1-9B-Instruct` | écrit et corrige | Apache 2.0 |
| `MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7` | vérifie | MIT |
| `Qwen/Qwen2.5-7B-Instruct` | remplaçant (plan B) | Apache 2.0 |

## Organisation

```
config.yaml       tous les réglages
requirements.txt  bibliothèques et versions
prompts/          prompts B, C, D et leur traduction française
notebooks/        01 à 05
src/
  outils.py       réglages, fichiers, reprise après un arrêt
  donnees.py      télécharger, nettoyer, découper, choisir les articles
  resume.py       charger le LLM, systèmes A, B et C
  verificateur.py passages, règle des nombres, NLI
  correction.py   système D
  chaine.py       enchaîner les étapes et enregistrer
  annotation.py   fichiers Excel, ordre mélangé, contrôles
  evaluation.py   scores, bootstrap, kappa, ROUGE
  analyse.py      tableaux de résultats et liste des échecs
  figures.py      figures
app/demo.py       page de démonstration
data/             identifiants des articles
modeles/          fichiers d'annotation vides, avec les consignes
results/          sorties, annotations, tableaux, figures
docs/             guide d'annotation, commandes Git
report/ slides/   plans
```

## Pourquoi chaque bibliothèque

| Bibliothèque | Besoin |
|---|---|
| transformers | charger Fanar et le modèle NLI avec leur propre tokeniseur |
| torch (déjà dans Colab) | calculs sur le GPU |
| accelerate, bitsandbytes | charger Fanar en 4 bits, sinon il ne tient pas sur le T4 |
| huggingface_hub (installé avec transformers) | télécharger XL-Sum |
| scikit-learn | TF-IDF, similarité cosinus, kappa |
| pandas, openpyxl | tableaux et fichiers Excel |
| rouge-score | ROUGE, avec notre découpage des mots arabes |
| matplotlib | figures |
| PyYAML | lire `config.yaml` |
| gradio | démonstration |

## Reproductibilité

- Graine fixe (42). Température 0 pour les résultats principaux ; 0,3 et trois graines pour les répétitions.
- Révisions exactes des modèles et des données dans `config.yaml`.
- Les réglages sont gelés dans `results/config_gelee.yaml` avant le test.
- Versions réellement utilisées : `results/versions.json`.
- Un autre GPU ou une autre version peut donner de petites différences de texte.

## Plan B : Kaggle

1. Créer un « Dataset » privé Kaggle avec le ZIP du projet.
2. Nouveau notebook : importer un notebook de `notebooks/`, GPU T4, Internet activé.
3. Remplacer la première cellule de code par celle-ci (adapter `NOM_DU_DATASET`) :

```python
!cp -r /kaggle/input/NOM_DU_DATASET/projet_nlp /kaggle/working/
%cd /kaggle/working/projet_nlp
%pip install -q -r requirements.txt
```

4. Télécharger le dossier `results/` avant de fermer : Kaggle ne l'écrit pas dans Drive.

Si Fanar échoue aussi sur Kaggle : `llm_choisi: "qwen"` dans `config.yaml`, puis recommencer le notebook 01.

## Limites connues du code

- Dans XL-Sum, le premier paragraphe de l'article sert de résumé de référence et manque dans le texte. A (Lead-3) commence donc après l'introduction.
- Des légendes de photos sont parfois collées au début de l'article.
- La règle des nombres ne voit pas les nombres écrits en lettres. « 3 millions » et « 3 000 000 » sont vus comme différents.
- La vérification d'une phrase dépend des 3 passages trouvés : un mauvais passage donne une fausse alerte.
- Une phrase non signalée n'est pas garantie exacte.

## Références et attribution

Les appels aux modèles suivent les exemples de leurs fiches Hugging Face. Une partie importante du code
a été écrite avec l'aide de Claude (Anthropic) : voir la déclaration d'usage de l'IA dans le rapport.
