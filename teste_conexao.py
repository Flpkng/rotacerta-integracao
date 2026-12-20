from app.database import conectar


def testar_conexao():
    conexao = conectar()
    cursor = conexao.cursor()

    try:
        cursor.execute("""
            SELECT codigo_rastreio, status
            FROM entregas
            LIMIT 10
        """)

        entregas = cursor.fetchall()

        print("Conexão com PostgreSQL estabelecida!")
        print(f"Entregas encontradas: {len(entregas)}")

        for entrega in entregas:
            print("--------------------------------")
            print(f"Código: {entrega['codigo_rastreio']}")
            print(f"Status: {entrega['status']}")

    finally:
        cursor.close()
        conexao.close()


if __name__ == "__main__":
    testar_conexao()
