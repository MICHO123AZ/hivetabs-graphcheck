# Contributing to HiveTabs

Start with `python -m unittest discover -s tests -v` from the checkout.
Please include a small synthetic example, the expected result and the Python
version with a bug report. Remove personal data and confidential inputs.

For a change to the solver, add a regression case checked against direct
enumeration or a hand calculation. Keep exact arithmetic and distinguish an
incomplete search from a proof of optimality. Use the standard library for
runtime code. Include only work you are entitled to distribute under MIT.

The repository uses a narrow ignore list. Check `git status --ignored`
when adding a new type of file and review the staged diff before committing.
Do not post credentials or sensitive security reports in public issues.
