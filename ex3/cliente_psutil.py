import json
import socket

HOST = "127.0.0.1"
PORTA = 9003


def exibir_menu():
    print("\n===== MONITOR DO SISTEMA (TCP + JSON + PSUTIL) =====")
    print("1. CPUs")
    print("2. Memoria RAM e virtual")
    print("3. Discos")
    print("4. Processos")
    print("5. Processos Top 5 CPU")
    print("6. Redes")
    print("7. Uptime, usuarios e bateria (opcional)")
    print("8. Sair")


def consultar_servidor(opcao):
    mensagem = json.dumps({"opcao": opcao}).encode("utf-8")
    with socket.create_connection((HOST, PORTA), timeout=5) as sock:
        sock.settimeout(5)
        sock.sendall(mensagem)
        sock.shutdown(socket.SHUT_WR)

        partes = []
        while True:
            pedaco = sock.recv(4096)
            if not pedaco:
                break
            partes.append(pedaco)

    return json.loads(b"".join(partes).decode("utf-8"))


def main():
    while True:
        exibir_menu()
        try:
            opcao = input("Escolha uma opcao (1-8): ").strip()
        except EOFError:
            break

        try:
            resposta = consultar_servidor(opcao)
            print("\n--- RESPOSTA JSON DO SERVIDOR ---")
            print(json.dumps(resposta, indent=2, ensure_ascii=False))
        except (ConnectionRefusedError, socket.timeout, OSError) as erro:
            print(f"\n[ERRO ESPERADO] Nao foi possivel conectar ao servidor: {erro}")
            break

        if opcao == "8":
            break


if __name__ == "__main__":
    main()
