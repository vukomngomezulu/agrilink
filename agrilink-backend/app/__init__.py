# Read agrilink-backend/.env before any module looks at its settings.
from .settings import load_env as _load_env

_load_env()
