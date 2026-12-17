import ipaddress
import socket
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

PORTAS = {
    20: "FTP",
    21: "FTP",
    22: "SSH",
    23: "Telnet",
    25: "SMTP",
    56: "DNS",
    80: "HTTP",
    110: "POP",
    443: "HTTPS",
}


def obter_subrede():
    if len(sys.argv) > 1:
        texto = sys.argv[1]
    else:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                s.connect(("8.8.8.8", 80))
                texto = f"{s.getsockname()[0]}/24"
        except OSError:
            print("Erro: informe a sub-rede. Ex: python3 ex1/scanner_multithread.py 10.2.12.0/24")
            sys.exit(1)

    try:
        return ipaddress.ip_network(texto, strict=False)
    except ValueError:
        print(f"Erro: sub-rede invalida -> '{texto}'")
        sys.exit(1)


def exibir_cabecalho(modo, rede, total_hosts):
    lista_portas = ", ".join(f"{p} ({n})" for p, n in PORTAS.items())
    print(f"\n=== PORT SCANNER ({modo}) ===")
    print(f"Sub-rede alvo   : {rede} ({total_hosts} hosts)")
    print(f"Portas testadas : {lista_portas}")
    print("-" * 60)


def host_ativo(ip):
    comando = ["ping", "-c", "1", "-W", "1", ip]
    resposta = subprocess.run(
        comando,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return resposta.returncode == 0


def escanear_portas(ip):
    abertas = []
    for porta, nome in PORTAS.items():
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.3)
            if sock.connect_ex((ip, porta)) == 0:
                abertas.append(f"{porta} ({nome})")
    return abertas


def verificar_host(ip):
    if host_ativo(ip):
        return (ip, escanear_portas(ip))
    return None


def main():
    rede = obter_subrede()
    hosts = [str(ip) for ip in rede.hosts()]
    qtd_threads = 50
    exibir_cabecalho(f"MULTITHREAD - {qtd_threads} threads", rede, len(hosts))

    inicio = time.time()
    with ThreadPoolExecutor(max_workers=qtd_threads) as executor:
        resultados = executor.map(verificar_host, hosts)
        ativos = [r for r in resultados if r is not None]
    tempo_total = time.time() - inicio

    for ip, abertas in ativos:
        texto_portas = ", ".join(abertas) if abertas else "nenhuma"
        print(f"Host ativo: {ip} | Portas abertas: {texto_portas}")
    if not ativos:
        print("Nenhum host ativo encontrado.")

    print(f"Tempo total: {tempo_total:.2f} segundos")


if __name__ == "__main__":
    main()
