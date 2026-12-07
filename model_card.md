# Model card: Halden complaint router

*Prototype, December 2026. The figures with coordinators are estimates.*

## Intended use

Routing English-language consumer complaints to one of Halden's eight desks with TF-IDF and logistic regression
(balanced class weights, `B1-balanced-weights`). Complaints it is at least 50% sure about go straight to a desk;
coordinators route the rest and can move any complaint.

## Data

16,000 public CFPB complaints (September 2023 to March 2024, personal details masked), labelled with the product the
consumer chose. Rechecked on 2,000 complaints from late 2025.

## How well it works

Alone it misroutes 162 complaints per 1,000 (84% accuracy, macro-F1 0.75). It is confident on 73% and right on 92%
of those, so with coordinators taking the rest, misroutes should fall to 59–86 per 1,000. Accuracy held at 85% in
late 2025.

## Where it goes wrong

Small desks suffer most: only 46% of Other lending complaints reach their desk (29% in late 2025), and 17% of
late-2025 Cards complaints went to Bank and transfers. A complaint naming no product is close to a guess. The setup
beats the model alone only if coordinators get over 62% of the hard cases right, which I haven't measured.

## Never use it to

Decide anything about a customer's case, such as a refund, credit or fraud. Don't rank customers by its confidence,
route without the confidence rule, or use it on other languages or products without retesting. Retrain it when the
unsure share or the desk mix moves.
