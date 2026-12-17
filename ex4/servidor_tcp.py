import socket

HOST = "127.0.0.1"
PORTA = 9004

with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((HOST, PORTA))
    srv.listen(1)
    print(f"[SERVIDOR TCP] Escutando em {HOST}:{PORTA}...", flush=True)

    conn, addr = srv.accept()
    with conn:
        print(f"[SERVIDOR TCP] Conexao aceita de {addr[0]}:{addr[1]}", flush=True)
        dados = conn.recv(1024)
        print(f"[SERVIDOR TCP] Recebido: {dados.decode('utf-8', errors='replace')}", flush=True)
        conn.sendall(b"Recebido com sucesso pelo servidor TCP!")
