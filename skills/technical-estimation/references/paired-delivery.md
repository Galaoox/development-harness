# Default paired estimate delivery

Read when choosing, generating or validating a detailed and summary CSV pair. Follow an explicitly requested schema instead of forcing this default.

- Use separate, nonempty files, UTF-8 BOM, semicolon delimiters and exact ordered headers `Titulo;Descripcion;Estimacion`, serialized as `"Titulo";"Descripcion";"Estimacion"`. Quote every field, including headers and numbers; escape an embedded quote by doubling it. Use one physical line per record and no embedded newlines or blank fields.
- Titles are unique; both files have the same exact titles, order and numeric hours. Use nonnegative decimal hours with a dot or comma, without grouping, signs or exponent notation. No total/subtotal rows. Put checkable scope and verification in the detailed description; each condensed line references the exact detailed CSV filename and meets the summary word cap (90 unless configured).
- The default reserve is one final task with the literal title `Uncertainty reserve` and at least one preceding base task. Use `--reserve-title` to choose a different literal. In `--no-reserve` mode (`reserve_title=None` in Python), neither CSV may contain a task titled `Uncertainty reserve` in any position, ignoring surrounding whitespace and case. This mode does not infer any other reserve titles; matching a reserve in reserve-enabled mode is still literal. Apply `--fixed-reserve` or `--reserve-percent` (not both) if there is an agreed arithmetic rule. Percentage applies to base effort without reserve and rounds half up to two decimal places. Without a rule, report the explicit amount without claiming a rate. `--expected-total` compares total effort, including reserve.

The [synthetic detail](../templates/estimate-technical.example.csv) and [summary](../templates/estimate-summary.example.csv) show two tasks totaling 6 hours plus a 25% reserve of 1.50 hours. From the repository root run the [validator](../scripts/validate_estimates.py) exactly as follows:

```sh
python -B skills/technical-estimation/scripts/validate_estimates.py skills/technical-estimation/templates/estimate-technical.example.csv skills/technical-estimation/templates/estimate-summary.example.csv --reserve-percent 25 --expected-total 7.50
```

Record the script exit and resulting arithmetic. `PASS` covers only structure and arithmetic; review the real consumer outcome, dependencies, overlap and feasibility with the estimate's owner.
