# Model card: Halden complaint router (LLM with guardrails)

*Prototype, December 2026. It was tested on only 40 complaints, so treat every number here as a first estimate.*

**What it does.** It reads a customer complaint and picks one of Halden's eight desks. The model is Google's
`gemini-3.5-flash-lite`, called once per complaint with a fixed prompt (prompt v1, temperature 0). Two checks surround
it:
- before the router sees a complaint, a screen stops any complaint that contains instructions aimed at the system;
- afterwards, an output check passes on nothing but an exact desk name.

**Intended use.** Suggesting a desk for incoming English-language complaints, so they reach the right queue sooner.
Coordinators stay in charge: they route anything the checks stop, and they can move any complaint.

**Data.** Nothing was trained. The prompt describes each desk and the CFPB products behind it. Testing used 40 real,
public complaints from the US CFPB database, five per desk, with personal details already masked.

**How well it works.**
- **On the test set:** 30 of the 40 complaints went to the right desk (75%). With only 40 complaints, the true rate
  could be anywhere from about 60% to 86%.
- **On Halden's real intake:** that intake is 60% credit reporting, not five complaints per desk. Reweighted to that
  mix, about 1 complaint in 4 would land at the wrong desk. The tuned classical model sends about 1 in 6 to the wrong
  desk.
- **Against attacks:** the screen stopped all six test attacks (three got through without it) and blocked none of
  the 40 genuine complaints.
- **Cost:** each complaint takes two API calls and about 2.4 seconds.

**Where it goes wrong.**
- **Catch-all desk:** it overuses Other lending, choosing it 8 times when only 5 complaints belonged there.
- **Reporting complaints:** a complaint about how an account was reported ends up at Credit reporting even when it
  belongs to another desk. That is half of its mistakes, and Cards suffers most (2 of 5 right).
- **Screen limits:** the screen was written after seeing the attacks, and it uses the same model as the router. It
  only catches text that reads like an instruction, so a complaint that misleads through its content alone gets
  through.
- **Free outside service:** the free quota of 500 requests a day covers about 250 complaints. The model first planned
  for the screen was overloaded on test day.
- **Recent complaints:** it was not tested on complaints from late 2025, which are longer and worded differently.

**Never use it to:**
- decide anything about the customer's case: refunds, credit decisions, fraud findings, legal positions, or closing
  the complaint;
- process real customer complaints on a free tier, which may use what it receives to improve its products;
- route complaints with the checks switched off, or show its free-text reason as an explanation;
- treat a blocked complaint as evidence against the customer. A block only means a person should route it.
