# Product-level evidence from China's critical-mineral export controls, 2023–2025

Replication data and code for a study of the effects of China's export licensing of critical minerals on Chinese
export volumes, export prices, replacement by other suppliers and rerouting through third countries.

Between August 2023 and April 2025 China required export licenses for five groups of minerals:

| Wave | Announcement (MOFCOM–GACC) | Products | Effective month |
|---|---|---|---|
| W1 | 2023 No. 23 | Gallium and germanium | August 2023 |
| W2 | 2023 No. 39 | Graphite | December 2023 |
| W3 | 2024 No. 33 | Antimony | September 2024 |
| W4 | 2025 No. 10 | Tungsten, tellurium, bismuth, molybdenum, indium | February 2025 |
| W5 | 2025 No. 18 | Samarium, gadolinium, terbium, dysprosium, lutetium, scandium, yttrium | April 2025 |

Each eight-digit (HS8) export line is coded as fully listed, partially listed or unlisted, from the ten-digit
reference customs codes quoted in the announcements. Each wave is estimated as a separate event in a stacked Poisson
(PPML) event study that compares the fully listed lines with 28 mineral products China did not restrict. With two to
sixteen treated lines per wave, inference is by randomization tests (on the coefficient and its t-statistic),
placebo control dates and synthetic controls. Monthly imports by origin of six large importers measure replacement,
prices paid and rerouting.

## Data

All data are public. The files used in the analysis are included.

| Folder / file | Content | Source |
|---|---|---|
| `data/raw/gacc/gacc_T_*.csv` | China's monthly exports by HS8 line and destination for the 25 HS6 headings that contain a listed product, January 2019–September 2026 | General Administration of Customs of China, online statistics platform (stats.customs.gov.cn), downloaded November 2026 |
| `data/raw/gacc/gacc_C8_*.csv` | Same, comparison products, January 2025–September 2026 | as above |
| `data/raw/gacc/gacc_C_*.csv` | Comparison products at HS6, 2025–2026 (used only to check HS8 coverage) | as above |
| `data/raw/comtrade/china_exports_hs6_monthly.csv` | China's monthly exports by HS6 and destination, 2019–2024 | UN Comtrade (comtradeplus.un.org), downloaded November 2026 |
| `data/raw/comtrade/comtrade_refill_controls.csv` | Comparison-product months re-downloaded after failed calls | UN Comtrade |
| `data/raw/comtrade/mirror_imports_hs6_monthly.csv` | Monthly imports of the United States, Japan, Germany, the Netherlands, India and Korea by origin, 19 HS6 lines, January 2022–August 2026 (Korea to December 2025) | UN Comtrade |
| `data/reference/hs8_codes.csv` | HS8 lines downloaded, years in the tariff, GACC description | compiled from the GACC tariff nomenclature |
| `data/reference/products.csv` | HS6 lines and their role (treated family or comparison product) | compiled |
| `data/reference/gacc_query_plan.csv` | The GACC queries (codes, period, file name) that produced each raw file | compiled |
| `data/reference/gacc_partner_m49.csv` | GACC partner codes matched to UN M49 country codes | compiled |
| `data/processed/` | Analysis panels and the legal coding, built by `code/03_build_panels.py` and `code/05_legal_coding.py` | derived |

GACC files are CSV in GB18030 encoding, with quantities in kilograms and values in US dollars. Two treated-line files
(`gacc_T_2021_01-12_b2.csv`, `gacc_T_2024_01-12_b1.csv`) report values in renminbi; `03_build_panels.py` converts
them to US dollars at the HS6-month rate implied by Comtrade. `gacc_C_2026_01-09.csv` is also in renminbi and is not
used in estimation. The GACC platform has no API; the files were downloaded by hand, one query
per file, as listed in `gacc_query_plan.csv`. The Comtrade files can be downloaded again with `01_download_comtrade_exports.py`
and `02_download_comtrade_imports.py`; a new download may differ because Comtrade revises its data.

## Code

Python 3.11 or later. Install the packages with `pip install -r requirements.txt`, then run everything from the
repository root:

```
python code/run_all.py
```

Results are written to `results/tables/` (CSV and TXT) and `results/figures/` (PNG and TIFF, 600 dpi). The
randomization scripts (08, 11, 12, 13, 14) take most of the run time, about 6–10 hours on two CPU cores. Random seeds
are fixed in `code/common.py`.

| Script | What it does | Main outputs |
|---|---|---|
| `01_download_comtrade_exports.py` | Downloads China's HS6 exports from UN Comtrade (not run by `run_all.py`) | `data/raw/comtrade/china_exports_hs6_monthly.csv` |
| `02_download_comtrade_imports.py` | Downloads the six importers' imports by origin (not run by `run_all.py`) | `data/raw/comtrade/mirror_imports_hs6_monthly.csv` |
| `03_build_panels.py` | Reads the GACC files, checks them, converts renminbi values, builds the treated and comparison panels | `data/processed/*.csv`, `gacc_file_report.csv` |
| `04_validate_against_comtrade.py` | Compares the GACC files with Comtrade HS6 exports for 2019–2024 | `validation_gacc_vs_comtrade.txt` |
| `05_legal_coding.py` | Codes every HS8 line as fully listed, partially listed or unlisted, with the reference codes | `data/processed/hs8_legal_status.csv` |
| `06_descriptives.py` | Descriptive statistics before each control; pre-period volume and raw change of each fully listed line | `table1_descriptives.csv`, `fully_listed_lines.csv` |
| `07_baseline.py` | Baseline stacked PPML estimates by wave, quantity and value | `baseline_by_wave.csv` |
| `08_randomization_inference.py` | Randomization p-values for the coefficient and the t-statistic; equal-weighted and collapsed versions | `randomization_inference.csv` |
| `09_placebo_dates.py` | Estimates at every earlier placebo control date (fully listed, partially listed and unlisted lines) | `placebo_dates_*.csv` |
| `10_synthetic_control.py` | Synthetic control for each wave with placebo p-values | `synthetic_control.csv` |
| `11_line_level.py` | Each fully listed line alone, with randomization p-values | `line_level_effects.csv` |
| `12_event_study.py` | Event-study bins with randomization bands; joint and linear pre-trend tests | `event_study_bins.csv`, `pretrend_tests.csv` |
| `13_value_unit_value.py` | Export value and unit value, with randomization p-values | `value_unit_value.csv` |
| `14_scope.py` | Partially listed and unlisted lines, with randomization p-values | `scope_partial_unlisted.csv` |
| `15_robustness.py` | Alternative windows, trends, samples, weights and comparison groups | `robustness.csv` |
| `16_destinations.py` | Exports to the United States by month; destination shares | `us_exports_monthly.csv`, `destination_shares.csv` |
| `17_importer_origins.py` | Six importers' imports of graphite, antimony and bismuth by origin | `importer_origin_totals.csv`, `importer_origin_detail.csv` |
| `18_importer_prices.py` | Unit values paid by importers, Chinese and other origins | `importer_unit_values.csv` |
| `19_passthrough.py` | Pass-through test for rerouting through third countries | `passthrough.csv` |
| `20_mirror_gap.py` | Mirror-gap measure of indirect shipment of Chinese-origin goods | `mirror_gap_offsets.csv`, `mirror_gap_annual.csv` |
| `21_figures.py` | Figures | `results/figures/*.png`, `*.tif` |

`common.py` holds the paths, the effective months, the stacking function and the estimation helpers;
`importer.py` holds the loaders for the importer-side data.

## Main definitions

- Event time is measured from the month in which the licensing requirement took effect. The baseline window is months
  −24 to +12, with an anticipation term for months −2 and −1.
- Fixed effects: product × stack and month × stack. Products with no exports in their window are dropped.
- "Clean" importer-side lines are HS6 lines in which listed products carry the line: natural graphite (250410),
  antimony oxides (282580), unwrought antimony (811010) and bismuth (810610).
- HS8 line 28469096 (other yttrium compounds) is partially listed: only its subheading 2846909690 is listed, not
  2846909601 (LED phosphors).

## License

Code: MIT License (see `LICENSE`). Data: the raw files are redistributed from GACC and UN Comtrade for research use;
cite the original sources when using them.

## Author

Abdelhadi Benghalem, University Center of Maghnia, Tlemcen, Algeria. E-mail: a.benghalem@cu-maghnia.dz.
ORCID: [0000-0003-4057-7448](https://orcid.org/0000-0003-4057-7448).
