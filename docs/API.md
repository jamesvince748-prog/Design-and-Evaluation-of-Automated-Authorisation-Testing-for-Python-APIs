# Local API guide

Use the loopback server at http://127.0.0.1:8765. The browser and Python client use the same application. The interactive workspace supports six deliberately selectable fictional accounts. Anyone with local access can select any of them, so keep the service local and use test content only.

## Workspace routes

| Method and path | Contract |
|---|---|
| GET /api/health | Service and database readiness |
| GET /api/accounts | Current account and fictional roster |
| POST /api/session/{account} | Select a demo account, replacing the previous session cookie |
| DELETE /api/session | End the current session |
| GET /api/documents | Return only readable documents |
| GET /api/documents/{id} | Return a readable record |
| PUT /api/documents/{id} | Submit title, body and current integer version |
| DELETE /api/documents/{id}?version=1 | Delete at the specified version if permitted |
| POST /api/demo/reset | Restore all ten shared demo documents as the cleared administrator Sam |
| GET /openapi.json | Machine-readable schema |

A missing account yields 401. Policy refusal yields 403. A missing document yields 404. An authorised stale version yields 409, and an invalid payload yields 422. Successful reads and updates return 200. A successful deletion returns 204 with an empty body.

## Test routes

| Method and path | Contract |
|---|---|
| GET /api/protocol | Ordered decision table and named examples |
| POST /api/check | Evaluate one case in a temporary SQLite database and report both observations |
| GET /api/study | Summary and file sizes for the latest completed run |
| GET /api/observations | The 36 fixed HTTP observations for that run |
| POST /api/study/run | Start a fresh comparison in the background, or return 409 if active |
| GET /api/study/status | Progress, state and run identifier on completion |
| GET /api/evidence/{filename} | Download one of seven named exports |

The outer check request returns a JSON envelope. Its HTTP status indicates whether the check ran. The inner document status, including a correct 403, is in actual.status. The same temporary fixture is used for the command-line experiment. The demonstration workspace is independent.

## Reproduce a decision

Start the lab, then open a second terminal and run `python tools/probe.py`. This standard-library client checks named examples 11, 12, 16 and 15. The base address is fixed to the local lab on port 8765.

The Postman collection in this folder can run without credentials against this local instance. Its requests cover the health endpoint and all 36 isolated examples. Each case compares the inner status with the expected code and checks the complete observation. It makes no changes to the demonstration documents.

## Reading a key

A case key consists of role, kind, action, five flags and a missing-field label. The flags denote ownership, same department, restricted classification, clearance and recognised identity in that order. For example, employee/note/edit/00001/none describes a recognised employee editing someone else's standard note from a different department with no clearance. The expected result is a refusal with an unchanged row.

## Inspecting evidence

Every HTTP line records the input, its seed and index, the decision row, the request, the actual body and the two snapshots. A dash in the seed column means fixed. Timings use the local machine. The offline evaluation clock excludes generation, file writes and HTTP calls. Hit-only timing is conditional on success. In checks.csv, each model stops on its first difference. In runs.csv, generated prefixes reuse those same physical observations. The two sets of generated rows must never be added.
