# Integração RotaCerta

Aplicação desenvolvida em Python para integração com o portal RotaCerta, armazenamento local de entregas em PostgreSQL e disponibilização dos dados por meio de uma API REST e de um painel web.

O projeto foi desenvolvido como uma solução de integração, consulta, armazenamento e acompanhamento de entregas logísticas.

## 1. Objetivo do projeto

Construir uma aplicação capaz de:

- Conectar-se ao portal RotaCerta.
- Autenticar-se utilizando as credenciais de acesso.
- Consultar entregas de forma paginada.
- Armazenar os dados em um banco PostgreSQL.
- Manter os registros atualizados.
- Armazenar o histórico de ocorrências.
- Disponibilizar os dados por uma API REST.
- Apresentar as informações em uma interface web.
- Realizar sincronizações automáticas e periódicas.

O portal utilizado não disponibiliza uma API pública documentada. A integração foi desenvolvida a partir da análise das requisições realizadas pelo próprio portal.

## 2. Tecnologias utilizadas

| Tecnologia | Finalidade |
|---|---|
| Python | Linguagem principal |
| FastAPI | Desenvolvimento da API REST |
| PostgreSQL 17 | Banco de dados |
| Docker Desktop | Ambiente do banco de dados |
| HTTPX | Comunicação HTTP com o portal |
| Pydantic Settings | Gerenciamento das configurações |
| Psycopg | Conexão com PostgreSQL |
| HTML e CSS | Estrutura e aparência do painel |
| JavaScript | Funcionalidades e comunicação com a API |
| Chart.js | Gráficos do painel |
| Git e GitHub | Versionamento do projeto |

## 3. Estrutura do projeto

```text
## 3. Estrutura do projeto

```text
RotaCerta teste/
│
├── app/
│   ├── __pycache__/
│   ├── __init__.py
│   ├── carga_historica.py
│   ├── conferir_cobertura.py
│   ├── config.py
│   ├── database.py
│   ├── main.py
│   ├── rotacerta.py
│   ├── sincronizacao.py
│
├── frontend/
│   ├── index.html
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── app.js
│
├── venv/
│
├── .env
├── .env.example
├── .gitignore
├── docker-compose.yml
├── README.md
├── requirements.txt
├── rotacerta_backup.dump
└── teste_conexao.py
```

### Descrição dos principais arquivos

| Arquivo ou pasta | Responsabilidade |
|---|---|
| `app/` | Código principal da aplicação |
| `carga_historica.py` | Importação histórica das entregas |
| `conferir_cobertura.py` | Conferência da cobertura dos dados |
| `config.py` | Configurações e variáveis de ambiente |
| `database.py` | Conexão com PostgreSQL |
| `main.py` | API FastAPI e disponibilização do painel |
| `rotacerta.py` | Comunicação com o portal RotaCerta |
| `sincronizacao.py` | Sincronização incremental e automática |
| `teste_entregas.py` | Testes relacionados às entregas |
| `frontend/` | Interface web do sistema |
| `venv/` | Ambiente virtual Python |
| `.env` | Credenciais e configurações privadas |
| `.env.example` | Modelo das variáveis de ambiente |
| `docker-compose.yml` | Configuração do PostgreSQL no Docker |
| `requirements.txt` | Dependências Python |
| `rotacerta_backup.dump` | Arquivo de backup do banco de dados |
| `teste_conexao.py` | Teste de conexão com o PostgreSQL |

## 4. Configuração do ambiente

### Pré-requisitos

- Python instalado.
- Docker Desktop instalado e em execução.
- Git instalado.
- Visual Studio Code (recomendado).

### 4.1. Configuração das variáveis de ambiente

O projeto utiliza um arquivo `.env` para armazenar credenciais e configurações.

Crie o arquivo `.env` na raiz do projeto, utilizando o `.env.example` como referência.

Exemplo:

```env
ROTACERTA_LOGIN=seu_login
ROTACERTA_SENHA=sua_senha
ROTACERTA_BASE_URL=https://rotacerta.solucoesterceirizadas.com.br

POSTGRES_DB=rotacerta
POSTGRES_USER=seu_usuario
POSTGRES_PASSWORD=sua_senha
```

As credenciais reais não devem ser adicionadas ao repositório GitHub.

### 4.2. Criar o ambiente virtual

No terminal, dentro da pasta do projeto:

```powershell
python -m venv venv
```

Ativar o ambiente virtual no PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 4.3. Instalar as dependências

```powershell
pip install -r requirements.txt
```

## 5. Banco de dados PostgreSQL

O PostgreSQL é executado em um container Docker.

Para iniciar o banco:

```powershell
docker compose up -d
```

Para verificar os containers:

```powershell
docker ps
```

O container utilizado no projeto é:

```text
rotacerta_db
```

A configuração utiliza um volume persistente chamado `postgres_data`, permitindo que os dados permaneçam armazenados mesmo após o encerramento do container.

Para consultar os logs:

```powershell
docker logs rotacerta_db
```

## 6. Estrutura do banco de dados

O PostgreSQL armazena as informações em tabelas específicas.

### Tabela: entregas

Armazena os dados principais das entregas.

Principais campos:

- `codigo_rastreio`
- `nota_fiscal`
- `pedido_cliente`
- `destinatario_nome`
- `destinatario_cidade`
- `destinatario_uf`
- `origem_cidade`
- `origem_uf`
- `peso_kg`
- `volumes`
- `valor_mercadoria`
- `valor_frete`
- `status`
- `previsao_entrega`
- `entregue_em`
- `criado_em`
- `atualizado_em`

O código de rastreio é utilizado como identificador único da entrega.

### Tabela: ocorrencias

Armazena o histórico de movimentações de cada entrega.

Principais campos:

- `codigo_rastreio`
- `tipo`
- `descricao`
- `local`
- `ocorrido_em`

O sistema verifica se uma ocorrência já existe antes de inseri-la novamente, evitando duplicações.

### Tabela: controle_sincronizacao

Armazena o horário de referência utilizado pelo processo incremental.

Essa tabela permite que o sistema mantenha um controle persistente entre as execuções.

## 7. Integração com o portal RotaCerta

A comunicação com o portal é realizada pelo módulo `app/rotacerta.py`.

### Autenticação

O sistema utiliza o endpoint de autenticação:

```text
POST /api/_/auth/sessao
```

Após a autenticação, o portal retorna um token de acesso, utilizado nas consultas seguintes por meio do cabeçalho:

```text
Authorization: Bearer TOKEN
```

A integração também utiliza o cabeçalho `X-RC-Client` identificado durante a análise das requisições do portal.

### Consulta de entregas

Endpoint utilizado:

```text
GET /api/_/v2/entregas
```

A consulta permite utilizar parâmetros de paginação e data de atualização:

- `pagina`
- `por_pagina`
- `ordenar`
- `atualizado_desde`

### Consulta individual

```text
GET /api/_/v2/entregas/{codigo_rastreio}
```

Essa consulta permite recuperar os detalhes de uma entrega, incluindo seu histórico de ocorrências.

### Tratamento de falhas

O cliente HTTP possui mecanismos de repetição para algumas situações:

- HTTP 401: tentativa de autenticação novamente.
- HTTP 429: espera antes de uma nova tentativa.
- HTTP 500, 502, 503 e 504: tentativas com intervalos crescentes.
- Erros de conexão: novas tentativas antes de interromper a operação.

## 8. API REST

A API foi desenvolvida utilizando FastAPI.

Para iniciar:

```powershell
uvicorn app.main:app --reload
```

Endereço local:

```text
http://127.0.0.1:8000
```

### Documentação interativa

A documentação Swagger pode ser acessada em:

```text
http://127.0.0.1:8000/docs
```

### Endpoints implementados

| Método | Endpoint | Descrição |
|---|---|---|
| GET | `/` | Verifica se a API está funcionando |
| GET | `/entregas` | Lista entregas com filtros e paginação |
| GET | `/entregas/{codigo_rastreio}` | Consulta uma entrega específica |
| GET | `/entregas/{codigo_rastreio}/ocorrencias` | Consulta o histórico de ocorrências |
| POST | `/entregas` | Cadastra uma entrega |
| POST | `/entregas/{codigo_rastreio}/ocorrencias` | Cadastra uma ocorrência |

### Paginação e filtros

A listagem de entregas permite consultar:

- Status.
- Número da página.
- Quantidade de registros por página.

Exemplo:

```text
GET /entregas?pagina=1&por_pagina=20
```

Exemplo filtrando pelo status:

```text
GET /entregas?status=entregue&pagina=1&por_pagina=20
```

## 9. Painel web

Foi desenvolvido um painel próprio para visualizar e acompanhar as entregas armazenadas no PostgreSQL.

A interface utiliza HTML, CSS e JavaScript, com apresentação em tema escuro e organização por páginas.

Acesso:

```text
http://127.0.0.1:8000/painel/
```

### Funcionalidades desenvolvidas

**Visão geral**

- Indicador de total de entregas cadastradas.
- Indicadores de situação das entregas.
- Distribuição das entregas por status.
- Gráficos utilizando Chart.js.
- Visualização de entregas recentes.

**Entregas**

- Listagem dos registros.
- Pesquisa por código ou destinatário.
- Filtro por status.
- Paginação.
- Navegação entre páginas.
- Campo para acessar diretamente uma página.
- Visualização dos detalhes de uma entrega.

**Rastreamento**

- Consulta de uma entrega pelo código de rastreio.
- Exibição das informações retornadas pela API.

**Ocorrências**

- Consulta do histórico de movimentações.
- Exibição das informações de cada ocorrência.

**Sincronização e configurações**

- Páginas dedicadas à organização e acompanhamento das funcionalidades do sistema.

### Atualização da interface

O JavaScript possui atualização periódica dos dados apresentados no painel.

Essa atualização consulta a API local e o banco de dados. Ela não substitui a sincronização com o portal RotaCerta.

## 10. Sincronização de entregas

A sincronização é implementada em:

```text
app/sincronizacao.py
```

O projeto possui mecanismos de carga histórica e sincronização incremental.

### Carga histórica

O módulo `carga_historica.py` foi desenvolvido para realizar a importação paginada das entregas existentes no portal.

### Sincronização incremental

A função `sincronizar_incremental()` utiliza a data de referência armazenada em `controle_sincronizacao` para consultar alterações no portal.

O processo:

1. Recupera a última referência de sincronização.
2. Consulta as entregas atualizadas desde essa referência.
3. Percorre as páginas retornadas pelo portal.
4. Insere novas entregas.
5. Atualiza registros existentes.
6. Consulta os históricos de ocorrências.
7. Evita duplicações.
8. Atualiza o controle de sincronização quando não são identificados erros no processamento.

### Atualização de registros existentes

A gravação utiliza:

```sql
ON CONFLICT (codigo_rastreio)
DO UPDATE SET
```

Dessa maneira, uma entrega existente pode receber novas informações e alterações de status sem gerar outro registro com o mesmo código.

A atualização considera a data `atualizado_em` para evitar substituir informações mais recentes por versões antigas.

### Sincronização automática

A aplicação inicia a sincronização em segundo plano junto com a inicialização do FastAPI, utilizando uma thread.

O intervalo incremental configurado é de aproximadamente cinco minutos.

Também foi adicionada uma rotina de conferência histórica periódica, programada para consultar as entregas modificadas nas últimas 24 horas a cada 60 minutos.

Essa conferência atualiza os dados principais das entregas sem consultar individualmente todos os históricos de ocorrências.

**Observação:** a rotina de conferência periódica foi implementada, mas sua capacidade de recuperar automaticamente todas as entregas novas ainda precisa de validação. A integração apresentou situações em que uma entrega encontrada pelo endpoint individual não apareceu na listagem incremental.

## 11. Tratamento de duplicações e integridade

A aplicação utiliza o código de rastreio como identificador único.

O banco possui proteção contra duplicação de entregas por meio de `ON CONFLICT`.

Para as ocorrências, o sistema verifica a existência de registros equivalentes antes de realizar novas inserções.

Esses mecanismos permitem executar consultas repetidas sem duplicar automaticamente os dados já armazenados.

## 12. Execução completa do projeto

Para executar a aplicação em um ambiente local:

**1. Inicie o Docker Desktop.**

**2. Inicie o PostgreSQL:**

```powershell
docker compose up -d
```

**3. Ative o ambiente virtual:**

```powershell
.\venv\Scripts\Activate.ps1
```

**4. Inicie a API:**

```powershell
uvicorn app.main:app --reload
```

**5. Acesse o painel:**

```text
http://127.0.0.1:8000/painel/
```

**6. Acesse a documentação:**

```text
http://127.0.0.1:8000/docs
```

A sincronização automática é iniciada junto com a API, conforme a configuração implementada em `app/main.py`.

## 13. Verificações e testes realizados

Durante o desenvolvimento, foram realizados testes de:

- Conexão com PostgreSQL.
- Autenticação no portal RotaCerta.
- Consulta paginada de entregas.
- Consulta individual por código de rastreio.
- Cadastro de entregas pelo Swagger.
- Cadastro e recuperação de ocorrências.
- Atualização de registros existentes.
- Paginação da API.
- Visualização das informações no painel.
- Recuperação de entregas por uma janela histórica de 24 horas.

Durante uma recuperação manual, a base local passou de 5.760 para 5.834 entregas, com correção de status de registros existentes.

Também foi identificado que a consulta individual pode retornar dados mais recentes que aqueles presentes na listagem incremental.

## 14. Pontos pendentes e limitações conhecidas

O projeto possui funcionalidades implementadas e testadas, mas alguns pontos ainda precisam de aprimoramento.

### Sincronização de novas entregas

Foi observado que uma entrega recém-cadastrada no portal pode ser encontrada pelo endpoint individual, mas não aparecer imediatamente no banco local.

É necessário continuar investigando o comportamento do filtro `atualizado_desde` e da listagem paginada.

### Conferência histórica

A rotina periódica de conferência das últimas 24 horas foi adicionada, mas ainda precisa de testes para comprovar que recupera automaticamente todas as entregas e alterações de status esperadas.

### Limite de requisições

O portal pode retornar HTTP 429 quando o limite de requisições é atingido.

A frequência de sincronização e as consultas individuais de histórico precisam ser controladas para evitar sobrecarga e bloqueios temporários.

### Execução contínua

A sincronização automática funciona enquanto o processo FastAPI permanece em execução.

Se o computador for desligado ou a aplicação for encerrada, a sincronização é interrompida. O banco PostgreSQL mantém os dados persistidos no volume Docker.

Para execução contínua independente do terminal, será necessário configurar posteriormente um serviço ou ambiente de hospedagem apropriado.

## 15. Segurança

- Credenciais do portal armazenadas em `.env`.
- Credenciais do banco armazenadas em variáveis de ambiente.
- `.env` excluído do versionamento.
- `.env.example` disponibilizado com valores de exemplo.
- Não compartilhar tokens de autenticação ou senhas.
- O acesso ao PostgreSQL é configurado para uso local.

## 16. Repositório

GitHub:

https://github.com/Flpkng/rotacerta-integracao

---

## Considerações finais

O projeto evoluiu de uma integração inicial com o portal RotaCerta para uma aplicação com banco de dados persistente, API REST, painel web e mecanismos de sincronização automática.

Foram desenvolvidos processos de autenticação, consulta paginada, armazenamento, atualização de registros, controle de duplicações e recuperação de dados históricos.

O próximo objetivo técnico é aprimorar a confiabilidade da sincronização incremental, garantindo que novas entregas e mudanças de status sejam refletidas no banco local de forma consistente.