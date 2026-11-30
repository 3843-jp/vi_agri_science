POSTGRES_SSL_MODES = {
    "disable",
    "allow",
    "prefer",
    "require",
    "verify-ca",
    "verify-full",
}


def resolve_postgres_sslmode(debug, configured_mode=None):
    """Choose secure production defaults and reject invalid libpq sslmode values."""
    sslmode = configured_mode or ("prefer" if debug else "require")
    if sslmode not in POSTGRES_SSL_MODES:
        raise ValueError(f"Unsupported DB_SSLMODE value: {sslmode}")
    return sslmode
