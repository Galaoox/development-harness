# UI state and ordering

Read when selection, sort, dependent filters or pagination spans server and client.

1. Trace control state and effective parameters from the UI action through request, producer/filter, stable sort and pagination to display and export. Check that filtering and sorting occur before cutting a page, using a tie-breaker that covers the whole result. Construct a case with an item belonging on the first page whose input arrives late, and tied values across a page boundary. Compare first and later pages and totals without duplicates or drops.
2. Make a selection, change an upstream filter and confirm the dependent filter is recomputed or cleared per contract. Check selection by stable business identity across sort, page change and refresh, and inspect which keys and effective types reach the downstream operation. Distinguish selected visible rows from a full dataset or snapshot before updates or removal.
3. Invert arrival of two requests while changing filters or pages. Verify loading, no-result, failure and settled UI state; a stale response must not replace a newer effective selection unless the contract explicitly permits it. Reconcile displayed and exported order and keys as separate consumers. Record the loaded frontend and backend revisions and each observed request/result pair.
