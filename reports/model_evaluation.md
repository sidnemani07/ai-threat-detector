# Model evaluation

## Results on the held-out test set

| model | accuracy | precision | recall | f1 | false_positive_rate | false_negative_rate |
| --- | --- | --- | --- | --- | --- | --- |
| Baseline (always benign) | 0.8346 | nan | 0.0 | 0.0 | 0.0 | 1.0 |
| Logistic Regression | 0.958 | 0.8826 | 0.8603 | 0.8713 | 0.0227 | 0.1397 |
| Random Forest | 0.9987 | 0.9971 | 0.9948 | 0.996 | 0.0006 | 0.0052 |

## Selected model

**Random Forest**, chosen as the model with the highest recall among those
with a false-positive rate of at most 1%.

## Leakage checks

- Test rows duplicated in training: 4.23%
- Top feature: Packet Length Std
- (Write here what the three leakage checks showed.)

## Limitations

These results are likely more optimistic than real-world performance would be. The Random Forest reached 99.87% accuracy, 0.9948 recall and a 0.06% false-positive rate. Scores this high on CIC-IDS2017 are common, and I treat them as a prompt to look for weaknesses in the experiment, not as proof the problem is solved.

**1. Random split and overlap between train and test.**
Flows were shuffled randomly into train and test, so near-identical flows from the same attack or session can appear in both. 4.23% of test rows have a feature-identical match in the training data (rounded to 3 decimal places). The test therefore partly measures memorisation. As a harder check, I trained on all capture files except one and tested on the held-out file. Recall was **[fill in: Cell 12 range]**, compared with 0.9948 on the random split. **[fill in: one sentence on what the drop means]**

**2. Possible reliance on a single feature.**
The most important feature was Packet Length Std. Retraining without it changed **[fill in: metric]** from **[fill in]** to **[fill in]**. **[fill in: whether performance depended on this one feature]**

**3. Age and artificial nature of the dataset.**
CIC-IDS2017 was recorded in a controlled lab in 2017, with simulated users and attacks run by the researchers. Real networks are noisier, and current attack techniques differ. Results here may not transfer to live traffic.

**4. Label quality.**
Published work has found labelling and flow-construction errors in this dataset. Some labels are probably wrong, which limits how far any score can be trusted.

**5. Binary labels hide rare attack types.**
The model only predicts attack or benign. Overall metrics are dominated by common traffic, so rare attack types with few examples could be missed without much effect on the totals. I did not evaluate per-attack-type performance.

**6. One split, one model-selection step.**
Results come from a single split. I chose the model using the same test set I report on, tuned very little, and did not use cross-validation, so the numbers carry no confidence intervals. A different seed could move them slightly.

**7. Fixed decision threshold.**
The model flags traffic at the default 50% probability. I did not explore how moving the threshold trades false alarms against missed attacks.

**8. False positives scale with traffic volume.**
A 0.06% false-positive rate sounds negligible, but it means about 600 false alerts per million benign flows. The Logistic Regression's 2.27% would mean about 22,700. On a busy network, even the better figure could overwhelm analysts.

**9. Offline, flow-based detection.**
The model scores completed flows, so it detects attacks after the fact rather than in real time. It cannot inspect encrypted payloads, would degrade as attacker behaviour changes, and has not been tested against traffic crafted to evade it.