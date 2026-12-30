# Your first script

You end up with a script that calls a number, holds the line, checks the audio quality and hangs up, with a result for each step. You need the [practice lab](lab.md) and the account from [First call](first-call.md).

You can build it below, or import the ready one: [first-script.json](../assets/tutorials/scripts/first-script.json) (**Scripts** > **Import**).

## Allow the destination

Scripts only dial what you allow. Open **Scripts**, click **Authorized destinations**, type `600` and click **Authorize**. `10*` allows every number that starts with 10. Numbers in the run dialog are authorized for that run and do not need the list.

## Build it

1. Click **New script** and choose **Blank**.

2. Click **Inputs**, then **Add input**: **Prompt** `Destination`, **Type** Numbers, **Variable** `destination`, **Default** `600`.

3. Add these steps from the list on the left. A click puts the step after the selected one.

    | Step    | Set                                              |
    | ------- | ------------------------------------------------ |
    | Number  | **Number**: `${destination}`                     |
    | Call    | leave as is (expects `200`, waits 30 s)          |
    | Wait    | **Seconds**: `5`                                 |
    | Quality | leave as is (MOS at least 3.8, loss at most 2 %) |
    | Hang up | leave as is                                      |

4. Click **Save**.

## Run it

Click **Run**, keep `600` and click **Run** again. The panel at the bottom shows each step.

![The script after a run: six steps passed](../assets/images/tutorials/script-first.png)

**Steps** says what each one saw, such as `MOS 4.39 · loss 0.0 %`. **Calls** has one row per call, and **Summary** the averages. If a step fails, the run stops there and the line at the top says why.

Run it again with `486` (authorize it first): the **Call** step fails with `486 Busy Here, expected 200`.

Next: [Simulate an IVR](ivr.md).
