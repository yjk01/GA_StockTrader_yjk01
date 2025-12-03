# Genetic Algorithm - Stock Trading

One-line tagline: Genetic-algorithm-based rule discovery for simple stock trading backtests.

## Overview

I've implemented a simple, human-readable trading rules using Genetic Algorithm and backtested them on historical CSV price data. The GA searches for rule combinations based on moving averages, exponential moving averages, and rolling maxima, then evaluates candidate rules by simulating buy/sell trades on the training data and validating on a test set.

This repository includes the main script `trader.py` and example CSV data folders `data/` and `test_data/`.

## Architecture

- `trader.py` is a single-file implementation with functions grouped by purpose:

  - Data loading: `load_data(file_path)` reads CSV rows and extracts a date and a price column (tries `Date`, `Price`, `Close`, or a fallback column).
  - Indicators: `cal_sma`, `cal_ema`, `cal_max` compute SMA/EMA/rolling max over a period.
  - Rule parsing/evaluation: `parse_rule`, `eval_rule`, and `buy_sell` convert compact rule strings into boolean buy/sell signals per day.
  - Trading simulation: `trade(dates, prices, signal, capital=20000, fee=7)` simulates buy/sell events and returns final capital.
  - Genetic operators: `create_random_rule`, `mutation`, `crossover`, `initialize_pop`, `eval_pop`, `select_parents`, and `next_gen` implement the GA loop.
  - `main()` orchestrates loading, GA runs, reporting, and validation on `test_data/`.

- Rule encoding: a rule is a fixed-length string with three sub-rules and logical connectors. Example pattern (visualized):

  `rAAA? rBBB? ? rCCC?`

  Where `r` is one of `s|e|m` meaning SMA/EMA/Max and `AAA`, `BBB`, `CCC` are 3-digit periods (e.g., `010` = 10 days). The two connectors are `&` or `|`.

  Example full rule: `s010&e050|m200` (note: the script formats periods as 3 digits internally).

## Requirements

- Python 3.8+

## Installation

```bash
# 1. Clone the repo (or download files)
git clone <your-repo-url>
cd StockTrading_GeneticAlg

# 2. Prepare data folders
# - Put training CSVs into `data/` (script will use up to first 5 files there)
# - Put validation CSVs into `test_data/`

# 3. Run
python3 trader.py
```

Notes:

- CSV files should have a date column (header `Date` or first column) and a price column (`Price` or `Close`), or the loader will attempt to infer the price from the second column.

## Usage

Run the main script and inspect console output. The script prints generation-level GA metrics, training results, and validation summary.

Basic run:

```bash
python3 trader.py
```

What the script prints (example):

- `Generation,Generation Best,Best Overall` — GA progress per generation
- `Best rule: <rule>` — best discovered rule string
- `Training Results:` — final balance per ticker used in training
- `Validation Data` — final balances, profit, and profit percentage per test ticker, with a summary (average profit, best/worst performer)

Example: using default data folder with 5 CSVs, the GA runs with `population_size=20` and `generations=200` and prints a CSV-ready summary to stdout.

### Rule examples

- `s010&e050|m200` — buy when price > SMA(10) AND price > EMA(50), OR price > max(200)
- You can observe evolved best rules printed by the script after GA completes.

## Configuration

The script uses variables defined in `main()` for quick local configuration. Edit `trader.py` or set variables before invoking `main()` if you prefer programmatic changes.

Key settings in `trader.py` (near `main()`):

- `data_folder = "data"` — training CSV folder
- `test_data_folder = "test_data"` — validation CSV folder
- `population_size = 20` — GA population size
- `generations = 200` — GA iterations
- `crossover_prob = 0.8` — crossover probability
- `mutation_prob = 0.001` — mutation probability
- `capital` and `fee` — parameters passed into `trade()` when simulating validation

If you want environment-variable-based configuration, you can wrap these variables with `os.environ.get(...)` and reload the file. The current project does not include environment-based configuration by default.

## Limitations

- Simplified trading model: integer shares only, fixed per-trade fee, no slippage, no bid/ask spread, no commissions beyond the fixed fee.
- No leverage or shorting support.
- Basic date parsing: script attempts several common date formats but may skip rows it cannot parse.
- The evaluation metric is final account balance summed across training tickers — this is a simple proxy for fitness and can bias results toward tickers with larger price scales.
- The GA is basic and uses random selection with weighting; it is not optimized for production-scale search.
