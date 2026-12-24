#!/usr/bin/env python3
"""sugar-check - what one pack of a packaged snack costs you in sugar.

Reads the numbers straight off a nutrition panel (sugar per 100 g, pack
size, serving size) and turns them into sugar per pack, teaspoons, and a
share of a day's free-sugar reference. A whole shelf can be compared at
once from a CSV. No dependencies, no network, no clock reads.
"""

from __future__ import annotations

import argparse
import csv
import io
import os
import re
import sys

HIGH_PER_100G = 22.5   # the front-of-pack "high" line for total sugars
LOW_PER_100G = 5.0     # the front-of-pack "low" line
TSP_G = 4.0            # grams of sugar in a level teaspoon
DAY_LIMIT = 25.0       # WHO free-sugar reference for an adult, grams


class UserError(Exception):
    """Something the person running the tool can fix."""


NUMBER_RE = re.compile(r"^\d+(\.\d+)?$")


def parse_number(text, what):
    value = (text or "").strip()
    if not NUMBER_RE.match(value):
        raise UserError("error: %s needs a number, got %r" % (what, text))
    number = float(value)
    if number <= 0:
        raise UserError("error: %s must be more than zero, got %r" % (what, text))
    return number


def round1(number):
    return int(number * 10 + 0.5) / 10.0


def fmt(number):
    if float(number).is_integer():
        return "%d" % int(number)
    return "%.1f" % number


def band(sugar_per_100g):
    if sugar_per_100g > HIGH_PER_100G:
        return "high"
    if sugar_per_100g <= LOW_PER_100G:
        return "low"
    return "medium"


def measure(sugar, pack, serving=None, limit=DAY_LIMIT):
    per_pack = sugar * pack / 100.0
    share = per_pack / limit * 100.0
    flags = []
    if per_pack > limit:
        flags.append("OVER ONE DAY")
    elif per_pack > limit * 0.75:
        flags.append("NEAR ONE DAY")
    if sugar > HIGH_PER_100G:
        flags.append("HIGH SUGAR")
    elif sugar <= LOW_PER_100G:
        flags.append("LOW SUGAR")
    return {
        "per_pack": per_pack,
        "teaspoons": per_pack / TSP_G,
        "share": share,
        "per_serving": None if serving is None else sugar * serving / 100.0,
        "serving_teaspoons": None if serving is None else sugar * serving / 100.0 / TSP_G,
        "flags": flags,
    }


def check_lines(name, sugar, pack, serving=None, limit=DAY_LIMIT):
    result = measure(sugar, pack, serving, limit)
    lines = [
        "%s: %s g per 100 g (%s), %s g in a %s g pack = %s tsp, %d%% of a %s g day"
        % (
            name,
            fmt(sugar),
            band(sugar),
            fmt(round1(result["per_pack"])),
            fmt(pack),
            fmt(round1(result["teaspoons"])),
            int(result["share"] + 0.5),
            fmt(limit),
        )
    ]
    if serving is not None:
        lines.append(
            "  a %s g serving has %s g = %s tsp"
            % (
                fmt(serving),
                fmt(round1(result["per_serving"])),
                fmt(round1(result["serving_teaspoons"])),
            )
        )
    if result["flags"]:
        lines.append("  flag: %s" % ", ".join(result["flags"]))
    return lines


def cmd_check(args):
    name = (args.name or "").strip()
    if not name:
        raise UserError("error: a product needs a name")
    sugar = parse_number(args.sugar, "--sugar")
    pack = parse_number(args.pack, "--pack")
    serving = parse_number(args.serving, "--serving") if args.serving is not None else None
    limit = parse_number(args.limit, "--limit") if args.limit is not None else DAY_LIMIT
    return check_lines(name, sugar, pack, serving, limit)


def read_shelf(path):
    if not os.path.exists(path):
        raise UserError("error: no file %r" % path)
    with io.open(path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise UserError("error: %s is empty" % path)
        columns = [name.strip().lower() for name in reader.fieldnames]
        for required in ("product", "sugar_per_100g", "pack_g"):
            if required not in columns:
                raise UserError("error: %s needs a %r column" % (path, required))
        rows = []
        for number, raw in enumerate(reader, start=2):
            record = {}
            for key, value in raw.items():
                if key is None:
                    continue
                record[key.strip().lower()] = (value or "").strip()
            if not any(record.values()):
                continue
            product = record.get("product", "")
            if not product:
                raise UserError("error: %s line %d has no product name" % (path, number))
            try:
                sugar = parse_number(record.get("sugar_per_100g"), "sugar_per_100g")
                pack = parse_number(record.get("pack_g"), "pack_g")
                serving = record.get("serving_g") or None
                if serving is not None:
                    serving = parse_number(serving, "serving_g")
            except UserError as exc:
                raise UserError("%s line %d: %s" % (path, number, str(exc)[len("error: "):]))
            rows.append((product, sugar, pack, serving))
    return rows


def cmd_shelf(args):
    rows = read_shelf(args.file)
    if not rows:
        raise UserError("error: %s has no rows" % args.file)
    limit = parse_number(args.limit, "--limit") if args.limit is not None else DAY_LIMIT
    measured = []
    for product, sugar, pack, serving in rows:
        measured.append((measure(sugar, pack, serving, limit), product, sugar, pack))
    measured.sort(key=lambda row: (-row[0]["per_pack"], row[1]))
    lines = ["shelf: %s, biggest sugar per pack first" % plural(len(measured), "item")]
    for result, product, sugar, pack in measured:
        lines.append(
            "  %-26s %s g per pack (%s g/100 g, %s)  %d%% of a %s g day%s"
            % (
                product[:26],
                fmt(round1(result["per_pack"])),
                fmt(sugar),
                band(sugar),
                int(result["share"] + 0.5),
                fmt(limit),
                ("  " + " ".join(result["flags"])) if result["flags"] else "",
            )
        )
    high = len([row for row in measured if row[2] > HIGH_PER_100G])
    over = len([row for row in measured if row[0]["per_pack"] > limit])
    total = sum(row[0]["per_pack"] for row in measured)
    lines.append(
        "%s, %s above the %s g/100 g line, %s over a %s g day, average %s g per pack"
        % (
            plural(len(measured), "item"),
            "%d" % high,
            fmt(HIGH_PER_100G),
            plural(over, "pack", "packs"),
            fmt(limit),
            fmt(round1(total / len(measured))),
        )
    )
    return lines


def plural(count, word, many=None):
    return "%d %s" % (count, word if count == 1 else (many or word + "s"))


def build_parser():
    parser = argparse.ArgumentParser(
        prog="sugar-check",
        description="What one pack of a packaged snack costs you in sugar.",
    )
    sub = parser.add_subparsers(dest="command")

    check = sub.add_parser("check", help="one product, from its nutrition panel")
    check.add_argument("name")
    check.add_argument("--sugar", required=True, help="total sugars per 100 g")
    check.add_argument("--pack", required=True, help="pack size in grams")
    check.add_argument("--serving", help="serving size in grams")
    check.add_argument("--limit", help="your own daily free-sugar reference in grams (default %s)" % fmt(DAY_LIMIT))
    check.set_defaults(func=cmd_check)

    shelf = sub.add_parser("shelf", help="a CSV of products: product, sugar_per_100g, pack_g, serving_g")
    shelf.add_argument("file")
    shelf.add_argument("--limit", help="your own daily free-sugar reference in grams (default %s)" % fmt(DAY_LIMIT))
    shelf.set_defaults(func=cmd_shelf)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_help(sys.stderr)
        return 2
    try:
        for line in args.func(args):
            print(line)
    except UserError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except OSError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
