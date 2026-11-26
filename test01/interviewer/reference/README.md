# NexLoan reference solution

Calibration only. Do not send this tree to candidates.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
make reset-db
make dev
```

```bash
PYTHONPATH=backend python3 -m pytest ../hidden_tests tests -q
```
