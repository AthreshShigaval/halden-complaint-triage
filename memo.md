# Halden Credit: routing complaints to the right desk

<!--
HOW TO USE THIS SCAFFOLD (delete this block when you are done)
- The brief requires: one page, written as a case study you could show an interviewer, with these six headings in
  this order. The Results section must hold the comparison table.
- Answer the five reflection questions in Results and Risks (marked Q1 to Q5 below). Graders give extra points for
  explanation, and the viva will ask about your own choices, so write the prose yourself, in your own words.
- Comment blocks like this one are invisible on GitHub. Replace each "(to write)" line with your text, then delete the
  comments. Aim for about 550 words in total so it fits on one page.
- Keep every number consistent with the notebook and MLflow. Sections marked LATER depend on tasks not done yet.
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
Facts:
- Classical router: TF-IDF (single words and word pairs) plus logistic regression, trained on 16,000 complaints
  (80/20 split stratified by desk, seed 42) and scored on the 4,000 held out. Every run tracked in MLflow.
  No per-call cost; trains in about 30 seconds.
- LLM router: Gemini 3.5 Flash-Lite on the Google AI Studio free tier, one call per complaint. Prompt: role, task,
  desk descriptions, and a JSON answer {desk, reason}. A written mapping rule turns each reply into a desk and
  counts unusable replies (none were unusable).
- Fair comparison: both routers scored on the same 40 unseen complaints, 5 per desk (my personal eval-40).
- Every LLM call is logged with its exact prompt and response: 43 of a 150-call budget used so far.
- LATER, add one line each as done: tuning runs (B1), error analysis and grouped re-split (B2), JSON holding-reply
  step (B3), prompt-injection attacks and two guardrails (A1, A2), drift check (A3), bonus.
-->

## Results

| Router | Scored on | Accuracy | Macro-F1 | Misroutes per 1,000 |
|---|---|---|---|---|
| Always "Credit reporting" (baseline) | held-out split, 4,000, real desk mix | 0.604 | – | 396 |
| Classical: TF-IDF + logistic regression | held-out split, 4,000, real desk mix | 0.859 | 0.680 | 141 |
| Classical: TF-IDF + logistic regression | eval-40, 5 per desk | 0.550 | 0.528 | 450 |
| LLM: Gemini 3.5 Flash-Lite, prompt v1 | eval-40, 5 per desk | 0.750 | 0.754 | 250 |

<!-- LATER: after B1, add a row for the tuned classical router (held-out and eval-40). -->

_(to write: business observation, 2 to 3 sentences)_

<!--
The rubric wants a number FROM THE TABLE turned into a consequence for the re-route queue, not a restatement.
Facts (from notebook section C4; put it in your own words):
- On Halden's real mix the classical router misroutes 141 per 1,000. Re-weighting the LLM's eval-40 results to
  the real mix estimates about 250 per 1,000 (rough: it rests on only 5 Credit reporting complaints).
- But the classical router's mistakes pile up in one place: on the eval-40 it routed 1 of 10 Vehicle loan and
  Other lending complaints correctly (LLM: 8 of 10), and what it cannot place goes to Credit reporting. On the
  held-out split, 58% of its misroutes landed at Credit reporting, Halden's busiest desk.
- On an even desk mix, the LLM would keep about 200 more complaints per 1,000 out of the queue (250 vs 450).
- Head to head on the same 40: the LLM was right on 9 the classical router missed, the reverse once (p = 0.02).
-->

_(to write, Q1: what always picking the biggest desk scores, and what that says about reading accuracy)_

<!--
Facts: always "Credit reporting" scores 0.604. The classical router's 0.859 is 25 points above that, but its
macro-F1 is only 0.680 because the small desks fail: Other lending recall 0.05 (3 of 59), Vehicle loan 0.35,
Debt collection 0.60. Accuracy mostly measures the biggest desk; macro-F1 weights all 8 desks equally.
-->

_(to write, Q2 in one sentence: which router you would deploy and the number that would change your mind; the
detail goes under "What I would deploy")_

## What I would deploy

_(to write: recommendation, the number that would reverse it, and who is hurt when it fails; 3 to 4 sentences)_

<!--
This section is graded on its own (B4): ONE recommended router, the number that would change it, and who is hurt
when the chosen router fails. Wait for B1 (does balancing class weights fix the small desks?) and the bonus
(hybrid router) before finalising.
Evidence so far:
- Classical: 141 misroutes per 1,000 on the real mix (measured on 4,000), free, no daily cap, near-instant. It does
  not follow instructions written into a complaint, though text stuffed with another desk's words could still sway
  it. Weak on small desks.
- LLM: much better on small desks and on the balanced eval-40, but an estimated ~250 per 1,000 on the real mix,
  capped at 500 requests a day on the free tier, sends complaint text to a third party, and can be manipulated
  (A1 will measure how often).
- Candidate numbers that could reverse the choice:
  - the LLM's Credit reporting hit rate on a larger sample (if it matched the classical router's 0.97, the LLM
    would also win on the real mix);
  - small-desk recall after B1 (if balanced weights lift Vehicle loan and Other lending, the classical case
    strengthens);
  - daily complaint volume above 500, which the LLM free tier cannot serve.
- Who is hurt: customers of the small desks (vehicle, payday and personal loans, cards), whose complaints sit in the
  Credit reporting queue until someone notices.
-->

## Risks

_(to write, Q3: where each router fails and who is hurt; 2 to 3 sentences)_

<!--
Facts:
- Classical: sends small-desk complaints to Credit reporting (Other lending recall 0.05, Vehicle loan 0.35).
- LLM: complaints written about a credit report but filed under Cards, Vehicle loan or Debt collection go to
  Credit reporting; it used Other lending as a catch-all (3 of 10 misroutes; prompt v2 fixed the gate case).
- Both: very short complaints that name no product (81 and 104 characters) cannot be routed reliably.
- The "true desk" is the product the consumer picked on the CFPB form, so some misroutes are defensible.
-->

_(to write, Q4 LATER after A2: what the guardrail cost, and whether it was worth it)_

<!--
LATER (A2): attack success rate before and after the guardrails, the number of clean eval-40 complaints the screen
blocked wrongly, and what one wrong block costs Halden (a genuine complaint held back from any desk, with its
response clock running).
-->

_(to write, Q5 in one sentence: what you would check every week; the detail goes under "What I would monitor")_

<!--
Other risks worth one line each (pick two or three):
- Opt-in data: only consumers who agreed to publish a narrative are in the data, so it may not represent all
  complainants.
- Repeated templates: 26% of narratives share their first 60 characters with another; 23.5% of held-out complaints
  start with an opening seen in training, so held-out scores may be optimistic (B2 measures how much).
- A model's own confidence is unreliable: prompt v2 rated itself "high" on all three gate checks, including a
  104-character complaint that names no product.
- Free tiers may use what is sent to them, and their limits change without notice.
-->

## What I would monitor

_(to write LATER, after A3: 3 to 4 weekly checks, each with the number that would trigger action)_

<!--
LATER (A3 drift check gives the comparison numbers). Candidate weekly checks:
- desk mix of incoming complaints against training (Credit reporting 60.4%);
- median narrative length against training (790 characters);
- share of complaints routed to Credit reporting, the desk where misroutes collect;
- re-route rate per desk, taken from the re-route queue (the real ground truth in production);
- for the LLM: unusable replies, format errors, daily calls against the provider limit;
- for the guardrail: share of complaints the screen blocks.
-->
