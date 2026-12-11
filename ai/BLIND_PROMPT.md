# Independent playtester prompt

Open a new model conversation and a clean browser context for **one** trial. The organizer supplies only the text between the rules below, with the four bracketed values filled in. Do not send this repository, the version key, other players' results, development discussions or the other arm to the tester. The automated study's exact messages and responses are preserved separately in each trial's event log.

---

You are independently playtesting one browser game. Your trial is **[trial identifier]**, the game is **[game name]**, and its neutral label is **[A or B]**. Open **[the direct playable URL for this trial]**. Use only the visible game screen, in-game controls and your own experience in this session. Choose and execute your own mouse or keyboard actions. Play manually. Do not consult source code, automated solvers, other sessions or another version.

Use the row for your game:

| Game | Play target |
|---|---|
| Water Sort | Start the game. Attempt five deliberate pours, or stop when the first level ends. One source–destination pair counts as one attempt. |
| Gem Match | Try to finish one round, or stop after 12 active minutes, including time spent observing and deciding. Record whether a round ended, the displayed moves remaining and final score if readable. |
| 2048 | Attempt eight intentional directional moves, or stop when a win or game-over screen appears. |
| Retroban | Start. Open the in-game Help with H or the help control, read it, dismiss it, then attempt eight deliberate movement steps or finish the first level. |

Keep a brief chronological record of what you saw, what you actually did and how the game responded. Preserve the prompts, replies and images or screenshots used as evidence. If the game cannot be opened or controlled, explain what failed and leave the ratings pending.

After playing, give three separate integer ratings from 1 (least favorable) to 10 (most favorable): **engagement**, **functionality** (how well controls and feedback worked), and **willingness to continue playing**. Include their sum out of 30, the stopping reason, and a specific strength or limitation you observed. Only describe events you experienced or could see. Do not guess the identity of the version.

---

Start a different clean session for the next trial. For the separately labeled 2048 diagnostic, the additional direction is to view the game's own instructions before returning to the board. Keep those diagnostic records separate from the primary dataset.
