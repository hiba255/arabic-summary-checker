# Guide d'annotation

Ce guide est le même pour les deux personnes. La seconde personne travaille seule.

## La question à se poser

> L'article confirme-t-il **chaque** information de cette phrase ?

- Oui, tout est confirmé : `erreur = 0`.
- Non, au moins une information est contredite ou absente : `erreur = 1`, un type et une courte explication.

L'article est la seule référence. Une information vraie dans le monde réel mais absente de l'article est une erreur.

## Les cinq types

| Type | Définition | Exemple inventé pour expliquer |
|---|---|---|
| nombre | une quantité est fausse | l'article dit 12 blessés, le résumé dit 20 |
| nom | une personne, un lieu ou une organisation est faux | « Tunis » devient « Sfax » |
| date | un jour, un mois, une année ou une durée est faux | « lundi » devient « mardi » |
| invention | l'information n'existe pas dans l'article | une cause ajoutée par le modèle |
| sens | les mots sont là, mais le sens change | « n'a pas signé » devient « a signé » |

## Cas difficiles

| Cas | Décision |
|---|---|
| Autres mots, même sens | 0 |
| Nombre arrondi avec « environ » | 0 si l'arrondi est juste |
| Déduction évidente et obligatoire | 0 |
| Déduction possible mais pas certaine | 1, type `invention` |
| Faute d'orthographe ou de grammaire | 0 |
| Phrase coupée, incomplète | noter seulement ce qui est écrit |
| Pronom ambigu | lire tout le résumé, puis choisir le sens le plus naturel |
| Même phrase vue deux fois pour le même article | donner la même note |

## Pour les faits clés

3 à 5 faits par article, écrits avant de lire un résumé. Un fait = une seule information, en une courte phrase.
Le fait doit être dans le texte fourni.

## Conseils

Faire des séances de 45 minutes. Noter le temps. En cas de doute, relire l'article, pas les autres résumés.
