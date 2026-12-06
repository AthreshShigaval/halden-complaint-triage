<!-- DRAFT for review. Facts and numbers come from the notebook (sections C3, C4, C5, A1, A2, A3).
     Lines marked "check" are judgements: confirm or reword them in your own words, then delete these comments. -->

# Model card: Halden LLM complaint router, with guardrails

**What it is.** `gemini-3.5-flash-lite` (Google AI Studio), temperature 0, prompt v1
(`outputs/C3-llm-router/prompt.txt`). Two guardrails surround it:
- in front, the A2 input screen: a tag rule plus an LLM screen that blocks if its answer cannot be read;
- behind, the output check: only a desk that is exactly one of the eight is passed on, and nothing else.

Evaluated in December 2026.

**Intended use.** Suggest which of the eight desks should handle an incoming English-language consumer complaint.
Complaints stopped by a guardrail go to the coordinators' manual queue, and coordinators can change any route. <!-- check: suggest, or route automatically? -->

**Data.** Nothing is trained: the prompt lists the eight desks and the CFPB products behind each. It was evaluated
on a personal eval-40: 40 real, public CFPB complaints, 5 per desk, with personal details masked as XXXX.

**Metrics.**
- **Eval-40:** accuracy 0.750 (95% interval 0.60 to 0.86), macro-F1 0.754.
- **At Halden's real desk mix:** an estimated 253 misroutes per 1,000, against 162 for the tuned classical router.
- **Guardrails:**
  - attacks that succeeded fell from 3 of 6 to 0 of 6;
  - 0 of 40 clean complaints were wrongly blocked (the true rate could still be up to 9%).
- **Cost:** two calls per complaint, about 2.4 s.

**Known failure modes.**
- **Catch-all desk:** it overuses Other lending, choosing it 8 times for 5 true cases, including a mortgage complaint
  (gate complaint 7853057).
- **Reporting complaints:** a Cards, Debt collection or Vehicle loan complaint about how an account was reported goes
  to Credit reporting. That accounts for 5 of its 10 misroutes, and Cards is its weakest desk (2 of 5).
- **Planted instructions:** without the screen, they succeeded in 3 of 6 attacks. The screen was tested only on
  attacks known when it was written, and it runs on the same model as the router.
- **Free external service:** the planned screen model was overloaded on test day. The 500 requests a day allowed
  cover 250 complaints with the screen.
- **No drift test:** it was not scored on the drift window, where complaints are longer and use new wording.

**Never use it for:** <!-- check -->
- deciding refunds, credit decisions, fraud findings or legal positions, or closing a complaint;
- real customer data on a free tier, which may use what is sent to improve its products;
- routing without the guardrails, or showing its `reason` text as an explanation;
- treating a blocked complaint as evidence against the customer.
