"""Exceções tipadas: o orquestrador (Pessoa B/C) decide a degradação a partir delas."""


class ServiceError(Exception):
    """Falha ao chamar um microsserviço."""

    def __init__(self, service: str, message: str, *, kind: str = "error", status_code: int | None = None):
        super().__init__(f"[{service}] {message}")
        self.service = service
        self.kind = kind  # timeout | connection | http_status | invalid_response | error
        self.status_code = status_code
        self.message = message

    def user_message(self) -> str:
        names = {"TP1": "classificador de skills", "TP2": "serviço de recuperação"}
        return (f"O {names.get(self.service, self.service)} está temporariamente indisponível "
                f"({self.kind}). Não é possível responder com segurança agora.")


class ServiceTimeout(ServiceError):
    def __init__(self, service: str, message: str = "tempo limite excedido"):
        super().__init__(service, message, kind="timeout")


class ServiceUnavailable(ServiceError):
    def __init__(self, service: str, message: str = "serviço inacessível", status_code: int | None = None):
        super().__init__(service, message, kind="connection" if status_code is None else "http_status",
                         status_code=status_code)


class ContractViolation(ServiceError):
    """Resposta HTTP 200 mas fora do contrato esperado."""

    def __init__(self, service: str, message: str):
        super().__init__(service, message, kind="invalid_response")
