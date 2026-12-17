import ssl
import urllib.error
import urllib.request

URL = "https://127.0.0.1:8443/login?usuario=aluno&senha=123456"

print("=== Teste A: Validacao SSL padrao (erro esperado em certificado local) ===")
try:
    with urllib.request.urlopen(URL, timeout=5) as resposta:
        print(resposta.read().decode("utf-8"))
except urllib.error.URLError as erro:
    print(f"[ERRO ESPERADO] Certificado nao confiavel: {erro.reason}")

print("\n=== Teste B: Conexao HTTPS aceitando certificado local ===")
contexto = ssl.create_default_context()
contexto.check_hostname = False
contexto.verify_mode = ssl.CERT_NONE

print(f"[CLIENTE HTTPS] Enviando GET para: {URL}")
with urllib.request.urlopen(URL, context=contexto, timeout=5) as resposta:
    print(f"[CLIENTE HTTPS] Status  : {resposta.status}")
    print(f"[CLIENTE HTTPS] Resposta: {resposta.read().decode('utf-8')}")
