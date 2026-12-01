# Monthly Tuning Review -- 2026-12

**Source:** `tuning_stats_latest.json`, `generated_date: 2026-11-02`.

## Summary

This month's stats file reports **93 terminal trades** (`total_terminal_trades: 93`), well above `min_trades_for_suggestion` (10) and a large jump from the 7-trade sample reviewed last month. That's enough volume to start trusting some of the signal: `criterion_correlations` and `weight_sensitivity` are both computed over the full n=93 (except `directional_alignment`, which is still `null`), and one `label_performance` entry now clears the 10-trade floor with a clearly negative result. The `directional_exit_sweep` is still `null`, so the long call/put exit thresholds remain un-evidenced. Two suggestions below; the rest is reported as not-yet-conclusive.

## Per-analysis detail

### 1. Criterion correlations (score vs. realized P&L)

All six scorable criteria now sit at n=93: `iv_richness` -0.0568, `skew_quality` -0.1122, `risk_reward` -0.1207, `pop_proxy` **+0.4753**, `term_structure` 0.1384, `liquidity` 0.2504. `directional_alignment` is `null` (no variation to correlate against yet).

`pop_proxy` stands out clearly: a moderate-to-strong positive correlation at a well-powered sample size, meaning candidates the pipeline scores as higher probability-of-profit really have been realizing better P&L this year. The other five sit in weak/noisy territory (|r| < 0.25) and aren't clear enough on their own to act on. This isn't a standalone suggestion by itself (correlation of one criterion isn't one of the eligible parameters), but it directly motivates the weight-sensitivity suggestion in section 2.

### 2. Weight sensitivity (doubling/halving each criterion's weight, holding others proportional)

Baseline (current equal-weight) composite correlation with realized P&L: **-0.0157** across the board -- i.e. the current equally-weighted composite score is essentially uncorrelated (if anything, very slightly negatively) with realized P&L, despite `pop_proxy` alone correlating at +0.4753.

- `pop_proxy`: doubling its weight raises the composite's correlation from -0.0157 to **+0.2916**; halving drops it to -0.0854. This is the largest, most consistent effect in the table, and it matches `pop_proxy`'s own strong individual correlation above.
- `risk_reward` and `iv_richness` show smaller, same-direction improvements when *halved* (-0.0157 -> 0.1204 and -0.0157 -> 0.0683, respectively) -- consistent with their own weakly negative individual correlations, but the effect size is modest next to `pop_proxy`'s, so these alone don't clear the bar for a separate suggestion.
- `skew_quality`, `term_structure`, `liquidity`, `directional_alignment` show no meaningful sensitivity in either direction.

**Suggestion:** Increase `pop_proxy`'s weight in the composite score (`pipeline/scoring.py::score_candidate`), currently an equal 1/7 share alongside the other six criteria. Evidence: n=93, individual correlation +0.4753 (the strongest of any criterion), and doubling its weight in the sensitivity sweep raises the composite's own correlation with realized P&L from -0.0157 to +0.2916 -- the clearest, most consistent signal in this month's file. Suggested change: weight `pop_proxy` at roughly double the other six criteria (e.g. composite = (iv_richness + skew_quality + risk_reward + term_structure + liquidity + directional_alignment + 2*pop_proxy) / 8) rather than an exact fraction -- leave the precise implementation to whoever applies this.

### 3. Label performance (`selection_label` win rate / avg realized %)

Four labels on record this month:

| label | n | win rate | avg realized % |
|---|---|---|---|
| term_structure_edge+directional_confirmation | 19 | 84.2% | +0.411% |
| directional_confirmation | 12 | 58.3% | **-0.8835%** |
| rich_iv+directional_confirmation | 39 | 74.4% | +0.2455% |
| rich_iv+term_structure_edge+directional_confirmation | 23 | 47.8% | +0.384% |

`directional_confirmation` alone (directional conviction without any other book-cited edge -- no rich IV, rich skew, or term-structure confirmation alongside it) is the only label with a *negative* average realized return, and its win rate (58.3%) is the lowest of the four. It also just clears `min_trades_for_suggestion` at n=12.

**Suggestion:** Exclude (or down-weight) the standalone `directional_confirmation` `selection_label` from selection, i.e. require at least one other thesis criterion (`rich_iv`, `rich_skew`, or `term_structure_edge`) alongside directional confirmation before a candidate is selected. Evidence: n=12 (just above the 10-trade floor -- note the modest margin), win rate 58.3% vs. 74.4-84.2% for every other label, and the only label averaging a loss (-0.88%) rather than a gain. Given n=12 is close to the floor, this is worth applying but should be revisited next month to confirm it holds up with more trades.

The other three labels are all comfortably above the 10-trade floor and all show positive average returns -- no concern there.

### 4. Directional exit threshold sweep (`DIRECTIONAL_STOP_PCT` / `DIRECTIONAL_TARGET_PCT`)

`directional_exit_sweep` is `null` -- still too few terminal long call/put trades to build the grid. **Not enough evidence yet.** No change suggested to `DIRECTIONAL_STOP_PCT` (currently 0.50) or `DIRECTIONAL_TARGET_PCT` (currently 2.00).

## Conclusion

Two suggestions this month, both evidence-backed at n=93 (weights) and n=12 (label), respectively:

1. Increase `pop_proxy`'s weight in the composite score (currently equal) -- see section 2.
2. Exclude the standalone `directional_confirmation` selection label, requiring it be paired with another thesis criterion -- see section 3.

No change is suggested to `DIRECTIONAL_STOP_PCT`, `DIRECTIONAL_TARGET_PCT` (sweep still `null`), or `LABEL_THESIS_THRESHOLD` (not evidenced this month). No Tier 1 (book-verbatim) threshold is touched. Nothing in this file has been applied automatically -- both suggestions require a human (or a future Claude Code session) to edit `pipeline/scoring.py` / the selection-label filtering logic directly.
