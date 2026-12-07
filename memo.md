# Halden Credit: routing complaints to the right desk

## Situation

A coordinator at Halden reads every complaint and sends it to one of eight desks. A complaint sent to the wrong desk
waits in a re-route queue while the customer's clock keeps running. I was asked three things:
- could a model do the routing?
- would a classical model or an LLM do it better?
- what happens when a complaint is written to fool the router?

I used 20,000 real CFPB complaints from 2023–24. Six in ten are about credit reporting.

## What I built

I trained a classical router (TF-IDF and logistic regression) on 16,000 complaints and tested it on 4,000, tracking
every run in MLflow. Balanced class weights did best of four one-change experiments. I compared it with Gemini 3.5
Flash-Lite on the same 40 unseen complaints, five per desk. I also built:
- a JSON holding-reply step;
- six injection attacks with two guardrails;
- a drift check;
- a hybrid router.

All of it used 139 of 150 allowed calls.

## Results

| Router | Scored on | Accuracy | Macro-F1 | Misroutes per 1,000 |
|---|---|---|---|---|
| Always "Credit reporting" (baseline) | held-out split, 4,000, real desk mix | 0.604 | – | 396 |
| Classical: TF-IDF + logistic regression | held-out split, 4,000, real desk mix | 0.859 | 0.680 | 141 |
| Classical, tuned (balanced class weights) | held-out split, 4,000, real desk mix | 0.838 | 0.752 | 162 |
| Classical: TF-IDF + logistic regression | eval-40, 5 per desk | 0.550 | 0.528 | 450 |
| Classical, tuned (balanced class weights) | eval-40, 5 per desk | 0.725 | 0.727 | 275 |
| LLM: Gemini 3.5 Flash-Lite, prompt v1 | eval-40, 5 per desk | 0.750 | 0.754 | 250 |

**The re-route queue.** The LLM wins on a balanced test (250 misroutes per 1,000 against 275). But at Halden's real
mix it would misroute about 253 against the tuned router's 162, roughly 90 more complaints per 1,000 in the queue.

**Reading accuracy.** A router that always says "Credit reporting" is right 60.4% of the time. My first classifier's
0.859 hid an Other lending recall of just 5%. So I chose models on macro-F1, which weighs every desk equally, giving
up 2 points of accuracy for 7 of macro-F1.

**Where the router gets confused.** Most errors come from three pairs:
- Credit reporting and Debt collection: the same collection account is filed under whoever the customer blames;
- Credit reporting and Cards: credit-report complaints about a card are full of card words;
- Cards and Bank and transfers: complaints often don't say whether a card is debit or credit.

Keeping repeated openings on one side of the split cost only 0.3 to 0.5 points. The template letters are easy, but
the model had not memorised them.

**My recommendation** is the classical router with coordinators for the complaints it is unsure about. An LLM
misroute rate below 162 per 1,000 on the real mix would change my mind.

## What I would deploy

The tuned router handles every complaint it scores at 0.5 confidence or above: 73% of them, 92% correctly (93% on
late-2025 data). Coordinators route the rest. If they are 90 to 100% accurate, misroutes drop from 162 to between 86
and 59 per 1,000. Coordinators would read 266 complaints in 1,000 rather than all of them, and there would be no API
calls or prompt to attack. It only stops paying off if coordinators get fewer than 62% of the hard cases right, the
model's own score on them. Small-desk customers, especially Other lending, are hurt most when it fails.

## Risks

**Where each router fails.**
- **The classical router** misses small and overlapping desks. Other lending recall is 0.46, and 0.29 on late-2025
  complaints, and 17% of late-2025 Cards complaints went to Bank and transfers, so payday, personal-loan and card
  customers wait.
- **The LLM** treats Other lending as a catch-all and can be manipulated: three of my six attacks worked, one
  revealing its prompt.

**The guardrails.** An input screen and an exact-desk output check stopped all six attacks and blocked none of the
40 genuine complaints, for one extra call each. That is worth it for any LLM use, though I wrote the screen after
seeing the attacks. The classical router routed all six attacks correctly without either guardrail.

**What is still assumed.** I haven't measured coordinator accuracy on the hard cases, and the data covers only
consumers who chose to publish.

**Each week** I would check that incoming complaints and the model's confidence still match my test data.

## What I would monitor

- **Share of complaints below 0.5 confidence:** 26% today. Above 35%, retrain.
- **Predicted desk mix:** PSI 0.053 after 20 months. Above 0.1, investigate.
- **Per-desk recall:** on about 100 labelled complaints a week, with extra Other lending and Cards cases.
- **Re-route rate per desk, and a sample of coordinator decisions:** to test the 59 to 86 estimate.
