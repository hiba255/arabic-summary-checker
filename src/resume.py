"""Charger le LLM et produire les resumes A, B et C."""

import re

import torch
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
    set_seed,
)

from src.donnees import decouper_phrases, nettoyer_texte


def charger_llm(reglages):
    """Charge le LLM en 4 bits, pour qu'il tienne dans la memoire du T4."""
    if not torch.cuda.is_available():
        raise RuntimeError("Pas de GPU. Menu Execution > Modifier le type > T4 GPU.")
    choix = reglages["llm_disponibles"][reglages["llm_choisi"]]
    # Fanar vient de Gemma 2, entraine en bfloat16. On garde ce format pour les
    # calculs : float16 accepte des nombres moins grands et peut deborder.
    quatre_bits = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.bfloat16,
    )
    tokeniseur = AutoTokenizer.from_pretrained(choix["nom"], revision=choix["revision"])
    modele = AutoModelForCausalLM.from_pretrained(
        choix["nom"],
        revision=choix["revision"],
        quantization_config=quatre_bits,
        dtype=torch.bfloat16,
        device_map={"": 0},
        # Methode d'attention conseillee pour Gemma 2.
        attn_implementation="eager",
    )
    modele.eval()
    return modele, tokeniseur


def remplir_prompt(prompt, valeurs):
    """Remplace {article}, {resume}... par les vrais textes."""
    for nom, texte in valeurs.items():
        prompt = prompt.replace("{" + nom + "}", texte)
    return prompt


def preparer_entree(message, tokeniseur):
    """Met le message au format de conversation attendu par le modele."""
    conversation = [{"role": "user", "content": message}]
    texte = tokeniseur.apply_chat_template(
        conversation, tokenize=False, add_generation_prompt=True
    )
    # Le format contient deja le jeton de debut : on ne l'ajoute pas deux fois.
    return tokeniseur(texte, return_tensors="pt", add_special_tokens=False)


def trouver_jetons_fin(tokeniseur):
    """Liste les jetons qui veulent dire 'j'ai fini'."""
    jetons = [tokeniseur.eos_token_id]
    vocabulaire = tokeniseur.get_vocab()
    # Fanar peut finir par <end_of_turn>, absent de ses reglages par defaut.
    if "<end_of_turn>" in vocabulaire:
        jetons.append(vocabulaire["<end_of_turn>"])
    return jetons


def options_hasard(temperature, reglages):
    """Temperature 0 : toujours le meme texte. Sinon : tirage au hasard."""
    if temperature == 0:
        return {"do_sample": False}
    return {
        "do_sample": True,
        "temperature": temperature,
        "top_k": reglages["generation"]["top_k"],
        "top_p": 1.0,
    }


def generer(message, modeles, reglages, tokens_max, temperature, graine):
    """Envoie un message au LLM et renvoie sa reponse nettoyee."""
    entree = preparer_entree(message, modeles["llm_tokeniseur"])
    longueur = entree["input_ids"].shape[1]
    if longueur + tokens_max > reglages["generation"]["contexte_max"]:
        raise ValueError("Texte trop long pour le modele : " + str(longueur) + " tokens.")
    # La graine est remise a chaque appel. Ainsi, reprendre apres un arret
    # donne le meme texte que sans arret.
    set_seed(graine)
    with torch.no_grad():
        sortie = modeles["llm"].generate(
            **entree.to(modeles["llm"].device),
            max_new_tokens=tokens_max,
            eos_token_id=trouver_jetons_fin(modeles["llm_tokeniseur"]),
            pad_token_id=modeles["llm_tokeniseur"].pad_token_id,
            # Les reglages de Fanar coupent ce cache. Sans lui, tout est recalcule
            # a chaque mot et la generation est beaucoup plus lente.
            use_cache=True,
            **options_hasard(temperature, reglages),
        )
    reponse = sortie[0][longueur:]
    texte = modeles["llm_tokeniseur"].decode(reponse, skip_special_tokens=True)
    return nettoyer_reponse(texte)


def nettoyer_reponse(texte):
    """Enleve la mise en forme (gras, puces, titre), jamais le contenu."""
    texte = nettoyer_texte(texte).replace("**", "")
    texte = re.sub(r"^\s*(?:الملخص|ملخص|الملخص النهائي|الجملة المصححة)\s*:\s*", "", texte)
    # Puces en debut de ligne : "- ", "* " ou "1. "
    texte = re.sub(r"(?m)^\s*(?:[-*•]|\d{1,2}[.)])\s+", "", texte)
    return texte.strip()


def resumer_lead3(article):
    """Systeme A : les 3 premieres phrases de l'article."""
    return decouper_phrases(article)[:3]


def resumer_direct(article, modeles, reglages, temperature, graine):
    """Systeme B : le LLM resume l'article."""
    message = remplir_prompt(reglages["prompts"]["B"], {"article": article})
    tokens = reglages["generation"]["tokens_resume"]
    texte = generer(message, modeles, reglages, tokens, temperature, graine)
    return decouper_phrases(texte)


def relire_resume(article, phrases_b, modeles, reglages, temperature, graine):
    """Systeme C : le LLM relit B avec l'article, sans aide du verificateur."""
    valeurs = {"article": article, "resume": " ".join(phrases_b)}
    message = remplir_prompt(reglages["prompts"]["C"], valeurs)
    tokens = reglages["generation"]["tokens_resume"]
    texte = generer(message, modeles, reglages, tokens, temperature, graine)
    return decouper_phrases(texte)
