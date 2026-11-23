# The maintenance suite's repository

Each trial of the `maintenance` Harbor suite boots from the `creditlib-suite` image, which this folder defines: `creditlib.py`, `trend.py` and their tests, as they were when the suite's tasks were written.

It's a snapshot on purpose. The live library is in `src/credit_memo/sandbox/`, and it changes when an issue is fixed. A task has to keep starting from the library that still has the fault, or it stops measuring anything.
