"""
Task 2 - REST API (CRUD) in plain Python (http.server)

Endpoints:
    GET    /transactions        -> list all transactions
    GET    /transactions/{id}   -> view one transaction
    POST   /transactions        -> add a new transaction
    PUT    /transactions/{id}   -> update an existing transaction
    DELETE /transactions/{id}   -> delete a transaction

Run:
    python3 server.py
Then test it in Postman at http://localhost:8000/transactions
"""
import json
import os
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer

HOST = "localhost"
PORT = 8000

# transactions.json is made by Task 1 (dsa/parse_sms.py)
DATA_FILE = os.path.join(os.path.dirname(__file__), "..", "dsa", "transactions.json")

# Fields a record can have (same as transactions.json)
FIELDS = [
    "id", "transaction_type", "amount", "currency", "fee", "sender", "sender_number",
    "receiver", "receiver_number", "new_balance", "transaction_id", "status",
    "timestamp", "address", "date", "readable_date", "body",
]
REQUIRED_FOR_POST = ["transaction_type", "amount", "sender", "receiver"]


# ---------------------------------------------------------------
# Data storage (kept in memory while the server runs)
# ---------------------------------------------------------------
def load_data():
    with open(DATA_FILE, encoding="utf-8") as f:
        records = json.load(f)
    # dictionary: id -> record  (fast lookup by id)
    return {record["id"]: record for record in records}


transactions = load_data()
next_id = max(transactions) + 1      # ids are never reused, even after DELETE


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


class APIHandler(BaseHTTPRequestHandler):

    # ---------- helpers ----------
    def send_json(self, status, payload):
        body = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, status, message):
        self.send_json(status, {"error": message})

    def is_authorized(self):
        """Task 3 (Basic Auth) will replace this. For now everyone is allowed."""
        return True

    def read_json_body(self):
        """Return the JSON body as a dict, or None if it is missing or invalid."""
        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return None
        return data if isinstance(data, dict) else None

    def parse_path(self):
        """
        '/transactions'      -> ("transactions", None)
        '/transactions/5'    -> ("transactions", "5")
        anything else        -> (None, None)
        """
        parts = [p for p in self.path.split("?")[0].split("/") if p]
        if len(parts) == 1 and parts[0] == "transactions":
            return "transactions", None
        if len(parts) == 2 and parts[0] == "transactions":
            return "transactions", parts[1]
        return None, None

    def get_record_id(self, raw_id):
        """Turn the id from the URL into an int. Sends a 400 error if it is not a number."""
        try:
            return int(raw_id)
        except ValueError:
            self.send_error_json(400, "Transaction id must be a whole number")
            return None

    def validate_fields(self, data):
        """Return an error message if a field has a wrong type, else None."""
        for field in ("amount", "fee", "new_balance"):
            if data.get(field) is not None and not is_number(data[field]):
                return f"'{field}' must be a number"
        return None

    # ---------- GET ----------
    def do_GET(self):
        if not self.is_authorized():
            return
        resource, raw_id = self.parse_path()
        if resource is None:
            return self.send_error_json(404, "Endpoint not found")

        if raw_id is None:                                   # GET /transactions
            return self.send_json(200, list(transactions.values()))

        record_id = self.get_record_id(raw_id)               # GET /transactions/{id}
        if record_id is None:
            return
        record = transactions.get(record_id)
        if record is None:
            return self.send_error_json(404, f"Transaction {record_id} not found")
        self.send_json(200, record)

    # ---------- POST ----------
    def do_POST(self):
        global next_id
        if not self.is_authorized():
            return
        resource, raw_id = self.parse_path()
        if resource is None or raw_id is not None:
            return self.send_error_json(404, "Endpoint not found")

        data = self.read_json_body()
        if data is None:
            return self.send_error_json(400, "Request body must be valid JSON (an object)")

        missing = [f for f in REQUIRED_FOR_POST if data.get(f) is None]
        if missing:
            return self.send_error_json(400, f"Missing required fields: {', '.join(missing)}")
        error = self.validate_fields(data)
        if error:
            return self.send_error_json(400, error)

        # Build a full record with the same keys as the others
        record = {field: data.get(field) for field in FIELDS}
        record["id"] = next_id
        record["currency"] = record["currency"] or "RWF"
        record["status"] = record["status"] or "completed"
        record["timestamp"] = record["timestamp"] or datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        transactions[next_id] = record
        next_id += 1
        self.send_json(201, record)

    # ---------- PUT ----------
    def do_PUT(self):
        if not self.is_authorized():
            return
        resource, raw_id = self.parse_path()
        if resource is None or raw_id is None:
            return self.send_error_json(404, "Endpoint not found")

        record_id = self.get_record_id(raw_id)
        if record_id is None:
            return
        record = transactions.get(record_id)
        if record is None:
            return self.send_error_json(404, f"Transaction {record_id} not found")

        data = self.read_json_body()
        if data is None:
            return self.send_error_json(400, "Request body must be valid JSON (an object)")
        error = self.validate_fields(data)
        if error:
            return self.send_error_json(400, error)

        unknown = [k for k in data if k not in FIELDS]
        if unknown:
            return self.send_error_json(400, f"Unknown fields: {', '.join(unknown)}")

        for field, value in data.items():
            if field != "id":                                # the id can never change
                record[field] = value
        self.send_json(200, record)

    # ---------- DELETE ----------
    def do_DELETE(self):
        if not self.is_authorized():
            return
        resource, raw_id = self.parse_path()
        if resource is None or raw_id is None:
            return self.send_error_json(404, "Endpoint not found")

        record_id = self.get_record_id(raw_id)
        if record_id is None:
            return
        if record_id not in transactions:
            return self.send_error_json(404, f"Transaction {record_id} not found")

        del transactions[record_id]
        self.send_json(200, {"message": f"Transaction {record_id} deleted"})


if __name__ == "__main__":
    server = HTTPServer((HOST, PORT), APIHandler)
    print(f"Loaded {len(transactions)} transactions")
    print(f"Server running at http://{HOST}:{PORT}/transactions  (Ctrl+C to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped")
        server.server_close()
