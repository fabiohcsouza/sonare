# Check the network

You end up knowing whether a server answers and what stands between you and it. You need Sonare; the examples use the [practice lab](lab.md).

## Does it answer? OPTIONS

1. Open **Tools** > **OPTIONS**.
2. In **Destination**, type `sip:127.0.0.1` and click **Send OPTIONS**.
3. Read the result:

| Result         | Meaning                                                                                                                             |
| -------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| `200`          | The server is alive                                                                                                                 |
| `401` or `407` | Alive, and asks for authentication. Sonare sends OPTIONS without a password, so a PBX often answers this way. The lab answers `401` |
| no response    | Nothing came back: wrong address or port, server down, or a firewall                                                                |

Click a result to see what was sent and received.

## What is in the way? Network

1. Open **Tools** > **Network**.
2. Fill **Host** and **Port**. On the lab: `127.0.0.1` and `5060`.
3. Fill **STUN server (optional)** to test NAT, and click **Test**.

![Network test of the lab](../assets/images/tutorials/network-test.png)

| Card                     | What it tells you                                                                                                                      | On the lab                                |
| ------------------------ | -------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------- |
| Host and port            | The addresses the name resolves to (A/AAAA) and whether TCP connects, with the time                                                    | `connected in` a few ms                   |
| SRV records              | Where the domain says its SIP servers are. `no record` is fine if you use the address directly                                         | Does not apply to an IP address           |
| TLS                      | Whether TLS answers, who the certificate is for, who issued it and how many days are left                                              | Connection refused: the lab has no TLS    |
| NAT (with a STUN server) | Your address as seen from outside. **Behind NAT: the address was rewritten on the way out** is common and fine when the PBX handles it | No card without a STUN server             |
| SIP ALG                  | Whether a router changes SIP on the way                                                                                                | Asks for a server outside your network    |
| MTU                      | The largest packet that arrives whole                                                                                                  | A normal local network carries 1500 bytes |

What to do:

- **SIP ALG found: something on the way rewrites SIP**: turn off SIP ALG in the router, or use TLS on the account. Test with a server outside your network. An ALG that undoes its change in the answer does not show up here.
- **No answer to packets above** a size, or a smaller limit than expected: use TCP or TLS on the account for large SIP messages.
- A certificate that is expired or not accepted: renew it on the server.

Next: [Your first script](first-script.md).
