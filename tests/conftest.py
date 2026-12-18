import os

os.environ.setdefault("API_KEY", "gizli")         # testlerde kullanılacak sahte anahtar
os.environ.setdefault("DATABASE_URL", "postgresql://postgres:dev@localhost:5432/postgres")

import os

os.environ.setdefault("API_KEY", "gizli")
os.environ.setdefault("DATABASE_URL", "postgresql://postgres:dev@localhost:5432/postgres")
os.environ.setdefault("CLOUDFLARE_ACCOUNT_ID", "test-account-id")
os.environ.setdefault("CLOUDFLARE_API_TOKEN", "test-api-token")
