# AI Agents as Playtesters

All four games have six complete human pairs, balanced actual starting versions and at least five independent-session AI rating records per version. Of 48 human rating sets, 47 came from initial sessions. P05 supplied one later rating for modified 2048 after stopping early. Page 4 compares results with and without it.

## Main finding

Human and AI mean totals favored opposite versions in 2 of four games. At least one group tied in 2 games. The groups shared a preference in 0 games. The largest absolute change in the AI mean was 0.40 points out of 30. These small differences make direction alone a fragile measure of agreement.

## Four design changes

| Game | Modified element | Shared features |
| --- | --- | --- |
| Water Sort | Added a prominent outline around the selected tube. | Tube layout, legal pours, completion effect and rules. |
| Gem Match | Changed the move allowance from 20 to 30. | Matching, score, controls and end-of-round rules. |
| 2048 | Expanded the existing instructions with a 2 + 2 → 4 example and the goal. | Tile movement, spawning, scoring and controls. |
| Retroban | Rewrote two Help paragraphs to explain pushing, position and blocked boxes. | Levels, movement, undo and win conditions. |

## Procedure and exposure

Eligibility required volunteers other than the submitting student who had played neither version of any of the four games. Each has an anonymous code. For each game, three codes were randomly assigned original first and three modified first. Game order was separately shuffled for each person. Volunteers rate both versions in the assigned order, with fresh game tabs and an opportunity to stop or mark a play missing.

Both groups attempt five pours in Water Sort, eight slides in 2048 or eight movements in Retroban, unless the level or game ends first. In Gem Match they try to finish one round, stopping at 12 active minutes if it runs longer. Both groups are asked to open Retroban Help before moving. The 2048 instructions remain available with no prompt before play.

One participant code, P04, was offered Chinese game interfaces and rating questions for both versions. The other five codes and the AI trials use English. Wording across languages may affect comparisons, especially when the modification changes instructions.

A fresh gpt-6.2-sol conversation in OpenAI Codex and a separate Chrome session were used for each AI trial. The play prompt asked for mouse or keyboard actions based on screenshots. The final prompt asked for three ratings and one observed feature, using only that session. Separate sessions developed the variants and rated them. The AI players received no version labels or other players’ results. See ai/protocol.json and the trial logs for the exact prompts.

After each version, both groups rate engagement, functionality and willingness to continue with integers from 1 to 10. Higher is more favorable. Their sum ranges from 3 to 30. A missing rating never becomes zero. Actual human order comes from the first launch of each version, and play length is self-reported.

# Version means and coverage

O denotes original and M modified. Each row averages n human ratings or independent AI sessions. Continue measures willingness to continue.

| Game | Raters | Version | n | Engagement /10 | Function /10 | Continue /10 | Total /30 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Water Sort | human | original | 6 | 5.67 | 7.17 | 5.83 | 18.67 |
| Water Sort | AI | original | 5 | 7.00 | 8.60 | 8.00 | 23.60 |
| Water Sort | human | modified | 6 | 6.33 | 7.50 | 5.50 | 19.33 |
| Water Sort | AI | modified | 5 | 7.00 | 8.40 | 8.00 | 23.40 |
| Gem Match | human | original | 6 | 6.33 | 6.50 | 6.33 | 19.17 |
| Gem Match | AI | original | 5 | 8.00 | 9.60 | 8.00 | 25.60 |
| Gem Match | human | modified | 6 | 6.50 | 6.67 | 6.17 | 19.33 |
| Gem Match | AI | modified | 5 | 8.00 | 9.40 | 7.80 | 25.20 |
| 2048 | human | original | 6 | 7.17 | 7.50 | 6.83 | 21.50 |
| 2048 | AI | original | 5 | 7.80 | 10.00 | 8.00 | 25.80 |
| 2048 | human | modified | 6 | 6.83 | 7.83 | 6.83 | 21.50 |
| 2048 | AI | modified | 5 | 7.60 | 9.80 | 8.00 | 25.40 |
| Retroban / Sokoban | human | original | 6 | 6.67 | 7.50 | 7.17 | 21.33 |
| Retroban / Sokoban | AI | original | 5 | 7.00 | 9.00 | 8.00 | 24.00 |
| Retroban / Sokoban | human | modified | 6 | 6.00 | 6.00 | 6.00 | 18.00 |
| Retroban / Sokoban | AI | modified | 5 | 7.00 | 9.00 | 8.00 | 24.00 |

## Paired human coverage and actual order

| Game | Complete human pairs /6 | O first | M first | AI O / M | Comparable |
| --- | --- | --- | --- | --- | --- |
| Water Sort | 6 | 3 | 3 | 5 / 5 | Yes |
| Gem Match | 6 | 3 | 3 | 5 / 5 | Yes |
| 2048 | 6 | 3 | 3 | 5 / 5 | Yes |
| Retroban / Sokoban | 6 | 3 | 3 | 5 / 5 | Yes |

The order counts reflect first launches. Human changes use paired scores. Exposure checks below refer to initial sessions only.

Modified 2048 includes P05’s make-up rating. The initial session remains unscored in the original-order log.

3 Gem Match entries reported fewer attempts than the number of successful swaps implied by the move counter. The exact attempt counts are uncertain. 9 Gem Match entries reported active play exceeding the recorded launch-to-rating interval by more than two minutes. A reopened game can omit earlier play from this interval. The tables retain the submitted scores.

In initial play, 7/12 scored Retroban plays reported viewing Help first. 2/12 scored Gem Match plays reported exceeding 12 active minutes. For 2048, 4/11 scored plays reported viewing instructions.

# Where do human and AI preferences agree?

Each cell gives human / AI change (modified minus original). Human change is the mean of paired differences. AI change is the difference between independent version means. A positive value favors the modified version. A negative value favors the original.

| Game | Engagement | Functionality | Willingness to continue | Total /30 |
| --- | --- | --- | --- | --- |
| Water Sort | 0.67 / 0.00 | 0.33 / -0.20 | -0.33 / 0.00 | 0.67 / -0.20 |
| Gem Match | 0.17 / 0.00 | 0.17 / -0.20 | -0.17 / -0.20 | 0.17 / -0.40 |
| 2048 | -0.33 / -0.20 | 0.33 / -0.20 | 0.00 / 0.00 | 0.00 / -0.40 |
| Retroban / Sokoban | -0.67 / 0.00 | -1.50 / 0.00 | -1.17 / 0.00 | -3.33 / 0.00 |

Water Sort. Humans gave the modified version the higher mean total. AI sessions gave the original version the higher mean total. They disagreed on functionality.

Gem Match. Humans gave the modified version the higher mean total. AI sessions gave the original version the higher mean total. Both groups agreed on willingness to continue. They disagreed on functionality.

2048. Humans gave both versions equal totals on average. AI sessions gave the original version the higher mean total. Both groups agreed on engagement. They disagreed on functionality.

Retroban / Sokoban. Humans gave the original version the higher mean total. AI sessions gave both versions equal totals on average. The largest gap was in functionality.

## Do individual players agree?

| Game | M higher | Tie | O higher | Change if O first | Change if M first |
| --- | --- | --- | --- | --- | --- |
| Water Sort | 2 | 1 | 3 | -2.67 | 4.00 |
| Gem Match | 3 | 1 | 2 | -0.67 | 1.00 |
| 2048 | 2 | 2 | 2 | 0.33 | -0.33 |
| Retroban / Sokoban | 1 | 2 | 3 | -6.67 | 0.00 |

The last two columns average the change in total score for three people each. Differences between these small groups can reflect who was assigned to each order as well as practice or fatigue.

## Interpretation and limits

An unchanged total can conceal opposing shifts in engagement and functionality. With six pairs, a one-point shift by one participant changes a game’s mean difference by 0.17 points.

Six volunteers are a convenience sample. Five fresh runs of one model per version sample its behavior under one prompt and interface. Balanced order can reduce learning and fatigue effects. In 2048 the instructions sit below the initial viewport. None of the ten main AI runs scrolled down. Their scores cannot identify the effect of reading the revised text. Random boards, screenshot visibility, model latency and the Gem Match time cap can also change the experience or prevent reaching the extra moves.

Run python analysis/analyze.py on the repository data in human/responses, human/retests and ai/ratings.csv. See report/playing-order.csv for first launches.

# Human follow-up play

Follow-up scores come from the same participants playing the games again. Prior familiarity and the order of the repeat visits can affect the ratings. P06 already had two initial ratings. Both repeat scores below are supplementary and carry no weight in the six-person averages.

| Participant and game | Version | Engagement /10 | Functionality /10 | Continue /10 | Total /30 |
| --- | --- | --- | --- | --- | --- |
| P05 · 2048 | Modified | 8 | 7 | 7 | 22 |
| P06 · Retroban / Sokoban | Original | 5 | 5 | 5 | 15 |
| P06 · Retroban / Sokoban | Modified | 3 | 3 | 3 | 9 |

The organizer’s screenshot of the 2048 A follow-up shows Game over, 395 in-game moves, a game score of 5,624 and 3:36 of play. The original screenshot is archived as human/retests/evidence/P05-2048-A-game-over.png.

P05 gave these three ratings directly to the organizer after the follow-up. The browser export still shows the play as started and its rating fields are blank.

P06 reported reading Help before moving in Retroban A. The form records 76 actions. A game screenshot supplied by the organizer showed Novoban level 1 completed in 76 steps.

P06 reported reading Help before moving in Retroban B and entered 322 actions. The form records that the action requirement was met. The participant stopped because they had become frustrated and did not want to continue. Level completion was unverified.

## How much does the make-up rating matter?

| 2048 paired change | Pairs | Engagement | Functionality | Continue | Total |
| --- | --- | --- | --- | --- | --- |
| Initial sessions only | 5 | -0.80 | 0.20 | -0.20 | -0.80 |
| Including make-up | 6 | -0.33 | 0.33 | 0.00 | 0.00 |

## Sensitivity to individual responses

P02 gave every item 10/10. Both Gem Match entries reported 20 active minutes, although the recorded intervals were 102 and 24 seconds. The actual duration is uncertain. The table shows how human total changes depend on P02 and P05, one omission at a time.

| Participants | Water Sort | Gem Match | 2048 | Retroban / Sokoban |
| --- | --- | --- | --- | --- |
| All six | 0.67 | 0.17 | 0.00 | -3.33 |
| Without P02 | 0.80 | 0.20 | 0.00 | -4.00 |
| Without P05 | -2.00 | 2.00 | -0.80 | -0.60 |

P02 contributes zero paired change. P05’s Water Sort change of +14 reverses the group preference, and the same person’s −17 accounts for most of the decline in Retroban. These checks describe sensitivity, with all six retained in the main tables.
