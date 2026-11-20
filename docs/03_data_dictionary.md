# DATA DICTIONARY

Every column that the project actually uses, with its Spanish source name, the English name
used in code, its unit, and where it comes from.

Source workbooks live in `data/raw/` and are part of the Zenodo dataset
(doi:10.5281/zenodo.18851842, CC BY 4.0).

---

## 1. `Parametros de stock.xlsx` - sheet `ABC-XYZ FO 2023-2024` (header on Excel row 3)

Loaded with `pandas.read_excel(..., header=2)`. Columns are selected **by position** because
the two 12-month blocks repeat the same header names (`Ene`, `Ene.1`, ...); the far-right
duplicate block (columns 58+) is discarded.

| Position | Spanish name | English name | Unit | Notes |
|---|---|---|---|---|
| 0 | Producto | `product` | - | Internal product code (P283...) |
| 1 | Código | `code` | - | Clinical code, joins to Arsenal `CÓDIGO INC` |
| 2 | Medicamento | `drug_name` / `name_es` | - | Free text, Spanish |
| 3 | UM | `unit` | - | Dispensing unit (FA, AM, CM, ...) |
| 4 | Precio Prom Pond | `price` | CLP / unit | Weighted average price |
| 5 | subunidad | `subunit` | - | FO (oncology drugs) or FC (other) |
| 6-17 | Ene ... Dic | `monthly_2023_01` ... `monthly_2023_12` | units | 2023 monthly consumption |
| 18-29 | Ene.1 ... Dic.1 | `monthly_2024_01` ... `monthly_2024_12` | units | 2024 monthly consumption |
| 30 | Consumo anual 2023 | `annual_2023` | units | |
| 31 | Consumo anual 2024 | `annual_2024` | units | |
| 32 | Consumo anual 2023-24 | `annual_2023_24` | units | 24-month total |
| 33-35 | Consumo Promedio mensual ... | `mean_monthly_2023`, `mean_monthly_2024`, `mean_monthly` | units/month | |
| 36 | 80/20 | `pareto_80_20` | - | Sheet's own Pareto flag |
| 37 | DST 2023-2024 | `std_monthly` | units/month | Standard deviation of monthly consumption |
| 38 | coeficiente de variación (CV) | `cv` | - | Dimensionless |
| 39 | Valor Consumo Anual 2023-24 | `annual_value` | CLP/year | Annual consumption value |
| 40-41 | Porcentaje del Total / Acumulado | `value_share`, `value_cumshare` | % | |
| 42 | Clasif. ABC | `abc` | - | Dataset's ABC label |
| 43 | Clasif. XYZ | `xyz` | - | Dataset's XYZ label |
| 44 | Clasif. ABC/XYZ | `abc_xyz` | - | Dataset's combined label |
| 45 | Stock a Junio 2025 | `stock_jun2025` | units | **Initial inventory of the simulation** |
| 46-47 | Meses de inventario | `months_of_inventory`, `_2` | months | |
| 48 | Stock Máximo | `max_stock` | units | Institutional order-up-to level |
| 49 | Punto de repo | `s_inst` | units | Institutional reorder point (baseline S0) |
| 50 | Stock Crítico | `crit_stock` | units | |
| 51 | (Condición crítica) | `crit_condition` | - | Text flag |
| 52 | Demanada diaria (sic) | `d_daily_sheet` | units/day | Sheet's own daily demand |
| 53 | Tiempo prom. entrega (días) | `lt_mean_sheet_days` | days | **= 30 for every row: placeholder, NOT used as a lead time** |
| 54 | Stock de seguridad recalculado | `ss_sheet` | units | Sheet's safety stock (~1 month of demand) |
| 55 | Punto de reorden en base a datos | `s_sheet_data` | units | Sheet's data-based reorder point |
| 56 | Diferencia relativa (%) | `dpr` | **fraction** | Relative difference; text "sin evaluación" for 3 rows, blank for 3 more |

## 2. `Ingresos 2023 -2024 tipos y tiempos de compra.xlsx`

### Sheet `Calculo tiempo de despacho` (header row 0)

| Spanish name | English name | Unit | Notes |
|---|---|---|---|
| producto | `product_key` | - | Free text; mojibake repaired (`ÃCIDO` -> `ÁCIDO`) |
| tipo_compra | `channel` | - | CENABAST, LICITACION, COMPRA AGIL |
| Fecha de solicitud | - | date | not used |
| fecha_ingreso | - | date | not used |
| Tiempo de espera | `days` | days | **used as empirical lead time** |

COMPRA AGIL rows hold Excel date serials (~45,000) in `Tiempo de espera` and are discarded
(9 rows). Columns 7-17 are side calculations and are dropped.

### Sheet `Tipos de compras unidas 2023-24` (header row 1)

| Spanish name | English name | Unit | Notes |
|---|---|---|---|
| Cod | `code` | - | Links the free-text product to a clinical code |
| Producto | `product_key` | - | Join key to the dispatch sheet (exact string match) |
| Tipo de compra | - | - | not used (channel already in the dispatch sheet) |

## 3. Cost workbooks

| File / cell | English name | Unit | Notes |
|---|---|---|---|
| `Costos de proceso de compra.xlsx`, label "Valor hora Hombre" | `K` | CLP / order | 22,189.554517. Staff cost per **hour**; used as the per-order cost. UNCERTAIN (see A-03) |
| same file, "COSTO TOTAL DEL PROCESO" | `procurement_total_process_clp` | CLP | 7,122,847 for 321 h (context only) |
| `Costos indirectos Unidad de Finanzas.xlsx`, row label `hi` | `h` | CLP / unit / year | 31.562954 |

## 4. Event sources

| File / sheet | Column | English name | Unit | Notes |
|---|---|---|---|---|
| `IC CENABAST.xlsx` / `IC 0% 2023-2025` | CODIGO GENERICO | `zgen_code` | - | One row per shortfall report |
| | NOMBRE GENERICO | `generic_name` | - | |
| | Q FALTANTE | `q_short` | units | Unsupplied quantity |
| `Arsenal.xlsx` / `Arsenal` (header row 3) | CÓDIGO INC | `code` | - | Matches the clinical code of the stock sheet |
| | CÓDIGO ZGEN | `zgen_code` | - | Matches the CENABAST generic code |
| `Reclamos.xlsx` / `Hoja1` | MEDICAMENTO | `drug_text` | - | Free text; matched with normalised fuzzy matching |
| | N° DE RECLAMO | `claim_no` | - | |
| `Resumen mermas 2023-2024.xlsx` | Medicamento mayor merma en monto | `drug_text` | - | Top wasted drugs by amount |
| | Valor | `amount` | CLP | |

## 5. Derived columns (written by the pipeline, not present in the sources)

| Column | Definition | Where |
|---|---|---|
| `nonzero_months` | Number of the 24 months with demand > 0 | `items.csv` |
| `dpr` (numeric) | `dpr` parsed as a fraction; text/blank -> NaN (later 0, flagged) | `items.csv` |
| `d_daily`, `sigma_d`, `sigma_month` | Policy demand statistics (see A-07/A-08) | `policy.py` |
| `annual_demand` | 12 x mean monthly demand (expected demand under the bootstrap) | `policy.py` |
| `lt_mean`, `lt_sd`, `lt_median`, `lt_cv`, `lt_source`, `n_sample` | Per-item empirical lead-time statistics | `lead_time_summary.csv` |
| `n_cenabast_shortfall`, `n_complaints`, `n_waste`, `events` | Event counts used by the LRI | `events.csv` |
| `f_dpr`, `g_cv`, `h_ltvar`, `e_events`, `c_abcxyz`, `lri`, `lri_tier` | LRI components and index | `lri.py` |
| `s_s0`, `target_s0`, `s_s1`, `target_s1`, `s_s2`, `q_s2`, `eoq` | Policy parameters | `policy.py` |
