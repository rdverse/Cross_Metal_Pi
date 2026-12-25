"""Turns the timings into yes or no, following the rules in the spec.

The best setting is picked on the odd rounds and judged on the even ones.
Picking and judging on the same rounds would reward lucky timings.
"""

from statistics import median

NEEDED = 0.10  # a change counts if latency drops by at least this much


def judge(rounds, candidates, baseline):
    """Compare the best candidate with the baseline.

    rounds is a list, in the order measured, of {setting: latency in ms}.
    """
    picking, judging = rounds[0::2], rounds[1::2]
    if not judging:
        raise ValueError("at least two rounds are needed")

    def typical(setting):
        return median(one[setting] for one in picking)

    best = min(candidates, key=typical)
    gains = [(one[baseline] - one[best]) / one[baseline] for one in judging]
    return {
        "best": best,
        "baseline": baseline,
        "gain": median(gains),
        "lowest_gain": min(gains),
        "highest_gain": max(gains),
        "matters": median(gains) >= NEEDED and min(gains) > 0,
    }


def judge_all(rounds):
    """Answer the three questions for one link speed and one amount of work.

    Settings are (pieces, layout) pairs.
    """
    settings = list(rounds[0])
    by_rows = [setting for setting in settings if setting[1] == "rows"]
    by_patches = [setting for setting in settings if setting[1] == "patches"]
    whole = (1, "rows")
    tile_size = judge(rounds, by_rows, whole)
    return {
        "tile size": tile_size,
        "layout": judge(rounds, by_patches, tile_size["best"]),
        "both": judge(rounds, settings, whole),
    }
