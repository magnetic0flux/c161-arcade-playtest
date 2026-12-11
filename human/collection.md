# Private collection and analysis

Check that each volunteer is someone other than the submitting student, has never played either study version of any of the four games, and agrees to take part and provide a full name to the private course form. Assign exactly one unused code per person. Use the six-code invitation sheet. Keep the invitation, version key and organizer files out of the participant ZIP.

Every participant plays eight versions. The submitted CSV includes assigned game order, assigned A/B order, actual first-launch order, opened/recorded timestamps, relaunch counts, stated exposure and missing status. Actual order is the order this local study page opened game tabs. Counts and active minutes are self-reported. The study cannot verify a person's identity or inspect deliberate actions inside the game.

Collect the completed CSV privately. Store exactly one latest export per code in human/responses as C161-P01-ratings.csv through C161-P06-ratings.csv. An earlier partial file can be replaced by that person's newer file after checking that finalized rows are preserved. Duplicate or conflicting submissions should be resolved with their owner. Leave absent slots blank. A participant can export a partial CSV and a separate local JSON backup at any point. The JSON is for that participant to recover their own play, not a second observation.

If a participant corrects a field after sending their export, retain the original byte-for-byte in `human/raw-returns/`. Make the confirmed edits in the analysis copy in `human/responses/` and record the changes in a dated, anonymous follow-up note. Read only the analysis copy when calculating results.

Store repeat-play exports from the dedicated retest page in `human/retests/`. These records use study ID `c161-mini-v1-retest`. The six-person comparison uses P05’s later 2048 A ratings for the one slot left unscored after early stopping. It keeps both of P06’s repeat ratings in the supplementary table only. The first-play tables preserve the original missing slot. Preserve the browser CSV as downloaded. The accompanying observations document where gameplay evidence came from. Three blank rating cells indicate that the player did not save scores.

When the organizer relays a participant’s actual ratings directly, record them with their source in `human/retests/participant-reported-ratings.json`. The browser CSV remains the verbatim website export. The normalized follow-up table includes the source for each set of scores.

Copy names-private-template.txt to a private location outside the shared project and enter the six participant names there. Submit the six lines directly to the private official form. Avoid putting a filled-in name sheet, messages, or email addresses in source control or public evidence.

The browser shows A/B only. The organizer key is Water Sort A original, Gem Match B original, 2048 B original, Retroban A original. The other label is the modified version. The shared assignment seed is 20261209. For each game independently, three of six codes were assigned A first by random sampling; each person's four-game order was randomly permuted. See assignments.csv and analysis/assign.py. A missing slot stays assigned to its original code, game and version.

Run `python analysis/analyze.py` from the project directory to rebuild the English report and all summary tables. The program also accepts explicit input and output paths; see `python analysis/analyze.py --help`. Public reporting uses codes and aggregate results only. Eligibility and names require organizer confirmation.

Participant P04 was offered Chinese instructions, game interfaces and rating questions for both versions on December 9. The other five participant codes use English. The original assignment, scoring scale, and saved responses are preserved. P04's CSV has optional first-launch, last-launch and rating language fields. A blank entry indicates that the event has no recorded language. Previously completed plays are retained. Language may affect how people understand the instructions and rating labels, particularly for the two games whose modification changes written instructions.
