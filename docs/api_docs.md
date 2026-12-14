# MoMo SMS REST API - Documentation

Base URL: `http://localhost:8000`

## Authentication

Every endpoint needs **Basic Authentication**. In Postman, open the **Authorization** tab, choose **Basic Auth** and enter the username and password. Postman then sends the header `Authorization: Basic base64(username:password)` for you. Default login for local testing: `group_e` / `group_e123`.

If the login is missing or wrong, the API answers `401 Unauthorized`.

For POST and PUT, we have set the **Body** tab to **raw** and **JSON**.

## Transaction object

| Field | Type | Meaning |
|---|---|---|
| `id` | integer | Unique id given by the API (1 to 1691 for the parsed data) |
| `transaction_type` | string | Kind of SMS, for example payment, transfer_sent, received_money |
| `amount` | integer | Amount in RWF |
| `currency` | string | RWF by default |
| `fee` | integer or null | Fee in RWF, null if the SMS does not say |
| `sender / receiver` | string or null | Names. 'You' means the account holder |
| `sender_number / receiver_number` | string or null | Phone or account numbers from the SMS |
| `new_balance` | integer or null | Balance after the transaction |
| `transaction_id` | string or null | Id written in the SMS (not unique, can be null) |
| `status` | string | completed, failed, reversed, initiated or info |
| `timestamp` | string | YYYY-MM-DD HH:MM:SS |
| `address, date, readable_date, body` | mixed | Original SMS attributes and text |

## Endpoints

### GET /transactions

List all SMS transactions.

**Request (Postman)**

| Setting | Value |
|---|---|
| Method | `GET` |
| URL | `http://localhost:8000/transactions` |
| Authorization tab | Basic Auth (username and password) |
| Body tab | none |

**Response: 200 OK**

```json
[
  {
    "id": 1,
    "transaction_type": "received_money",
    "amount": 2000,
    "currency": "RWF",
    "fee": null,
    "sender": "Jane Smith",
    "sender_number": "*********013",
    ...
  },
  ... (1691 records in total, same fields as GET /transactions/{id})
]
```

**Error codes**

| Code | When |
|---|---|
| 401 | Missing or wrong login |

### GET /transactions/{id}

View one transaction.

**Request (Postman)**

| Setting | Value |
|---|---|
| Method | `GET` |
| URL | `http://localhost:8000/transactions/1` |
| Authorization tab | Basic Auth (username and password) |
| Body tab | none |

**Response: 200 OK**

```json
{
  "id": 1,
  "transaction_type": "received_money",
  "amount": 2000,
  "currency": "RWF",
  "fee": null,
  "sender": "Jane Smith",
  "sender_number": "*********013",
  "receiver": "You",
  "receiver_number": null,
  "new_balance": 2000,
  "transaction_id": "76662021700",
  "status": "completed",
  "timestamp": "2024-05-10 16:30:51",
  "address": "M-Money",
  "date": 1715351458724,
  "readable_date": "10 May 2024 4:30:58 PM",
  "body": "You have received 2000 RWF from Jane Smith (*********013) on your mobile money account at 2024-05-10 16:30:51. Message from sender: . Your new balance:2000 RWF. Financial Transaction Id: 76662021700."
}
```

**Error codes**

| Code | When |
|---|---|
| 400 | The id is not a whole number (for example /transactions/abc) |
| 401 | Missing or wrong login |
| 404 | No transaction with that id |

### POST /transactions

Add a new transaction. The API gives it the next free id. Required fields: transaction_type, amount, sender, receiver. Other fields are optional (currency defaults to RWF, status to completed, timestamp to the current time).

**Request (Postman)**

| Setting | Value |
|---|---|
| Method | `POST` |
| URL | `http://localhost:8000/transactions` |
| Authorization tab | Basic Auth (username and password) |
| Headers | Content-Type: application/json (Postman adds it when Body is raw, JSON) |
| Body tab | raw, JSON (see below) |

Body (raw, JSON):

```json
{
  "transaction_type": "transfer_sent",
  "amount": 5000,
  "sender": "Elizabeth",
  "receiver": "Jane Smith",
  "fee": 100,
  "receiver_number": "250791666666"
}
```

**Response: 201 Created**

```json
{
  "id": 1692,
  "transaction_type": "transfer_sent",
  "amount": 5000,
  "currency": "RWF",
  "fee": 100,
  "sender": "Elizabeth",
  "sender_number": null,
  "receiver": "Jane Smith",
  "receiver_number": "250791666666",
  "new_balance": null,
  "transaction_id": null,
  "status": "completed",
  "timestamp": "2026-12-13 14:19:57",
  "address": null,
  "date": null,
  "readable_date": null,
  "body": null
}
```

**Error codes**

| Code | When |
|---|---|
| 400 | Broken JSON, missing required field, unknown field, or amount/fee/new_balance is not a number |
| 401 | Missing or wrong login |
| 404 | Wrong URL (for example POST /transactions/5) |

### PUT /transactions/{id}

Update an existing transaction. Send only the fields you want to change. Fields you leave out keep their current value, and no field is required. The id never changes.

**Request (Postman)**

| Setting | Value |
|---|---|
| Method | `PUT` |
| URL | `http://localhost:8000/transactions/1692` |
| Authorization tab | Basic Auth (username and password) |
| Headers | Content-Type: application/json (Postman adds it when Body is raw, JSON) |
| Body tab | raw, JSON |

Body (raw, JSON):

```json
{
  "amount": 7000,
  "status": "pending"
}
```

**Response: 200 OK**

```json
{
  "id": 1692,
  "transaction_type": "transfer_sent",
  "amount": 7000,
  "currency": "RWF",
  "fee": 100,
  "sender": "Elizabeth",
  "sender_number": null,
  "receiver": "Jane Smith",
  "receiver_number": "250791666666",
  "new_balance": null,
  "transaction_id": null,
  "status": "pending",
  "timestamp": "2026-12-13 14:19:57",
  "address": null,
  "date": null,
  "readable_date": null,
  "body": null
}
```

**Error codes**

| Code | When |
|---|---|
| 400 | Broken JSON, unknown field (field names are case-sensitive), amount/fee/new_balance not a number, or the id is not a whole number |
| 401 | Missing or wrong login |
| 404 | No transaction with that id |

### PATCH /transactions/{id}

Not implemented. The server answers `501 Not Implemented` for PATCH, so use PUT to update a record.

### DELETE /transactions/{id}

Delete a transaction. Ids are never reused.

**Request (Postman)**

| Setting | Value |
|---|---|
| Method | `DELETE` |
| URL | `http://localhost:8000/transactions/1692` |
| Authorization tab | Basic Auth (username and password) |
| Body tab | none |

**Response: 200 OK**

```json
{
  "message": "Transaction 1692 deleted"
}
```

**Error codes**

| Code | When |
|---|---|
| 400 | The id is not a whole number |
| 401 | Missing or wrong login |
| 404 | No transaction with that id |

## Error response examples

`401 Unauthorized` (the response also has the header `WWW-Authenticate: Basic realm="MoMo REST API"`)

```json
{
  "error": "Unauthorized",
  "message": "Invalid username or password"
}
```

The `message` is `Missing authentication credentials` when there is no Authorization header, `Invalid authentication scheme` when the scheme is not Basic, and `Invalid authentication credentials` when the header cannot be decoded.

`404 Not Found`

```json
{
  "error": "Transaction 99999 not found"
}
```

`404 Not Found` for an unknown URL

```json
{
  "error": "Endpoint not found"
}
```

`400 Bad Request`

```json
{
  "error": "Missing required fields: transaction_type, sender, receiver"
}
```

Other 400 messages: `Request body must be valid JSON (an object)`, `'amount' must be a number`, `Unknown fields: Status` and `Transaction id must be a whole number`.

## Status codes used

| Code | Name | Meaning |
|---|---|---|
| 200 | OK | GET, PUT or DELETE worked |
| 201 | Created | POST created a new transaction |
| 400 | Bad Request | Broken JSON, missing or wrong fields, or a bad id |
| 401 | Unauthorized | Missing or wrong login (Basic Auth) |
| 404 | Not Found | The id or the URL does not exist |
| 501 | Not Implemented | The method (for example PATCH) is not supported |
