import json
import socket
import time
from datetime import datetime
import psutil

HOST = "127.0.0.1"
PORTA = 9003


def bytes_para_gb(valor):
    return round(valor / (1024 ** 3), 2)


def bytes_para_mb(valor):
    return round(valor / (1024 ** 2), 2)


def obter_cpus():
    freq = psutil.cpu_freq()
    return {
        "nucleos_fisicos": psutil.cpu_count(logical=False),
        "threads_logicas": psutil.cpu_count(logical=True),
        "uso_percentual": psutil.cpu_percent(interval=0.5),
        "frequencia_atual_mhz": round(freq.current, 1) if freq else "N/A",
    }


def obter_memoria():
    ram = psutil.virtual_memory()
    swap = psutil.swap_memory()
    return {
        "ram": {
            "total_gb": bytes_para_gb(ram.total),
            "usada_gb": bytes_para_gb(ram.used),
            "disponivel_gb": bytes_para_gb(ram.available),
            "percentual_uso": ram.percent,
        },
        "virtual_swap": {
            "total_gb": bytes_para_gb(swap.total),
            "usada_gb": bytes_para_gb(swap.used),
            "livre_gb": bytes_para_gb(swap.free),
            "percentual_uso": swap.percent,
        },
    }


def obter_discos():
    lista_discos = []
    for part in psutil.disk_partitions(all=False):
        if part.mountpoint.startswith("/snap"):
            continue
        try:
            uso = psutil.disk_usage(part.mountpoint)
            lista_discos.append({
                "dispositivo": part.device,
                "ponto_montagem": part.mountpoint,
                "sistema_arquivos": part.fstype,
                "total_gb": bytes_para_gb(uso.total),
                "usado_gb": bytes_para_gb(uso.used),
                "livre_gb": bytes_para_gb(uso.free),
                "percentual_uso": uso.percent,
            })
        except (PermissionError, OSError):
            continue
    return lista_discos


def obter_processos():
    contagem_status = {}
    amostra = []
    total = 0

    for proc in psutil.process_iter(["pid", "name", "status"]):
        try:
            info = proc.info
            total += 1
            st = info.get("status", "desconhecido")
            contagem_status[st] = contagem_status.get(st, 0) + 1
            if len(amostra) < 10:
                amostra.append({
                    "pid": info["pid"],
                    "nome": info["name"],
                    "status": st,
                })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    return {
        "total_processos": total,
        "resumo_por_status": contagem_status,
        "primeiros_10": amostra,
    }


def obter_top5_cpu():
    processos = list(psutil.process_iter(["pid", "name"]))
    for proc in processos:
        try:
            proc.cpu_percent(None)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    time.sleep(0.5)

    ranking = []
    for proc in processos:
        try:
            uso = proc.cpu_percent(None)
            ranking.append({
                "pid": proc.info["pid"],
                "nome": proc.info["name"],
                "cpu_percent": round(uso, 2),
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    ranking.sort(key=lambda item: item["cpu_percent"], reverse=True)
    return ranking[:5]


def obter_redes():
    stats = psutil.net_if_stats()
    addrs = psutil.net_if_addrs()
    io = psutil.net_io_counters()

    interfaces = []
    for nome, enderecos in addrs.items():
        ipv4 = [e.address for e in enderecos if e.family == socket.AF_INET]
        ipv6 = [e.address.split("%")[0] for e in enderecos if e.family == socket.AF_INET6]
        ativa = stats[nome].isup if nome in stats else False
        interfaces.append({
            "interface": nome,
            "ativa": ativa,
            "ipv4": ipv4,
            "ipv6": ipv6,
        })

    return {
        "interfaces": interfaces,
        "trafego_total": {
            "enviado_mb": bytes_para_mb(io.bytes_sent),
            "recebido_mb": bytes_para_mb(io.bytes_recv),
            "pacotes_enviados": io.packets_sent,
            "pacotes_recebidos": io.packets_recv,
        },
    }


def obter_uptime_sistema():
    boot_ts = psutil.boot_time()
    segundos_ligado = int(time.time() - boot_ts)
    horas, resto = divmod(segundos_ligado, 3600)
    minutos, segundos = divmod(resto, 60)

    bateria = psutil.sensors_battery()
    info_bateria = (
        f"{round(bateria.percent, 1)}% (na tomada: {bateria.power_plugged})"
        if bateria
        else "Nao detectada (desktop ou VM)"
    )

    usuarios = [u.name for u in psutil.users()]
    return {
        "ligado_desde": datetime.fromtimestamp(boot_ts).strftime("%d/%m/%Y %H:%M:%S"),
        "tempo_ligado": f"{horas}h {minutos}m {segundos}s",
        "usuarios_logados": usuarios,
        "bateria": info_bateria,
    }


FUNCOES_OPCOES = {
    "1": ("CPUs", obter_cpus),
    "2": ("Memoria RAM e virtual", obter_memoria),
    "3": ("Discos", obter_discos),
    "4": ("Processos", obter_processos),
    "5": ("Processos Top 5 CPU", obter_top5_cpu),
    "6": ("Redes", obter_redes),
    "7": ("Uptime, usuarios e bateria (opcional)", obter_uptime_sistema),
}


def processar_requisicao(texto_json):
    try:
        pedido = json.loads(texto_json)
        opcao = str(pedido.get("opcao", "")).strip()
    except (json.JSONDecodeError, AttributeError):
        return {"status": "erro", "mensagem": "JSON invalido recebido pelo servidor."}

    if opcao == "8":
        return {"status": "ok", "opcao": "8", "mensagem": "Encerrando sessao do cliente."}

    if opcao not in FUNCOES_OPCOES:
        return {
            "status": "erro",
            "opcao": opcao,
            "mensagem": f"Opcao invalida: '{opcao}'. Escolha um numero de 1 a 8.",
        }

    titulo, funcao = FUNCOES_OPCOES[opcao]
    return {
        "status": "ok",
        "opcao": opcao,
        "titulo": titulo,
        "dados": funcao(),
    }


def receber_tudo(conn):
    partes = []
    while True:
        pedaco = conn.recv(4096)
        if not pedaco:
            break
        partes.append(pedaco)
    return b"".join(partes).decode("utf-8", errors="replace")


def main():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((HOST, PORTA))
        srv.listen(5)
        print(f"[SERVIDOR] Escutando em {HOST}:{PORTA} (Ctrl+C para encerrar)", flush=True)

        try:
            while True:
                conn, addr = srv.accept()
                with conn:
                    conn.settimeout(5.0)
                    texto = receber_tudo(conn)
                    resposta = processar_requisicao(texto)
                    print(
                        f"[SERVIDOR] {addr[0]}:{addr[1]} | opcao={resposta.get('opcao', '?')} | status={resposta['status']}",
                        flush=True,
                    )
                    conn.sendall(json.dumps(resposta, ensure_ascii=False).encode("utf-8"))
        except KeyboardInterrupt:
            print("\n[SERVIDOR] Encerrado pelo usuario.")


if __name__ == "__main__":
    main()
