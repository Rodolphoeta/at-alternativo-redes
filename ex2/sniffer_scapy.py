import sys
from scapy.all import Raw, TCP, sniff

if len(sys.argv) < 2:
    print("Uso: sudo ./venv/bin/python ex2/sniffer_scapy.py <porta>")
    sys.exit(1)

porta = int(sys.argv[1])
print(f"Sniffer Scapy capturando na interface 'lo' (tcp port {porta}) por 4s...", flush=True)

pacotes = sniff(iface="lo", filter=f"tcp port {porta}", timeout=4)
pacotes_dados = [p for p in pacotes if p.haslayer(TCP) and p.haslayer(Raw)]

print(f"Pacotes TCP capturados : {len(pacotes)}")
print(f"Pacotes com conteudo   : {len(pacotes_dados)}\n")

encontrou_texto_claro = False
for i, pkt in enumerate(pacotes_dados, 1):
    dados = bytes(pkt[Raw].load)
    previa = "".join(chr(b) if 32 <= b < 127 else "." for b in dados[:100])
    if b"senha=" in dados or b"token=" in dados:
        encontrou_texto_claro = True
    print(f"[Pacote #{i}] {pkt[TCP].sport} -> {pkt[TCP].dport} ({len(dados)} bytes)")
    print(f"  Conteudo: {previa}")

print("\n--- RESULTADO ---")
if len(pacotes_dados) == 0:
    print("AVISO: Nenhum pacote com dados foi capturado. Execute novamente.")
elif encontrou_texto_claro:
    print("ALERTA: senha/token VISIVEIS em texto puro! (SEM criptografia)")
else:
    print("PROTEGIDO: nenhum dado legivel nos pacotes! (CRIPTOGRAFADO com SSL/TLS)")
