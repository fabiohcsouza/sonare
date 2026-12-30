# Monitorar uma rota

No fim você tem o Sonare ligando para um número a cada 15 minutos e avisando o seu sistema quando o teste falha. Você precisa do [laboratório](lab.md), da conta `1001`, de `600` em **Destinos autorizados** e do Python 3 para o receptor de exemplo.

Importe o [monitor-route.json](../assets/tutorials/scripts/monitor-route.json) em **Scripts** > **Importar**. Ele liga para `600`, espera 5 s, confere a **Qualidade** e desliga.

## Ligar o intervalo

1. Abra o script. O passo **Gatilho** tem **Modo** Intervalo e **A cada (min)** `15`. Use `1` enquanto testa.
2. Ligue a chave **Ativo** e clique em **Salvar**.

Ele roda enquanto o Sonare estiver aberto. Uma execução que vence enquanto outro script roda não começa por cima dele.

## Ser avisado por webhook

1. Em **Ajustes** > **Variáveis**, clique em **Nova variável**: nome `webhook_secret`, tipo segredo, valor `change-me-webhook-secret`.

2. Em **Ajustes** > **Webhooks**, clique em **Novo webhook**: **URL** `http://127.0.0.1:8099/sonare`, **Segredo** `${webhook_secret}`, evento **Teste falhou**. Clique em **Salvar**.

3. Salve isto como `receiver.py` e execute `python3 receiver.py`:

    ```python
    import hashlib
    import hmac
    from http.server import BaseHTTPRequestHandler, HTTPServer

    SECRET = b'change-me-webhook-secret'


    class Receiver(BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers['Content-Length']))
            wanted = 'sha256=' + hmac.new(SECRET, body, hashlib.sha256).hexdigest()
            ok = hmac.compare_digest(wanted, self.headers.get('X-Sonare-Signature', ''))
            if ok:
                print(body.decode(), flush=True)
            self.send_response(204 if ok else 401)
            self.end_headers()


    HTTPServer(('127.0.0.1', 8099), Receiver).serve_forever()
    ```

4. Quebre a rota: troque o número do passo **Número** por `486`, autorize o `486`, salve e clique em **Executar**.

O receptor imprime uma linha:

```json
{"event": "test.failed", "at": 1798346052.2, "data": {"script": "Monitorar a rota", "trigger": "manual", "ok": false, "reason": "Ligar: 486 Busy Here, esperava 200", "seconds": 0.1, "calls": 1}}
```

| Chave                         | Valor                                                                              |
| ----------------------------- | ---------------------------------------------------------------------------------- |
| `event`                       | `test.finished` depois de toda execução, `test.failed` só depois de uma que falhou |
| `at`                          | Segundos desde 1970                                                                |
| `data.script`, `data.trigger` | O nome do script e o que o disparou                                                |
| `data.ok`, `data.reason`      | O resultado e a linha que o explica                                                |
| `data.seconds`, `data.calls`  | Quanto demorou e quantas chamadas fez                                              |

O header `X-Sonare-Event` repete o evento. `X-Sonare-Signature` é `sha256=` mais o HMAC-SHA256 do corpo cru com o seu segredo: confira antes de confiar no corpo.

## Avisar também quando dá certo

O script termina com um passo **Webhook** desligado. Para usar, ligue a chave **Ligado**, coloque em **URL** um sistema seu e salve: cada execução que passa envia `{"script", "number", "text"}` com o evento `script.webhook`. Uma execução que falha para antes dele, então, se esses avisos pararem de chegar, há algo errado com a rota ou com o próprio monitor. O passo falha se a resposta não for 2xx. O receptor acima responde `401`, porque só aceita envios assinados.

A seguir: [Referência de scripts](script-reference.md).
