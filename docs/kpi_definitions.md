# KPI definitions

All three KPIs are views in `qkpi_gold`, built on the gold base views, with the columns
from `docs/kpi_contract.md`: grain columns, `numerator`, `denominator`, `rate`.
An order belongs to the month in which it **started** (`order_month`).
When rates are combined across rows (for example all plants in one month), use
`sum(numerator) / sum(denominator)`, never the average of `rate`.

## Scrap rate: `kpi_scrap_rate`

**Question:** what share of the units we produced did we throw away?

| | |
|---|---|
| Numerator | sum of `scrapped_quantity` of all scrap bookings on the orders in the group |
| Denominator | sum of `quantity_produced` of all orders in the group |
| Grain | month × plant × product family |
| Source | `v_production_orders`, `v_scrap` |

**Edge cases.** A group with production but no scrap has rate 0 and still appears.
Scrap is counted in the month of the order it is booked on, not the month of the
booking, so scrap and production always match up. Quarantined orders (silver rules
R02–R04) are missing from both numerator and denominator.

## First pass yield: `kpi_first_pass_yield`

**Question:** of the orders we inspected, how many passed at the first attempt?

| | |
|---|---|
| Numerator | orders whose **first** inspection (earliest `inspection_ts`) has result `pass` |
| Denominator | orders with at least one inspection |
| Grain | month × plant × product family |
| Source | `v_inspections` |

**Edge cases.** FPY counts orders, not units: inspection results are recorded per
order. An order that is reworked and passes at the second inspection counts as
**not** first-pass, which is the point of the KPI: rework costs time even when the
part is shipped. Orders never inspected are excluded from the denominator, not
counted as failures. If two inspections of an order have the same timestamp, the
lower `inspection_id` counts as first.

## Complaint rate: `kpi_complaint_rate`

**Question:** how many customer complaints do we get per unit produced?

| | |
|---|---|
| Numerator | number of complaints received in the month for the product family |
| Denominator | units produced (`quantity_produced`) in the same month for the same product family |
| Grain | month × product family (complaints carry no plant) |
| Source | `v_customer_complaints`, `v_production_orders` |

**Edge cases.** A complaint relates to a product shipped weeks earlier, so complaints
and production in the same month are only loosely linked. This is a standard
simplification for a monthly KPI, and a trailing 3-month production denominator
would be the next refinement. The rate is very small; reports show it as a
percentage with three decimals (or multiply by 1,000,000 for ppm). Complaints with no
product family are quarantined in silver (R02) and so are not counted.
