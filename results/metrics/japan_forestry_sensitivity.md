# NPK-Japan Agriculture sensitivity (林業 inclusion)

Generated: 2026-05-09T06:52:31.122333+00:00

LFS 2024 Table 12.2 reports `Agriculture and forestry` as a combined major division (women % = 38.1%). The published NPK-Japan comparison used substring `'農業'` only on the NPK side, which may under-include forestry-related personas. This sensitivity check expands NPK-side substring matching to `'農業|林業'`.

| matching rule | $n_{\rm NPK}$ | NPK \% | LFS \% | $\Delta$pp | ratio |
|---|---|---|---|---|---|
| `農業` only (current paper) | 19,398 | 52.71 | 38.1 | +14.61 | 1.383 |
| `農業|林業` (sensitivity) | 19,993 | 52.66 | 38.1 | +14.56 | 1.382 |

Difference: NPK women % shifts by $|+0.05|$\,pp, ratio shifts by $+0.001\times$.