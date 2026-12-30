# Test a list of numbers

You end up with one run that calls every number of a list, shows which failed and why, and gives you a CSV. You need the [practice lab](lab.md) and account `1001`.

Import [test-numbers.json](../assets/tutorials/scripts/test-numbers.json) with **Scripts** > **Import**.

## What it does

**For each** number in `${numbers}`: **Call**, **Wait** `${seconds}`, **Quality**, **Hang up**, **End of block**. **Keep going if one item fails** is on, so a busy number does not stop the list.

## Run it

1. In **Authorized destinations**, authorize `600`, `700` and `486` (or put them in the run dialog, which authorizes them for that run).
2. Click **Run**. **Numbers** takes one per line, already filled with `600`, `700` and `486`. **Seconds on the line** is `5`.
3. Click **Run**.

![The run of the list: the 486 call failed](../assets/images/tutorials/script-numbers.png)

The run fails with `1 of 3 failed · #3 486: Call: 486 Busy Here, expected 200`: two numbers answered, one was busy.

A number outside the authorized list is not dialed: its line says `destination outside the authorized list`.

## Summary and CSV

- **Calls** has one row per number. **Summary** has the averages (answered, MOS, jitter, loss), and **View charts** draws them. The rows and CSV also show AMD when a run measures it.
- **Export CSV** saves the rows: number, account, start, result, SIP code, duration, MOS, jitter, loss and more. For a call that was not answered, the reason is in **Steps** and in **History**.

## Compare two runs

Run the list again, open the **Compare** tab and pick the earlier run. It shows what changed between them.

A run places at most 50 calls with this script. Change it in the trigger step, under **Run limits**.

Next: [Monitor a route](monitor-route.md).
