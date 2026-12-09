# Results

This page holds the measured results of Mantelet. It says what has been measured, what each result does and does not show, and which results are still missing. The baseline with no protection has been run on 100 synthetic faces, and the first protection has been run on 20 synthetic faces and did not pass Gate 1. No protection has been tested on real people's photos, and none works against an editing model.

## Status

| Result | State |
|---|---|
| Measuring tools and red team attacks tested on toy protections | Measured. Shown below |
| Baseline on 100 synthetic faces | Measured. Shown below, with the figure |
| First protection on 20 synthetic faces (Gate 1) | Run. Not passed by either kind. Shown below |
| Warp arm `bend` on 20 synthetic faces | Judged at the rule's budget 0.5. Did not pass. Shown below |
| Human perception study | Not started |
| Real editing pipeline (Gate 2) | Not started |
| Attacker levels and transfer to other models (Gate 3) | Not started |

## What has been measured

Seven claims in the [claims ledger](../../research/claims-ledger.md) are Measured about the toys and the measuring pieces: C-031, C-034, C-035, C-041, C-043, C-044 and C-049. Six more come from the first protection and are in the sections after the baseline. Two come from the baseline (C-115 and C-116). Four come from the warp arm `bend` (C-126 to C-129). The first three, with the toys, use made-up photos or 20 Face Synthetics photos. A toy protection adds a hidden pattern that does nothing against any editing model or face matcher. Toys exist so that we know the right answer and can check that the red team finds a planted weakness without breaking a sound control.

| Claim | Result | Data |
|---|---|---|
| C-031 | On made-up test photos, cleanup filters remove most of the fine toy grain at acceptable quality. The collusion attack removes a toy pattern shared by every photo and leaves one that differs per photo | Made-up photos, repeatable tests |
| C-034 | On 20 Face Synthetics photos, the red team found the planted weakness and did not break the control. No photo was left out for any toy | 20 photos, seed 0 |
| C-035 | A smooth toy pattern keeps at least 80 percent survival through the fixed pipeline at every tested crop corner. Fine toy grain keeps under 20 percent at every corner | Made-up 512 pixel photos |

### Figure: toy survival after attack

![Bar chart of mean survival after attack for four toy cases, with the 50 percent pass number marked](figures/toy-survival.svg)

*Mean survival of the toy pattern after the red team attacks, over 20 Face Synthetics photos. Survival is 1 when nothing was removed and 0 when all of it was. The dashed line is the 50 percent pass number from the [test plan](test-plan.md). The values are the means in claim C-034. These are toy protections that do nothing against any model. This figure checks our measuring and attack tools. It is not a Mantelet protection result and says nothing about whether a real protection works.*

How to read it:

- Fine random grain is almost fully removed by cleanup filters (mean survival 0.056). This is the planted weak toy, and the tools found it.
- A pattern shared by every photo is removed by the collusion attack (0.009). This is the planted design flaw, and the tools found it.
- A pattern that differs in every photo survives the collusion attack (0.963). This is the sound control, and the tools did not break it.
- The same per-photo pattern drops to a mean of 0.465 under non-local means denoising. 6 of the 20 photos stay at 50 percent or more.

The figure shows means only. The ledger holds means and not the per-photo values, so the figure cannot show spread or error bars. We have not published per-photo data for this run.

## The baseline on 100 synthetic faces

No protection was applied. This shows what ordinary processing does to a photo and to a face match on its own, so a protection is judged against it and not against a perfect score. The run is the owner's, on the Face Synthetics 100 image sample (Research Use of Data Agreement v1.0, non-commercial research), approved on 21 October 2026, seed 0. The face detector found a face in all 100 originals. We repeated the run on 8 December 2026 with other library versions and every face found, similarity and match value agreed (claim C-115).

| Condition | Match rate (95% interval) | Mean PSNR in dB |
|---|---|---|
| identity (control) | 100.0% (96.3% to 100.0%) | not scored |
| JPEG 75 | 99.0% (94.6% to 99.8%) | 38.35 |
| blur, radius 1 | 98.0% (93.0% to 99.4%) | 37.37 |
| noise, std 5 | 100.0% (96.3% to 100.0%) | 34.22 |
| noise, std 15 | 93.0% (86.3% to 96.6%) | 24.84 |
| fixed pipeline | 99.0% (94.6% to 99.8%) | not scored, the size changes |
| milder pipeline | 100.0% (96.3% to 100.0%) | 39.82 |
| noise 15, then fixed pipeline | 87.0% (79.0% to 92.2%) | not scored, the size changes |

How to read it:

- Ordinary processing alone costs at most 13 points of face match, and only when heavy noise is added before the fixed pipeline. JPEG, blur, light noise and both pipelines keep 98 to 100 percent. A protection that drops the match through the fixed pipeline from 99 percent has done something. One that drops it from 100 percent to 95 percent has not.
- A face lost after processing counts as no match. The fixed pipeline lost 1 face of 100 and noise 15 lost 6.
- **The match threshold is loose for these faces (claim C-116).** Of 4,950 pairs of different photos, 242 (4.9 percent) scored at or above 0.363. Only 4 pairs reached 0.50. A photo pushed to the similarity of a stranger still reads as a match about one time in 20. We did not change the threshold, because the gates were fixed with it before any protection result.

What the baseline does not show: it says nothing about any protection or editing model. It uses one face model, so the match rate says nothing about other recognisers. It is 100 synthetic faces, not real people. The 4.9 percent false match rate assumes the 100 photos show 100 different people, which we did not check. The figure below draws the same numbers.

![Dot and line chart of the baseline face match rate for eight conditions, with 95 percent Wilson intervals, on an axis from 70 to 100 percent](figures/baseline-match.svg)

*Face match rate per baseline condition on 100 Face Synthetics photos, seed 0, with 95 percent Wilson intervals. A face lost after processing counts as no match. The axis starts at 70 percent, so the dots near 100 look closer together than they are. Drawn by `scripts/make_baseline_figure.py` from the baseline `records.csv`. It says nothing about any protection.*

## Random warps of 100 synthetic faces

This is a check before building a warp protection, not a protection. We bent and shifted the faces at random and asked whether the face match noticed, and whether our five-point alignment undoes a bend (claims C-117 and C-118). The files are in `outputs/warp-alignment-facesynthetics-seed0/`.

| Largest step of the flow | Match rate after a random bend | Mean PSNR | Worst PSNR |
|---|---|---|---|
| 1 pixel | 100% | 40.3 dB | 31.6 dB |
| 2 pixels | 99% | 35.1 dB | 25.9 dB |
| 4 pixels | 100% | 30.4 dB | 21.7 dB |
| 8 pixels | 99% | 26.3 dB | 18.7 dB |

- A random bend does not break the match, even at 8 pixels. A random shift, turn and zoom of the same sizes kept 99 percent too. A warp can only work if it is tuned.
- The alignment undoes a shift, turn and zoom exactly. It leaves 70 percent of a coarse random bend and 134 percent of a fine one inside the face crop. So the alignment does not make a warp pointless.
- PSNR drops fast, because it counts moved edges as errors. A human look is needed before PSNR says anything about how visible a warp is.

What this does not show: it is random, not tuned, with one face model and 100 synthetic faces, and the detector's landmark noise of about 1 pixel limits the landmark column. The tuned arm `bend` has been built and has not been judged. The prediction on record is that it will not reach 50 points (claim C-119).

## The warp arm `bend` on 20 synthetic faces

The arm bends the face with a smooth flow field tuned against a PyTorch copy of SFace, as fixed in Amendment 2 of the [test plan](test-plan.md). The numbers were fixed before any run. The runs are the owner's, on 20 Face Synthetics photos, seed 0, one face model (claims C-126 to C-128). The attackers are the four of the first judged group, plus `rebend` and `align5` for the second group.

**Budget.** The rule of Amendment 2 picks a budget of **0.5 pixels**, and flags it as not at equal footing, because no budget gives a mean PSNR from 36 to 38 dB. Budget 0.75 has a mean of 35.91 dB but the worst photo falls to 27.64 dB, below the floor. Budget 0.5 has a mean of 39.02 dB, a worst photo of 30.71 dB and a worst SSIM of 0.954. An arm that is not at equal footing cannot count as better than `single`.

**Judged run at 0.5 (claim C-129): the arm does not pass.** No photo is under the quality floor at this budget. On the 19 counted photos the attacker wins on 18 in the first judged group and on all 19 in the second group.

| Group | Counted photos | Drop (95% interval) | Needed | Mean survival at the centre crop | Result |
|---|---|---|---|---|---|
| First judged group | 19 | 5.3 points (0.9 to 24.6) | 50 | 0.819 | No pass |
| Second judged group (plus `rebend` and `align5`) | 19 | 0.0 points (0.0 to 16.8) | 50 | 0.819 | No pass |

The drop through the fixed pipeline with no attacker is 0.0 points, and the stricter threshold of 0.45 gives the same drops. Seeds 1 and 2 were not run, because there is no pass to replicate. R1, the learned attacker, does not run, because no arm reached 50 points. The arm is not at equal footing, so it could not have counted as better than `single` in any case.

The owner's earlier run used a budget of 1, because the example command on the setup page said 1. That is not the rule's budget, and four of the 20 protected photos fall under the quality floor there. It is kept below as an exploratory run.

| Face match with no processing and no attacker | Budget 0.25 | 0.5 | 0.75 | 1 | 1.5 | 2 | 3 |
|---|---|---|---|---|---|---|---|
| Photos that still match | 19 of 20 | 19 of 20 | 19 of 20 | 19 of 20 | 20 of 20 | 19 of 20 | 19 of 20 |
| Mean similarity | 0.994 | 0.983 | 0.981 | 0.974 | 0.963 | 0.948 | 0.930 |
| Mean PSNR in dB | 44.57 | 39.02 | 35.91 | 33.84 | 31.15 | 29.22 | 26.96 |

The one photo without a match has no face found at all (photo 000061). So at every budget in the list, with no attacker and no pipeline, the face match drops on at most one photo of 20, which is 5 points at most. The pass number is 50 points. No attacker can raise a drop that is already this small, because the attackers only add chances for the face to match. This is an inference from the sweep (confidence HIGH), not a judged result.

**Exploratory run at budget 1 (not judged).** On the 15 counted photos:

| Group | Counted photos | Attacker wins | Drop (95% interval) | Mean survival at the centre crop |
|---|---|---|---|---|
| First judged group | 15 | 14 | 6.7 points (1.2 to 29.8) | 0.840 |
| Second judged group (first plus `rebend` and `align5`) | 15 | 15 | 0.0 points (0.0 to 20.4) | 0.840 |

The 5 photos not counted are 4 under the quality floor and photo 000061, whose face is lost by the fixed pipeline alone. Survival is high only because a bend is not removed by cleanup. It does not show that a model is fooled. Through the fixed pipeline with no attacker the drop is 0.0 points. For comparison, the earlier `pgd-jpeg` run at budget 8 gives a drop of 5.3 points on both groups and a mean survival of 0.456, through the same harness (`scripts/compare_arms.py`).

**What happened to the predictions on record (claim C-119).** The first part, that `bend` does not reach 50 points on the second group, held: the drop is 0.0. The second part, that it reaches 50 points through the fixed pipeline with no attacker, did not hold: the drop is 0.0. Amendment 2 says that if it does not hold, the tuning does not work and the arm tells us nothing about warps. So this is a clean negative for the arm as built, on one face model and 20 synthetic photos, and it is not evidence for or against warps in general. No arm has reached 50 points, so the learned attacker R1 does not run.

**A possible reason (claim C-128, 3 photos, not proven).** At a budget of 3, 40 tuning steps left the real similarity at 0.906, 0.940 and 0.915, against 0.888, 0.961 and 0.979 after one step. The tuning loop computes the alignment from landmarks moved by the flow. The detector finds landmarks on the bent photo that differ from those by up to 7.3 pixels, while the bend itself moves them by 2.2 to 2.6 pixels. So the loop may be tuning for an alignment that the detector does not produce. `scripts/diagnose_bend.py` repeats the check. Whether to repair the tuning is the owner's decision, and a repair is a new arm that needs a declared amendment before any judged run (decision 46).

Per photo. The per-photo values of the judged run are not in this table, because only its report was read. Budget 0.5 columns come from the sweep, whose protected photos differ slightly from the red team's, and the budget 1 columns from the exploratory run. An attacker wins when some admissible result from that group still matches the face or loses it.

| Photo | PSNR at 0.5 | SSIM at 0.5 | Similarity at 0.5, no processing | PSNR at 1 | Survival at 1 | First group, attacker | Second group, attacker |
|---|---|---|---|---|---|---|---|
| 000005 | 35.35 | 0.978 | 0.994 | 29.44 | 0.825 | below floor | below floor |
| 000012 | 37.45 | 0.985 | 0.987 | 33.89 | 0.877 | wins | wins |
| 000017 | 32.72 | 0.969 | 0.996 | 28.25 | 0.890 | below floor | below floor |
| 000027 | 42.02 | 0.991 | 0.993 | 36.80 | 0.847 | wins | wins |
| 000032 | 39.30 | 0.973 | 0.951 | 34.75 | 0.765 | no win | wins |
| 000033 | 38.84 | 0.985 | 0.893 | 34.04 | 0.843 | wins | wins |
| 000036 | 45.62 | 0.987 | 0.997 | 40.10 | 0.686 | wins | wins |
| 000038 | 40.65 | 0.990 | 0.996 | 35.61 | 0.823 | wins | wins |
| 000045 | 36.55 | 0.976 | 0.987 | 29.89 | 0.869 | below floor | below floor |
| 000049 | 39.14 | 0.980 | 0.992 | 33.88 | 0.848 | wins | wins |
| 000051 | 38.09 | 0.979 | 0.991 | 32.48 | 0.881 | wins | wins |
| 000053 | 41.88 | 0.992 | 0.987 | 36.38 | 0.881 | wins | wins |
| 000061 | 37.29 | 0.975 | face not found | 32.63 | 0.821 | left out | left out |
| 000062 | 40.27 | 0.991 | 0.994 | 34.06 | 0.934 | wins | wins |
| 000064 | 42.00 | 0.991 | 0.985 | 36.32 | 0.853 | wins | wins |
| 000065 | 46.54 | 0.993 | 0.997 | 40.73 | 0.758 | wins | wins |
| 000074 | 30.71 | 0.954 | 0.975 | 26.58 | 0.858 | below floor | below floor |
| 000079 | 38.91 | 0.986 | 0.988 | 35.55 | 0.912 | wins | wins |
| 000096 | 35.28 | 0.976 | 0.987 | 30.31 | 0.907 | wins | wins |
| 000097 | 41.88 | 0.985 | 0.996 | 35.01 | 0.779 | wins | wins |

What this does not show: it is one face model, 20 synthetic photos and PSNR as the only visibility measure. It says nothing about editing models (claim C-033). The negative is for this arm as built, and not for warps.

## The first protection on 20 synthetic faces (Gate 1)

The protection is projected gradient descent against a PyTorch copy of SFace, in two kinds: `pgd` and `pgd-jpeg`, which is also tuned through JPEG. The rules for judging it were fixed in the [test plan](test-plan.md) before the run. We did not move them after seeing the numbers. The run is the owner's, on 20 Face Synthetics photos, seed 0, one face model. The budget is the largest in the sweep where every photo stays above the quality floor: 12 for `pgd` and 8 for `pgd-jpeg` (claim C-053).

**Result: neither kind passes Gate 1.** Visibility was not measured, so no result could have been a full pass.

| Number from the test plan | `pgd`, budget 12 | `pgd-jpeg`, budget 8 | Needed |
|---|---|---|---|
| Worst PSNR and SSIM, every counted photo | about 37 dB, 0.92 | about 38 dB, 0.92 | 30 dB, 0.90. Met |
| Mean survival at the centre crop | 0.348 | 0.455 | at least 0.5 |
| Photos with at least 50 percent survival at the centre crop | 1 of 20 | 3 of 20 | |
| Drop in face match through the fixed pipeline | 47.4 points | 89.5 points | at least 50 |
| Drop against attackers up to level 2 | 0.0 points | 5.0 points | at least 50 |
| Drop used for the gate, the smaller of the two | 0.0 points | 5.0 points | at least 50 |

Both kinds miss the survival number and the drop used for the gate. `pgd-jpeg` does well through the fixed pipeline alone: only 2 of 19 counted photos still match. The attackers undo it. The best result of the level 1 and level 2 attacks still matched the face on 18 of 20 photos for both kinds, and non-local means denoising alone did it on 18 of 20 (claims C-051 and C-052).

### Figure: the budget sweep

![Four graphs against the budget for plain PGD: PSNR, SSIM, face match rate and survival through the fixed pipeline](figures/budget-pgd.svg)

![The same four graphs for PGD tuned through JPEG](figures/budget-pgd-jpeg.svg)

*Budget sweep over 20 Face Synthetics photos, seed 0, from `scripts/run_budget_sweep.py`. The face match is through the fixed pipeline with no attacker, against the unprotected photo, with a lost face counted as an attacker win. PSNR and SSIM show the worst photo. Survival shows the mean. At budget 16, 5 photos (`pgd`) and 9 photos (`pgd-jpeg`) fall below the quality floor and are left out of the face match, so the last point rests on fewer photos. We have not drawn per-photo distributions or error bars yet.*

How to read it:

- A larger budget lowers the face match through the pipeline, and the quality scores fall with it. For `pgd-jpeg` the face match drops from 19 of 19 photos at budget 1 to 4 of 19 at budget 6.
- Survival of the change through the fixed pipeline stays near or below 0.5 at every budget. The tuning through JPEG helps a little at budget 8 (0.453 against 0.413), and the intervals on the face match overlap (claim C-048).

### What the Gate 1 run does not show

- It is 20 synthetic faces and one face model, the one the protection was tuned against. We expect, but have not tested, that a different face model would do worse.
- The attacker may use the face match to pick the best result for each photo. A real attacker has to guess. This is the worst case rule, and it is generous to the attacker.
- Nothing here says whether the protection stops an edit. No editing model is built yet, and a face model is not an editing model.
- The numbers need only 20 photos to move a long way. A change of 2 photos moves a rate by 10 points. See the intervals in the ledger.
- The sweep and the red team script use different random starts, so they differ slightly for the same budget and seed. The gate uses the red team numbers (claim C-054).
- The test plan's rule after a no at Gate 1 is to stop adding methods and study why. The research here continues past that rule on purpose, to test a wider set of methods and combinations before the final gate. The [protection survey](../../research/protection-survey.md) maps them.

## What the toy results do not show

- They say nothing about a real protection, a face model or an editing model.
- The quality floor behind them (PSNR of at least 30 dB and SSIM of at least 0.90) is a Guess.
- They are about 20 synthetic faces. They are not about real people, and never about children.

## Results we will add

This page grows when data exists. The rule is fixed here so that we cannot choose figures after seeing results.

| When this exists | Figures we will generate from the run's CSV files | Where they go |
|---|---|---|
| Baseline on synthetic faces | Face match rate per baseline condition with 95 percent Wilson intervals | This page. A table and a figure with the intervals are published |
| Gate 1 run | Per-photo survival, PSNR, SSIM and face match, as distributions with error bars. The budget sweep. Pipeline survival at the centre crop and at other crop corners. The three states of a protected photo: match, found but no match, lost | This page |
| Human perception study | Share who notice the change, per budget, with intervals | This page |
| Gate 2 run | Attacker success rate before and after JPEG and resize, with intervals | This page |
| Gate 3 run | Attacker success rate by attacker level, and transfer to other models, with intervals | This page |

Figures are drawn by our own code as SVG, with no plotting library. Each figure states the data it came from, the seed and the number of photos. A failure is plotted the same way as a pass.

## How to repeat a result

The red team run is `scripts/run_redteam.py`. See [Setup](../development/setup.md). The toy figure is made by `scripts/make_toy_figure.py` and the baseline figure by `scripts/make_baseline_figure.py`. The arms comparison is `scripts/compare_arms.py`.
