# Les prompts en français

Les prompts sont en arabe parce que Fanar est un modèle centré sur l'arabe.
Cette traduction sert à les expliquer à l'oral. Les mots entre accolades sont
remplacés par le vrai texte.

## B : résumé direct (`prompt_b.txt`)
Résume l'article d'actualité suivant en arabe standard, en 3 ou 4 phrases seulement.
Appuie-toi uniquement sur les informations de l'article et n'ajoute aucune information.
Écris directement le résumé en un seul paragraphe, sans titre, sans liste, sans commentaire.

## C : relecture simple (`prompt_c.txt`)
Voici un article d'actualité et son résumé. Relis le résumé et compare-le à l'article,
puis corrige chaque information que l'article ne confirme pas ou contredit.
Si le résumé est correct, réécris-le tel quel.
Écris directement le résumé final en un paragraphe de 3 ou 4 phrases seulement, sans titre, sans liste, sans commentaire.

## D : correction ciblée (`prompt_d.txt`)
Voici une phrase d'un résumé, qui peut contenir une information fausse, avec des passages
de l'article original. Réécris la phrase en t'appuyant uniquement sur les passages.
Change le moins de mots possible et n'ajoute aucune information nouvelle.
Si les passages ne confirment rien de la phrase, écris un seul mot : « حذف » (suppression).
Écris seulement la phrase corrigée, sans commentaire.
