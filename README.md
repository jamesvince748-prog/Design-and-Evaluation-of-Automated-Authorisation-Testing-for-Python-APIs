# Authorisation Lab

**Shane Driushan Gomez** · Cyber Security Individual Project, Module 2203

Design and Evaluation of Automated Authorisation Testing for Python APIs

[Local API guide](docs/API.md) · [Test collection](docs/Authorisation-Lab.postman_collection.json) · [Recorded study](evidence/summary.json) · [Test evidence](docs/screenshots/) · [Verification workflow](.github/workflows/tests.yml)

![Overview of Authorisation Lab showing reference checks and the six offline families](docs/screenshots/07-overview.png)

## Start the application

Extract the project first. Use Python 3.12 with pip and venv. The first setup needs internet access for the locked Python packages. The interface, fonts, application, tests and recorded data then run locally.

- **Windows** — Double-click **Start-Lab.bat**. To run the regression suite and a fresh study, use **Test-Lab.bat** afterwards.
- **Linux or macOS** — Run `sh start-lab.sh` from this directory.
- **Read results immediately** — Open [evidence/report.html](evidence/report.html) from your extracted copy in a browser. This file works offline and shows both budgets.

The server opens [http://127.0.0.1:8765](http://127.0.0.1:8765). Keep its terminal open. Stop it with Ctrl+C. To change the port, activate the virtual environment and run `python -m lab --port 8766 --open`. The supplied collection and probe use port 8765.

### Manual setup

```sh
python -m venv .venv
```

Activate the environment in the same terminal. Use `.venv\Scripts\activate.bat` in Windows Command Prompt or `source .venv/bin/activate` in Bash. Then run the following commands.

```sh
python -m pip install -r requirements-lock.txt
python -m pip check
python tools/environment.py
python -m lab --open
```

## A short demonstration

1. Open **Case runner** and run example **11**. A cleared manager edits a restricted departmental report. The response is 200 and the stored version advances to 2.
2. Select **12** and run it. The manager lacks clearance. The correct outcome is 403 and the row remains at version 1. Open **Response** and **SQLite** to compare what the caller and the observer can see.
3. Run **16** and **15** for the difference between an identity challenge and successful removal. Export an individual check as JSON.
4. In **Documents**, select Mia Chen and then Leo Grant. The visible document lists differ. Sam Lee is the cleared administrator who can restore the fictional documents. Restoring the demo discards all shared demo edits.
5. Open **Study results**. Switch between 96 checks and the first 36 per seed. The family chart counts distinct models out of three. The frequency table separately counts trials out of sixty.
6. In **Evidence**, download the archived outputs or start a new comparison. New studies use temporary fixtures and write to a fresh folder in `runs/`.

## Run the tests

Use a second terminal with the virtual environment active. Only the last probe needs the running browser server.

```sh
python -m pytest -q
python -m lab.study --validate
python -m lab.study --verify evidence
python -m lab.study
python tools/reconcile.py --repeat
python tools/probe.py
```

The frozen release is `run-20261220T112843Z-3e3d5d`. The package contains [pytest output](docs/regression.txt), [the two-run comparison](docs/repeat.txt) and [Newman output](docs/newman.txt). The repeat script compares the ordered input keys and outcomes and all first-hit and stopping counts. Runtime and identifiers will change. A dependency or strategy change can also affect the sequence. Keep the released input files and line endings intact to verify the old evidence.

For Postman, import [the collection](docs/Authorisation-Lab.postman_collection.json) and run it against the local service. The optional command-line equivalent needs Newman installed separately.

```sh
newman run docs/Authorisation-Lab.postman_collection.json
```

## Measured results

The reference service matched all **1,956** expected HTTP outcomes across **535** distinct abstract inputs. The regression suite passed **53 tests**. Newman completed **37 requests and 146 assertions**. These are separate checks, with some inputs in common.

| Selector | Models reached | Trials with a difference | Comparisons | Median models per sequence |
|---|---:|---:|---:|---:|
| Fixed examples | 15 / 18 | 15 / 18 | 273 | 15 |
| Generated, first 36 | 14 / 18 | 68 / 360 | 11,486 | 4 |
| Generated, up to 96 | 17 / 18 | 124 / 360 | 27,075 | 6 |

The shorter budget reuses each longer sequence. It is never added to the longer total. The 18 variants are offline changes to observations. They have no HTTP routes. The study measures detection of known changes using synthetic data in one bounded policy.

## Project map

| Location | Purpose |
|---|---|
| lab/service.py | FastAPI personnel and document operations, server policy and SQLite transactions |
| lab/domain.py and protocol/rules.json | Finite case vocabulary and separate decision table |
| lab/fixture.py | Temporary SQLite harness and HTTP observer |
| lab/selectors.py and protocol/fixed.csv | Named inputs and seeded Hypothesis generation |
| lab/benchmark.py and protocol/ | Offline models and independently specified controls |
| lab/study.py | Measurement, export, verification and repeatable command-line execution |
| lab/app.py and lab/static/ | Browser UI, local routes and job progress |
| tests/ | API, state, concurrency, integrity and experiment tests |
| evidence/ | Archived observations, trial summaries and a standalone report |
| docs/ | Test collection, schema, terminal logs and twenty unedited screenshots |

## Local use and troubleshooting

Only fictional documents belong in this application. The account selector deliberately permits switching identities. It is a classroom demonstration without a production sign-in system. Keep it on the loopback interface. No cloud database, API key or live external service is required.

If the app does not open, check the terminal for missing dependencies or a busy port. If the verification command reports changed inputs, restore an unedited release copy for verification. Use a different folder for experiments that change the policy. The browser displays the most recent completed study selected by `runs/latest`, while `evidence/` remains the archived baseline.

The local Inter and Manrope fonts include their respective OFL licence files in `lab/static/`. The software uses FastAPI, Starlette, SQLite, Hypothesis and pytest. All direct versions are listed in requirements.txt. The tested environment is recorded in evidence/summary.json.
