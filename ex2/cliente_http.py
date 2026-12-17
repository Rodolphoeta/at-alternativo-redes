import urllib.request

URL = "http://127.0.0.1:8080/login?usuario=aluno&senha=123456"

print(f"[CLIENTE HTTP] Enviando GET para: {URL}")
with urllib.request.urlopen(URL, timeout=5) as resposta:
    print(f"[CLIENTE HTTP] Status  : {resposta.status}")
    print(f"[CLIENTE HTTP] Resposta: {resposta.read().decode('utf-8')}")
