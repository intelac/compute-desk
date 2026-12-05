# Validate GPU-hour forward contracts before they reach the venue

Today the desk forwards anything the fund sends. `qa/desk_conformance.py contract`
shows a GPU model that does not exist, a region we do not deliver in and a
quarter that already ended all going straight to the venue.

Contract code: `GPU-<MODEL>-<REGION>-<YYYY>Q<n>`, e.g. `GPU-H100-TYO-2027Q1`.

- Models: H100, H200, B200, MI300X. Regions: TYO, SJC, IAD, FRA, SIN.
- Delivery quarter must not be before the current quarter.
- Quantity is GPU-hours, in whole 8-GPU node-hours (a multiple of 8).
- Limit orders only. Price is USD per GPU-hour, 0.10 to 20.00 inclusive.
- Symbols that do not start with `GPU-` are not ours: pass them through.

A refused order must not reach the venue, and the fund must get an
ExecutionReport rejection (39=8) whose Text(58) names the offending value.

Done when `python3 qa/desk_conformance.py contract` passes.
