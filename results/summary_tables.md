## Automatic metrics
| Strategy | Lang | n | EM | Sim. | Hit@0.7 |
|---|---|---|---|---|---|
| Zero-shot | all | 30 | 0.20 | 0.74 | 0.63 |
| Zero-shot | java | 15 | 0.13 | 0.75 | 0.67 |
| Zero-shot | python | 15 | 0.27 | 0.73 | 0.60 |
| Few-shot | all | 30 | 0.23 | 0.71 | 0.53 |
| Few-shot | java | 15 | 0.20 | 0.69 | 0.53 |
| Few-shot | python | 15 | 0.27 | 0.72 | 0.53 |
| Summarise-then-name | all | 30 | 0.20 | 0.71 | 0.57 |
| Summarise-then-name | java | 15 | 0.20 | 0.74 | 0.60 |
| Summarise-then-name | python | 15 | 0.20 | 0.69 | 0.53 |

## Similarity at several thresholds (share of suggestions)
| Strategy | Median sim. | >=0.5 | >=0.6 | >=0.7 | >=0.8 | >=0.9 |
|---|---|---|---|---|---|---|
| Zero-shot | 0.83 | 0.77 | 0.70 | 0.63 | 0.57 | 0.27 |
| Few-shot | 0.76 | 0.73 | 0.63 | 0.53 | 0.47 | 0.30 |
| Summarise-then-name | 0.73 | 0.80 | 0.70 | 0.57 | 0.40 | 0.30 |

## Rater profile
- Education level: Graduate (4), working professional (2), Undergraduate (Bachelor’s student) (1), Graduate student (Master/PhD) (1)
- Major: Software Engineering (4), AI (1), Management Information Systems (1), Cybersecurity (1), Information Technology (1)
- Java skill: Advanced (4), Intermediate (4)
- Python skill: Advanced (5), Intermediate (3)

## Inter-rater reliability (Krippendorff's alpha, ordinal)
| clarity | purpose | accuracy |
|---|---|---|
| 0.24 | 0.25 | 0.20 |

## AI judge ratings (mean of clarity, purpose, accuracy)
| Source | Lang | n | AI judge mean (1-5) |
|---|---|---|---|
| Original | all | 30 | 4.06 |
| Original | java | 15 | 4.07 |
| Original | python | 15 | 4.04 |
| Zero-shot | all | 30 | 4.51 |
| Zero-shot | java | 15 | 4.53 |
| Zero-shot | python | 15 | 4.49 |
| Few-shot | all | 30 | 4.41 |
| Few-shot | java | 15 | 4.27 |
| Few-shot | python | 15 | 4.56 |
| Summarise-then-name | all | 30 | 4.63 |
| Summarise-then-name | java | 15 | 4.71 |
| Summarise-then-name | python | 15 | 4.56 |

## Human ratings (mean of clarity, purpose, accuracy)
| Source | Lang | n | Human mean (1-5) |
|---|---|---|---|
| Original | all | 20 | 3.69 |
| Original | java | 10 | 3.83 |
| Original | python | 10 | 3.55 |
| Zero-shot | all | 20 | 3.95 |
| Zero-shot | java | 10 | 4.07 |
| Zero-shot | python | 10 | 3.83 |
| Few-shot | all | 20 | 3.98 |
| Few-shot | java | 10 | 3.94 |
| Few-shot | python | 10 | 4.02 |
| Summarise-then-name | all | 20 | 4.06 |
| Summarise-then-name | java | 10 | 4.12 |
| Summarise-then-name | python | 10 | 3.99 |

## Pairwise Wilcoxon signed-rank tests (Holm-corrected per measure)
| Measure | Comparison | n (non-tied) | p | p (Holm) | rank-biserial r |
|---|---|---|---|---|---|
| Similarity (30) | Zero-shot vs Few-shot | 9 | 0.496 | 1.000 | 0.289 |
| Similarity (30) | Zero-shot vs Summarise-then-name | 16 | 0.669 | 1.000 | 0.132 |
| Similarity (30) | Few-shot vs Summarise-then-name | 17 | 0.963 | 1.000 | -0.020 |
| AI judge | Zero-shot vs Few-shot | 5 | 0.312 | 0.568 | 0.600 |
| AI judge | Zero-shot vs Summarise-then-name | 14 | 0.284 | 0.568 | -0.324 |
| AI judge | Few-shot vs Summarise-then-name | 13 | 0.070 | 0.210 | -0.571 |
| AI judge: Claude vs original | Zero-shot vs Original | 21 | 0.015 | 0.030 | 0.606 |
| AI judge: Claude vs original | Few-shot vs Original | 21 | 0.047 | 0.047 | 0.494 |
| AI judge: Claude vs original | Summarise-then-name vs Original | 20 | 0.002 | 0.007 | 0.776 |
| Human | Zero-shot vs Few-shot | 6 | 0.844 | 0.844 | -0.143 |
| Human | Zero-shot vs Summarise-then-name | 11 | 0.206 | 0.618 | -0.455 |
| Human | Few-shot vs Summarise-then-name | 11 | 0.413 | 0.826 | -0.303 |
| Human: Claude vs original | Zero-shot vs Original | 16 | 0.093 | 0.147 | 0.478 |
| Human: Claude vs original | Few-shot vs Original | 15 | 0.074 | 0.147 | 0.525 |
| Human: Claude vs original | Summarise-then-name vs Original | 15 | 0.018 | 0.055 | 0.692 |

## Spearman correlations
| Pair | n | Spearman rho | p |
|---|---|---|---|
| Human vs similarity | 60 | -0.269 | 0.038 |
| Human vs AI judge (shared methods) | 80 | 0.351 | 0.001 |
| AI judge vs similarity | 90 | 0.419 | 0.000 |
