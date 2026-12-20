# Responsible AI Notes

This document describes the limits, risks and appropriate use of the AI Threat
Detector, a machine learning model that classifies network flows as Normal or
Attack. It is a learning and portfolio project, **not** a production security tool.

## 1. What the model does and does not do

- **Does:** scores a single network flow (summary statistics such as packet sizes,
  durations and counts) and returns Normal or Attack with a probability.
- **Does not:** identify the type of attack, inspect packet contents, explain its
  decision to an analyst, take action on traffic automatically, or reliably
  detect attack types it was not trained on (see sections 2 and 4).
- **Intended use:** demonstrating an end-to-end machine learning workflow (data
  cleaning, model comparison, API, dashboard, tests and containerisation) on
  public research data.
- **Not intended for:** protecting a real network, blocking traffic automatically,
  or making decisions about individual people.

## 2. Performance summary

| Model | Recall | Precision | F1 | False-positive rate |
| --- | --- | --- | --- | --- |
| Baseline (always "benign") | 0.0000 | n/a | 0.0000 | 0.0000 |
| Logistic Regression | 0.8603 | 0.8826 | 0.8713 | 0.0227 |
| Random Forest (selected) | 0.9948 | 0.9971 | 0.9960 | 0.0006 |

The baseline reached 83.46% accuracy while catching no attacks at all, which is
why accuracy alone was not used to judge the models. The Random Forest was
selected by a rule set in advance: the highest recall among models with a
false-positive rate of at most 1%. Only the Random Forest met that limit.

**These numbers need careful reading.** They come from a random split, so the
test set contains the same kinds of attack as the training set, and 4.23% of
test rows have a feature-identical match in the training data. In a harder test,
a forest was trained on all capture files except one and tested on the file it
had not seen. In this dataset the attack types are concentrated in particular
capture files, so holding a file out removes whole attack types from training.
Recall on the held-out file was below 1% for six of the seven files containing
attacks, and 63.5% for DDoS, the exception. The false-positive rate stayed below
0.5% on every file. This check used a smaller forest (50 trees, at most 200,000
training rows), and the Infiltration file contains only 36 attack flows, so that
individual result is very uncertain. Overall, the model recognises the attack
types it was trained on but largely fails to detect attack types it has not seen.

## 3. False positives and false negatives

### False positives (normal traffic flagged as an attack)

- The selected model's false-positive rate is 0.06%, about 600 false alerts per
  million normal flows. The Logistic Regression's 2.27% would be about 22,700.
- Illustration: a network producing 10 million normal flows a day would see
  roughly 6,000 false alerts a day from the selected model. Even a small rate
  produces a large volume at network scale.
- Why it matters: analysts have limited time, and a stream of false alerts leads
  to alert fatigue, where real alerts get ignored. If alerts ever triggered
  automatic blocking, false positives could also disrupt legitimate users.

### False negatives (attacks the model misses)

- Recall of 99.5% means about 5 missed attacks per 1,000 on the random split. The
  Logistic Regression would miss about 140 per 1,000.
- Why it matters: a missed attack can mean a breach goes unnoticed, and the model
  gives no signal that it missed something.
- Recall was not broken down by attack type on the random split. The
  held-out-file test (section 2) shows that attacks unlike anything in the
  training data are mostly missed, and that unfamiliar traffic is classified as
  benign. Rare attack types, such as Infiltration, are especially hard to
  evaluate because there are so few examples.

### The trade-off

The model flags a flow as an attack when its predicted probability is 0.5 or
higher. Lowering that threshold would catch more attacks but raise false alarms,
and raising it would do the opposite. I did not tune the threshold. I chose
between models by capping the false-positive rate at 1%, because false alarms are
what make a detector unusable in practice.

## 4. Dataset and evaluation limitations

- **Age and origin:** CIC-IDS2017 was recorded in a lab in 2017 with simulated
  users and attacks run by the researchers. Real networks are noisier, and
  current attack techniques differ.
- **Label quality:** published research has found labelling and flow-construction
  errors in this dataset, so some training and test labels are probably wrong.
- **Overlap between train and test:** 4.23% of test rows have a feature-identical
  match (rounded to 3 decimal places) in the training data, so the test is
  partly easier than a truly fresh one.
- **Reliance on particular features:** the most important feature in the Random
  Forest was Packet Length Std, at roughly 8% of total importance. Importance was
  spread across many closely related packet-length features, with the top nine
  accounting for about half of the total, and Destination Port ranked tenth at
  about 2.5%. When Packet Length Std was removed and a smaller forest retrained
  (50 trees, 300,000 training rows), recall was unchanged (0.9921 with all
  features, 0.9922 without) and so were F1 (0.9943) and the false-positive rate
  (0.0007). The model therefore does not depend on this single feature, but this
  is partly because the other packet-length features carry much of the same
  information. It does not rule out reliance on packet-size patterns specific to
  the attack tools used in this dataset.
- **Unseen attack types:** in a leave-one-capture-file-out test, recall fell from
  0.9948 on the random split to under 1% on six of the seven attack files (DDoS
  was the exception at 63.5%), while false positives stayed below 0.5%.
  Unfamiliar traffic is therefore mostly classified as benign. The model should
  be treated as a detector of known attack types, not as protection against novel
  attacks.
- **Single split, no cross-validation:** results come from one split. I also
  picked the model using the same test set I report on, so the numbers are
  slightly flattering and carry no confidence intervals.
- **Per-type results:** recall was not broken down by attack type on the random
  split. The held-out-file results give a per-file view only, and some attack
  types have very few examples.
- **Binary labels:** all attack types were collapsed into a single "attack" class.

## 5. Privacy and security

- **Data used:** flow statistics (sizes, timings and counts) and the destination
  port. The feature names contain no IP addresses. Only public research data and
  a small sample file are used.
- **Why flow metadata still matters:** even without packet contents, patterns of
  who talks to what, when and how much can reveal user behaviour. A real
  deployment would need access controls, retention limits and a clear policy on
  who can see the data.
- **API security:** the API has no authentication or rate limiting. A real
  deployment would need both, plus request logging.
- **Model file:** the model is stored with joblib, which can execute code when
  loaded. Model files should only be loaded from sources you trust.
- **Adversaries:** an attacker who understands the model could craft traffic to
  evade it. The model has not been tested against deliberate evasion.
- **Deployment:** the API runs in a Docker container locally.

## 6. Bias and fairness

The concern here is less about demographic groups and more about whose "normal"
the model learned.

- The model learned what normal traffic looks like from one lab's simulated
  users. Legitimate but unusual behaviour may be flagged more often, for example
  an administrator running a network scanning tool, backup or replication jobs
  with unusual traffic patterns, or applications that were not part of the
  original recording.
- Networks that differ from the lab setup may see more false positives. That cost
  would fall hardest on organisations with the least analyst time to investigate
  alerts.

## 7. Human oversight

- A probability is not proof. Predictions can be wrong in both directions, and
  the dashboard states that a human should verify alerts.
- The model should **prioritise alerts for a human analyst**, not block traffic or
  take action on its own.
- Before acting on an alert, an analyst should check other evidence, such as other
  logs, what the host is normally used for, and whether the traffic matches
  known legitimate activity.

## 8. Before any real-world use I would

1. Evaluate on recent, realistic traffic from the target network.
2. Report performance per attack type, not just overall.
3. Tune the decision threshold with the people who would handle the alerts.
4. Use a separate validation set and cross-validation for model selection.
5. Add authentication, logging, and monitoring for model drift as attacker
   behaviour and normal traffic change over time.
6. Test with splits that hold out attack types or time periods, and consider
   anomaly detection for attacks the model has not seen.

## 9. Summary

The model performs very well at recognising attack types it was trained on, but
tests on held-out capture files show it largely fails to detect attack types it
has not seen. Its low false-positive rate would still produce many false alerts
at network scale. It should only ever act as an aid that helps a human analyst
decide what to look at first.