# Script reference

You end up with every trigger, step, input type and variable in one place, with the names the app shows. You need Sonare open on **Scripts** to follow along.

## Triggers

The first step of a script is its trigger. Everything except manual needs the **Active** switch on and Sonare open. One script runs at a time: a call that arrives while another run is going on does not start a second one.

| Mode                                     | Fields                                    |
| ---------------------------------------- | ----------------------------------------- |
| Manual: button only                      | -                                         |
| Cron: at fixed times                     | Cron                                      |
| Interval: every N minutes                | Every (min)                               |
| Incoming call                            | Call from, Compare, On account            |
| Registration: when the account registers | On account                                |
| After: another script, or app start      | After script, Wait (s), Only if it passed |

| Field               | Starts as           | Notes                                              |
| ------------------- | ------------------- | -------------------------------------------------- |
| Cron                | `*/15 8-18 * * 1-5` | minute hour day month weekday                      |
| Every (min)         | `15`                |                                                    |
| Call from           | empty               | The number of the caller; empty accepts any        |
| Compare             | Contains the number | Choices: Contains the number, Exact number.        |
| On account          | empty               | Empty: any account                                 |
| After script        | empty               | The script's name; empty waits for Sonare to open  |
| Wait (s)            | `0`                 |                                                    |
| Only if it passed   | on                  | Off, it also runs when the other script fails      |
| If it fails, repeat | `0`                 | Runs the script again up to N times before failing |

## Steps

### Number

#### Number

Sets the number to dial. With Repeat for each number, a list runs the following steps once per number.

| Field                  | Starts as   | Notes                                       |
| ---------------------- | ----------- | ------------------------------------------- |
| Number                 | `${number}` | Text, `${var}` or a comma-separated list    |
| Repeat for each number | on          | Off: a list with more than one number fails |

### Call

#### Call

Dials the current number and waits for the final response.

| Field             | Starts as | Notes                                             |
| ----------------- | --------- | ------------------------------------------------- |
| Account           | empty     | Empty uses the script's account. Accepts `${var}` |
| Expected response | `200`     | 200 = answered                                    |
| Wait (s)          | `30`      | Accepts `${var}`                                  |
| Headers           | empty     | One per line, Name: value (accepts `${var}`)      |

#### Answer

Answers the incoming call (Incoming call trigger).

| Field     | Starts as | Notes |
| --------- | --------- | ----- |
| Code      | `200`     |       |
| After (s) | `0`       |       |

#### Hold

Puts the call on hold and takes it off later.

| Field   | Starts as | Notes              |
| ------- | --------- | ------------------ |
| Seconds | `5`       | 0 keeps it on hold |

#### SIP INFO / MESSAGE

Sends a request within the call and checks the response.

| Field             | Starts as                 | Notes                   |
| ----------------- | ------------------------- | ----------------------- |
| Method            | INFO                      | Choices: INFO, MESSAGE. |
| Content-Type      | `application/dtmf-relay`  |                         |
| Body              | `Signal=1 / Duration=160` | Accepts `${var}`        |
| Expected response | `200`                     |                         |

#### Hang up

Ends the call.

| Field        | Starts as | Notes                 |
| ------------ | --------- | --------------------- |
| Expected end | empty     | Empty accepts any end |

#### Transfer

Blind transfer (REFER) of the call.

| Field | Starts as | Notes                     |
| ----- | --------- | ------------------------- |
| To    | empty     | Number, extension or sip: |

### Audio

#### Speak

Speaks a text on the call with the Piper voice chosen in Settings.

Needs the voice extra and a voice or model set up in Settings.

| Field | Starts as                | Notes            |
| ----- | ------------------------ | ---------------- |
| Text  | `Hello, this is a test.` | Accepts `${var}` |

#### Listen

Transcribes the next thing the other side says (local Whisper) and stores it in a variable.

Needs the voice extra and a voice or model set up in Settings.

| Field                         | Starts as | Notes                                                            |
| ----------------------------- | --------- | ---------------------------------------------------------------- |
| Wait (s)                      | `10`      | 1 to 60. Accepts `${var}`                                        |
| Must contain                  | empty     | Empty only stores it. Ignores case and accents. Accepts `${var}` |
| If it does not contain, go to | empty     | Step label; empty fails the step                                 |
| Save in                       | `fala`    | Variable with the heard text                                     |

#### Send DTMF

Sends digits on the call.

| Field  | Starts as | Notes                                 |
| ------ | --------- | ------------------------------------- |
| Digits | `1`       | 0-9 \* \#, accepts `${var}`           |
| Method | RFC 4733  | Choices: RFC 4733, SIP INFO, In-band. |

#### Play audio

Sends a WAV (8 kHz mono) to the other side.

| Field    | Starts as | Notes |
| -------- | --------- | ----- |
| WAV file | empty     |       |

#### Menu (IVR)

Plays the audio and reads the digit. Each option goes to the step with that label. Digits during the audio already count.

| Field             | Starts as                       | Notes                                                        |
| ----------------- | ------------------------------- | ------------------------------------------------------------ |
| Audio             | empty                           | WAV 8 kHz mono. Empty plays two beeps.                       |
| Options           | `1:vendas, 2:suporte, 9:inicio` | digit:label, separated by commas                             |
| Digits            | `1`                             | How many digits to read (\# ends earlier)                    |
| Wait (s)          | `5`                             | After the audio                                              |
| Attempts          | `3`                             | Repeats the menu if no digit or an invalid option is entered |
| No answer goes to | empty                           | Label after the attempts; empty fails the script             |
| Save in           | `option`                        | Variable with the digit                                      |

#### Wait for audio

Passes when the other side talks or plays something (IVR prompt) for a minimum time.

| Field              | Starts as | Notes      |
| ------------------ | --------- | ---------- |
| Minimum audio (ms) | `600`     |            |
| Wait (s)           | `8`       |            |
| Level              | `500`     | 0 to 32767 |

### Check

#### Wait for DTMF

Fails if the digits received are different.

| Field     | Starts as | Notes                  |
| --------- | --------- | ---------------------- |
| Expected  | `1`       | Empty accepts anything |
| Wait (s)  | `10`      |                        |
| Ends with | `#`       |                        |

#### AMD

Classifies who answered and compares with the expected result. The result is measured and appears in Summary and CSV.

| Field    | Starts as | Notes                                                          |
| -------- | --------- | -------------------------------------------------------------- |
| Expected | human     | Choices: human, machine, voicemail, ivr, sit, silence, unsure. |
| Wait (s) | `10`      |                                                                |

#### Quality

Checks the call's RTP up to here. The RTP stats update the running Summary and the CSV.

| Field        | Starts as | Notes            |
| ------------ | --------- | ---------------- |
| Minimum MOS  | `3.8`     | Accepts `${var}` |
| Max loss (%) | `2`       | Accepts `${var}` |

### Flow

#### Wait

Pause with the call open.

| Field   | Starts as | Notes            |
| ------- | --------- | ---------------- |
| Seconds | `2`       | Accepts `${var}` |

#### For each

Repeats the steps up to the End of block for each list item. In parallel, each item has its own call.

| Field                        | Starts as     | Notes                                                       |
| ---------------------------- | ------------- | ----------------------------------------------------------- |
| List                         | `${destinos}` | Items separated by commas, or a list variable               |
| Dial each item               | on            | On: each item becomes `${number}` and Call dials it         |
| Variable                     | `number`      | Each iteration goes to `${var}`                             |
| In parallel                  | `1`           | How many items at once. Accepts `${var}`                    |
| Calls per second             | `0`           | 0: no limit. Accepts `${var}`                               |
| Keep going if one item fails | off           | The block only fails at the end, with the count of failures |

#### If

Runs the steps up to the End of block only if the condition holds.

| Field        | Starts as   | Notes                                                                                 |
| ------------ | ----------- | ------------------------------------------------------------------------------------- |
| Value        | `${option}` | Accepts `${var}`                                                                      |
| Condition    | equal       | greater and less compare numbers. Choices: equal, different, contains, greater, less. |
| Compare with | `1`         |                                                                                       |

#### Repeat

Repeats the steps up to the End of block. `${i}` is the current iteration (1, 2, 3…). In parallel, each iteration has its own call.

| Field                             | Starts as | Notes                                                       |
| --------------------------------- | --------- | ----------------------------------------------------------- |
| Times                             | `3`       | Accepts `${var}`                                            |
| Variable                          | `i`       | Each iteration goes to `${var}`                             |
| In parallel                       | `1`       | How many iterations at once. Accepts `${var}`               |
| Calls per second                  | `0`       | 0: no limit. Accepts `${var}`                               |
| Keep going if one iteration fails | off       | The block only fails at the end, with the count of failures |

#### End of block

Closes the For each, If or Repeat above.

#### Set variable

Stores a value for the following steps, as `${name}`.

| Field | Starts as   | Notes            |
| ----- | ----------- | ---------------- |
| Name  | `resultado` |                  |
| Value | empty       | Accepts `${var}` |

#### Notify

Shows a system notification. In browser mode it only goes to the run log.

| Field | Starts as   | Notes            |
| ----- | ----------- | ---------------- |
| Title | `Sonare`    | Accepts `${var}` |
| Text  | `${number}` | Accepts `${var}` |

#### Webhook

Sends a JSON POST (script, number and text). Fails unless the answer is 2xx.

| Field  | Starts as  | Notes                                                               |
| ------ | ---------- | ------------------------------------------------------------------- |
| URL    | `https://` | Only http:// or https://                                            |
| Text   | empty      | Accepts `${var}`                                                    |
| Secret | empty      | A secret variable, like `${webhook_secret}`; signs with HMAC-SHA256 |

#### Go to

Jumps to the step with the label (loops and menus).

| Field | Starts as | Notes |
| ----- | --------- | ----- |
| Label | `inicio`  |       |

## Input types

Inputs are asked when the script runs. Add them in **Inputs** > **Add input**; each one has **Prompt**, **Type**, **Variable** and **Default**, and numbers can be **Several numbers** and **Required**.

| Type     | What you give                                        |
| -------- | ---------------------------------------------------- |
| Numbers  | One number, or one per line with **Several numbers** |
| Accounts | Accounts of this Sonare                              |
| Count    | A number                                             |
| Text     | Free text                                            |

## Variables

Write `${name}` in any field that accepts it. A script knows these:

| Variable                                         | Value                                                        |
| ------------------------------------------------ | ------------------------------------------------------------ |
| `${number}`                                      | The number of the current item or of the Number step         |
| `${i}`                                           | The turn of a Repeat block: 1, 2, 3                          |
| `${option}`                                      | The digit read by Menu (IVR); change the name in **Save in** |
| `${name}` of an input                            | What you answered                                            |
| `${name}` of Set variable or a **Save in** field | What that step stored                                        |

## Limits

| Limit                      | Value |
| -------------------------- | ----- |
| Steps in a script          | 100   |
| Inputs                     | 10    |
| Calls in parallel          | 10    |
| Calls per second           | 10    |
| Calls per run              | 100   |
| Retries of a failed script | 3     |

A new script stops after 600 seconds and 10 calls. Change both in the trigger step, under **Run limits**.
