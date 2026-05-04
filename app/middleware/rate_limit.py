"""Instance SlowAPI partagée : clé = adresse IP client (voir « get_remote_address »).

Les routes sensibles (login, inscription) appliquent « @limiter.limit(...) » dans les routers.
"""

from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
