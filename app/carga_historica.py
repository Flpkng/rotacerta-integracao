
import time

from app.database import conectar
from app.rotacerta import RotaCertaClient
from app.sincronizacao import sincronizar_ocorrencias_entrega


def preparar_controle():
    conexao = conectar()
    cursor = conexao.cursor()

    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS controle_carga_historica (
                codigo_rastreio VARCHAR(30) PRIMARY KEY
                    REFERENCES entregas(codigo_rastreio),
                processado_em TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
        """)

        conexao.commit()

    except Exception:
        conexao.rollback()
        raise

    finally:
        cursor.close()
        conexao.close()


def executar_carga_historica():
    cliente = RotaCertaClient()

    preparar_controle()

    conexao = conectar()
    cursor = conexao.cursor()

    try:
        cursor.execute("""
            SELECT e.codigo_rastreio
            FROM entregas e
            LEFT JOIN controle_carga_historica c
                ON c.codigo_rastreio = e.codigo_rastreio
            WHERE c.codigo_rastreio IS NULL
            ORDER BY e.criado_em ASC NULLS LAST
        """)

        codigos = [registro["codigo_rastreio"]
                   for registro in cursor.fetchall()]

    finally:
        cursor.close()
        conexao.close()

    total = len(codigos)
    sucessos = 0
    erros = 0

    print(f"\nEntregas pendentes: {total}")

    for indice, codigo in enumerate(codigos, start=1):
        try:
            print(f"\n[{indice}/{total}] Processando {codigo}...")

            sincronizar_ocorrencias_entrega(
                codigo,
                cliente=cliente
            )

            conexao = conectar()
            cursor = conexao.cursor()

            try:
                cursor.execute("""
                    INSERT INTO controle_carga_historica
                        (codigo_rastreio)
                    VALUES (%s)
                    ON CONFLICT (codigo_rastreio) DO NOTHING
                """, (codigo,))

                conexao.commit()

            finally:
                cursor.close()
                conexao.close()

            sucessos += 1

        except Exception as erro:
            erros += 1
            print(f"Falha em {codigo}: {erro}")

        if indice % 10 == 0 or indice == total:
            print(
                f"\nProgresso: {indice}/{total} | "
                f"Sucessos: {sucessos} | Erros: {erros}"
            )

        time.sleep(1.2)

    print("\n===== CARGA HISTÓRICA FINALIZADA =====")
    print(f"Entregas processadas: {sucessos}")
    print(f"Entregas com erro: {erros}")
    print("As entregas com erro poderão ser tentadas novamente.")


if __name__ == "__main__":
    executar_carga_historica()
