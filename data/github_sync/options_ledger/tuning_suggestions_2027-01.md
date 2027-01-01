# Monthly Tuning Review -- 2027-01

**Source:** `tuning_stats_latest.json`, `generated_date: 2026-12-02`.

## Summary

This month's stats file reports **227 terminal trades** (`total_terminal_trades: 227`), well above `min_trades_for_suggestion` (10) and more than double the 93-trade sample reviewed last month. `criterion_correlations` and `weight_sensitivity` are both computed over the full n=227 (`directional_alignment` is still `null` -- no variation to correlate against yet). All four `label_performance` entries clear the 10-trade floor, ranging from n=23 to n=83. `directional_exit_sweep` is still `null`, so the long call/put exit thresholds (`DIRECTIONAL_STOP_PCT`, `DIRECTIONAL_TARGET_PCT`) remain un-evidenced. The two suggestions below both repeat findings first raised in `tuning_suggestions_2026-12.md` (neither has been applied to `pipeline/scoring.py` yet) and are now backed by a substantially larger, more robust sample.

## Per-analysis detail

### 1. Criterion correlations (score vs. realized P&L)

All six scorable criteria sit at n=227: `iv_richness` -0.0489, `skew_quality` -0.214, `risk_reward` 0.0549, `pop_proxy` **+0.286**, `term_structure` 0.1021, `liquidity` 0.0031. `directional_alignment` is `null`.

`pop_proxy` is again the clearest signal: the only criterion with a consistent, moderate positive correlation with realized P&L. Its magnitude is smaller than last month's (+0.4753 at n=93), as expected with more data smoothing out an early read, but it remains the largest positive correlation by a clear margin and is now backed by more than double the sample. `skew_quality` has the largest-magnitude correlation overall (-0.214, negative), but as section 2 shows, that doesn't translate into a clear weight-sensitivity effect, so it isn't turned into a suggestion on its own. The rest sit in weak/noisy territory (|r| < 0.11) and aren't actionable by themselves. None of this is a standalone suggestion (correlation of one criterion isn't itself an eligible parameter), but it motivates section 2.

### 2. Weight sensitivity (doubling/halving each criterion's weight, holding others proportional)

Baseline (current equal-weight, 1/7 each) composite correlation with realized P&L: **0.085** across the board.

- `pop_proxy`: doubling raises the composite's correlation from 0.085 to **0.2355** (+0.1505); halving drops it to 0.0312 (-0.0538). This is, again, the largest and most consistent effect in the table, matching `pop_proxy`'s own strongest positive individual correlation.
- `iv_richness`: halving raises it to 0.1345 (+0.0495); doubling drops it to -0.0135 (-0.0985). Directionally consistent with its own weakly negative correlation, but the effect size is well under a third of `pop_proxy`'s.
- `risk_reward`: halving raises it to 0.1003 (+0.0153); doubling drops it to 0.0664 (-0.0186). Small effect.
- `term_structure`: doubling raises it to 0.1042 (+0.0192); halving drops it to 0.0756 (-0.0094). Small effect.
- `skew_quality`: doubled 0.0823, halved 0.0873 -- barely moves from baseline despite having the largest-magnitude individual correlation of any criterion. Worth flagging as a non-finding: no clear, actionable sensitivity here this month.
- `liquidity`: doubled 0.0874, halved 0.0798 -- flat, consistent with its near-zero individual correlation.
- `directional_alignment`: flat at 0.085 in both directions -- no variance to correlate against.

**Suggestion (reaffirming `tuning_suggestions_2026-12.md` section 2, not yet applied):** Increase `pop_proxy`'s weight in the composite score (`pipeline/scoring.py::score_candidate`), currently an equal 1/7 share alongside the other six criteria. Evidence: n=227 (more than double last month's n=93), individual correlation +0.286 (still the strongest of any criterion), and doubling its weight in the sensitivity sweep raises the composite's own correlation with realized P&L from 0.085 to 0.2355 -- unchanged in direction from last month and still the clearest, most consistent signal in the table. Suggested change (same as last month, unchanged): weight `pop_proxy` at roughly double the other six criteria, e.g. `composite = (iv_richness + skew_quality + risk_reward + term_structure + liquidity + directional_alignment + 2*pop_proxy) / 8` rather than an exact fraction -- leave the precise implementation to whoever applies this.

### 3. Label performance (`selection_label` win rate / avg realized %)

Four labels on record this month:

| label | n | win rate | avg realized % |
|---|---|---|---|
| term_structure_edge+directional_confirmation | 58 | 79.3% | +22.41% |
| directional_confirmation | 23 | 65.2% | **-4.23%** |
| rich_iv+term_structure_edge+directional_confirmation | 63 | 63.5% | +7.75% |
| rich_iv+directional_confirmation | 83 | 68.7% | +12.68% |

The standalone `directional_confirmation` label (directional conviction with no other book-cited edge alongside it -- no rich IV, rich skew, or term-structure confirmation) is the only label with a *negative* average realized return (-4.23%), while every other label averages a solidly positive return (+7.75% to +22.41%). To be precise about what the evidence does and doesn't show: its win rate (65.2%) is not the strict lowest of the four -- `rich_iv+term_structure_edge+directional_confirmation` is slightly lower at 63.5% -- so the clear, actionable signal here is the negative average return, not the win rate. Sample size is n=23, comfortably above `min_trades_for_suggestion` and nearly double last month's n=12 for the same label.

**Suggestion (reaffirming `tuning_suggestions_2026-12.md` section 3, not yet applied):** Exclude (or down-weight) the standalone `directional_confirmation` `selection_label` from selection, i.e. require at least one other thesis criterion (`rich_iv`, `rich_skew`, or `term_structure_edge`) alongside directional confirmation before a candidate is selected. Evidence: n=23 (up from n=12 last month, and now further from the evidence floor), avg realized -4.23% vs. +7.75% to +22.41% for every other label, and it remains the only label averaging a loss. This is the same finding as last month, now on a larger and more convincing sample.

The other three labels are all comfortably above the 10-trade floor and all show positive average returns -- no concern there.

### 4. Directional exit threshold sweep (`DIRECTIONAL_STOP_PCT` / `DIRECTIONAL_TARGET_PCT`)

`directional_exit_sweep` is `null` -- still too few terminal long call/put trades to build the grid, even though the overall trade count (227) is now large. **Not enough evidence yet.** No change suggested to `DIRECTIONAL_STOP_PCT` (currently 0.50) or `DIRECTIONAL_TARGET_PCT` (currently 2.00).

## Conclusion

Two suggestions this month, both repeats of last month's findings now backed by a substantially larger sample (n=227 vs. n=93 overall; n=23 vs. n=12 for the label-specific finding):

1. Increase `pop_proxy`'s weight in the composite score (currently equal) -- see section 2.
2. Exclude the standalone `directional_confirmation` selection label, requiring it be paired with another thesis criterion -- see section 3.

Neither suggestion has been applied to `pipeline/scoring.py` since it was first raised in `tuning_suggestions_2026-12.md`; both continue to hold up as the sample has grown, which is itself mild additional support for acting on them. No change is suggested to `DIRECTIONAL_STOP_PCT`, `DIRECTIONAL_TARGET_PCT` (sweep still `null`), or `LABEL_THESIS_THRESHOLD` (not evidenced this month). No Tier 1 (book-verbatim) threshold is touched. Nothing in this file has been applied automatically -- both suggestions require a human (or a future Claude Code session) to edit `pipeline/scoring.py` / the selection-label filtering logic directly.
