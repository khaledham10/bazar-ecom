"""Erreurs métier, indépendantes de HTTP. `main.py` les traduit en codes HTTP."""


class NotFoundError(Exception):
    """Ressource inconnue -> 404."""


class BusinessRuleError(Exception):
    """Garde-fou métier violé -> 409."""
