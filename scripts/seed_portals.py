"""Seed both portals through their APIs (the bots themselves only use the UI), and write the bots' inputs.

Idempotent. Test data only: example.test addresses, local passwords from .env.example.
"""
import base64
import csv
import json
import os
import random
import sys
from pathlib import Path

import requests

NINJA = os.environ.get("NINJA_URL", "http://localhost:8012")
ESPO = os.environ.get("ESPO_URL", "http://localhost:8013")
NINJA_ADMIN = (os.environ.get("NINJA_ADMIN_EMAIL", "admin@ninja.test"), os.environ.get("NINJA_ADMIN_PASSWORD", "Ninja-local-only1"))
PORTAL_USER = ("portal@acme.example.test", os.environ.get("PORTAL_PASSWORD", "Portal-local-only1"))
ESPO_AUTH = base64.b64encode(f"admin:{os.environ.get('ESPO_ADMIN_PASSWORD', 'Espo-local-only1')}".encode()).decode()
DATA = Path(__file__).resolve().parent.parent / "data"
random.seed(20261214)


def ninja():
    s = requests.Session()
    s.headers.update({"X-Requested-With": "XMLHttpRequest", "Content-Type": "application/json"})
    r = s.post(f"{NINJA}/api/v1/login", json={"email": NINJA_ADMIN[0], "password": NINJA_ADMIN[1]}, timeout=60)
    r.raise_for_status()
    s.headers["X-API-TOKEN"] = r.json()["data"][0]["token"]["token"]
    clients = s.get(f"{NINJA}/api/v1/clients?name=Acme%20Supplies", timeout=60).json()["data"]
    if clients:
        client = clients[0]
    else:
        client = s.post(f"{NINJA}/api/v1/clients", timeout=60, json={
            "name": "Acme Supplies", "contacts": [{"first_name": "Pat", "last_name": "Portal", "email": PORTAL_USER[0],
                                                   "password": PORTAL_USER[1], "send_email": False}]}).json()["data"]
    have = s.get(f"{NINJA}/api/v1/invoices?client_id={client['id']}&per_page=100", timeout=60).json()["data"]
    created = 0
    for n in range(6 - len(have)):
        lines = [{"product_key": f"SKU-{random.randint(100, 999)}", "notes": "Office supplies", "quantity": random.randint(1, 20),
                  "cost": round(random.uniform(5, 120), 2)} for _ in range(random.randint(1, 4))]
        inv = s.post(f"{NINJA}/api/v1/invoices", json={"client_id": client["id"], "line_items": lines}, timeout=60).json()["data"]
        s.post(f"{NINJA}/api/v1/invoices/bulk", json={"action": "mark_sent", "ids": [inv["id"]]}, timeout=60).raise_for_status()
        created += 1
    total = s.get(f"{NINJA}/api/v1/invoices?client_id={client['id']}&per_page=100", timeout=60).json()["data"]
    numbers = sorted(i["number"] for i in total)
    (DATA / "expected_invoices.json").write_text(json.dumps(numbers, indent=1))
    print(f"ninja: client {client['id']}, {len(numbers)} invoices ({created} new): {numbers}")


def espo():
    h = {"Espo-Authorization": ESPO_AUTH, "Content-Type": "application/json"}
    first = ["Ada", "Ben", "Cleo", "Dev", "Eli", "Fay", "Gus", "Hana", "Ivo", "Jun", "Kai", "Lea", "Max", "Nia", "Oto",
             "Pia", "Quin", "Rae", "Sol", "Tia"]
    rows = []
    for i, fn in enumerate(first):
        email = f"{fn.lower()}.contact{i:02d}@example.test"
        found = requests.get(f"{ESPO}/api/v1/Contact", headers=h, timeout=60,
                             params={"where[0][type]": "equals", "where[0][attribute]": "emailAddress", "where[0][value]": email}).json()
        if not found["total"]:
            requests.post(f"{ESPO}/api/v1/Contact", headers=h, timeout=60, json={
                "firstName": fn, "lastName": f"Contact{i:02d}", "emailAddress": email, "title": "Buyer",
                "phoneNumber": f"+1 202 555 01{i:02d}"}).raise_for_status()
        if i % 2 == 0:  # half of them get an update from the "spreadsheet"
            role = random.choice(["Head of Purchasing", "Procurement Lead", "Office Manager"])
            rows.append({"email": email, "phone": f"+1 202 555 09{i:02d}", "description": f"Role: {role}. Updated from the supplier sheet."})
    with open(DATA / "crm_updates.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["email", "phone", "description"])
        w.writeheader()
        w.writerows(rows)
    cases = [{"ref": f"PORTAL-{1000 + n}", "subject": s, "priority": p, "account": "", "description": d}
             for n, (s, p, d) in enumerate([
                 ("Invoice total looks wrong", "High", "Invoice shows 12 items, we received 10."),
                 ("Change delivery address", "Normal", "Please deliver to dock 4 from next month."),
                 ("Request W-9 form", "Low", "Accounting needs your W-9 for the new year."),
                 ("Damaged shipment", "Urgent", "Two boxes arrived crushed, photos on file."),
                 ("Add a second contact", "Normal", "Please add finance@ as invoice recipient.")])]
    (DATA / "cases.json").write_text(json.dumps(cases, indent=1))
    print(f"espo: 20 contacts, {len(rows)} updates in data/crm_updates.csv, {len(cases)} cases in data/cases.json")


def reset_cases():
    """Delete the cases the case flow creates ([PORTAL-...]), so an end-to-end run starts clean."""
    h = {"Espo-Authorization": ESPO_AUTH}
    found = requests.get(f"{ESPO}/api/v1/Case", headers=h, timeout=60, params={
        "where[0][type]": "startsWith", "where[0][attribute]": "name", "where[0][value]": "[PORTAL-", "maxSize": 200}).json()
    for case in found["list"]:
        requests.delete(f"{ESPO}/api/v1/Case/{case['id']}", headers=h, timeout=60).raise_for_status()
    print(f"espo: deleted {len(found['list'])} bot-created cases")


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    if "--reset-cases" in sys.argv:
        reset_cases()
        sys.exit(0)
    ninja()
    espo()
    sys.exit(0)
