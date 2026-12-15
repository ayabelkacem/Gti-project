import os


DB_HOST = os.environ.get("DB_HOST")
DB_PORT = int(os.environ.get("DB_PORT", "1521"))
DB_SERVICE = os.environ.get("DB_SERVICE")
DB_USER = os.environ.get("DB_USER")
DB_PASSWORD = os.environ.get("DB_PASSWORD")


def get_db_config():
    settings = {
        "DB_HOST": DB_HOST,
        "DB_SERVICE": DB_SERVICE,
        "DB_USER": DB_USER,
        "DB_PASSWORD": DB_PASSWORD,
    }
    missing = [name for name, value in settings.items() if not value]
    if missing:
        raise RuntimeError(
            "Missing Oracle database environment variables: "
            + ", ".join(missing)
        )
    return DB_HOST, DB_PORT, DB_SERVICE, DB_USER, DB_PASSWORD