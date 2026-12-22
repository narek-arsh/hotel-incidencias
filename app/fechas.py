from datetime import datetime, timezone


def ahora_utc() -> datetime:
    """Hora actual en UTC y sin zona, que es como se guardan las fechas en la base.

    Sustituye a datetime.utcnow(), obsoleto desde Python 3.12.
    """
    return datetime.now(timezone.utc).replace(tzinfo=None)
