# Simulate an IVR

You end up with Sonare answering as an IVR (menu: 1 sales, 2 support) and a second script that calls it and checks the answer. You need the [practice lab](lab.md) and accounts `1001` and `1002` added in **Accounts** (password `change-me-1002` for the second).

Ready to import with **Scripts** > **Import**: [ivr-answer.json](../assets/tutorials/scripts/ivr-answer.json) and [ivr-check.json](../assets/tutorials/scripts/ivr-check.json).

## The IVR

Import `ivr-answer.json`. It does this:

![The IVR script in the editor](../assets/images/tutorials/script-ivr.png)

1. **Trigger** **Incoming call**: any caller, any account.
2. **Answer**.
3. **Menu (IVR)**, labelled `menu`: two beeps, then reads one digit. **Options** `1:sales, 2:support` jump to the step with that **Label**. With no digit it goes to `end`.
4. `sales`: waits 1 s, sends `11`, goes to `end`.
5. `support`: waits 1 s, sends `22`.
6. `end`: waits 3 s and hangs up.

The digits sent back stand for what a real IVR would play. To play your own prompt, choose a WAV (8 kHz mono) in **Audio** of the Menu step.

Turn **Active** on and click **Save**. The script now answers every call while Sonare is open.

## Call it by hand

1. Open the dialer, choose account `Lab 1001` and call `1002`.
2. After the beeps, press `1`.
3. The IVR sends `11` and hangs up a few seconds later. In **History**, the call's **Log** shows the digits, and the script's run shows `1 → sales`.

## Call it from a script

One Sonare runs one script at a time, so while it is answering it cannot run the caller. Use a second Sonare:

- on another computer (run the lab for your network, as in [Practice lab](lab.md#use-it-from-another-computer)), or
- on the same Linux computer, with its own data folder: `XDG_DATA_HOME=~/sonare-caller sonare`.

In the second Sonare:

1. Add account `1001`.
2. In **Scripts**, authorize `1002` and `700`, and import `ivr-check.json`.
3. Click **Run**, set **Destination** `1002`, **Key to press** `1` and **Digits expected back** `11`.

The script calls, waits for the beeps (**Wait for audio**, 200 ms), sends the key (**Send DTMF**) and compares the reply (**Wait for DTMF**). Run it again with `2` and `22`. If the IVR replies with something else, the run fails with `Wait for DTMF: expected 11, received 22`.

You do not need a second Sonare to try the check script: the lab's `700` behaves the same way, and it is the default destination.

Next: [Test a list of numbers](test-numbers.md).
