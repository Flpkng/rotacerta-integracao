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
    chave = "entregas"

    # Marca o início deste ciclo. O próximo ciclo retomará
    # a partir deste ponto, mesmo se houver interrupção.
    inicio_ciclo = datetime.now(timezone.utc)

    conexao = conectar()
    cursor = conexao.cursor()

    try:
        cursor.execute(
            """
            SELECT ultima_sincronizacao
            FROM controle_sincronizacao
            WHERE chave = %s
            """,
            (chave,)
        )

        resultado = cursor.fetchone()

        if resultado:
            atualizado_desde = (
                resultado["ultima_sincronizacao"] - timedelta(minutes=5)
                )
        else:
            # Primeira execução: utiliza uma janela inicial de 30 minutos.
            atualizado_desde = inicio_ciclo - timedelta(minutes=30)

            cursor.execute(
                """
                INSERT INTO controle_sincronizacao
                    (chave, ultima_sincronizacao)
                VALUES (%s, %s)
                """,
                (chave, atualizado_desde)
            )
            conexao.commit()

    finally:
        cursor.close()
        conexao.close()

    pagina = 1
    total_recebido = 0
    total_erros = 0

    print("\nIniciando sincronização incremental...")
    print(f"Buscando alterações desde: {atualizado_desde}")

    while True:
        dados = cliente.listar_entregas(
            pagina=pagina,
            por_pagina=50,
            atualizado_desde=atualizado_desde.isoformat(
                timespec="seconds"
            )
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

                total_recebido += 1
                time.sleep(1.2)

            except Exception as erro:
                total_erros += 1
                print(
                    f"Erro ao sincronizar a entrega "
                    f"{codigo}: {erro}"
                )

        print(f"Página {pagina}: {len(entregas)} entregas recebidas")

        if pagina >= dados.get("total_paginas", 1):
            break

        pagina += 1
        time.sleep(2)

    if total_erros == 0:
        conexao = conectar()
        cursor = conexao.cursor()

        try:
            cursor.execute(
                """
                UPDATE controle_sincronizacao
                SET ultima_sincronizacao = %s
                WHERE chave = %s
                """,
                (inicio_ciclo, chave)
            )
            conexao.commit()

            print(
                "Controle de sincronização atualizado com sucesso."
            )

        except Exception:
            conexao.rollback()
            raise

        finally:
            cursor.close()
            conexao.close()

    else:
        print(
            "Houve erros. O controle de sincronização "
            "não foi avançado."
        )

    print("\n===== RESULTADO DA SINCRONIZAÇÃO =====")
    print(f"Entregas processadas: {total_recebido}")
    print(f"Entregas com erro: {total_erros}")


def sincronizar_conferencia():
    print("\nIniciando conferência histórica das últimas 24 horas...")

    cliente = RotaCertaClient()
    atualizado_desde = (
        datetime.now(timezone.utc) - timedelta(hours=24)
    )

    pagina = 1
    total = 0

    while True:
        dados = cliente.listar_entregas(
            pagina=pagina,
            por_pagina=50,
            atualizado_desde=atualizado_desde.isoformat(
                timespec="seconds"
            )
        )

        entregas = dados.get("itens", [])

        if not entregas:
            break

        for entrega in entregas:
            salvar_entrega(entrega)
            total += 1

        print(
            f"Conferência - página {pagina}: "
            f"{len(entregas)} entregas."
        )

        if pagina >= dados.get("total_paginas", 1):
            break

        pagina += 1
        time.sleep(2)

    print(f"Conferência concluída. Entregas verificadas: {total}")

def iniciar_sincronizacao_automatica():
    print("Sincronização automática iniciada.")

    intervalo = 5 * 60
    intervalo_conferencia = 60 * 60

    ultima_conferencia = time.monotonic()

    while True:
        inicio = time.monotonic()

        try:
            sincronizar_incremental()

            if (
                time.monotonic() - ultima_conferencia
                >= intervalo_conferencia
            ):
                sincronizar_conferencia()
                ultima_conferencia = time.monotonic()

        except Exception as erro:
            print(f"Erro na sincronização: {erro}")

        duracao = time.monotonic() - inicio
        espera = max(0, intervalo - duracao)

        print(
            f"Próxima sincronização em "
            f"{espera / 60:.1f} minutos."
        )

        time.sleep(espera)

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
                WHERE
                    entregas.atualizado_em IS NULL
                    OR EXCLUDED.atualizado_em >= entregas.atualizado_em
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