<!-- footprint-ai tokens:70911756 -->
# AI footprint

This repository was built with about **70.9 M tokens** of AI assistance (373,921 generated; the rest is context the assistant read, 69,266,787 of it from its cache).

| Estimate | low | central | high |
|---|---|---|---|
| Energy | 0.24 kWh | **1 kWh** | 5.9 kWh |
| CO₂e (United States grid, 2025, 384 g/kWh) | 0.094 kg | **0.4 kg** | 2.3 kg |
| Water | 0.32 L | **3.8 L** | 36 L |

The token counts are exact; the energy per token is an assumption (no provider publishes it), so read the range, not the central figure alone.

## What that compares to

| | Same as | low | central | high |
|---|---|---|---|---|
| CO₂e | km in an average petrol car | 0.55 (1 in 2) | **2.4** | 13.4 |
|  | km by high-speed train in France (TGV) | 40.7 | **174** | 987 |
|  | one-way flights Paris–London, one passenger (≈344 km) | 0.0018 (1 in 555) | **0.0077 (1 in 130)** | 0.044 (1 in 23) |
|  | one-way flights Paris–New York, one passenger (≈5,840 km) | 0.00011 (1 in 9,184) | **0.00046 (1 in 2,152)** | 0.0026 (1 in 379) |
| Energy | kettles of 1 L boiled | 2.4 | **10.4** | 59.1 |
|  | smartphone charges | 12.8 | **54.7** | 311 |
|  | washing-machine cycles (their electricity) | 0.44 (1 in 2) | **1.9** | 10.7 |
|  | km in an electric car | 1.3 | **5.4** | 30.9 |
| Water | minutes under a standard shower head | 0.034 (1 in 30) | **0.39 (1 in 3)** | 3.7 |
|  | washing-machine cycles (their water) | 0.0089 (1 in 113) | **0.1 (1 in 10)** | 0.99 |
|  | baths | 0.004 (1 in 251) | **0.047 (1 in 21)** | 0.44 (1 in 2) |

Typical values from public sources, to give a sense of scale, not a measurement: each one's source is in [equivalents.json](https://github.com/GluonTools/footprint-ai/blob/main/equivalents.json).

## How it was counted

- Counted on 1 machine(s)
- Plus 2 entries added by hand
- Energy = tokens × Wh per token (by kind: output, input, cache writes, cache reads) × the data centre's PUE; CO₂e = energy × the grid's intensity; water = cooling water + the power plants' water. Every number, its source and a worked example: [footprint-ai's method](https://github.com/GluonTools/footprint-ai#method).
- Method v2, coefficients db379fa81fe6, updated 2026-12-22
- Computed by [footprint-ai](https://github.com/GluonTools/footprint-ai) from `.footprint-ai/ledger.json` (no prompts, code or paths are kept).
