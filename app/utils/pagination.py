"""Petits helpers HTTP listes (pagination type « skip / limit »)."""


def pagination_has_more(skip: int, limit: int, total: int) -> bool:
    """Indique s’il reste des éléments au-delà de la fenêtre « [skip, skip+limit[ »."""
    return skip + limit < total
