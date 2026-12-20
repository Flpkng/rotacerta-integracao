import psycopg
from psycopg.rows import dict_row
from app.config import settings


def conectar():
    conexao = psycopg.connect(
        host="localhost",
        port=5432,
        dbname=settings.postgres_db,
        user=settings.postgres_user,
        password=settings.postgres_password,
        row_factory=dict_row
    )

    return conexao
