#!/bin/sh
set -eu

PROJECT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$PROJECT_ROOT"

if [ ! -x "$PROJECT_ROOT/.venv/bin/python" ]; then
    echo "Virtual environment not found. Create it and install requirements first:" >&2
    echo "  python3 -m venv .venv" >&2
    echo "  .venv/bin/pip install --require-hashes -r requirements.txt" >&2
    exit 1
fi

if [ -z "${JWT_SECRET:-}" ]; then
    SECRET_DIR="$PROJECT_ROOT/.secrets"
    SECRET_FILE="$SECRET_DIR/jwt_secret"
    if [ -L "$SECRET_FILE" ]; then
        echo "Refusing to use a symbolic link as the JWT secret file." >&2
        exit 1
    fi
    mkdir -p "$SECRET_DIR"
    chmod 700 "$SECRET_DIR"
    if [ ! -s "$SECRET_FILE" ]; then
        if ! command -v openssl >/dev/null 2>&1; then
            echo "OpenSSL is required to generate the initial JWT secret." >&2
            exit 1
        fi
        (umask 077; set -C; openssl rand -hex 32 > "$SECRET_FILE") 2>/dev/null || {
            if [ ! -s "$SECRET_FILE" ]; then
                echo "Could not safely create the JWT secret file." >&2
                exit 1
            fi
        }
    fi
    chmod 600 "$SECRET_FILE"
    JWT_SECRET=$(cat "$SECRET_FILE")
    export JWT_SECRET
fi

if [ "${#JWT_SECRET}" -lt 32 ]; then
    echo "JWT_SECRET must contain at least 32 characters." >&2
    exit 1
fi

if [ -n "${BOOTSTRAP_ADMIN_LOGIN:-}" ] && [ -z "${BOOTSTRAP_ADMIN_PASSWORD:-}" ]; then
    echo "BOOTSTRAP_ADMIN_PASSWORD is required when BOOTSTRAP_ADMIN_LOGIN is set." >&2
    exit 1
fi
if [ -z "${BOOTSTRAP_ADMIN_LOGIN:-}" ] && [ -n "${BOOTSTRAP_ADMIN_PASSWORD:-}" ]; then
    echo "BOOTSTRAP_ADMIN_LOGIN is required when BOOTSTRAP_ADMIN_PASSWORD is set." >&2
    exit 1
fi
if [ -n "${BOOTSTRAP_ADMIN_PASSWORD:-}" ] && [ "${#BOOTSTRAP_ADMIN_PASSWORD}" -lt 12 ]; then
    echo "BOOTSTRAP_ADMIN_PASSWORD must contain at least 12 characters." >&2
    exit 1
fi

export DATABASE_URL="${DATABASE_URL:-sqlite+pysqlite:///$PROJECT_ROOT/warehouse.db}"
export HOST="${HOST:-127.0.0.1}"
export PORT="${PORT:-8000}"
if [ -n "${PYTHONPATH:-}" ]; then
    PYTHONPATH="$PROJECT_ROOT:$PYTHONPATH"
else
    PYTHONPATH="$PROJECT_ROOT"
fi
export PYTHONPATH

"$PROJECT_ROOT/.venv/bin/alembic" upgrade head

if [ -z "${BOOTSTRAP_ADMIN_LOGIN:-}" ] && [ -z "${BOOTSTRAP_ADMIN_PASSWORD:-}" ]; then
    USER_COUNT=$("$PROJECT_ROOT/.venv/bin/python" -c \
        'import os; from sqlalchemy import create_engine, text; engine=create_engine(os.environ["DATABASE_URL"]); connection=engine.connect(); print(connection.execute(text("SELECT count(*) FROM users")).scalar()); connection.close()')
    if [ "$USER_COUNT" -eq 0 ]; then
        if [ ! -t 0 ]; then
            echo "No users exist. Run interactively to set up the first administrator." >&2
            exit 1
        fi
        printf "Initial administrator login: "
        IFS= read -r BOOTSTRAP_ADMIN_LOGIN
        while :; do
            printf "Initial administrator password (minimum 12 characters, input hidden): "
            trap 'stty echo 2>/dev/null || true' 0 HUP INT TERM
            stty -echo
            IFS= read -r BOOTSTRAP_ADMIN_PASSWORD
            stty echo
            trap - 0 HUP INT TERM
            printf "\n"
            if [ "${#BOOTSTRAP_ADMIN_PASSWORD}" -ge 12 ]; then
                break
            fi
            echo "Password is too short. Use at least 12 characters." >&2
        done
        export BOOTSTRAP_ADMIN_LOGIN BOOTSTRAP_ADMIN_PASSWORD
    fi
fi

exec "$PROJECT_ROOT/.venv/bin/gunicorn" \
    --bind "$HOST:$PORT" \
    'app:create_app()'
