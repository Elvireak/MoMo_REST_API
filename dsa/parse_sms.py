"""
Task 1 - Data Parsing
Reads modified_sms_v2.xml and converts every <sms> record into a Python
dictionary (JSON object). The result is a list of dictionaries.

Run:  python3 parse_sms.py modified_sms_v2.xml transactions.json

Teammates can also import it:
    from parse_sms import parse_sms_xml
    transactions = parse_sms_xml("modified_sms_v2.xml")   # list of dicts
"""
import json
import re
import sys
from datetime import datetime
import xml.etree.ElementTree as ET


# One pattern per kind of message. Each pattern uses named groups:
#   amount, fee, sender, receiver, receiver_number, timestamp,
#   new_balance, transaction_id

PATTERNS = [
    ("received_money", re.compile(
        r"You have received (?P<amount>[\d,]+) RWF from (?P<sender>.+?) "
        r"\((?P<sender_number>[\d*]+)\) on your mobile money account at "
        r"(?P<timestamp>[\d-]+ [\d:]+)\..*?Your new balance:\s*(?P<new_balance>[\d,]*) RWF"
        r"\. Financial Transaction Id: (?P<transaction_id>\d+)", re.S)),

    ("payment", re.compile(
        r"TxId: (?P<transaction_id>\d+)\. Your payment of (?P<amount>[\d,]+) RWF to "
        r"(?P<receiver>.+?) (?P<receiver_number>\d+) has been completed at "
        r"(?P<timestamp>[\d-]+ [\d:]+)\. Your new balance: (?P<new_balance>[\d,]+) RWF\. "
        r"Fee was (?P<fee>[\d,]+) RWF")),

    ("payment", re.compile(
        r"Your payment of (?P<amount>[\d,]+) RWF to (?P<receiver>.+?) "
        r"\((?P<receiver_number>\d+)\) has been completed at (?P<timestamp>[\d-]+ [\d:]+)\."
        r".*?Your new balance: (?P<new_balance>[\d,]+) RWF\. Fee was (?P<fee>[\d,]+) RWF"
        r".*?Financial Transaction Id: (?P<transaction_id>\d+)", re.S)),

    ("airtime_payment", re.compile(
        r"\*162\*TxId:(?P<transaction_id>\d+)\*S\*Your payment of (?P<amount>[\d,]+) RWF to "
        r"(?P<receiver>.+?) with token.*?completed at (?P<timestamp>[\d-]+ [\d:]+)\. "
        r"Fee was (?P<fee>[\d,]+) RWF\. Your new balance: (?P<new_balance>[\d,]+) RWF", re.S)),

    ("bank_deposit", re.compile(
        r"A bank deposit of (?P<amount>[\d,]+) RWF has been added to your mobile money "
        r"account at (?P<timestamp>[\d-]+ [\d:]+)\. Your NEW BALANCE :(?P<new_balance>[\d,]+) RWF")),

    ("transfer_sent", re.compile(
        r"\*165\*S\*(?P<amount>[\d,]+) RWF transferred to (?P<receiver>.+?) "
        r"\((?P<receiver_number>\d+)\) from (?P<sender_number>\d+) at "
        r"(?P<timestamp>[\d-]+ [\d:]+) \. Fee was: (?P<fee>[\d,]+) RWF\. "
        r"New balance: (?P<new_balance>[\d,]+) RWF")),

    ("bank_transfer_sent", re.compile(
        r"You have transferred (?P<amount>[\d,]+) RWF to (?P<receiver>.+?) "
        r"\((?P<receiver_number>\d+)\) from your mobile money account (?P<sender_number>\S+) "
        r"\S* ?at (?P<timestamp>[\d-]+ [\d:]+)\. Your new balance:\s*(?P<new_balance>[\d,]*)"
        r".*?Financial Transaction Id: (?P<transaction_id>\d+)", re.S)),

    ("direct_payment", re.compile(
        r"A transaction of (?P<amount>[\d,]+) RWF by (?P<sender>.+?)\s+on your MOMO account "
        r"was successfully completed at (?P<timestamp>[\d-]+ [\d:]+)\..*?"
        r"Your new balance:(?P<new_balance>[\d,]+) RWF\. Fee was (?P<fee>[\d,]+) RWF\. "
        r"Financial Transaction Id: (?P<transaction_id>\d+)", re.S)),

    ("agent_withdrawal", re.compile(
        r"You (?P<sender>.+?) \((?P<sender_number>[\d*]+)\) have via agent: (?P<receiver>.+?) "
        r"\((?P<receiver_number>\d+)\), withdrawn (?P<amount>[\d,]+) RWF .*? at "
        r"(?P<timestamp>[\d-]+ [\d:]+) .*?Your new balance: (?P<new_balance>[\d,]+) RWF\. "
        r"Fee paid: (?P<fee>[\d,]+) RWF.*?Financial Transaction Id: (?P<transaction_id>\d+)", re.S)),

    ("failed_transaction", re.compile(
        r"the transaction with amount (?P<amount>[\d,]+) RWF for (?P<receiver>.+?) with message: .*? "
        r"failed at (?P<timestamp>[\d-]+ [\d:]+)", re.S)),

    ("reversal_completed", re.compile(
        r"Your transaction to (?P<receiver>.+?) \((?P<receiver_number>\d+)\) with "
        r"(?P<amount>[\d,]+) RWF has been reversed at (?P<timestamp>[\d-]+ [\d:]+)\. "
        r"Your new balance is (?P<new_balance>[\d,]+) RWF")),

    ("reversal_initiated", re.compile(
        r"A reversal has been initiated for your transaction to (?P<receiver>.+?) "
        r"\((?P<receiver_number>\d+)\) with (?P<amount>[\d,]+) RWF")),

    ("failed_payment", re.compile(
        r"TxId:(?P<transaction_id>\d+)\*S\*Your payment of (?P<amount>[\d,]+) RWF to "
        r"(?P<receiver>.+?) with token.*?has failed at (?P<timestamp>[\d-]+ [\d:]+)", re.S)),

    ("data_bundle", re.compile(
        r"Yello!Umaze kugura .*? igura (?P<amount>[\d,]+) RWF")),

    ("deposit_summary", re.compile(
        r"\d+\) (?P<timestamp>[\d-]+) DEPOSIT RWF (?P<amount>[\d,]+) "
        r"Receiver: (?P<receiver_number>\d+)")),

    ("otp", re.compile(r"one-time password")),
]

# Status of each message type
STATUS = {
    "failed_transaction": "failed",
    "failed_payment": "failed",
    "reversal_completed": "reversed",
    "reversal_initiated": "initiated",
    "otp": "info",
    "unknown": "info",
}


def to_int(text):
    """'1,000' -> 1000 ; '' -> None"""
    if text is None or text == "":
        return None
    return int(text.replace(",", ""))


def readable_to_timestamp(text):
    """'10 May 2024 4:30:58 PM' -> '2024-05-10 16:30:58' (same format as the SMS text)"""
    try:
        return datetime.strptime(text, "%d %b %Y %I:%M:%S %p").strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return text


def parse_body(body):
    """Find which pattern matches the SMS text and return the extracted fields."""
    for kind, pattern in PATTERNS:
        match = pattern.search(body)
        if match:
            fields = {k: v for k, v in match.groupdict().items() if v is not None}
            fields["transaction_type"] = kind
            return fields
    return {"transaction_type": "unknown"}


def parse_sms_xml(path):
    """Read the XML file and return a list of dictionaries (one per <sms>)."""
    root = ET.parse(path).getroot()
    records = []

    for i, sms in enumerate(root.findall("sms"), start=1):
        fields = parse_body(sms.get("body", ""))

        record = {
            "id": i,                                   # unique id for the API
            "transaction_type": fields.get("transaction_type"),
            "amount": to_int(fields.get("amount")),
            "currency": "RWF" if fields.get("amount") else None,
            "fee": to_int(fields.get("fee")) if "fee" in fields else None,
            "sender": fields.get("sender", "You" if fields["transaction_type"] in
                                 ("transfer_sent", "bank_transfer_sent", "payment",
                                  "airtime_payment") else None),
            "sender_number": fields.get("sender_number"),
            "receiver": fields.get("receiver", "You" if fields["transaction_type"] in
                                   ("received_money", "bank_deposit") else None),
            "receiver_number": fields.get("receiver_number"),
            "new_balance": to_int(fields.get("new_balance")),
            "transaction_id": fields.get("transaction_id"),
            "status": STATUS.get(fields["transaction_type"], "completed"),
            "timestamp": fields.get("timestamp"),      # time written inside the SMS text
            # original SMS attributes from the XML
            "address": sms.get("address"),
            "date": int(sms.get("date")),              # epoch in milliseconds
            "readable_date": sms.get("readable_date"),
            "body": sms.get("body"),
        }
        # fall back to the SMS readable date if the body has no timestamp
        if not record["timestamp"]:
            record["timestamp"] = readable_to_timestamp(sms.get("readable_date"))
        elif len(record["timestamp"]) == 10:          # date only, e.g. '2024-08-23'
            record["timestamp"] = readable_to_timestamp(sms.get("readable_date"))
        records.append(record)

    return records


if __name__ == "__main__":
    xml_path = sys.argv[1] if len(sys.argv) > 1 else "modified_sms_v2.xml"
    out_path = sys.argv[2] if len(sys.argv) > 2 else "transactions.json"

    data = parse_sms_xml(xml_path)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"Parsed {len(data)} records -> {out_path}")
