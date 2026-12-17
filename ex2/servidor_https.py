import os
import ssl
from http.server import BaseHTTPRequestHandler, HTTPServer

HOST = "127.0.0.1"
PORTA = 8443
PASTA = os.path.dirname(os.path.abspath(__file__))


class MeuServidor(BaseHTTPRequestHandler):
    def do_GET(self):
        corpo = "Resposta do servidor: acesso autorizado | token=ABC-987".encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def log_message(self, format, *args):
        print(f"[SERVIDOR HTTPS] {args[0]}", flush=True)


HTTPServer.allow_reuse_address = True
servidor = HTTPServer((HOST, PORTA), MeuServidor)

contexto = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
contexto.load_cert_chain(
    certfile=os.path.join(PASTA, "cert.pem"),
    keyfile=os.path.join(PASTA, "key.pem"),
)
servidor.socket = contexto.wrap_socket(servidor.socket, server_side=True)

print(f"Servidor HTTPS (SSL/TLS) ativo em https://{HOST}:{PORTA}", flush=True)
servidor.serve_forever()
