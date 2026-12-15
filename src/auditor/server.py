import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .core import auditar, demo_relatorio
from .web import PAGINA


class Manipulador(BaseHTTPRequestHandler):
    def _json(self, status, corpo):
        dados = (json.dumps(corpo, ensure_ascii=False) + "\n").encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def do_GET(self):
        if self.path == "/":
            dados = PAGINA.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)
        elif self.path == "/api/health":
            self._json(200, {"status": "ok", "agente": "ara729", "porta": 7290})
        elif self.path == "/api/demo":
            self._json(200, demo_relatorio().resumo())
        else:
            self._json(404, {"erro": "rota não encontrada"})

    def do_POST(self):
        if self.path != "/api/auditar":
            self._json(404, {"erro": "rota não encontrada"})
            return
        try:
            tamanho = int(self.headers.get("Content-Length", 0))
            pedido = json.loads(self.rfile.read(tamanho) or b"{}")
            texto = pedido.get("texto", "")
            if not texto.strip():
                raise ValueError('campo "texto" vazio')
            self._json(200, auditar(texto, pedido.get("nome", "infra.tf")).resumo())
        except (ValueError, json.JSONDecodeError) as e:
            self._json(400, {"erro": str(e)})

    def log_message(self, *args):
        pass


def criar_servidor(porta=7290):
    return ThreadingHTTPServer(("127.0.0.1", porta), Manipulador)


def servir(porta=7290):
    print(f"ARA 729 Auditor de Infra em http://127.0.0.1:{porta} (Ctrl+C para parar)")
    criar_servidor(porta).serve_forever()
