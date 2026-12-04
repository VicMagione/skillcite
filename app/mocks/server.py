"""(Opcional) Sobe os mocks como servidores HTTP reais nas portas 8001/8002, para testar
o integrador de ponta a ponta com `curl`:  python -m app.mocks.server
Usa apenas a biblioteca padrão."""
from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from app.mocks.fixtures import TP1_DEFAULT, TP1_RULES, TP2_DEFAULT, TP2_RULES, normalize


def _match(text, rules, default):
    t = normalize(text)
    for kws, resp in rules:
        if any(normalize(k) in t for k in kws):
            return resp
    return default


def _make_handler(route: str, build):
    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path != route:
                return self._send(404, {"detail": "not found"})
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
                self._send(200, build(body))
            except Exception as exc:  # noqa: BLE001
                self._send(422, {"detail": str(exc)})

        def _send(self, code, payload):
            data = json.dumps(payload).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):
            pass
    return H


def main():
    tp1 = HTTPServer(("127.0.0.1", 8001), _make_handler("/predict", lambda b: _match(b["text"], TP1_RULES, TP1_DEFAULT)))
    tp2 = HTTPServer(("127.0.0.1", 8002), _make_handler(
        "/skills/recommend", lambda b: {"results": _match(b["query"], TP2_RULES, TP2_DEFAULT)[: int(b.get("k", 5))]}))
    threading.Thread(target=tp1.serve_forever, daemon=True).start()
    print("Mock TP1 em http://127.0.0.1:8001/predict | Mock TP2 em http://127.0.0.1:8002/skills/recommend (Ctrl+C para sair)")
    try:
        tp2.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
