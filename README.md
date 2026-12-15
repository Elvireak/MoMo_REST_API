# MoMo SMS REST API

A REST API for mobile money (MoMo) SMS data. It reads `modified_sms_v2.xml`,
converts the SMS records into JSON, and serves them through a secured CRUD API
written with Python's standard `http.server` library.

## Team: Group_E

- Sampson Foli Ofotsu
- Nkusi Teta Lovella
- Akayezu Elvire
- Elizabeth Apet Ater

## Repository contents

- `dsa/parse_sms.py` - Parses XML and writes transaction JSON
- `dsa/search_compare.py` - Compares linear, dictionary, and binary search
- `api/server.py` - REST API with CRUD and Basic Authentication
- `docs/api_docs.md` - Endpoint and error documentation
- `postman/` - Postman collection and environment
- `Screenshots/` - Successful and error-case screenshots
- `modified_sms_v2.xml` - Source SMS data
- `docs/MoMo_REST_API_Report.pdf` - Project report

## Project structure

```text
MoMo_REST_API/
├── api/
│   └── server.py
├── dsa/
│   ├── parse_sms.py
│   ├── search_compare.py
│   └── transactions.json
├── docs/
│   ├── api_docs.md
│   └── MoMo_REST_API_Report.pdf
├── postman/
│   ├── MoMo_REST_API.postman_collection.json
│   └── MoMo_REST_API.postman_environment.json
├── Screenshots/
├── modified_sms_v2.xml
└── README.md
```

## Requirements

- Python 3.8 or newer
- No third-party Python packages
- Postman or another HTTP client for testing

On Windows, use `python` or `py` instead of `python3`.

## Setup

Clone the repository and enter it:

```bash
git clone https://github.com/Elvireak/MoMo_REST_API.git
cd MoMo_REST_API
```

Make sure `modified_sms_v2.xml` is in the repository root, then create the
parsed JSON file:

```bash
python dsa/parse_sms.py modified_sms_v2.xml dsa/transactions.json
```

The parser should report:

```text
Parsed 1691 records -> dsa/transactions.json
```

## Run the API

```bash
cd api
python server.py
```

The server loads the transactions and prints:

```text
Loaded 1691 transactions
Server running at http://localhost:8000/transactions
```

Keep the terminal open while testing. Press `Ctrl+C` to stop the server.

CRUD changes are kept in memory only. Restarting the server reloads the
original data from `dsa/transactions.json`.

## Authentication

Every endpoint requires HTTP Basic Authentication.

| Username   | Password      |
| ---------- | ------------- |
| `group_e`  | `group_e123`  |

To use custom credentials, set environment variables before starting the server:

### Windows PowerShell

```powershell
$env:API_USERNAME = "group_e"
$env:API_PASSWORD = "group_e123"
python server.py
```

### macOS/Linux

```bash
export API_USERNAME=group_e
export API_PASSWORD=group_e123
python server.py
```

Missing or incorrect credentials return `401 Unauthorized`.

## Endpoints

| Method   | URL                    | Purpose               |
| -------- | ---------------------- | --------------------- |
| `GET`    | `/transactions`        | List all transactions |
| `GET`    | `/transactions/{id}`   | Get one transaction   |
| `POST`   | `/transactions`        | Add a transaction     |
| `PUT`    | `/transactions/{id}`   | Update a transaction  |
| `DELETE` | `/transactions/{id}`   | Delete a transaction  |

Full request and response details are available in
[the API documentation](docs/api_docs.md).

## Test with Postman

1. Start the API server.
2. In Postman, import both files from the `postman/` folder.
3. Select the `MoMo_REST_API` environment.
4. Run the requests for list, get, create, update, and delete operations.

The environment provides `base_url`, `username`, and `password`. POST and PUT
bodies use raw JSON.

For a fresh server, POST creates ID `1692`, and PUT and DELETE can use that
ID. Postman also contains requests for `400`, `401`, `404`, and `501` errors.

## Search comparison

Run the DSA benchmark from the repository root:

```bash
python dsa/search_compare.py
```

It compares linear search, dictionary lookup, and binary search for existing
and missing IDs across 20, 100, 500, and all 1691 records.

## Security note

Basic Authentication is suitable for this local class project but is not strong
enough for a production API. It uses Base64 encoding, not encryption, and this
server uses plain HTTP. A production service should use HTTPS and an
authentication system such as JWT or OAuth 2.0.
