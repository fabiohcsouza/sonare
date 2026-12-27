# First call

You end up with an extension registered, one call to the echo and its ladder and quality on screen. You need the [practice lab](lab.md) running.

## Add the account

1. Open **Accounts** and click **New account**.
2. Keep **Register** selected.
3. Fill in **Name** `Lab 1001`, **Server** `127.0.0.1`, **Port** `5060`, **User (extension)** `1001` and **Password** `change-me-1001`.
4. Click **Create account**. The account shows as registered.

## Call the echo

1. Click the round button in the corner, or press Ctrl+D, to open the dialer.
2. Type `600` and call.
3. Say something: you hear it back.
4. Wait a few seconds and hang up.

## Read the call

Open **History** and click the call.

![A call to the echo in History: quality on top, SIP ladder below](../assets/images/tutorials/echo-ladder.png)

- **SIP** `200 OK`: the call was answered.
- **MOS** from 1 to 5 is the voice quality. On the lab it stays near 4.4. Below 3.8 people notice.
- **Jitter** and **Loss** say how evenly the audio packets arrived and how many did not.
- **Ladder SIP** shows the messages in order. The `401 Unauthorized` after the first `INVITE` is normal: the PBX asks for the password, and Sonare sends the `INVITE` again with it.

Click a message to read it in full. **SDP** shows the codec both sides agreed on.

Next: [Why a call failed](why-it-failed.md).
