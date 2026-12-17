import time
import requests
import logging
import json
from pathlib import Path
from datetime import date, timedelta

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


class NasaDonkiExtractor:
    """Extrator de eventos da API NASA DONKI para persistência na camada Bronze."""

    def __init__(
            self,
            api_key: str,
            chunk_size: int = 60,   # Limite prático de janela temporal adotado para a API DONKI
            max_attempt: int = 5,
            retry_delay: float = 1.0
        ) -> None:
        """Inicializa o extrator validando credenciais e parâmetros de paginação e retry."""
        logging.info("Criando instância do extrator de dados.")

        # Falha cedo se parâmetros críticos forem inválidos para evitar execuções parciais
        if not api_key or not api_key.strip():
            raise ValueError("api_key inválida ou vazia.")
        if chunk_size < 1:
            raise ValueError("chunk_size deve ser maior ou igual a 1.")
        if max_attempt < 1:
            raise ValueError("max_attempt deve ser maior ou igual a 1.")
                                
        self.api_key = api_key.strip()

        self.chunk_size = chunk_size
        self.retry_delay = retry_delay
        self.max_attempt = max_attempt

        self.data: dict = {}
        self.base_url: str  = ""
        self.endpoints: list[str] = []

        # Reutiliza conexões TCP entre chunks e endpoints durante a execução
        self.session = requests.Session()

        logging.info("Instância do extrator DONKI inicializada.")

    def _fetch_donki_range(self, endpoint: str, chunk_start: date, chunk_end: date) -> list[dict] | None:
        """Consulta um intervalo de datas do endpoint com retry para falhas transitórias."""
        url = f"{self.base_url}/{endpoint}"

        logging.debug("Requisitando %s para %s..%s.", url, chunk_start, chunk_end)
        
        params = {
            "startDate": chunk_start.strftime("%Y-%m-%d"),
            "endDate": chunk_end.strftime("%Y-%m-%d"),
            "api_key": self.api_key
        }

        for attempt in range(1, self.max_attempt + 1):
            try:
                response = self.session.get(
                    url, 
                    params=params,
                    timeout=30
                    )
                # Em algumas rotas/janelas sem ocorrências, o 404 equivale à ausência de eventos
                if response.status_code == 404:
                    logging.warning(
                        "Endpoint '%s' retornou 404 para %s..%s; tratando como sem dados no intervalo.",
                        endpoint,
                        chunk_start,
                        chunk_end
                    )
                    return None

                response.raise_for_status()

                data = response.json()
                logging.info("Consulta realizada com sucesso para '%s'.", endpoint)
                return data

            except requests.exceptions.HTTPError as e:
                status = e.response.status_code if e.response is not None else None
                retryable_codes = [429, 502, 503, 504]

                # Erros 4xx/5xx fora da lista (ex.: 401/403 de autenticação) não devem gastar retry
                if status not in retryable_codes:
                    logging.exception("Falha na requisição do endpoint '%s' ('%s..%s').", endpoint, chunk_start, chunk_end)
                    raise

                if attempt == self.max_attempt:
                    logging.error(
                        "Falha definitiva no endpoint '%s' (%s..%s) após {attempt} tentativa(s).", 
                        endpoint, 
                        chunk_start, 
                        chunk_end
                    )
                    raise

            except requests.exceptions.Timeout:
                if attempt == self.max_attempt:
                    logging.error(
                        "Falha definitiva no endpoint '%s' (%s..%s) após {attempt} tentativa(s).", 
                        endpoint, 
                        chunk_start, 
                        chunk_end
                    )
                    raise

            except requests.exceptions.JSONDecodeError:
                logging.exception("JSON inválido retornado pelo endpoint '%s'.", endpoint)
                raise

            except requests.exceptions.RequestException as e:
                logging.exception("Falha na requisição do endpoint '%s' ('%s..%s).", endpoint, chunk_start, chunk_end)
                raise

            # Backoff exponencial para reduzir contenção em rate limit (429) ou instabilidade (5xx/timeout)
            sleep_for = self.retry_delay * (2 ** (attempt - 1))
            logging.warning(
                "Tentativa %s/%s falhou para '%s' (%s..%s). Aguardando %s.2f antes de tentar novamente.",
                attempt,
                self.max_attempt,
                endpoint,
                chunk_start,
                chunk_end,
                sleep_for
            )
            time.sleep(sleep_for)

    def _collect_history(self, endpoint: str, start_date: date, end_date: date) -> list[dict] | None:
        """Fatía o período total em janelas de chunk_size dias e consolida os registros do endpoint."""
        logging.info("Iniciando coleta dos dados do %s para %s até %s.", endpoint, start_date, end_date)

        records = []

        current_date = start_date

        while current_date <= end_date:
            # Garante que o último chunk não ultrapasse end_date
            chunk_end = min(
                current_date + timedelta(days=self.chunk_size - 1), 
                end_date
            )
            chunck_data = self._fetch_donki_range(endpoint, current_date, chunk_end)

            if chunck_data is not None:
                records.extend(chunck_data)
                    
            current_date = chunk_end + timedelta(days=1)
        
        logging.info("Coleta de '%s' finalizada: %s registro(s).", endpoint, len(records))
        return records

    def _collect_data(self, start_date: date, end_date: date) -> dict[str, list[dict]]:
        """Executa a coleta histórica para todos os endpoints configurados."""
        logging.info("Iniciando coleta dos dados para os endpoints %s.", self.endpoints)

        if start_date > end_date:
            raise ValueError("start_date (%s) não pode ser posterior a end_date (%s).", start_date, end_date)
        else:
            self.data = {}
            empty_endpoints = []

            for endpoint in self.endpoints:

                dados = self._collect_history(
                    endpoint, start_date, end_date
                    )

                if dados:
                    self.data[endpoint] = dados
                else:
                    empty_endpoints.append(endpoint)

            if not empty_endpoints:
                logging.info("Todos os %s endpoint(s) retornaram registros.", len(self.endpoints))
            else:
                logging.warning("Endpoints sem registros no período: %s.", empty_endpoints)

            return self.data
    
    def _save_bronze_data(self, output_dir: Path) -> None:
        """Persiste o payload bruto em JSON na camada Bronze sem alterar a estrutura original da API."""
        logging.info("Salvando dados na camada Bronze em '%s'.", output_dir)

        for endpoint, records in self.data.items():
            file_name = endpoint.lower()
            output_path = output_dir / f"{file_name}_data.json"

            if records:
                with output_path.open("w", encoding="utf-8") as f:
                    json.dump(records, f, indent=4, ensure_ascii=False)

                logging.info("Arquivo Bronze salvo: %s (%s registro(s)).", output_path, len(records))

            else: 
                logging.warning("Endpoint '%s' sem registros; arquivo não gravado (%s).", endpoint, output_path)

    def run(
            self,
            base_url: str,
            endpoints: list[str],
            start_date: date,
            end_date: date,
            output_dir: str
        ) -> None:
        """Orquestra a extração e a gravação dos arquivos da camada Bronze."""
        logging.info("Iniciando pipeline DONKI para endpoints=%s (%s..%s).", endpoints, start_date, end_date)

        self.base_url = base_url
        self.endpoints = endpoints

        self._collect_data(
            start_date=start_date,
            end_date=end_date
        )

        target_dir = Path(output_dir)
        target_dir.mkdir(parents = True, exist_ok=True)

        self._save_bronze_data(output_dir=target_dir)

        logging.info("Pipeline DONKI concluído com sucesso.")