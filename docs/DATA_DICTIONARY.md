# Data dictionary and import contract

## Storage units

- Money: integer Iranian **Toman**. Rial input is accepted only when explicitly labelled and exactly divisible by 10.
- Mileage: integer kilometers.
- Engine displacement: liters (floating point).
- Dates: ISO Gregorian `date` in SQLite. Jalali input is converted at the boundary.
- Manufacturing year: Gregorian integer in SQLite; Jalali input is converted using the first day of that Jalali year. The UI displays a Jalali model year.
- Missing optional values: `NULL` in SQL and `None`/`unknown` at the application boundary.

## Entities

`Vehicle` is a reusable brand/model. `VehicleSpecification` is a reusable variant with trim, year, fuel, transmission and engine fields. `Listing` references one specification and one source. `PriceHistory` references a listing and stores asking or transaction observations. This avoids copying specifications into every advertisement.

## Required import fields

`brand`, `model`, `manufacturing_year`, `mileage_km`, `asking_price_toman`, `city`, and `listing_date` are required. Other fields are optional but are validated when present. Unknown condition labels are rejected rather than silently changed; use `unknown`/`نامشخص` when the value is not known.

## Duplicate policy

1. Exact listing URL.
2. Source + external listing id.
3. Exact specification + mileage + asking price + city + listing date (also catches repeats with different source labels).

`skip` leaves the existing row unchanged. `update` updates the existing row and records changed price observations. Duplicate lookup happens before creating new vehicle/specification records, preventing orphan variants.

## Model target honesty

The default target is `asking_price_toman`; it is not a guaranteed sale price. `transaction_price_toman` can be selected only when enough non-null observations exist. Asking price is excluded from model features to avoid target leakage.
