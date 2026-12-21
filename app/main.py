from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from datetime import datetime, date
from decimal import Decimal
from psycopg.rows import dict_row
from app.database import conectar
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from threading import Thread
from app.sincronizacao import iniciar_sincronizacao_automatica
app = FastAPI()
_thread_sincronizacao = None


@app.on_event("startup")
def iniciar_servicos():
    global _thread_sincronizacao

    if (
        _thread_sincronizacao is None
        or not _thread_sincronizacao.is_alive()
    ):
        _thread_sincronizacao = Thread(
            target=iniciar_sincronizacao_automatica,
            daemon=True,
            name="sincronizacao-rotacerta"
        )

        _thread_sincronizacao.start()
PASTA_FRONTEND = Path(__file__).resolve().parent.parent / "frontend"

app.mount(
    "/painel",
    StaticFiles(directory=PASTA_FRONTEND, html=True),
    name="painel"
)

class NovaOcorrencia(BaseModel):
    tipo: str
    descricao: str
    local: str
    ocorrido_em: datetime | None = None

class NovaEntrega(BaseModel):
    codigo_rastreio: str
    nota_fiscal: str | None = None
    pedido_cliente: str | None = None
    destinatario_nome: str | None = None
    destinatario_cidade: str | None = None
    destinatario_uf: str | None = None
    origem_cidade: str | None = None
    origem_uf: str | None = None
    peso_kg: Decimal | None = None
    volumes: int | None = None
    valor_mercadoria: Decimal | None = None
    valor_frete: Decimal | None = None
    status: str | None = None
    previsao_entrega: date | None = None
    entregue_em: datetime | None = None
    criado_em: datetime | None = None
    atualizado_em: datetime | None = None

#ROTAS PARA NÃO FICAR PERDIDO (Já estou)

@app.get("/")
def inicio():
    return {"message": "API RotaCerta funcionando!"}

@app.get("/entregas")
def listar_entregas(
    status: str | None = None,
    pagina: int = Query(1, ge=1),
    por_pagina: int = Query(20, ge=1, le=100)
):
    conexao = conectar()
    cursor = conexao.cursor(row_factory=dict_row)
    consulta_contagem = "SELECT COUNT(*) AS total FROM entregas"
    parametros_contagem = []

    if status:
        consulta_contagem += " WHERE status = %s"
        parametros_contagem.append(status)

    cursor.execute(consulta_contagem, parametros_contagem)
    total = cursor.fetchone()["total"]
    total_paginas = (total + por_pagina - 1) // por_pagina

    consulta = "SELECT * FROM entregas"
    parametros = []

    if status:
        consulta += " WHERE status = %s"
        parametros.append(status)

    consulta += " ORDER BY atualizado_em DESC LIMIT %s OFFSET %s"

    deslocamento = (pagina - 1) * por_pagina

    parametros.extend([por_pagina, deslocamento])

    cursor.execute(consulta, parametros)

    entregas = cursor.fetchall()

    cursor.close()
    conexao.close()

    return {
        "pagina": pagina,
        "por_pagina": por_pagina,
        "total": total,
        "total_paginas": total_paginas,
        "entregas": entregas
    }

@app.get("/entregas/{codigo_rastreio}")
def buscar_entrega(codigo_rastreio: str):

    conexao = conectar()

    try:
        cursor = conexao.cursor()

        cursor.execute(
            "SELECT * FROM entregas WHERE codigo_rastreio = %s",
            (codigo_rastreio,)
        )

        entrega = cursor.fetchone()
        cursor.close()

    finally:
        conexao.close()

    if entrega is None:
        raise HTTPException(
            status_code=404,
            detail="Entrega não encontrada."
        )

    return entrega

@app.get("/entregas/{codigo_rastreio}/ocorrencias")
def listar_ocorrencias(codigo_rastreio: str):
    conexao = conectar()

    try:
        cursor = conexao.cursor()

        cursor.execute(
            """SELECT * FROM ocorrencias WHERE codigo_rastreio = %s""",
            (codigo_rastreio,)
        )

        ocorrencias = cursor.fetchall()
        cursor.close()

    finally:
        conexao.close()
    if not ocorrencias:
        raise HTTPException(
            status_code=404,
            detail="Nenhuma ocorrência encontrada para esta entrega."
        )
    return ocorrencias

@app.post("/entregas/{codigo_rastreio}/ocorrencias")
def cadastrar_ocorrencia(codigo_rastreio: str, ocorrencia: NovaOcorrencia):
    conexao = conectar()
    cursor = conexao.cursor()
    try:
            # Verifica se a entrega existe

            cursor.execute(
                "SELECT codigo_rastreio FROM entregas WHERE codigo_rastreio = %s",
                (codigo_rastreio,)
            )
            entrega = cursor.fetchone()
            if entrega is None:
                raise HTTPException(
                    status_code=404,
                    detail="Entrega não encontrada."
                )
            # Cadastra a ocorrência
            cursor.execute(
                """INSERT INTO ocorrencias (codigo_rastreio, tipo, descricao, local, ocorrido_em)
                VALUES (%s, %s, %s, %s, COALESCE(%s, NOW()))
                RETURNING id, codigo_rastreio, tipo, descricao, local, ocorrido_em""",
                (codigo_rastreio, ocorrencia.tipo, ocorrencia.descricao, ocorrencia.local, ocorrencia.ocorrido_em)
            )
            nova_ocorrencia = cursor.fetchone()
            conexao.commit()
            return nova_ocorrencia
    finally:
        cursor.close()
        conexao.close()


@app.post("/entregas", status_code=201)
def cadastrar_entrega(entrega: NovaEntrega):
    conexao = conectar()
    cursor = conexao.cursor(row_factory=dict_row)

    try:
        cursor.execute(
            """INSERT INTO entregas (
                codigo_rastreio, nota_fiscal, pedido_cliente,
                destinatario_nome, destinatario_cidade, destinatario_uf,
                origem_cidade, origem_uf, peso_kg, volumes,
                valor_mercadoria, valor_frete, status, previsao_entrega,
                entregue_em, criado_em, atualizado_em
            )
            VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s, %s, %s, %s
            )
            ON CONFLICT (codigo_rastreio) DO NOTHING
            RETURNING *""",
            (
                entrega.codigo_rastreio,
                entrega.nota_fiscal,
                entrega.pedido_cliente,
                entrega.destinatario_nome,
                entrega.destinatario_cidade,
                entrega.destinatario_uf,
                entrega.origem_cidade,
                entrega.origem_uf,
                entrega.peso_kg,
                entrega.volumes,
                entrega.valor_mercadoria,
                entrega.valor_frete,
                entrega.status,
                entrega.previsao_entrega,
                entrega.entregue_em,
                entrega.criado_em,
                entrega.atualizado_em
            )
        )

        nova_entrega = cursor.fetchone()

        if nova_entrega is None:
            raise HTTPException(
                status_code=409,
                detail="Essa entrega já está cadastrada."
            )

        conexao.commit()
        return nova_entrega

    except Exception as erro:
        conexao.rollback()
        print(f"Erro ao cadastrar entrega: {erro}")
        raise

    finally:
        cursor.close()
        conexao.close()