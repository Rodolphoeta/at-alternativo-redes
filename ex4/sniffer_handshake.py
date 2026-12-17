import sys
from scapy.all import IP, Raw, TCP, sniff

PORTA = int(sys.argv[1]) if len(sys.argv) > 1 else 9004
INTERFACE = sys.argv[2] if len(sys.argv) > 2 else "lo"


def obter_mtu(interface):
    try:
        with open(f"/sys/class/net/{interface}/mtu", "r", encoding="utf-8") as f:
            return int(f.read().strip())
    except OSError:
        return None


def obter_mss(tcp):
    for nome, valor in tcp.options:
        if nome == "MSS":
            return valor
    return None


def formatar_opcoes(tcp):
    itens = []
    for nome, valor in tcp.options:
        if valor is None or valor == b"":
            itens.append(str(nome))
        else:
            itens.append(f"{nome}={valor}")
    return ", ".join(itens) if itens else "nenhuma"


print(f"[SNIFFER] Capturando na interface '{INTERFACE}' (tcp port {PORTA}) por 4s...", flush=True)
pacotes = sniff(iface=INTERFACE, filter=f"tcp port {PORTA}", timeout=4)

vistos = set()
seq_cliente = None
seq_servidor = None
porta_cliente = None
mss_cliente = None
mss_servidor = None
handshake_ok = False
recusada = False

print("\n=== ESTABELECIMENTO DA CONEXAO (THREE-WAY HANDSHAKE) ===")

for pkt in pacotes:
    if not (pkt.haslayer(IP) and pkt.haslayer(TCP)):
        continue

    ip = pkt[IP]
    tcp = pkt[TCP]
    flags = str(tcp.flags)

    # Remove copias duplicadas que a interface loopback (lo) gera no Linux
    chave = (ip.src, ip.dst, tcp.sport, tcp.dport, tcp.seq, tcp.ack, flags)
    if chave in vistos:
        continue
    vistos.add(chave)

    if flags == "S" and seq_cliente is None:
        seq_cliente = tcp.seq
        porta_cliente = tcp.sport
        mss_cliente = obter_mss(tcp)
        print(f"\n[PASSO 1 - SYN] Cliente -> Servidor ({ip.src}:{tcp.sport} -> {ip.dst}:{tcp.dport})")
        print(f"  Flags: {flags} | SEQ={tcp.seq} (rel: 0) | ACK={tcp.ack} (rel: 0) | Window={tcp.window}")
        print(f"  Opcoes TCP: {formatar_opcoes(tcp)}")
        print(f"  MSS anunciado pelo cliente: {mss_cliente} bytes")

    elif flags == "SA" and seq_cliente is not None and tcp.dport == porta_cliente and seq_servidor is None:
        seq_servidor = tcp.seq
        mss_servidor = obter_mss(tcp)
        print(f"\n[PASSO 2 - SYN-ACK] Servidor -> Cliente ({ip.src}:{tcp.sport} -> {ip.dst}:{tcp.dport})")
        print(f"  Flags: {flags} | SEQ={tcp.seq} (rel: 0) | ACK={tcp.ack} (rel: {tcp.ack - seq_cliente}) | Window={tcp.window}")
        print(f"  Opcoes TCP: {formatar_opcoes(tcp)}")
        print(f"  MSS anunciado pelo servidor: {mss_servidor} bytes")

    elif (
        flags == "A"
        and seq_cliente is not None
        and seq_servidor is not None
        and not handshake_ok
        and tcp.sport == porta_cliente
        and tcp.seq == seq_cliente + 1
        and tcp.ack == seq_servidor + 1
    ):
        handshake_ok = True
        print(f"\n[PASSO 3 - ACK] Cliente -> Servidor ({ip.src}:{tcp.sport} -> {ip.dst}:{tcp.dport})")
        print(
            f"  Flags: {flags} | SEQ={tcp.seq} (rel: {tcp.seq - seq_cliente}) | "
            f"ACK={tcp.ack} (rel: {tcp.ack - seq_servidor}) | Window={tcp.window}"
        )
        print("  -> Three-way handshake CONCLUIDO! Canal pronto para troca de dados.")

    elif "R" in flags and seq_cliente is not None and tcp.dport == porta_cliente and not handshake_ok:
        recusada = True
        print(f"\n[CONEXAO RECUSADA - {flags}] Servidor -> Cliente ({ip.src}:{tcp.sport} -> {ip.dst}:{tcp.dport})")
        print(f"  Flags: {flags} | SEQ={tcp.seq} | ACK={tcp.ack} (rel: {tcp.ack - seq_cliente})")
        print("  -> Nao ha servidor ouvindo na porta. Handshake interrompido.")

    elif handshake_ok and pkt.haslayer(Raw):
        texto = bytes(pkt[Raw].load).decode("utf-8", errors="replace")
        direcao = "Cliente -> Servidor" if tcp.sport == porta_cliente else "Servidor -> Cliente"
        print(f"\n[DADOS] {direcao} ({len(pkt[Raw].load)} bytes): '{texto}'")

print("\n=== RESUMO DA NEGOCIACAO DO MSS ===")
mtu = obter_mtu(INTERFACE)
if mtu is not None:
    print(f"MTU da interface '{INTERFACE}'   : {mtu} bytes")
if mss_cliente is not None:
    print(f"MSS anunciado pelo cliente : {mss_cliente} bytes (no SYN)")
if mss_servidor is not None:
    print(f"MSS anunciado pelo servidor: {mss_servidor} bytes (no SYN-ACK)")

if mss_cliente is not None and mss_servidor is not None:
    mss_efetivo = min(mss_cliente, mss_servidor)
    print(f"MSS efetivo negociado      : {mss_efetivo} bytes (menor valor entre os dois)")
    print("Regra IPv4                 : MSS = MTU - 20 bytes (IP) - 20 bytes (TCP)")
    print("Comparacao Ethernet padrao : MTU 1500 - 40 = 1460 bytes")
elif recusada:
    print("Sem negociacao de MSS: porta fechada (resposta RST-ACK).")
else:
    print("Nao foi possivel capturar o par SYN + SYN-ACK. Execute novamente.")
