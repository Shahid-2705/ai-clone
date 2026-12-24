# Blinded profile evaluation

The evaluation compares a configured simulation with the same model using an empty profile. Each prompt starts two new conversations under the Personal role, with identical inference settings. The evaluation runs in a temporary database, without the workspace's previous messages, memories or documents.

## Prepare examples

Use [the synthetic input](../tests/fidelity-synthetic.json) as a format example. For a real evaluation save a private copy under .data, set origin to consented and confirm consent only if the participant has authorized both the profile and the examples. Remove names, access details, unrelated third parties and private identifiers.

Supply a short profile based on information available before the test period. Include 3–40 held-out cases. Each case has a prompt and the person's actual reference response. For a choice between A and B include the two options in the prompt and add the actual choice in the separate choice field. Omit choice for open-ended cases. Balance the order of choices. Include difficult trade-offs and cases where a generic answer might be wrong. Do not include the expected answer in the profile or the question. The reference and answer key are excluded from both inference requests.

## Run locally

From the project directory in PowerShell, with Ollama running, choose the input file and run the evaluation.

```powershell
.\.venv\Scripts\python.exe -m scripts.fidelity .data\participant.json
```

To reproduce the software check, substitute tests\fidelity-synthetic.json. The program creates a new .data\review-* directory. It contains the unencrypted prompts, reference responses and model outputs in review.html. Keep the directory private and delete it when no longer needed. Generation still passes through Ollama on the same computer.

## Score

An authorized reviewer who has not seen the key opens review.html locally. Each pair independently randomizes left and right. Score Voice, Priorities and Judgment separately using the person's actual reply as the reference. Use Tie if both match equally well and Neither when neither matches. Save ratings.json, then supply the ratings and matching review directory.

```powershell
.\.venv\Scripts\python.exe -m scripts.fidelity "$HOME\Downloads\ratings.json" --score .data\review-BATCH
```

Replace review-BATCH with the directory created for that batch. The scorer checks the batch ID and requires a rating for every criterion. It reports wins for each condition, ties and neither responses separately. Keep the key and summary hidden until ratings are final.

## Interpret

The automatic summary counts exact first-choice agreement. Ambiguous or missing choices count as misses. The word-count statistic measures brevity only. Neither is a psychological measure. Look for improvement over the baseline, disagreement between raters, and errors on specific cases. A tie with the baseline is no evidence of a personalization benefit. Report participant results only with their consent. The bundled dataset represents a fictional participant and cannot measure the user's personality.
