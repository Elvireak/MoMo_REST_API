# MoMo SMS REST API

A REST API for mobile money (MoMo) SMS data. It reads `modified_sms_v2.xml`, turns the SMS records into JSON, and serves them through a secured CRUD API written in plain Python (`http.server`, no framework).

**Team:** Group_E
**Members:**-Sampson Foli Ofotsu
             -Nkusi Teta Lovella
             -Akayezu Elvire
             -Elizabeth Apet Ater

## What is inside

| Part | What it does |
|---|---|
| `dsa/parse_sms.py` | Parses the XML into a list of dictionaries and saves `dsa/transactions.json` |
| `dsa/search_compare.py` | Compares linear search, dictionary lookup and binary search |
| `api/server.py` | The REST API with CRUD endpoints and Basic Authentication |
| `docs/api_docs.md` | Endpoint documentation (requests, responses, error codes) |
| `postman/` | Postman collection and environment for testing |
| `screenshots/` | Screenshots of the test cases |
| `modified_sms_v2.xml` | The source SMS data |
| `docs/MoMo_REST_API_Report.pdf` | The PDF report |

## Project structure

```
MoMo_REST_API/
├── api/
│   └── server.py                  # REST API (CRUD + Basic Auth)
├── dsa/
│   ├── parse_sms.py               # XML -> JSON parser
│   ├── search_compare.py          # linear vs dictionary vs binary search
│   └── transactions.json          # parsed data (1,691 records)
├── docs/
│   ├── api_docs.md                # endpoint documentation
│   └── MoMo_REST_API_Report.pdf   # PDF report
├── postman/
│   ├── MoMo_REST_API.postman_collection.json
│   └── MoMo_REST_API.postman_environment.json
├── screenshots/                   # test screenshots (GET, POST, PUT, DELETE, 400, 401, 404, 501)
├── modified_sms_v2.xml            # source data
└── README.md
```

## Requirements

- Python 3.8 or newer
- No extra packages. Only Python's built-in libraries are used, so there is nothing to `pip install`.
- [Postman](https://www.postman.com/downloads/) for testing

> **Windows:** use `python` (or `py`) instead of `python3` in every command below. On Mac and Linux use `python3`.

## Setup

1. Clone the repo and go into it:
   ```bash
   git clone <https://github.com/Elvireak/MoMo_REST_API>
   cd MoMo_REST_API
   ```
2. Make sure `modified_sms_v2.xml` is in the main folder of the repo.
3. Create the JSON data from the XML:
   ```bash
   python dsa/parse_sms.py modified_sms_v2.xml dsa/transactions.json
   ```
   You should see: `Parsed 1691 records -> dsa/transactions.json`

## Run the API

```bash
cd api
python server.py
```

You should see `Loaded 1691 transactions` and the address `http://localhost:8000/transactions`. Keep this terminal open. Press `Ctrl+C` to stop the server.

Changes made with POST, PUT and DELETE are kept in memory only. When you stop the server, the data goes back to the original file.

## Login (Basic Authentication)

Every endpoint needs a login. The default for local testing is:

| Username | Password |
|---|---|
| `group_e` | `group_e123` |

To use your own login, set environment variables before starting the server:

```bash
# Git Bash / Mac / Linux
export API_USERNAME=group_e
export API_PASSWORD=group_e123
python server.py
```

A missing or wrong login returns `401 Unauthorized`.

## Endpoints

| Method | URL | What it does |
|---|---|---|
| GET | `/transactions` | List all transactions |
| GET | `/transactions/{id}` | View one transaction |
| POST | `/transactions` | Add a new transaction |
| PUT | `/transactions/{id}` | Update the fields you send |
| DELETE | `/transactions/{id}` | Delete a transaction |

Full details with request and response examples are in [`docs/api_docs.md`](docs/api_docs.md).

## Test with Postman

1. Open Postman and click **Import**. Select both files from the `postman/` folder.
2. In the top right dropdown, select the environment **MoMo_REST_API**.
3. Start the server (see above).
4. Run the requests in order: ALL, ONE, NEW TRANSACTION, UPDATE TRANSACTION, REMOVE TRANSACTION. The POST request creates record 1692 (the next free id on a fresh server), and PUT and DELETE use that id. The last four requests test the error cases: 401 - Unauthorized (wrong login), 400 - Bad Request, 501 - Not Implemented (PATCH is not supported) and 404 - Not Found.

The environment holds `base_url`, `username` and `password` (already filled in with the defaults). Every request uses Basic Auth with `{{username}}` and `{{password}}`, so to use a different login, change the environment values (and set the same `API_USERNAME` and `API_PASSWORD` when you start the server). For POST and PUT the Body tab is **raw** and **JSON**. To see the 401 error, run the `401 - Unauthorized` request, which uses a wrong password.

## Search comparison (DSA)

```bash
cd dsa
python search_compare.py
```

It compares linear search, dictionary lookup and binary search on 20, 100, 500 and all records, for ids that exist and for an id that does not. Results and the reflection are in the PDF report (`docs/MoMo_REST_API_Report.pdf`).

## Security note

Basic Authentication is simple but weak: the password is only base64-encoded, it is sent with every request, and the server here uses plain HTTP. It is fine for this class project on localhost. A real API should use HTTPS together with JWT or OAuth 2.0. See the report for the full reflection.
