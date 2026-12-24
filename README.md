# sugar-check

What one pack of a packaged snack costs you in sugar: grams per pack, teaspoons, and how much of a day's free-sugar reference it uses, straight from the numbers on the nutrition panel.

One Python file, no dependencies, no network, no state, and no clock reads.

## The problem

Razorpay's Fix My Itch list carries this one in **Food & Beverage**: "Why can't consumers track sugar content in packaged snacks?", itch score 78.5. Checked on the live list on **2026-12-24** (`razorpay.com/m/fix-my-itch`, ALL PROBLEMS, Food & Beverage filter).

The list is curated by Razorpay from what people submitted. The score is theirs, not a demand survey, and this repo does not claim the problem is big or that anyone asked for this tool.

A label gives sugar per 100 g. A pack is not 100 g. The gap between those two numbers is where most of the sugar hides: a 78 g per 100 g drink in a 30 g sachet is 23 g of sugar, and a 16.5 g per 100 g biscuit in a 250 g pack is 41 g. This tool does that arithmetic for one product or for a whole shelf.

## The two reference lines

- **High and low per 100 g**: the NHS food-label guidance says more than **22.5 g of total sugars per 100 g is high** and 5 g or less is low ([nhs.uk food labels](https://www.nhs.uk/live-well/eat-well/food-guidelines-and-food-labels/how-to-read-food-labels/), checked 2026-12-24). Those two lines are used here unchanged.
- **A day's free sugars**: WHO recommends free sugars below 10% of daily energy, about **50 g** on a 2000 kcal diet, and conditionally below 5%, about **25 g** ([WHO healthy diet fact sheet](https://www.who.int/news-room/fact-sheets/detail/healthy-diet), [WHO 2015 sugars guideline](https://www.who.int/publications/i/item/9789241549028)). This tool defaults to the stricter **25 g** and takes `--limit` if you want the 50 g line or your own number.
- **Teaspoons**: 4 g of sugar per level teaspoon, a fixed constant here so the arithmetic is reproducible.

## What it does

| Command | What it does |
| --- | --- |
| `check NAME --sugar G_PER_100G --pack G [--serving G] [--limit G]` | one product from its panel |
| `shelf FILE.csv [--limit G]` | a CSV of products, biggest sugar per pack first |

CSV columns: `product`, `sugar_per_100g`, `pack_g`, and optionally `serving_g`. A bad row stops the run and names the line number.

Nothing else: no product database, no barcode scanning, no photos, no network.

## Quick start

```
$ python3 sugar_check.py check "Choco malt drink" --sugar 78 --pack 30 --serving 30
Choco malt drink: 78 g per 100 g (high), 23.4 g in a 30 g pack = 5.9 tsp, 94% of a 25 g day
  a 30 g serving has 23.4 g = 5.9 tsp
  flag: NEAR ONE DAY, HIGH SUGAR
$ python3 sugar_check.py check "Salted peanuts" --sugar 4 --pack 200
Salted peanuts: 4 g per 100 g (low), 8 g in a 200 g pack = 2 tsp, 32% of a 25 g day
  flag: LOW SUGAR
$ python3 sugar_check.py shelf shelf.csv
shelf: 5 items, biggest sugar per pack first
  Digestive biscuits         41.3 g per pack (16.5 g/100 g, medium)  165% of a 25 g day  OVER ONE DAY
  Mango juice                26 g per pack (13 g/100 g, medium)  104% of a 25 g day  OVER ONE DAY
  Choco malt drink           23.4 g per pack (78 g/100 g, high)  94% of a 25 g day  NEAR ONE DAY HIGH SUGAR
  Fruit yoghurt              12 g per pack (12 g/100 g, medium)  48% of a 25 g day
  Salted peanuts             8 g per pack (4 g/100 g, low)  32% of a 25 g day  LOW SUGAR
5 items, 1 above the 22.5 g/100 g line, 2 packs over a 25 g day, average 22.1 g per pack
```

## What the numbers mean

- **Sugar per pack** = sugar per 100 g x pack size / 100. That is what eating the pack costs, which is how a pack is usually eaten.
- **Teaspoons** = grams / 4, rounded to one decimal.
- **Share of a day** = sugar per pack / your limit. Over 100% means one pack passes the line on its own.
- **Flags**: `OVER ONE DAY` above the limit, `NEAR ONE DAY` above three quarters of it, `HIGH SUGAR` above 22.5 g per 100 g, `LOW SUGAR` at 5 g or less.
- **Shelf** sorts by sugar per pack, not per 100 g, because the pack is what you eat. The footer counts how many items are above the high line and how many packs pass a day on their own.

## Limits

- **The label's "sugars" figure is total sugars, not free sugars.** It includes the natural sugar in milk, fruit and malt, so a fruit yoghurt is scored on sugar the WHO line was never about. This tool compares a total-sugar number with a free-sugar reference; that overstates. The README says so rather than hiding it.
- It does no arithmetic the label has not already done: sugar per 100 g, pack size and serving size are yours to read off the pack. A wrong read gives a wrong answer.
- No added-sugar or ingredient analysis, no glycaemic index, no calories, no salt or fat.
- The 22.5 g and 5 g lines are the UK front-of-pack guidance, applied to any product anywhere. They are not an Indian standard, and this tool does not claim one.
- No state, no file, no history: every run is a pure calculation, so nothing to lose and nothing to sync.
- Python 3.9 or newer. No third-party packages.

## Landscape, checked 2026-12-24

None of these were installed, tested or compared; they are what a search for this problem turns up, so that nobody mistakes this repo for the only option.

- **Label-reading guidance** from the NHS and WHO, which is where the thresholds above come from.
- **Food scanning apps** such as the Open Food Facts based scanners and the big commercial nutrition apps, which look a product up by barcode and show its panel.

Those need a database and a camera. This repo needs neither: it does the pack arithmetic on numbers you can see, and it can compare a whole shelf from a CSV in one command.

## Tests

```
python -m unittest -v
```

17 tests, standard library only. They cover the single-product line, the serving line, each flag and its boundary (22.5 exactly is not high, 5 exactly is low), a custom limit, bad and zero inputs, rounding half up, shelf sorting by pack, missing columns, a bad row naming its line, blank lines, a missing file and an empty CSV.

CI runs the same suite on ubuntu-24.04 and windows-latest with Python 3.9 and 3.13.

## License

MIT. Copyright (c) 2026 Mehul Jhabak.
