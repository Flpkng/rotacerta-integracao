# Integração RotaCerta

Aplicação desenvolvida em Python para integração com o portal RotaCerta, automatizando a importação, o armazenamento e a atualização de informações relacionadas às entregas e seus históricos de ocorrências.

Os dados são armazenados localmente em um banco PostgreSQL e disponibilizados por meio de uma API REST desenvolvida com FastAPI.

## Objetivos

- Automatizar a importação de entregas do portal RotaCerta.
- Armazenar os dados em um banco de dados PostgreSQL.
- Recuperar e armazenar o histórico de ocorrências de cada entrega.
- Realizar sincronização incremental para manter os registros atualizados.
- Reduzir registros duplicados durante as importações.
- Disponibilizar consultas por meio de uma API REST.
- Permitir o cadastro manual de entregas e ocorrências.

## Tecnologias utilizadas

- **Python:** linguagem principal do projeto.
- **FastAPI:** desenvolvimento da API REST.
- **PostgreSQL:** banco de dados relacional.
- **Docker e Docker Compose:** gerenciamento do ambiente do banco de dados.
- **HTTPX:** comunicação HTTP com o portal RotaCerta.
- **Pydantic:** validação e configuração dos dados.
- **Git e GitHub:** versionamento e hospedagem do código.

## Estrutura do projeto

```text
RotaCerta/
│
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── database.py
│   ├── config.py
│   ├── rotacerta.py
│   ├── sincronizacao.py
│   ├── carga_historica.py
│   └── conferir_cobertura.py
│
├── .env.example
├── .gitignore
├── docker-compose.yml
├── requirements.txt
├── teste_conexao.py
└── README.md
```

## Funcionamento da aplicação

A integração é dividida em etapas:

1. **Autenticação:** a aplicação realiza a autenticação no portal RotaCerta para obter acesso aos dados.
2. **Consulta de entregas:** são realizadas requisições para recuperar as informações das entregas.
3. **Carga histórica:** são consultados os detalhes individuais das entregas para recuperar seus históricos de ocorrências.
4. **Armazenamento:** os dados são registrados no PostgreSQL, utilizando o código de rastreio como identificador da entrega.
5. **Sincronização incremental:** a aplicação consulta periodicamente as alterações realizadas no portal e atualiza os registros locais.
6. **Disponibilização por API:** os dados podem ser consultados por meio dos endpoints disponibilizados pelo FastAPI.

A sincronização automática está configurada para executar em intervalos de 5 minutos.

## Banco de dados

O projeto utiliza PostgreSQL e possui as seguintes tabelas principais:

- **entregas:** armazena informações cadastrais, destinatário, origem, valores, status e datas relacionadas às entregas.
- **ocorrencias:** armazena os eventos e históricos associados a cada código de rastreio.
- **controle_carga_historica:** registra o acompanhamento da importação histórica.
- **controle_sincronizacao:** armazena informações de controle da sincronização.

O código de rastreio é utilizado para relacionar as entregas aos seus respectivos históricos de ocorrências.

O PostgreSQL utiliza um volume persistente gerenciado pelo Docker, permitindo preservar os dados mesmo após a recriação do container.

## Endpoints da API

A documentação interativa da API é disponibilizada pelo Swagger.

| Método | Endpoint | Descrição |
|---|---|---|
| GET | `/` | Verifica o início da API |
| GET | `/entregas` | Lista entregas com filtros e paginação |
| POST | `/entregas` | Cadastra uma entrega manualmente |
| GET | `/entregas/{codigo_rastreio}` | Consulta uma entrega específica |
| GET | `/entregas/{codigo_rastreio}/ocorrencias` | Lista as ocorrências de uma entrega |
| POST | `/entregas/{codigo_rastreio}/ocorrencias` | Cadastra uma ocorrência manualmente |

## Configuração e execução

### 1. Pré-requisitos

Antes de iniciar, é necessário possuir:

- Python instalado.
- Docker Desktop instalado e em execução.
- Git instalado.

### 2. Clonar o repositório

```bash
git clone https://github.com/Flpkng/rotacerta-integracao.git
cd rotacerta-integracao
```

### 3. Criar o ambiente virtual

```bash
python -m venv venv
```

Ativar no Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Instalar as dependências

```bash
pip install -r requirements.txt
```

### 5. Configurar as variáveis de ambiente

Crie um arquivo `.env` na raiz do projeto, utilizando o `.env.example` como modelo.

Preencha as credenciais de acesso ao portal RotaCerta e as configurações do PostgreSQL.

**Importante:** o arquivo `.env` contém informações confidenciais e não deve ser enviado ao GitHub.

### 6. Iniciar o banco de dados

Com o Docker Desktop em execução, utilize:

```bash
docker compose up -d
```

### 7. Iniciar a API

Em um terminal, execute:

```bash
uvicorn app.main:app --reload
```

A API estará disponível em:

```text
http://127.0.0.1:8000
```

### 8. Acessar a documentação Swagger

Abra o navegador e acesse:

```text
http://127.0.0.1:8000/docs
```

Por meio do Swagger, é possível executar e testar os endpoints da aplicação.

### 9. Iniciar a sincronização automática

Em outro terminal, com o ambiente virtual ativado, execute:

```bash
python -m app.sincronizacao
```

A aplicação realizará a sincronização incremental automaticamente, repetindo o processo a cada 5 minutos.

## Segurança

- Credenciais armazenadas em variáveis de ambiente.
- Arquivo `.env` excluído do versionamento.
- PostgreSQL configurado para aceitar conexões pela interface local.
- Dados armazenados em volume persistente do Docker.
- Arquivo `.env.example` disponibilizado sem credenciais reais.

## Testes realizados

Durante o desenvolvimento, foram realizados testes para verificar:

- Autenticação e comunicação com o portal RotaCerta.
- Importação histórica das entregas.
- Sincronização incremental automática.
- Armazenamento e atualização dos registros no PostgreSQL.
- Consulta individual de entregas.
- Consulta do histórico de ocorrências.
- Cadastro manual de entregas.
- Cadastro manual de ocorrências.
- Verificação de registros duplicados.
- Verificação de integridade entre entregas e ocorrências.

## Status do projeto

**Versão funcional implementada.**

A aplicação possui integração com o portal RotaCerta, armazenamento em PostgreSQL, carga histórica, sincronização incremental automática e API REST para consulta e cadastro de entregas e ocorrências.

O projeto foi desenvolvido com foco na automação do acompanhamento de entregas, organização dos dados e disponibilização das informações por meio de uma interface de API.