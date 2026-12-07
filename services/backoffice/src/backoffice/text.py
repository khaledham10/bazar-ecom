"""Normalisation de texte pour la recherche insensible à la casse et aux accents."""

import unicodedata


def normalize(text: str) -> str:
    """« Hélène  Dupré » -> « helene dupre » : sans accents, minuscules, espaces réduits."""
    decomposed = unicodedata.normalize("NFKD", text)
    without_accents = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(without_accents.casefold().split())


def identity_key(first_name: str, last_name: str) -> str:
    """Clé de recherche d'un client à partir de son prénom et de son nom."""
    return normalize(f"{first_name} {last_name}")
