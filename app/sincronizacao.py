from app.rotacerta import RotaCertaClient
from app.database import conectar
from datetime import datetime, timedelta, timezone
import time


def sincronizar_entregas(pagina_inicial=1,):
    cliente = RotaCertaClient()

    pagina = pagina_inicial
    total_importado = 0
    total_atualizado = 0

    while True:
        dados = cliente.listar_entregas(
            pagina=pagina,
            por_pagina=50
        )

        entregas = dados.get("itens", [])

        if not entregas:
            break

        for entrega in entregas:
            salvar_entrega(entrega)

        print(f"Página {pagina}: {len(entregas)} entregas recebidas")

        total_importado += len(entregas)
        pagina += 1

        if pagina > dados.get("total_paginas", 1):
            break
        time.sleep(2)  # Pequena pausa para evitar sobrecarga no servidor

    print(f"Total de entregas recebidas: {total_importado}")


def sincronizar_incremental():
    cliente = RotaCertaClient()

    # Busca alterações dos últimos 30 minutos.
    atualizado_desde = (
        datetime.now().astimezone() - timedelta(minutes=30)
    ).isoformat(timespec="seconds")

    pagina = 1
    total_recebido = 0

    print("\nIniciando sincronização incremental...")
    print(f"Buscando alterações desde: {atualizado_desde}")

    while True:
        dados = cliente.listar_entregas(
            pagina=pagina,
            por_pagina=50,
            atualizado_desde=atualizado_desde
        )

        entregas = dados.get("itens", [])

        if not entregas:
            break

        for entrega in entregas:
            codigo = entrega.get("codigo_rastreio")

            try:
                salvar_entrega(entrega)

                sincronizar_ocorrencias_entrega(
                    codigo,
                    cliente=cliente
                )

                time.sleep(1.2)

            except Exception as erro:
                print(
                    f"Erro ao sincronizar a entrega "
                    f"{codigo}: {erro}"
                )

        total_recebido += len(entregas)

        print(
            f"Página {pagina}: "
            f"{len(entregas)} entregas processadas"
        )

        if pagina >= dados.get("total_paginas", 1):
            break

        pagina += 1
        time.sleep(2)

    print(
        f"Sincronização incremental concluída. "
        f"{total_recebido} entregas processadas."
    )

def testar_sincronizacao_em_lote(limite=5):
    cliente = RotaCertaClient()

    print(f"\nIniciando teste com {limite} entregas...")

    dados = cliente.listar_entregas(
        pagina=1,
        por_pagina=limite
    )

    entregas = dados.get("itens", [])

    print(f"Entregas recebidas: {len(entregas)}")

    total_sucesso = 0
    total_erros = 0

    for entrega in entregas:
        codigo = entrega.get("codigo_rastreio")

        try:
            print(f"\nProcessando entrega: {codigo}")

            salvar_entrega(entrega)

            sincronizar_ocorrencias_entrega(
                codigo,
                cliente=cliente
            )

            total_sucesso += 1
            time.sleep(1.2)

        except Exception as erro:
            total_erros += 1
            print(f"Erro na entrega {codigo}: {erro}")

    print("\n===== RESULTADO DO TESTE =====")
    print(f"Entregas processadas: {total_sucesso}")
    print(f"Entregas com erro: {total_erros}")

def iniciar_sincronizacao_automatica():
    print("Sincronização automática iniciada.")

    while True:
        try:
            sincronizar_incremental()

        except Exception as erro:
            print(f"Erro na sincronização: {erro}")

        print("Próxima sincronização em 15 minutos.")
        time.sleep(15 * 60)

def salvar_entrega(entrega):
    conexao = conectar()
    cursor = conexao.cursor()

    try:
        destinatario = entrega.get("destinatario") or {}
        origem = entrega.get("origem") or {}

        cursor.execute(
            """
            INSERT INTO entregas (
                codigo_rastreio,
                nota_fiscal,
                pedido_cliente,
                destinatario_nome,
                destinatario_cidade,
                destinatario_uf,
                origem_cidade,
                origem_uf,
                peso_kg,
                volumes,
                valor_mercadoria,
                valor_frete,
                status,
                previsao_entrega,
                entregue_em,
                criado_em,
                atualizado_em
            )
            VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s, %s
            )
            ON CONFLICT (codigo_rastreio)
            DO UPDATE SET
                nota_fiscal = EXCLUDED.nota_fiscal,
                pedido_cliente = EXCLUDED.pedido_cliente,
                destinatario_nome = EXCLUDED.destinatario_nome,
                destinatario_cidade = EXCLUDED.destinatario_cidade,
                destinatario_uf = EXCLUDED.destinatario_uf,
                origem_cidade = EXCLUDED.origem_cidade,
                origem_uf = EXCLUDED.origem_uf,
                peso_kg = EXCLUDED.peso_kg,
                volumes = EXCLUDED.volumes,
                valor_mercadoria = EXCLUDED.valor_mercadoria,
                valor_frete = EXCLUDED.valor_frete,
                status = EXCLUDED.status,
                previsao_entrega = EXCLUDED.previsao_entrega,
                entregue_em = EXCLUDED.entregue_em,
                atualizado_em = EXCLUDED.atualizado_em
            """,
            (
                entrega.get("codigo_rastreio"),
                entrega.get("nota_fiscal"),
                entrega.get("pedido_cliente"),
                destinatario.get("nome"),
                destinatario.get("cidade"),
                destinatario.get("uf"),
                origem.get("cidade"),
                origem.get("uf"),
                entrega.get("peso_kg"),
                entrega.get("volumes"),
                entrega.get("valor_mercadoria"),
                entrega.get("valor_frete"),
                entrega.get("status"),
                entrega.get("previsao_entrega"),
                entrega.get("entregue_em"),
                entrega.get("criado_em"),
                entrega.get("atualizado_em")
            )
        )

        conexao.commit()

    except Exception:
        conexao.rollback()
        raise

    finally:
        cursor.close()
        conexao.close()

def sincronizar_ocorrencias_entrega(codigo_rastreio, cliente=None):
    if cliente is None:
        cliente = RotaCertaClient()

    print(f"Buscando histórico da entrega {codigo_rastreio}...")

    dados = cliente.buscar_entrega(codigo_rastreio)
    ocorrencias = dados.get("ocorrencias", [])

    conexao = conectar()
    cursor = conexao.cursor()

    novas_ocorrencias = 0

    try:
        for ocorrencia in ocorrencias:
            cursor.execute(
                """
                INSERT INTO ocorrencias (
                    codigo_rastreio,
                    tipo,
                    descricao,
                    local,
                    ocorrido_em
                )
                SELECT %s, %s, %s, %s, %s
                WHERE NOT EXISTS (
                    SELECT 1
                    FROM ocorrencias
                    WHERE codigo_rastreio = %s
                    AND tipo IS NOT DISTINCT FROM %s
                    AND descricao IS NOT DISTINCT FROM %s
                    AND local IS NOT DISTINCT FROM %s
                    AND ocorrido_em IS NOT DISTINCT FROM %s
                )
                """,
                (
                    codigo_rastreio,
                    ocorrencia.get("tipo"),
                    ocorrencia.get("descricao"),
                    ocorrencia.get("local"),
                    ocorrencia.get("ocorrido_em"),
                    codigo_rastreio,
                    ocorrencia.get("tipo"),
                    ocorrencia.get("descricao"),
                    ocorrencia.get("local"),
                    ocorrencia.get("ocorrido_em")
                )
            )

            novas_ocorrencias += cursor.rowcount

        conexao.commit()

        print(f"Ocorrências encontradas: {len(ocorrencias)}")
        print(f"Novas ocorrências salvas: {novas_ocorrencias}")

    except Exception:
        conexao.rollback()
        raise

    finally:
        cursor.close()
        conexao.close()

if __name__ == "__main__":
    iniciar_sincronizacao_automatica()