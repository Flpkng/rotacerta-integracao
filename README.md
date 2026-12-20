# Integração RotaCerta

## Sobre o projeto

Este projeto consiste no desenvolvimento de uma aplicação para integração com o portal RotaCerta, com o objetivo de automatizar a consulta, o armazenamento e a atualização de informações relacionadas às entregas de uma empresa.

A aplicação realiza a comunicação com o portal, importa os dados das entregas e seus respectivos históricos de ocorrências, armazenando essas informações em um banco de dados PostgreSQL para permitir consultas por meio de uma API.

## Objetivos

- Automatizar a importação de entregas do portal RotaCerta.
- Armazenar as informações em um banco de dados local.
- Recuperar e armazenar o histórico de ocorrências de cada entrega.
- Atualizar os registros por meio de sincronização incremental.
- Evitar registros duplicados durante as importações.
- Disponibilizar os dados por meio de uma API.

## Tecnologias utilizadas

- **Python:** linguagem principal do projeto.
- **FastAPI:** desenvolvimento da API.
- **PostgreSQL:** armazenamento dos dados.
- **Docker:** gerenciamento do ambiente do banco de dados.
- **HTTPX:** comunicação HTTP com o portal RotaCerta.
- **Git e GitHub:** versionamento e publicação do código.

## Estrutura do projeto

```text
RotaCerta/
│
├── app/
│   ├── main.py
│   ├── database.py
│   ├── config.py
│   ├── rotacerta.py
│   ├── sincronizacao.py
│   ├── carga_historica.py
│   └── conferir_cobertura.py
│
├── .env
├── .env.example
├── .gitignore
├── docker-compose.yml
├── requirements.txt
├── start.py
├── teste_conexao.py
└── README.md
```

## Funcionamento da aplicação

A integração é dividida em algumas etapas:

1. **Comunicação com o portal:** a aplicação realiza a autenticação e consulta os dados disponibilizados pelo RotaCerta.
2. **Importação das entregas:** os registros são consultados e armazenados no PostgreSQL.
3. **Carga histórica:** a aplicação consulta os detalhes individuais das entregas para recuperar seus históricos de ocorrências.
4. **Sincronização incremental:** são consultadas periodicamente as entregas que sofreram atualizações, permitindo manter os dados locais atualizados.
5. **Disponibilização dos dados:** a API permite consultar as entregas, aplicar filtros, navegar entre páginas e visualizar os históricos de ocorrências.

## Banco de dados

O projeto utiliza PostgreSQL e possui duas tabelas principais:

- **entregas:** armazena os dados cadastrais e as informações de acompanhamento das entregas.
- **ocorrencias:** armazena o histórico de eventos relacionados a cada código de rastreio.

O código de rastreio identifica cada entrega e é utilizado para relacionar os registros de ocorrências.

## Configuração e execução

As credenciais e configurações de acesso devem ser armazenadas em variáveis de ambiente, utilizando o arquivo `.env`.

O arquivo `.env.example` disponibiliza um modelo das variáveis necessárias, sem expor informações confidenciais.

O banco de dados é executado por meio do Docker Compose.

## Status do desenvolvimento

Projeto em desenvolvimento, com implementação da integração com o portal, armazenamento dos dados, importação de históricos e disponibilização de consultas por API.

As funcionalidades e os resultados finais serão atualizados conforme a conclusão dos testes.
