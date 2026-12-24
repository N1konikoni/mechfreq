# Validation on public bearing recordings

mechfreq was run with its default match settings on 205 recordings from three laboratory rigs: the drive-end and fan-end bearings of the CWRU rig, five bearing types on the HUST rig, and the 6203 motor bearings of the UORED rig. These are test benches at constant speed, not machines in service.

In short:

- On CWRU and HUST the faulty part usually has the strongest family of lines: 72 of 105 recordings on CWRU, 40 of 42 on HUST. Wrong bearing dimensions give about a third.
- That depends on the right dimensions. With common catalogue values instead of the ones in the dataset paper, HUST drops to 29 of 42.
- On UORED it does not work: 3 of 15, no better than wrong dimensions.
- CWRU ball faults are mostly missed: 9 of 28.
- "Present" does not mean "faulty". A fault line was reported on 4 of 8 (CWRU), 11 of 15 (HUST) and 14 of 20 (UORED) recordings of healthy bearings.

`docs/validation_results.csv` has one row per recording, and two for HUST. `tools/validate_public.py` makes the file and the tables below.

## The recordings

| Rig | Recordings used | Bearings | Damage | Source | Terms |
|---|---|---|---|---|---|
| CWRU | 113 (109 files) | 6205 at the drive end, 6203 at the fan end | single points made by electro-discharge machining, 7 to 28 mil across | [Case Western Reserve University Bearing Data Center](https://engineering.case.edu/bearingdatacenter) | none stated on the pages checked |
| HUST | 57 | 6204 to 6208 | cracks 0.2 mm wide, cut by wire | [10.17632/cbv7jyx4p9.3](https://doi.org/10.17632/cbv7jyx4p9.3), described in [10.1186/s13104-023-06400-4](https://doi.org/10.1186/s13104-023-06400-4) | CC BY 4.0 |
| UORED | 35 | 6203 | grown on the rig, in degreased bearings run to failure | UORED-VAFCLS, [10.17632/y2px5tg92h.5](https://doi.org/10.17632/y2px5tg92h.5), described in [10.1016/j.dib.2023.109327](https://doi.org/10.1016/j.dib.2023.109327) | CC BY 4.0 |

Used are the recordings of healthy bearings and of single faults of the outer race, the inner race or a ball. From CWRU these are the 12 kHz fault files, each read at the end where the faulty bearing sits, and the normal files, read at both ends. Compound faults, cage faults and the "developing" state of UORED are left out, because the three line families name no single part there.

The recordings are not in this repository. `docs/validation_results.csv` and `tools/uored_speed.csv` hold numbers derived from them.

## Getting the files

- CWRU: from the download pages of the site above. File 105 is `https://engineering.case.edu/sites/default/files/105.mat`.
- HUST and UORED: open the DOI in a browser and download there. Mendeley Data checks for a human visitor, so scripted downloads fail. Only the `.mat` files are needed.

Put each set in its own folder; subfolders are fine, zip files must be unpacked. Then, from the root of this repository, with numpy, scipy and matplotlib installed:

```bash
python tools/validate_public.py path/to/cwru path/to/hust path/to/uored
```

It prints the tables below and writes `out/validation_results.csv`. If files are missing, it lists them, so running it on three empty folders prints everything you need. It takes a few seconds on ten cores and about 20 seconds on one.

## Errors in the files, and what the script does

| Files | Problem | Handling |
|---|---|---|
| CWRU 97 to 100 (normal) | The site gives no sample rate for them. At 48 kHz the 1x and 2x shaft lines stand at least 15.9 dB above their surroundings at both ends, and the records last 5 to 10 s. At 12 kHz they would last 20 to 40 s, unlike all others. Known 12 kHz files (105, 108) show no such lines when read at 48 kHz. | read at 48 kHz |
| CWRU 158 | States 1773 rpm. The shaft lines of all three sensors are at about 1797. | 1797 rpm |
| CWRU 279 | States 1732 rpm. The shaft lines are at about 1775. | nominal 1772 rpm |
| CWRU 98, 99, 3001 to 3008 | No speed of their own. | nominal speed for the motor load |
| CWRU 99 | Also holds recording 98. | the variable with the file's number is read |
| HUST, all | The variable `fs` is the shaft frequency in Hz, not the sample rate. The data paper says so. | sample rate 51,200 Hz, speed from `fs` |
| HUST B602, B604, B800, B802, B804 | Shorter than the 10 s of the others, the shortest 4.1 s. | used as they are |
| UORED, all | One stored speed per file, 1709 to 2190 rpm, on a motor whose shaft lines are at 1767 to 1786 rpm. | speed from the signal, see below |

The UORED speeds are in `tools/uored_speed.csv`. For each file, candidate speeds from 1700 to 1800 rpm in steps of 0.5 were scored by the mean level in dB at 1, 3, 5 and 7 times shaft speed in a Welch spectrum of the acceleration (8 s segments, padded to 16 s). Even multiples were left out because 60 and 120 Hz mains lines lie next to two of them. `comb_db` is the best score above the median score. A speed was accepted at 12 dB or more, if leaving out the fifth multiple moved it by at most 5 rpm. Files 16 to 19 of the healthy set failed that and got the median of the accepted speeds, 1784 rpm, so their speed is a guess. Neither the bearing dimensions nor the fault labels entered.

Bearing dimensions come from the CWRU site and from the UORED paper. The HUST paper gives bore, outside diameter, ball diameter and ball count but no pitch diameter; the script takes the mean of bore and outside diameter.

## Rules

The rules were written down before mechfreq was run on any of these files. The files were not unseen, though: their speeds and sample rates had been checked, and an earlier analysis with a different score had been done on them. This is a check, not a blind test.

- The signal goes in as stored. `envelope_spectrum` uses the band 1000 to 5000 Hz on every rig, and one periodogram over the whole record, which is the default. `lines` and `match` use their defaults.
- mechfreq names no faulty part; the script does. It averages `snr_db` over harmonics 1 to 3 of BPFO (outer race), BPFI (inner race) and BDF (ball) and names the part with the highest mean. It always names one.
- A fault line is present when `match` says so.
- Recordings of one bearing are not independent, so bearings are counted too. A good result counts for a bearing when it holds in more than half of its recordings. A bad one counts as soon as one recording shows it. The three outer-race positions of one CWRU fault size count as one bearing, because the site does not say whether they are three.
- Control: the same with wrong dimensions, 100 random draws per bearing type (6 to 12 balls, ball diameter 0.15 to 0.35 of the pitch diameter). No search window of a draw overlaps one of the true geometry. The tables give the mean over the draws and the range.

One thing changed after the results were known. The first run took common catalogue dimensions for HUST, on the wrong assumption that the dataset paper gives none. The rows "HUST" are that run. The rows "HUST, paper dimensions" were added later and use the published ones. Nothing else in the rules was touched.

## Results

### Which part is named, in recordings of faulty bearings

"Draws at least as good" counts the wrong geometries that named at least as many recordings right.

| Rig | True part | Recordings right | Bearings right | Wrong geometry, recordings | Wrong geometry, bearings | Draws at least as good |
|---|---|---|---|---|---|---|
| CWRU | outer | 37/49 | 4/6 | 25 % (0 to 80) | 17 % (0 to 67) | 1 of 100 |
| CWRU | inner | 26/28 | 6/7 | 56 % (0 to 100) | 49 % (0 to 100) | 9 of 100 |
| CWRU | ball | 9/28 | 1/7 | 28 % (0 to 61) | 15 % (0 to 57) | 39 of 100 |
| CWRU | all | 72/105 | 11/20 | 34 % (12 to 71) | 27 % (0 to 60) | 1 of 100 |
| HUST | outer | 6/15 | 1/5 | 19 % (0 to 60) | 16 % (0 to 60) | 12 of 100 |
| HUST | inner | 14/15 | 5/5 | 50 % (0 to 93) | 51 % (0 to 100) | 2 of 100 |
| HUST | ball | 9/12 | 3/4 | 30 % (0 to 92) | 29 % (0 to 100) | 6 of 100 |
| HUST | all | 29/42 | 9/14 | 33 % (12 to 57) | 32 % (7 to 57) | 0 of 100 |
| HUST, paper dimensions | outer | 13/15 | 4/5 | 17 % (0 to 47) | 13 % (0 to 60) | 0 of 100 |
| HUST, paper dimensions | inner | 15/15 | 5/5 | 43 % (0 to 93) | 43 % (0 to 100) | 0 of 100 |
| HUST, paper dimensions | ball | 12/12 | 4/4 | 34 % (0 to 75) | 35 % (0 to 75) | 0 of 100 |
| HUST, paper dimensions | all | 40/42 | 13/14 | 31 % (7 to 52) | 30 % (7 to 50) | 0 of 100 |
| UORED | outer | 2/5 | 2/5 | 20 % (0 to 60) | 20 % (0 to 60) | 26 of 100 |
| UORED | inner | 0/5 | 0/5 | 45 % (0 to 100) | 45 % (0 to 100) | 100 of 100 |
| UORED | ball | 1/5 | 1/5 | 27 % (0 to 100) | 27 % (0 to 100) | 66 of 100 |
| UORED | all | 3/15 | 3/15 | 31 % (7 to 67) | 31 % (7 to 67) | 83 of 100 |

### Lines reported present in recordings of faulty bearings

| Rig | True part | Right part, recordings | Right part, bearings | Another part, recordings | Another part, bearings | Any line, wrong geometry, recordings |
|---|---|---|---|---|---|---|
| CWRU | outer | 44/49 | 6/6 | 44/49 | 5/6 | 83 % (61 to 96) |
| CWRU | inner | 24/28 | 6/7 | 24/28 | 6/7 | 84 % (50 to 100) |
| CWRU | ball | 7/28 | 1/7 | 10/28 | 3/7 | 22 % (4 to 46) |
| CWRU | all | 75/105 | 13/20 | 78/105 | 14/20 | 67 % (50 to 83) |
| HUST | outer | 9/15 | 3/5 | 14/15 | 5/5 | 67 % (27 to 93) |
| HUST | inner | 15/15 | 5/5 | 15/15 | 5/5 | 99 % (80 to 100) |
| HUST | ball | 10/12 | 3/4 | 11/12 | 4/4 | 93 % (67 to 100) |
| HUST | all | 34/42 | 11/14 | 40/42 | 14/14 | 86 % (71 to 95) |
| HUST, paper dimensions | outer | 14/15 | 5/5 | 15/15 | 5/5 | 68 % (40 to 100) |
| HUST, paper dimensions | inner | 15/15 | 5/5 | 12/15 | 4/5 | 97 % (73 to 100) |
| HUST, paper dimensions | ball | 12/12 | 4/4 | 10/12 | 4/4 | 93 % (83 to 100) |
| HUST, paper dimensions | all | 41/42 | 14/14 | 37/42 | 13/14 | 85 % (74 to 98) |
| UORED | outer | 2/5 | 2/5 | 2/5 | 2/5 | 52 % (0 to 80) |
| UORED | inner | 2/5 | 2/5 | 5/5 | 5/5 | 45 % (0 to 100) |
| UORED | ball | 4/5 | 4/5 | 3/5 | 3/5 | 42 % (0 to 80) |
| UORED | all | 8/15 | 8/15 | 10/15 | 10/15 | 46 % (20 to 80) |

### Fault lines reported present in recordings of healthy bearings

The columns "with sidebands" also count the BPFI sidebands, which `annotate` prints by default.

| Rig | Recordings | Bearings | With sidebands, recordings | With sidebands, bearings | Wrong geometry, recordings | Wrong geometry, bearings |
|---|---|---|---|---|---|---|
| CWRU | 4/8 | 1/2 | 5/8 | 2/2 | 26 % (0 to 75) | 58 % (0 to 100) |
| HUST | 11/15 | 4/5 | 11/15 | 4/5 | 28 % (0 to 73) | 43 % (0 to 80) |
| HUST, paper dimensions | 11/15 | 4/5 | 11/15 | 4/5 | 27 % (0 to 67) | 42 % (0 to 80) |
| UORED | 14/20 | 14/20 | 17/20 | 17/20 | 50 % (20 to 80) | 50 % (20 to 80) |

### Where the line of the faulty part sits

This table was added afterwards to explain the misses. For each recording it takes the strongest line within 3 % of the computed 1x frequency of the faulty part, if one stands 18 dB above the floor. Lines within 0.5 % of a whole multiple of shaft speed are set apart, because they may be plain shaft harmonics.

| Rig | True part | Recordings with a line within 3 % | On a shaft multiple | Offset of the others, median and range | Beyond 1 % |
|---|---|---|---|---|---|
| CWRU | outer | 38/49 | 1 | +0.3 % (-0.0 to +0.5) | 0/37 |
| CWRU | inner | 28/28 | 0 | -0.2 % (-2.1 to +0.4) | 4/28 |
| CWRU | ball | 5/28 | 0 | +0.4 % (-1.7 to +0.7) | 1/5 |
| HUST | outer | 14/15 | 0 | +1.0 % (-0.1 to +1.3) | 7/14 |
| HUST | inner | 15/15 | 0 | -0.6 % (-1.0 to +0.1) | 1/15 |
| HUST | ball | 12/12 | 0 | +0.4 % (-0.7 to +1.9) | 3/12 |
| HUST, paper dimensions | outer | 14/15 | 0 | +0.2 % (-0.5 to +1.0) | 0/14 |
| HUST, paper dimensions | inner | 15/15 | 0 | -0.1 % (-0.6 to +0.1) | 0/15 |
| HUST, paper dimensions | ball | 9/12 | 0 | -0.1 % (-0.7 to +0.5) | 0/9 |
| UORED | outer | 4/5 | 1 | +1.0 % (+0.9 to +2.0) | 1/3 |
| UORED | inner | 4/5 | 3 | +1.7 % (+1.7 to +1.7) | 1/1 |
| UORED | ball | 2/5 | 1 | -1.4 % (-1.4 to -1.4) | 1/1 |

## What went wrong, and why

**Wrong ball diameters.** A third of a millimetre is enough. The catalogue ball of a 6204 is 7.938 mm, the HUST paper says 7.6 mm. That moves BPFO from 3.05 to 3.09 times shaft speed, more than the 1 % that `match` searches. The outer-race line was the strongest one in the envelope spectra of all three 6204 recordings, and the first run missed it. Bearings of one type number differ between makers, so take the dimensions from the maker of the bearing you have.

**Lines next to the window.** The three outer-race lines found on UORED sit 0.9 to 2.0 % above the computed frequency, although the dimensions are the published ones. In `O_6_2` the strongest line below 20 times shaft speed is at 3.11, the computed BPFO is 3.05, and none of the nine fault lines was reported. `--rel-tol` widens the window.

**Neighbouring lines.** When the ball diameter is a fifth of the pitch diameter, 3xBPFO and 2xBPFI are the same frequency. The 6205 to 6208 are close to that, so a strong outer-race fault also shows up as an inner-race line. This is one reason why a line of another part is present in most faulty recordings. On the 6203, BDF is within 1 % of 4 times shaft speed and BPFI is about 1 % below 5 times. On UORED, three of the four lines found near the inner-race frequency are shaft multiples, and the ball was named in 4 of 5 inner-race faults.

**No line at all.** In 23 of 28 CWRU ball-fault recordings no line within 3 % of 1xBDF reaches 18 dB, so widening the search window that far does not help.

**Lines on healthy bearings.** Some are real. The healthy 6205 on HUST has all three BPFI harmonics at more than 30 dB on average in every recording; a line at a fault frequency is then correct and still no proof of a fault. All four healthy CWRU recordings show lines at 3.96 to 4.00 times shaft speed and at twice that, at both ends of the motor. Their cause is not known. At the fan end they fall into the BDF window of the 6203.

**The 18 dB threshold on real envelopes.** Wrong dimensions also produce lines on healthy bearings: in 26 to 28 % of the recordings on CWRU and HUST and in half of those on UORED. The threshold was set on simulated spectra with white noise, where it gave no false line. Real envelope spectra hold many narrow lines from other sources, and in a spectrum over the whole record they stand out just as clearly.

Other settings of `match` and `envelope_spectrum` were tried afterwards on the same recordings, to find these causes. Averaging (`--df 1`) removed most of the lines on healthy bearings on HUST and UORED, and none on CWRU. The numbers are left out, because settings picked on these recordings cannot be judged on them.

## Limits

- Three rigs, constant speed, single faults, small deep-groove ball bearings. Nothing here was measured on a machine in service.
- Few bearings: two healthy ones on CWRU, five on HUST, twenty on UORED, and four to seven per fault class. The recordings of one bearing look alike.
- On CWRU and HUST the damage was machined. Natural damage occurs only on UORED, where the result is poor.
- The band of 1000 to 5000 Hz was fixed for all rigs. A user would look for the resonance first, and might do better or worse.
- The CWRU bearings come from two makers: those with 28 mil faults are NTN equivalents of the SKF type. The script uses the SKF dimensions for both.
- The motor of the UORED rig has a second 6203 at its other end, which may add lines of its own. This was not checked.
