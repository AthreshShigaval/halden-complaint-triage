# Model card: Halden complaint router

*Prototype, December 2026. The model's numbers come from 4,000 held-out complaints and 2,000 later ones. The figures
for the version with coordinators are estimates.*

## What it is

A classifier that reads a customer complaint and picks one of Halden's eight desks. It uses TF-IDF word features and
logistic regression with balanced class weights (`B1-balanced-weights`), trained on 16,000 complaints. When it is at
least 50% confident, the complaint goes straight to that desk. Otherwise a coordinator routes it by hand.

## Intended use

Routing incoming English-language consumer complaints about Halden's eight product areas, so most of them reach the
right queue without waiting for a person. Coordinators keep the hard cases and can move any complaint.

## Data

The model was trained on 20,000 real, public complaints from the US CFPB database (September 2023 to March 2024), with
personal details masked. A complaint's "correct" desk is the product the consumer picked when filing it. I checked
the model again on 2,000 complaints from November and December 2025.

## How well it works

- **On its own,** it sends 162 of every 1,000 complaints to the wrong desk (84% accuracy). Balancing the class
  weights made it fairer to the small desks, raising macro-F1 from 0.68 to 0.75.
- **The confidence rule:** the model is confident about 73% of complaints and gets 92% of those right. With
  coordinators taking the rest, misroutes should fall to between 59 and 86 per 1,000, depending on how accurate
  coordinators are.
- **On the late-2025 complaints it held up:** accuracy was 85%, the same 26% fell below the confidence line, and 93%
  of the rest were right.
- **No outside dependencies:** it costs nothing per complaint and needs no outside service. There is no prompt to
  manipulate, and it routed all six of my test attack complaints correctly.

## Where it goes wrong

- **Small desks:** Other lending is right less than half the time (46%, falling to 29% on late-2025 complaints), and
  Student loan slipped from 91% to 78%.
- **Overlapping desks:** a collection account on a credit report can go to either Credit reporting or Debt
  collection, and Cards complaints drift towards Bank and transfers (17% in late 2025).
- **Word counting:** the model only counts words, so padding a complaint with another desk's vocabulary can sway it,
  and a very short complaint that names no product is close to a guess.
- **Untested assumption:** I haven't measured how accurate coordinators are on the hard cases. The setup beats the
  model alone only if they get more than 62% of them right.

## Never use it to

- decide anything about a customer's case, such as a refund, a credit decision, a fraud finding, a legal position or
  closing the complaint;
- rank or judge customers by its confidence score, which only says how sure the model is about the desk;
- route without the confidence rule, or route complaints in other languages or about other products without
  retesting it;
- keep it running unchecked: retrain it when the share of unsure complaints or the desk mix starts to move.
