from http.server import BaseHTTPRequestHandler, HTTPServer

HOST = "127.0.0.1"
PORTA = 8080


class MeuServidor(BaseHTTPRequestHandler):
    def do_GET(self):
        corpo = "Resposta do servidor: acesso autorizado | token=ABC-987".encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, format, *args):
        print(f"[SERVIDOR HTTP] {args[0]}", flush=True)


HTTPServer.allow_reuse_address = True
servidor = HTTPServer((HOST, PORTA), MeuServidor)
print(f"Servidor HTTP ativo em http://{HOST}:{PORTA}", flush=True)
servidor.serve_forever()
