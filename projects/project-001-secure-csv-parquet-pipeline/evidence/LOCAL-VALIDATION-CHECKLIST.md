# Local Validation Checklist

- [ ] Only synthetic CSV data was used.
- [ ] `python -m pytest -q` passed.
- [ ] `python -m compileall src tests` passed.
- [ ] Valid, invalid, duplicate, collision, schema, binary, symlink, and concurrency tests passed.
- [ ] Input count equals trusted plus quarantined count.
- [ ] Audit summary contains no raw row or source filename.
- [ ] Quarantine is under `output/`, which Git ignores.
- [ ] No `.env`, database, output, cache, or credential file is staged.
- [ ] No Azure call or resource creation is claimed by this local evidence.

## Observed result

Record the date, Python version, test count, and commit SHA after running the commands. Do not commit generated patient-like records or local database files.
