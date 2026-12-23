<!-- footprint-ai tokens:71914233 -->
# AI footprint

💬 This repository was built with about **71.9 M tokens** of AI assistance (377,714 generated; the rest is context the assistant read, 70,250,969 of it from its cache).

| Estimate | low | central | high |
|---|---|---|---|
| ⚡ Energy | 0.25 kWh | **1.1 kWh** | 6 kWh |
| ☁️ CO₂e (United States grid, 2025, 384 g/kWh) | 0.095 kg | **0.4 kg** | 2.3 kg |
| 💧 Water | 0.32 L | **3.8 L** | 36 L |

The token counts are exact; the energy per token is an assumption (no provider publishes it), so read the range, not the central figure alone.

## What that compares to

| | Same as | low | central | high |
|---|---|---|---|---|
| ☁️ CO₂e | 🚗 km in an average petrol car | 0.56 (1 in 2) | **2.4** | 13.5 |
|  | 🚄 km by high-speed train in France (TGV) | 41.2 | **176** | 1,000 |
|  | ✈️ one-way flights Paris–London, one passenger (≈344 km) | 0.0018 (1 in 549) | **0.0078 (1 in 129)** | 0.044 (1 in 23) |
|  | 🗽 one-way flights Paris–New York, one passenger (≈5,840 km) | 0.00011 (1 in 9,077) | **0.00047 (1 in 2,126)** | 0.0027 (1 in 374) |
| ⚡ Energy | 🫖 kettles of 1 L boiled | 2.5 | **10.5** | 59.8 |
|  | 📱 smartphone charges | 13.0 | **55.4** | 315 |
|  | 🧺 washing-machine cycles (their electricity) | 0.45 (1 in 2) | **1.9** | 10.9 |
|  | 🔌 km in an electric car | 1.3 | **5.5** | 31.3 |
| 💧 Water | 🚿 minutes under a standard shower head | 0.034 (1 in 29) | **0.4 (1 in 3)** | 3.8 |
|  | 🧺 washing-machine cycles (their water) | 0.009 (1 in 112) | **0.11 (1 in 9)** | 1 |
|  | 🛁 baths | 0.004 (1 in 248) | **0.047 (1 in 21)** | 0.45 (1 in 2) |

Typical values from public sources, to give a sense of scale, not a measurement: each one's source is in [equivalents.json](https://github.com/GluonTools/footprint-ai/blob/main/equivalents.json).

## How it was counted

- Counted on 1 machine(s)
- Plus 2 entries added by hand
- Energy = tokens × Wh per token (by kind: output, input, cache writes, cache reads) × the data centre's PUE; CO₂e = energy × the grid's intensity; water = cooling water + the power plants' water. Every number, its source and a worked example: [footprint-ai's method](https://github.com/GluonTools/footprint-ai#method).
- Method v2, coefficients db379fa81fe6, updated 2026-12-23
- Computed by [footprint-ai](https://github.com/GluonTools/footprint-ai) from `.footprint-ai/ledger.json` (no prompts, code or paths are kept).
