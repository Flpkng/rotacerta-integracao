
import httpx
import time

from app.config import settings


class RotaCertaClient:

    def __init__(self):
        self.base_url = settings.rotacerta_base_url
        self.token = None

    def fazer_login(self):

        url = f"{self.base_url}/api/_/auth/sessao"

        dados = {
            "login": settings.rotacerta_login,
            "senha": settings.rotacerta_senha
        }

        cabecalhos = {
         "Accept": "application/json",
        "Content-Type": "application/json",
        "X-RC-Client": "portal-web/3.4.1",
        "Origin": self.base_url,
        "Referer": f"{self.base_url}/login"
        }

        resposta = httpx.post(
            url,
            json=dados,
            headers=cabecalhos,
            timeout=30
        )

        resposta.raise_for_status()

        resultado = resposta.json()

        print("Login realizado.Acesso liberado:", resultado.get("liberado"))
        print("Token recebido:", bool(resultado.get("access_token")))
        print("Expira informada:", resultado.get("expira_em"))

        if not resultado.get("liberado"):
            raise Exception("Acesso ao RotaCerta não liberado.")

        self.token = resultado["access_token"]

        return resultado.get("expira_em")


    def buscar_entrega(self, codigo_rastreio):
        if not self.token:
            self.fazer_login()

        url = f"{self.base_url}/api/_/v2/entregas/{codigo_rastreio}"

        cabecalhos = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
            "X-RC-Client": "portal-web/3.4.1"
        }

        for tentativa in range(10):
            try:
                resposta = httpx.get(
                    url,
                    headers=cabecalhos,
                    timeout=60
                )

                if resposta.status_code == 401:
                    if tentativa == 9:
                        resposta.raise_for_status()

                    print("Token expirado. Realizando novo login...")
                    self.token = None
                    self.fazer_login()
                    cabecalhos["Authorization"] = f"Bearer {self.token}"
                    continue

                if resposta.status_code == 429:
                    if tentativa == 9:
                        resposta.raise_for_status()

                    espera = 60
                    print(
                        f"Limite de requisições atingido. "
                        f"Aguardando {espera} segundos..."
                    )
                    time.sleep(espera)
                    continue

                if resposta.status_code in [500, 502, 503, 504]:
                    if tentativa == 9:
                        resposta.raise_for_status()

                    espera = 10 * (tentativa + 1)
                    print(
                        f"Instabilidade no portal. "
                        f"Nova tentativa em {espera} segundos..."
                    )
                    time.sleep(espera)
                    continue

                resposta.raise_for_status()
                return resposta.json()

            except httpx.RequestError as erro:
                if tentativa == 9:
                    raise

                espera = 10 * (tentativa + 1)
                print(f"Falha de conexão: {erro}")
                print(f"Tentando novamente em {espera} segundos...")
                time.sleep(espera)

        raise Exception(
            f"Não foi possível consultar a entrega {codigo_rastreio}."
        )

    def listar_entregas(self, pagina=1, por_pagina=200, atualizado_desde=None):
        if not self.token:
         self.fazer_login()

        url = f"{self.base_url}/api/_/v2/entregas"

        cabecalhos = {
         "Authorization": f"Bearer {self.token}",
         "Accept": "application/json",
         "X-RC-Client": "portal-web/3.4.1"
        }

        parametros = {
         "pagina": pagina,
         "por_pagina": por_pagina,
         "ordenar": "-atualizado_em"
        }
        if atualizado_desde:
            parametros["atualizado_desde"] = atualizado_desde

        for tentativa in range(10):
            try:
                resposta = httpx.get(
                    url,
                    headers=cabecalhos,
                    params=parametros,
                    timeout=60
                )

                resposta.raise_for_status()

                print("URL consultada:", resposta.url)
                print("Status da resposta:", resposta.status_code)

                resultado = resposta.json()

                print("Total informado pelo portal:", resultado.get("total"))
                print("Páginas informadas:", resultado.get("total_paginas"))
                print("Entregas recebidas:", len(resultado.get("itens", [])))

                return resultado

            except httpx.HTTPStatusError as erro:
                if erro.response.status_code == 401:
                    if tentativa == 9:
                        raise

                    print("Token expirado. Realizando novo login...")
                    self.token = None
                    self.fazer_login()
                    cabecalhos["Authorization"] = f"Bearer {self.token}"
                    continue

                if erro.response.status_code == 429:
                    if tentativa == 9:
                        raise
                    print("Limite de requisições atingido. Aguardando 60 segundos...")
                    time.sleep(60)
                    continue

                if erro.response.status_code not in [500, 502, 503, 504]:
                    raise

                if tentativa == 9:
                    raise
                espera = 10 * (tentativa + 1)
                print(f"Instabilidade no portal."
                      f"Nova tentativa em {espera} segundos..."
                      f"(Tentativa {tentativa + 1} de 10)")
                time.sleep(espera)

            except httpx.RequestError as erro:
                if tentativa == 9:
                    print("Não foi possível conectar ao RotaCerta após 10 tentativas.")
                    raise
                espera = 10 * (tentativa + 1)

                print(f"Falha de conexão: {erro}")
                print(f"Tentando novamente em {espera} segundos...")

                time.sleep(espera)
                continue

        return resposta.json()
