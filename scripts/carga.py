"""Mede a rota /saude, que consulta o Postgres.

Tres pedidos de aquecimento ficam de fora da conta.
Depois: 20 pedidos um por vez, e 20 ao mesmo tempo.

Uso, com a aplicacao ja no ar:

    python scripts/carga.py http://127.0.0.1:8088
"""

import concurrent.futures
import statistics
import sys
import time
import urllib.request


def uma(url):
    inicio = time.perf_counter()
    try:
        with urllib.request.urlopen(url, timeout=15) as resp:
            corpo = resp.read()
            codigo = resp.status
    except Exception as exc:
        return None, str(exc)
    ms = (time.perf_counter() - inicio) * 1000.0
    compacto = corpo.replace(b" ", b"")
    if codigo != 200 or b'"banco":"ok"' not in compacto:
        return None, "resposta inesperada %s" % codigo
    return ms, None


def medir(url, quantidade, paralelo):
    # paralelo=True abre todas as conexoes juntas.
    # O servidor tem um worker: os pedidos esperam a vez.
    inicio = time.perf_counter()
    if paralelo:
        with concurrent.futures.ThreadPoolExecutor(max_workers=quantidade) as pool:
            saida = list(pool.map(lambda _: uma(url), range(quantidade)))
    else:
        saida = [uma(url) for _ in range(quantidade)]
    parede = (time.perf_counter() - inicio) * 1000.0
    valores = []
    erros = []
    for ms, err in saida:
        if err:
            erros.append(err)
        else:
            valores.append(ms)
    return valores, erros, parede


def linha(nome, valores, erros, parede):
    if not valores:
        print("%s; sem medidas; erros=%d" % (nome, len(erros)))
    else:
        print(
            "%s; n=%d; media=%.1f; min=%.1f; max=%.1f; parede=%.1f; erros=%d"
            % (
                nome,
                len(valores),
                statistics.mean(valores),
                min(valores),
                max(valores),
                parede,
                len(erros),
            )
        )
    for err in erros:
        print("  erro:", err)


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8088"
    url = base.rstrip("/") + "/saude"
    print("url", url)
    for _ in range(3):
        uma(url)
    seq, err_seq, parede_seq = medir(url, 20, False)
    par, err_par, parede_par = medir(url, 20, True)
    linha("sequencial", seq, err_seq, parede_seq)
    linha("paralelo", par, err_par, parede_par)


if __name__ == "__main__":
    main()
