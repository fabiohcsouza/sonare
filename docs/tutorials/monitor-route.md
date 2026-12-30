# Monitor a route

You end up with Sonare calling a number every 15 minutes and posting to your system when the test fails. You need the [practice lab](lab.md), account `1001`, `600` in **Authorized destinations**, and Python 3 for the example receiver.

Import [monitor-route.json](../assets/tutorials/scripts/monitor-route.json) with **Scripts** > **Import**. It calls `600`, waits 5 s, checks **Quality** and hangs up.

## Turn on the interval

1. Open the script. The **Trigger** step has **Mode** Interval and **Every (min)** `15`. Use `1` while you try it.
2. Turn **Active** on and click **Save**.

It runs while Sonare is open. A run that is due while another script runs does not start on top of it.

## Get told by webhook

1. In **Settings** > **Variables**, click **New variable**: name `webhook_secret`, type secret, value `change-me-webhook-secret`.

2. In **Settings** > **Webhooks**, click **New webhook**: **URL** `http://127.0.0.1:8099/sonare`, **Secret** `${webhook_secret}`, event **Test failed**. Click **Save**.

3. Save this as `receiver.py` and run `python3 receiver.py`:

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

4. Break the route: change the **Number** step to `486`, authorize `486`, save and click **Run**.

The receiver prints one line:

```json
{"event": "test.failed", "at": 1798345561.4, "data": {"script": "Monitor the route", "trigger": "manual", "ok": false, "reason": "Call: 486 Busy Here, expected 200", "seconds": 0.1, "calls": 1}}
```

| Key                           | Value                                                                  |
| ----------------------------- | ---------------------------------------------------------------------- |
| `event`                       | `test.finished` after every run, `test.failed` only after a failed one |
| `at`                          | Seconds since 1970                                                     |
| `data.script`, `data.trigger` | The script name and what started it                                    |
| `data.ok`, `data.reason`      | The result and the line that explains it                               |
| `data.seconds`, `data.calls`  | How long it took and how many calls it placed                          |

The header `X-Sonare-Event` repeats the event. `X-Sonare-Signature` is `sha256=` plus the HMAC-SHA256 of the raw body with your secret: check it before you trust the body.

## Also report success

The script ends with a **Webhook** step, turned off. To use it, turn **On**, set **URL** to a system of yours and save: each run that passes posts `{"script", "number", "text"}` under the event `script.webhook`. A failed run stops before it, so if these stop arriving, something is wrong with the route or with the monitor itself. The step fails unless the answer is 2xx. The receiver above answers it with `401`, because it only accepts signed posts.

Next: [Script reference](script-reference.md).
