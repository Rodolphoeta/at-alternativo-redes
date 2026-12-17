import socket
import sys

HOST = "127.0.0.1"
PORTA = int(sys.argv[1]) if len(sys.argv) > 1 else 9004

print(f"[CLIENTE TCP] Conectando em {HOST}:{PORTA}...")
try:
    with socket.create_connection((HOST, PORTA), timeout=3) as sock:
        print("[CLIENTE TCP] Conexao estabelecida (handshake concluido)!")
        sock.sendall(b"Ola servidor TCP!")
        resposta = sock.recv(1024)
        print(f"[CLIENTE TCP] Resposta: {resposta.decode('utf-8', errors='replace')}")
except (ConnectionRefusedError, socket.timeout, OSError) as erro:
    print(f"[CLIENTE TCP] [ERRO ESPERADO] Conexao falhou: {erro}")
