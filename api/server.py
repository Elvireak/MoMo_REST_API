import json
import os
import base64
import binascii
import hmac
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer

# Server configuration
HOST = "localhost"
PORT = 8000

# Basic Authentication credentials
# Read from environment variables; the defaults are for local testing only
USERNAME = os.environ.get("API_USERNAME", "group_e")
PASSWORD = os.environ.get("API_PASSWORD", "group_e123")

# Transactions data file
DATA_FILE = os.path.join(
    os.path.dirname(__file__),
    "..",
    "dsa",
    "transactions.json"
)

# Fields a transaction can have
FIELDS = [
    "id", "transaction_type", "amount", "currency", "fee",
    "sender", "sender_number", "receiver", "receiver_number",
    "new_balance", "transaction_id", "status", "timestamp",
    "address", "date", "readable_date", "body"
]

REQUIRED_FOR_POST = [
    "transaction_type", "amount", "sender", "receiver"
]


# ---------- DATA STORAGE ----------

def load_data():
    with open(DATA_FILE, encoding="utf-8") as f:
        records = json.load(f)

    return {record["id"]: record for record in records}


transactions = load_data()

next_id = max(transactions, default=0) + 1


# ---------- HELPER FUNCTIONS ----------

def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


class APIHandler(BaseHTTPRequestHandler):

    # ---------- JSON RESPONSE ----------

    def send_json(self, status, payload):
        body = json.dumps(
            payload,
            indent=2,
            ensure_ascii=False
        ).encode("utf-8")

        self.send_response(status)
        self.send_header(
            "Content-Type",
            "application/json; charset=utf-8"
        )
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_error_json(self, status, message):
        self.send_json(status, {"error": message})

    # ---------- BASIC AUTHENTICATION ----------

    def is_authorized(self):

        auth_header = self.headers.get("Authorization")

        # Check if credentials were provided
        if not auth_header:
            return self.unauthorized(
                "Missing authentication credentials"
            )

        try:
            scheme, token = auth_header.split(" ", 1)

            # Check authentication scheme
            if scheme.lower() != "basic":
                return self.unauthorized(
                    "Invalid authentication scheme"
                )

            # Decode Base64 credentials
            decoded = base64.b64decode(
                token,
                validate=True
            ).decode("utf-8")

            username, password = decoded.split(":", 1)

        except (ValueError, UnicodeDecodeError, binascii.Error):
            return self.unauthorized(
                "Invalid authentication credentials"
            )

        # Verify username and password
        valid_username = hmac.compare_digest(
            username, USERNAME
        )

        valid_password = hmac.compare_digest(
            password, PASSWORD
        )

        if not (valid_username and valid_password):
            return self.unauthorized(
                "Invalid username or password"
            )

        return True

    # ---------- UNAUTHORIZED RESPONSE ----------

    def unauthorized(self, message):

        body = json.dumps({
            "error": "Unauthorized",
            "message": message
        }).encode("utf-8")

        self.send_response(401)
        self.send_header(
            "WWW-Authenticate",
            'Basic realm="MoMo REST API"'
        )
        self.send_header(
            "Content-Type",
            "application/json"
        )
        self.send_header(
            "Content-Length",
            str(len(body))
        )
        self.end_headers()
        self.wfile.write(body)

        return False

    # ---------- READ JSON BODY ----------

    def read_json_body(self):
        try:
            length = int(self.headers.get("Content-Length", 0))

            data = json.loads(
                self.rfile.read(length).decode("utf-8")
            )

        except (ValueError, UnicodeDecodeError):
            return None

        return data if isinstance(data, dict) else None

    # ---------- PARSE URL ----------

    def parse_path(self):
        parts = [
            p for p in self.path.split("?")[0].split("/")
            if p
        ]

        if len(parts) == 1 and parts[0] == "transactions":
            return "transactions", None

        if len(parts) == 2 and parts[0] == "transactions":
            return "transactions", parts[1]

        return None, None

    # ---------- GET TRANSACTION ID ----------

    def get_record_id(self, raw_id):
        try:
            return int(raw_id)

        except ValueError:
            self.send_error_json(
                400,
                "Transaction id must be a whole number"
            )
            return None

    # ---------- VALIDATE FIELDS ----------

    def validate_fields(self, data):
        for field in ("amount", "fee", "new_balance"):

            if data.get(field) is not None:
                if not is_number(data[field]):
                    return f"'{field}' must be a number"

        return None

    # ==========================================
    # GET REQUESTS
    # ==========================================

    def do_GET(self):

        if not self.is_authorized():
            return

        resource, raw_id = self.parse_path()

        if resource is None:
            return self.send_error_json(
                404,
                "Endpoint not found"
            )

        # GET /transactions
        if raw_id is None:
            return self.send_json(
                200,
                list(transactions.values())
            )

        # GET /transactions/{id}
        record_id = self.get_record_id(raw_id)

        if record_id is None:
            return

        record = transactions.get(record_id)

        if record is None:
            return self.send_error_json(
                404,
                f"Transaction {record_id} not found"
            )

        self.send_json(200, record)

    # ==========================================
    # POST REQUEST
    # ==========================================

    def do_POST(self):
        global next_id

        if not self.is_authorized():
            return

        resource, raw_id = self.parse_path()

        if resource is None or raw_id is not None:
            return self.send_error_json(
                404,
                "Endpoint not found"
            )

        data = self.read_json_body()

        if data is None:
            return self.send_error_json(
                400,
                "Request body must be valid JSON (an object)"
            )

        # Check required fields
        missing = [
            f for f in REQUIRED_FOR_POST
            if data.get(f) is None
        ]

        if missing:
            return self.send_error_json(
                400,
                f"Missing required fields: {', '.join(missing)}"
            )

        error = self.validate_fields(data)

        if error:
            return self.send_error_json(400, error)

        unknown = [
            k for k in data if k not in FIELDS
        ]

        if unknown:
            return self.send_error_json(
                400,
                f"Unknown fields: {', '.join(unknown)}"
            )

        # Create a new transaction
        record = {
            field: data.get(field)
            for field in FIELDS
        }

        record["id"] = next_id
        record["currency"] = record["currency"] or "RWF"
        record["status"] = record["status"] or "completed"

        record["timestamp"] = (
            record["timestamp"]
            or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        )

        transactions[next_id] = record
        next_id += 1

        self.send_json(201, record)

    # ==========================================
    # PUT REQUEST
    # ==========================================

    def do_PUT(self):

        if not self.is_authorized():
            return

        resource, raw_id = self.parse_path()

        if resource is None or raw_id is None:
            return self.send_error_json(
                404,
                "Endpoint not found"
            )

        record_id = self.get_record_id(raw_id)

        if record_id is None:
            return

        record = transactions.get(record_id)

        if record is None:
            return self.send_error_json(
                404,
                f"Transaction {record_id} not found"
            )

        data = self.read_json_body()

        if data is None:
            return self.send_error_json(
                400,
                "Request body must be valid JSON (an object)"
            )

        error = self.validate_fields(data)

        if error:
            return self.send_error_json(400, error)

        unknown = [
            k for k in data if k not in FIELDS
        ]

        if unknown:
            return self.send_error_json(
                400,
                f"Unknown fields: {', '.join(unknown)}"
            )

        # Update transaction fields
        for field, value in data.items():

            if field != "id":
                record[field] = value

        self.send_json(200, record)

    # ==========================================
    # DELETE REQUEST
    # ==========================================

    def do_DELETE(self):

        if not self.is_authorized():
            return

        resource, raw_id = self.parse_path()

        if resource is None or raw_id is None:
            return self.send_error_json(
                404,
                "Endpoint not found"
            )

        record_id = self.get_record_id(raw_id)

        if record_id is None:
            return

        if record_id not in transactions:
            return self.send_error_json(
                404,
                f"Transaction {record_id} not found"
            )

        del transactions[record_id]

        self.send_json(
            200,
            {
                "message": f"Transaction {record_id} deleted"
            }
        )


# ==========================================
# START SERVER
# ==========================================

if __name__ == "__main__":

    server = HTTPServer((HOST, PORT), APIHandler)

    print(f"Loaded {len(transactions)} transactions")
    print(f"Server running at http://{HOST}:{PORT}/transactions")
    print("Basic Authentication enabled")
    print("Press CTRL+C to stop the server")

    try:
        server.serve_forever()

    except KeyboardInterrupt:
        print("\nServer stopped")
        server.server_close()
