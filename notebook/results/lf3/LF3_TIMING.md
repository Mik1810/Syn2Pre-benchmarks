# MNIST · Syn²Pre Core 3 LF3 timing estimate

On 17 December 2026 the estimate for the full benchmark was **about 59 hours** on an Intel Core 7 240H, WSL, NumPy with one BLAS thread. It comprises about 53.15 hours of acquisition and 5.48 hours for 4,500 predictions. The indicative range of 55–75 hours allows for machine variability. It is not a confidence interval.

The notebook now uses the first **5,000 images** in their original order for every model. The 28 × 28 resolution, the 500 test IDs in data/02_digits/mnist/native.csv and the nine positions per image are unchanged. For LF3 the estimate was **34 minutes** (15 for acquisition and 19 for testing). The times of the other models and of saving are extra.

## Measurements and method

Actual acquisition from scratch took 19.98 s for 1,000 images and 97.92 s for 2,000. For larger sizes we timed single updates and queries on states rebuilt from real images, prefix statistics, identity B2 pairs and initially zero contrasts. All 60,000 images were distinct. The following times are medians in seconds, rounded.

| Images | Update | Prediction |
|---:|---:|---:|
| 5,000 | 0.413 | 0.251 |
| 15,000 | 1.464 | 0.935 |
| 30,000 | 3.132 | 2.207 |
| 45,000 | 4.877 | 3.179 |
| 60,000 | 6.661 | 4.387 |

The cumulative cost was estimated by trapezoidal integration of the marginal time from 2,000 images onwards (0.111 s per update in the last block). The test time is the median per query multiplied by 4,500. The peak observed in the measuring process was 3,766 MiB.

The 59 hours are a projection. The full training was not run. The measurements on rebuilt states serve only the time estimate. Historical results on 60,000 images must be kept separate from the measurements on the 5,000-image prefix.

The common-protocol run in the appendix of benchmarks_lf3.ipynb later measured LF3 on the same 5,000 images at 16.06 minutes of training and 22.19 minutes of testing (38.25 minutes in total, four threads).
