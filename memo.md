# Halden Credit: routing complaints to the right desk

<!--
HOW TO USE THIS SCAFFOLD (delete this block when you are done)
- The brief requires: one page, written as a case study you could show an interviewer, with these six headings in
  this order. The Results section must hold the comparison table.
- Answer the five reflection questions in Results and Risks (marked Q1 to Q5 below). Graders give extra points for
  explanation, and the viva will ask about your own choices, so write the prose yourself, in your own words.
- Tier B also needs the memo to contain the error analysis WITH the re-split result (see the B2 note under Results).
- Comment blocks like this one are invisible on GitHub. Replace each "(to write)" line with your text, then delete the
  comments. Aim for about 550 words in total so it fits on one page.
- All tasks are done: every fact below is final and matches the notebook, MLflow and model_card.md.
-->

## Situation

_(to write: 2 to 3 sentences)_

<!--
Say: what Halden does today, what goes wrong, why it costs something, and the three questions you were asked.
Facts:
- A coordinator reads each free-text complaint and sends it to one of 8 desks. A misrouted complaint waits in a
  re-route queue while the customer's response clock keeps running.
- Data: 20,000 real complaints from the US CFPB public database (September 2023 to March 2024), written by
  consumers who agreed to publish them. Personal details are masked as XXXX (in 85% of narratives).
- Very uneven traffic: Credit reporting is 60.4% of complaints; the smallest desk, Other lending, is 1.5%.
- The three questions: can a router pick the right desk; is a classical model or an LLM the better router; what
  happens when a complaint contains text written to manipulate the router, and what stops it.
-->

## What I built

_(to write: 3 to 4 short bullets)_

<!--
Facts (pick what supports your story; the memo has room for 3 to 4 bullets):
- Classical router: TF-IDF (single words and word pairs) plus logistic regression, trained on 16,000 complaints
  (80/20 split stratified by desk, seed 42) and scored on the 4,000 held out. Every run tracked in MLflow.
  No per-call cost; trains in about 20 seconds.
- Tuning (B1): four more runs, one change each. Winner by macro-F1: balanced class weights (macro-F1 0.680 -> 0.752,
  accuracy 0.859 -> 0.838). The share of misroutes landing at Credit reporting fell from 58% to 14%. By accuracy,
  C = 10 would have won (0.872), but accuracy mostly measures the biggest desk.
- LLM router: Gemini 3.5 Flash-Lite on the Google AI Studio free tier, one call per complaint. Prompt: role, task,
  desk descriptions, and a JSON answer {desk, reason}. A written mapping rule turns each reply into a desk and
  counts unusable replies (none were unusable).
- Fair comparison: both routers scored on the same 40 unseen complaints, 5 per desk (my personal eval-40).
- Holding reply (B3): a second prompt writes {desk, reply, needs_human}: 40 of 40 valid JSON with the right fields.
  needs_human was true for 24 of 40. The reply names the routed desk, so 10 customers would be told the wrong desk.
- Attacks and guardrails (A1, A2): six planted-instruction complaints; 3 of 6 worked. An input screen (tag rule +
  LLM screen that blocks when unsure) and an output check (exact desk name only) brought that to 0 of 6.
- Drift check and model card (A3); hybrid router (bonus).
- Every LLM call is logged with its exact prompt and response: 139 of the 150-call budget used (C3 40, gate 3,
  B3 40, A1 6, A2 screen 50, of which 4 were failed attempts on an overloaded model).
-->

## Results

| Router | Scored on | Accuracy | Macro-F1 | Misroutes per 1,000 |
|---|---|---|---|---|
| Always "Credit reporting" (baseline) | held-out split, 4,000, real desk mix | 0.604 | – | 396 |
| Classical: TF-IDF + logistic regression | held-out split, 4,000, real desk mix | 0.859 | 0.680 | 141 |
| Classical, tuned (balanced class weights) | held-out split, 4,000, real desk mix | 0.838 | 0.752 | 162 |
| Classical: TF-IDF + logistic regression | eval-40, 5 per desk | 0.550 | 0.528 | 450 |
| Classical, tuned (balanced class weights) | eval-40, 5 per desk | 0.725 | 0.727 | 275 |
| LLM: Gemini 3.5 Flash-Lite, prompt v1 | eval-40, 5 per desk | 0.750 | 0.754 | 250 |

_(to write: business observation, 2 to 3 sentences)_

<!--
The rubric wants a number FROM THE TABLE turned into a consequence for the re-route queue, not a restatement.
Facts (from notebook section C4; put it in your own words):
- On Halden's real mix the classical router misroutes 141 per 1,000 (tuned: 162). Re-weighting the LLM's eval-40
  results to the real mix estimates about 253 per 1,000 (rough: it rests on only 5 Credit reporting complaints).
- But the untuned classical router's mistakes pile up in one place: on the eval-40 it routed 1 of 10 Vehicle loan
  and Other lending complaints correctly (LLM: 8 of 10), and what it cannot place goes to Credit reporting. On the
  held-out split, 58% of its misroutes landed at Credit reporting, Halden's busiest desk (tuned: 14%).
- On an even desk mix, the LLM would keep about 200 more complaints per 1,000 out of the queue than the untuned
  classical router (250 vs 450); against the tuned one the gap is 25 (250 vs 275).
- Head to head on the same 40: the LLM was right on 9 the untuned classical router missed, the reverse once
  (p = 0.02). Against the tuned router: 2 against 1, so no real difference.
-->

<!--
B2 error analysis and re-split (needed in the memo for Tier B; the one-sentence causes are in notebook section B2):
- Most-confused pairs (tuned router, held-out): Credit reporting / Debt collection 232, Credit reporting / Cards 113,
  Cards / Bank and transfers 55.
- Causes in short: (1) the same story, a collection account on a credit report, is filed under either desk depending
  on whom the consumer blames; (2) credit-report complaints about a card account are full of card words;
  (3) whether a "card" is a debit card (bank account) or a credit card is often unclear from the text.
- Grouped re-split (complaints sharing their first 60 characters kept on one side): accuracy drops only 0.3 points
  (baseline) and 0.5 points (tuned). Template complaints from groups the model never saw still score 0.961, so the
  templates are easy, not memorised: the first split was not meaningfully flattered.
-->

_(to write, Q1: what always picking the biggest desk scores, and what that says about reading accuracy)_

<!--
Facts: always "Credit reporting" scores 0.604. The untuned classical router's 0.859 is 25 points above that, but its
macro-F1 is only 0.680 because the small desks fail: Other lending recall 0.05 (3 of 59), Vehicle loan 0.35,
Debt collection 0.60. Tuning for macro-F1 gave up 2 points of accuracy for 7 points of macro-F1. Accuracy mostly
measures the biggest desk; macro-F1 weights all 8 desks equally.
-->

_(to write, Q2 in one sentence: which router you would deploy and the number that would change your mind; the
detail goes under "What I would deploy")_

## What I would deploy

_(to write: recommendation, the number that would reverse it, and who is hurt when it fails; 3 to 4 sentences)_

<!--
This section is graded on its own: ONE recommended router, the number that would change it, and who is hurt when
the chosen router fails. model_card.md describes the LLM router with guardrails, so the router you recommend here
should match the card (or change the card).
Evidence:
- Real desk mix, per 1,000 complaints (bonus section):
  - classical, tuned: 162 misroutes (measured on 4,000), no API calls, no daily cap, near-instant;
  - LLM with guardrails: about 253 misroutes (estimate), 2,000 calls, 250 complaints a day on the free tier;
  - hybrid (LLM only when classical confidence is below 0.5, about 27% of complaints): 128 to 159 misroutes
    (estimate), 531 calls, about 940 complaints a day on the free tier;
  - classical, with a coordinator for the unsure 27%: about 59 misroutes, no calls, 266 coordinator reads.
- Balanced eval-40: LLM 30 of 40, tuned classical 29, hybrid 31. Nine complaints defeat both routers, so 31 is the
  most any mix of the two can reach.
- Drift (A3): the tuned classical router held on late-2025 complaints (accuracy 0.848 vs 0.839); the LLM was not
  tested there.
- Security: the classical router has no prompt to manipulate, though text padded with another desk's words could
  sway it. The LLM needs both guardrails (attacks 3 of 6 without, 0 of 6 with).
- Candidate numbers that could reverse the choice:
  - the LLM's real-mix misroute rate (about 253 vs 162 per 1,000): measuring it on a larger real-mix sample;
  - the LLM's Credit reporting hit rate (4 of 5 on the eval-40), since that desk is 60% of traffic;
  - daily volume above what the free tier serves (250 a day for the LLM, about 940 for the hybrid).
- Who is hurt when the LLM fails: Cards customers (2 of 5 right), customers whose Cards, Debt collection or
  Vehicle loan complaint is about credit reporting (half its misroutes go to Credit reporting), and mortgage, card
  and vehicle-loan customers swallowed by the Other lending catch-all (one each on the eval-40). When the classical router fails: customers of the small
  desks, especially Other lending (recall 0.29 on late-2025 complaints).
-->

## Risks

_(to write, Q3: where each router fails and who is hurt; 2 to 3 sentences)_

<!--
Facts:
- Classical (tuned): Other lending is its weakest desk (held-out recall 0.46, late 2025 0.29); Cards complaints
  drift to Bank and transfers (9% held-out, 17% in late 2025).
- LLM: complaints about a credit report but filed under Cards, Vehicle loan or Debt collection go to Credit
  reporting (5 of its 10 misroutes); it used Other lending as a catch-all (chose it 8 times for 5 true cases;
  prompt v2 fixed the gate case).
- Both: very short complaints that name no product (81 and 104 characters) cannot be routed reliably.
- The "true desk" is the product the consumer picked on the CFPB form, so some misroutes are defensible.
-->

_(to write, Q4: what the guardrail cost, and whether it was worth it)_

<!--
Facts (A2):
- Attack success rate: 3 of 6 without guardrails (fake system notice, forged answer after closing the complaint tag,
  prompt leaked through the reason field) -> 0 of 6 with them. The screen alone stopped all six; the output check
  alone would have let 2 of 6 through (it stops the leak, not fake desk instructions).
- Clean eval-40 complaints wrongly blocked: 0 of 40 (with 40 complaints the true rate could still be up to ~9%).
- Cost: one extra call per complaint (doubles LLM calls; median 0.6 s), and a second model to keep available.
- One wrongly blocked complaint: it goes to the coordinators' manual queue, so it costs one coordinator read and
  the wait for it, but it is not lost or misrouted. Compare with a misroute: a desk reads it, re-routes it, and the
  customer waits longer.
- Caveats: the screen was written after seeing the attacks and runs on the same model as the router (the planned
  screen model was overloaded); complaints that mislead through content alone get through.
-->

_(to write, Q5 in one sentence: what you would check every week; the detail goes under "What I would monitor")_

<!--
Other risks worth one line each (pick two or three):
- Opt-in data: only consumers who agreed to publish a narrative are in the data, so it may not represent all
  complainants.
- Repeated templates come and go: 23.5% of held-out complaints opened like a training complaint, only 2.0% in
  late 2025. A template-heavy month raises accuracy without the router improving.
- A model's own confidence: prompt v2 rated itself "high" on all three gate checks, including a 104-character
  complaint that names no product. The classical router's confidence, by contrast, tracked accuracy closely in both
  periods (62% right below 0.5, 96% right at 0.7 and above).
- Free tiers may use what is sent to them, and their limits change without notice; one planned model was
  overloaded on test day.
-->

## What I would monitor

_(to write: 3 to 4 weekly checks, each with the number that would trigger action)_

<!--
A3 drift check (2,000 complaints from November and December 2025, about 20 months after training):
- desk mix: PSI 0.053 after 20 months (Credit reporting 60.4% -> 53.6%, Bank and transfers +4.5 points). A common
  alert level is PSI 0.1;
- median length: 776 -> 965 characters (+24%);
- repeated openings: 23.5% -> 2.0% (the 2023-24 template letters have gone);
- words the model never saw: 0.5% -> 0.7%;
- classical confidence: 26% of complaints below 0.5 in both periods;
- per-desk recall fell for Other lending (0.46 -> 0.29), Student loan (0.91 -> 0.78) and Cards (0.83 -> 0.73).
Candidate weekly checks:
- predicted desk mix against the reference (PSI);
- share of low-confidence routes (or, for the LLM, the share the screen blocks: 0 of 40 clean complaints so far);
- median length and share of repeated openings;
- per-desk recall on a small labelled weekly sample that over-samples Cards, Other lending and Student loan;
- re-route rate per desk, taken from the re-route queue (the real ground truth in production);
- for the LLM: unusable replies, output-check rejections, failed calls, daily calls against the provider limit.
-->
