
import time

from app.rotacerta import RotaCertaClient
from app.database import conectar


def conferir_cobertura():
    cliente = RotaCertaClient()

    # Consulta a primeira página para descobrir o total.
    primeira_pagina = cliente.listar_entregas(
        pagina=1,
        por_pagina=50
    )

    total_portal = primeira_pagina.get("total", 0)
    total_paginas = primeira_pagina.get("total_paginas", 0)

    codigos_portal = set()

    print(f"Total informado pelo portal: {total_portal}")
    print(f"Total de páginas: {total_paginas}")
    print("Iniciando conferência...\n")

    # Consulta todas as páginas.
    for pagina in range(1, total_paginas + 1):

        if pagina == 1:
            dados = primeira_pagina
        else:
            dados = cliente.listar_entregas(
                pagina=pagina,
                por_pagina=50
            )

        entregas = dados.get("itens", [])

        for entrega in entregas:
            codigo = entrega.get("codigo_rastreio")

            if codigo:
                codigos_portal.add(codigo)

        print(
            f"Página {pagina}/{total_paginas}: "
            f"{len(entregas)} entregas conferidas"
        )

        if pagina < total_paginas:
            time.sleep(2)

    # Consulta os códigos existentes no banco.
    conexao = conectar()
    cursor = conexao.cursor()

    try:
        cursor.execute(
            "SELECT codigo_rastreio FROM entregas"
        )

        codigos_banco = {
            registro["codigo_rastreio"]
            for registro in cursor.fetchall()
        }

    finally:
        cursor.close()
        conexao.close()

    # Compara os dois conjuntos.
    faltantes = codigos_portal - codigos_banco
    extras = codigos_banco - codigos_portal
    print("\nCódigos extras no banco:")
    for codigo in sorted(extras):
        print(codigo)

    print("\nVerificação dos códigos:")
    print("Portal:", len(codigos_portal))
    print("Banco:", len(codigos_banco))
    print("Faltantes:", len(faltantes))
    print("Extras:", len(extras))
    print("Interseção:", len(codigos_portal & codigos_banco))
    print("\n===== VERIFICAÇÃO MATEMÁTICA =====")
    print(f"Total de códigos no portal: {len(codigos_portal)}")
    print(f"Total de códigos no banco: {len(codigos_banco)}")
    print(f"Faltantes calculados: {len(faltantes)}")
    print(f"Extras calculados: {len(extras)}")
    print(f"Diferença entre os conjuntos: {len(codigos_portal) - len(codigos_banco)}")
    print(f"Faltantes menos extras: {len(faltantes) - len(extras)}")
    print("\n========== RESULTADO ==========")
    print(f"Total informado pelo portal: {total_portal}")
    print(f"Códigos únicos encontrados no portal: {len(codigos_portal)}")
    print(f"Entregas cadastradas no banco: {len(codigos_banco)}")
    print(f"Entregas faltantes no banco: {len(faltantes)}")
    print(f"Códigos extras no banco: {len(extras)}")

    if faltantes:
        print("\nPrimeiros códigos que faltam:")
        for codigo in sorted(faltantes)[:30]:
            print(codigo)

    print("\nConferência finalizada!")


if __name__ == "__main__":
    conferir_cobertura()