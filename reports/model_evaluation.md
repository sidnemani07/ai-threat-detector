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

(Write this yourself: what could make these results look better than reality?)
