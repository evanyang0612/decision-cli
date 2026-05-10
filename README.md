# decision-cli

A personal decision tracking CLI. Record decisions when you make them, review outcomes months later, and spot patterns in how you think.

## Install

```bash
git clone https://github.com/evanyang0612/decision-cli.git
cd decision-cli
pip install -e .
```

## Usage

```bash
decision add          # log a new decision (interactive)
decision list         # list all decisions, flag ones due for review
decision show 1       # full detail for decision #1
decision review 1     # record the outcome of decision #1
```

## Example

```
$ decision add
決策是什麼: Accept the new job offer
當下背景: Current job feels stagnant, new offer is 30% higher pay
考慮過哪些選項: Stay, Accept offer, Negotiate current job
最終選擇: Accept offer
當下信心程度 1–10: 7
風險: medium
為什麼這樣決定: Growth ceiling at current company is clear
預計回顧日期: 2026-08-10

✓ 已記錄（id=1）

$ decision list
 ID  決策                   選擇           信心  風險    記錄日       回顧日
 1   Accept the new job...  Accept offer   7     medium  2026-05-10  2026-08-10

$ decision review 1
回顧 #1：Accept the new job offer
當時選擇：Accept offer
當時理由：Growth ceiling at current company is clear

結果如何: Great team, learned a lot
滿意程度 1–10: 9
學到什麼: Discomfort at the start was worth pushing through

✓ 回顧已記錄
```

## Data

Stored locally at `~/.decisions/decisions.db` (SQLite). Your data never leaves your machine.

## License

MIT
