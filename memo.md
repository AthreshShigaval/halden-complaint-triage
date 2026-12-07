# Halden Credit: routing complaints to the right desk

## Situation

Halden routes every complaint to one of eight desks, and a misrouted one waits in a re-route queue while the
customer's clock runs. Using 20,000 real CFPB complaints, I tested whether a classical model or an LLM routes better,
and what stops text written to fool the router.

## What I built

I trained a TF-IDF and logistic-regression router on 16,000 complaints, tracked in MLflow, and compared it with
Gemini 3.5 Flash-Lite on 40 unseen complaints, five per desk. I also built a JSON reply step, six attacks, two
guardrails, a drift check and a hybrid router.

## Results

| Router | Scored on | Accuracy | Macro-F1 | Misroutes per 1,000 |
|---|---|---|---|---|
| Always "Credit reporting" | held-out 4,000, real mix | 0.604 | – | 396 |
| Classical | held-out 4,000, real mix | 0.859 | 0.680 | 141 |
| Classical, balanced weights | held-out 4,000, real mix | 0.838 | 0.752 | 162 |
| Classical, balanced weights | eval-40 | 0.725 | 0.727 | 275 |
| LLM: Gemini 3.5 Flash-Lite | eval-40 | 0.750 | 0.754 | 250 |

The LLM wins the balanced eval-40, 250 misroutes per 1,000 against 275. But at Halden's real mix I estimate it would
make about 253 against the tuned router's 162, so about 90 more complaints in every 1,000 would wait in the re-route
queue.

Accuracy flatters here. Always answering "Credit reporting" scores 60.4%, and my first model's 0.859 hid an Other
lending recall of 5%. So I tuned for macro-F1, which weighs every desk equally.

Most errors fall between Credit reporting and Debt collection (one collection account, two possible desks), Credit
reporting and Cards (card words in credit-report complaints), and Cards and Bank and transfers (debit or credit
unstated). Keeping repeated openings on one side of the split moved scores only 0.3 to 0.5 points, so the template
letters were easy, not memorised.

I recommend the tuned classical router, with coordinators for the complaints it is unsure about. An LLM below 162
misroutes per 1,000 on the real mix would change my mind.

## What I would deploy

Complaints the router scores at 0.5 confidence or above go straight to a desk: 73% of them, 92% correctly.
Coordinators route the other 266 in 1,000, and at 90 to 100% accuracy misroutes fall from 162 to 59–86 per 1,000. It
stops paying off only if they get under 62% of these hard cases right, which I haven't measured.

## Risks

The classical router fails small and overlapping desks. Other lending recall is 0.46 (0.29 on late-2025 data), so
payday and personal-loan customers wait, and card customers drift to Bank and transfers. The LLM uses Other lending as
a catch-all, stranding mortgage, card and vehicle-loan customers, and three of my six attacks fooled it.

An input screen and an exact-desk output check stopped all six attacks and blocked none of the 40 genuine complaints,
for one extra call each. A wrong block costs one coordinator's read. It is worth it for any LLM use, though I wrote
the screen after seeing the attacks. Each week I would check that incoming complaints and the model's confidence
still match my test data.

## What I would monitor

The share of complaints below 0.5 confidence (26% now, retrain above 35%), the predicted desk mix (PSI 0.053 after 20
months, investigate above 0.1), per-desk recall on about 100 labelled complaints a week, and re-route rates plus a
sample of coordinator decisions to test the 59–86 estimate.
