# Contributing a failure case

Open a pull request with one reproducible payment failure.
Explain the decision an agent gets wrong and who relies on it.

## Build the example

1. Choose the next free APF number and follow the existing file names.
2. Keep the case self-contained and under 80 lines.
3. Use invented records and integer units. State all trust assumptions.
4. Give BROKEN and CLEAN the same shape. Change only the relevant evidence.
5. Make naive accept both records for a plausible reason.
6. Make reference explain the failure and return None for the control.
7. Set EXPECTED to the exact diagnostic and explain the numbers.
8. Add a test that varies a boundary or removes one observation.
9. Update the runner count, tests and both README tables.

## Check the submission

Run `python3 run_all.py` and `python3 -B -m unittest discover -s tests -v`.
Use plain ASCII and only the Python standard library.
Exclude personal data, private records, credentials and machine details.
Do not require a wallet, a network connection or a special device.
Include the comparison row and the clean result in the pull request.
Submit only work you can share under Apache-2.0.
