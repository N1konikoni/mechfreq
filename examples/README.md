# Example recordings

`mechfreq demo` copies these files to a folder of yours and runs on them.

| Files | What it is |
|---|---|
| `hust_6205.toml`, `hust_outer_race.mat` | Real. A 6205 bearing with a crack cut into the outer race, 1492.8 rpm |
| `hust_6205.toml`, `hust_healthy.mat` | Real. A healthy 6205 on the same rig, 1495.8 rpm |
| `conveyor.toml`, `conveyor_signal.csv` | Synthetic, written by `tools/make_example_signal.py`. A conveyor drive with an outer-race fault on the motor bearing |

## Credit for the real recordings

The two `hust_*.mat` files are the first 2 seconds of `O500.mat` and `N500.mat` from the HUST bearing dataset by Nguyen Duc Thuan and Hoang Si Hong, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes made here: cut to 2 seconds (51,200 samples per second) and stored as 32-bit floats. The MIT license of mechfreq does not cover them.

- Dataset: [10.17632/cbv7jyx4p9.3](https://doi.org/10.17632/cbv7jyx4p9.3)
- Paper: N. D. Thuan and H. S. Hong, "HUST bearing: a practical dataset for ball bearing fault diagnosis", BMC Research Notes 16, 138 (2023), [10.1186/s13104-023-06400-4](https://doi.org/10.1186/s13104-023-06400-4)
