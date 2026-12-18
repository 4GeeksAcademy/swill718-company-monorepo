#!/usr/bin/env python3
"""
Generate test CSV data matching the TrackFlow incident analysis spec.
Produces incidents-trackflow.csv with exactly 100 records (95 valid + 5 invalid).
"""
import csv
import random
import sys
import os

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "raw")
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "incidents-trackflow.csv")

random.seed(42)

# ── Valid carriers by country ──────────────────────────────────────
CARRIERS_BY_COUNTRY = {
    "US": ["UPS", "FEDEX", "DHL_US"],
    "ES": ["MRW", "SEUR", "DHL_ES", "LOCAL_ES"],
}

VALID_CATEGORIES = [
    "LOST_PARCEL",
    "DELAYED_DELIVERY",
    "WRONG_ADDRESS",
    "RETURN_REQUEST",
    "DAMAGE",
]

# ── Target distribution for valid records (95 total) ───────────────
CATEGORY_TARGETS = {
    "LOST_PARCEL": 14,
    "DELAYED_DELIVERY": 38,
    "WRONG_ADDRESS": 19,
    "RETURN_REQUEST": 17,
    "DAMAGE": 7,
}

STATUS_TARGETS = {
    "OPEN": 29,
    "CLOSED": 52,
    "DISCARDED": 14,
}

COUNTRY_TARGETS = {
    "US": 50,
    "ES": 45,
}

SATISFACTION_DISTRIBUTION = {1: 6, 2: 11, 3: 15, 4: 14, 5: 6}  # sum=52

# ── Template data for descriptions ─────────────────────────────────
DESCRIPTIONS_BY_CATEGORY = {
    "LOST_PARCEL": [
        "Customer reports parcel not delivered and tracking shows no updates",
        "Package marked as delivered but customer never received it",
        "Tracking number shows delivered but recipient claims otherwise",
        "Parcel lost in transit, no update in 7 days",
        "Delivery driver confirmed drop-off but package missing",
    ],
    "DELAYED_DELIVERY": [
        "Package was supposed to arrive yesterday but no update",
        "Delivery delayed due to weather conditions in sorting facility",
        "Customer complaining about delivery being 3 days late",
        "Shipment delayed at customs clearance expected delay 2 days",
        "Operational delay at hub, rescheduled for next day delivery",
    ],
    "WRONG_ADDRESS": [
        "Driver delivered package to wrong building number",
        "Parcel left at neighbors address not at customer door",
        "Delivery photo shows different entrance than customers building",
        "Address label printed incorrectly missing apartment number",
        "Package delivered to wrong street name similar spelling",
    ],
    "RETURN_REQUEST": [
        "Customer wants to return item received in wrong size",
        "Requesting return label for damaged product received",
        "Customer no longer needs the item wants to return",
        "Return requested because product does not match description",
        "Customer wants to exchange for different color variant",
    ],
    "DAMAGE": [
        "Box arrived crushed with visible damage to contents",
        "Product packaging torn and item appears used or damaged",
        "Liquid contents leaked during transit damaging other items",
        "Fragile item arrived broken customer very upset",
        "Corner of package smashed inner product likely compromised",
    ],
}

FIRST_NAMES = ["Ana", "Carlos", "Maria", "John", "Sarah", "Mike", "Laura", "David", "Elena", "James"]
LAST_NAMES = ["Garcia", "Smith", "Lopez", "Johnson", "Martinez", "Brown", "Wilson", "Torres", "Davis", "Rodriguez"]
DOMAINS = ["gmail.com", "outlook.com", "yahoo.com", "hotmail.com", "company.es"]

# ── Build valid records ────────────────────────────────────────────
def build_valid_records():
    records = []
    id_counter = 1

    # Assign category counts to meet targets
    category_list = []
    for cat, count in CATEGORY_TARGETS.items():
        category_list.extend([cat] * count)
    random.shuffle(category_list)

    # Assign status meeting targets, but ensure CLOSED records align with category count
    status_list = []
    for st, count in STATUS_TARGETS.items():
        status_list.extend([st] * count)
    random.shuffle(status_list)

    # Assign country meeting targets
    country_list = []
    for co, count in COUNTRY_TARGETS.items():
        country_list.extend([co] * count)
    random.shuffle(country_list)

    # Build satisfaction score pool for the 52 CLOSED records
    satisfaction_pool = []
    for score, count in SATISFACTION_DISTRIBUTION.items():
        satisfaction_pool.extend([score] * count)
    random.shuffle(satisfaction_pool)
    satisfaction_idx = 0

    for i in range(95):
        incident_id = f"TRF-{id_counter:06d}"
        id_counter += 1

        category = category_list[i]
        country = country_list[i]
        status = status_list[i]

        # Pick carrier valid for this country
        carrier = random.choice(CARRIERS_BY_COUNTRY[country])

        # Generate a realistic tracking number
        tracking_number = f"TRK{random.randint(10000000, 99999999)}"

        # Description
        description = random.choice(DESCRIPTIONS_BY_CATEGORY[category])

        # Email
        first = random.choice(FIRST_NAMES)
        last = random.choice(LAST_NAMES)
        email = f"{first.lower()}.{last.lower()}{random.randint(1,99)}@{random.choice(DOMAINS)}"

        # Satisfaction score
        if status == "CLOSED":
            score = satisfaction_pool[satisfaction_idx]
            satisfaction_idx += 1
        else:
            score = ""

        records.append({
            "incident_id": incident_id,
            "date": f"2026-{random.randint(1,12):02d}-{random.randint(1,28):02d}",
            "country": country,
            "customer_type": random.choice(["B2B", "B2C"]),
            "tracking_number": tracking_number,
            "carrier": carrier,
            "category": category,
            "description": description,
            "status": status,
            "customer_email": email,
            "satisfaction_score": score,
        })

    return records, id_counter

# ── Build invalid records ──────────────────────────────────────────
def build_invalid_records(start_id):
    records = []
    id_counter = start_id

    # 1. Invalid tracking number (blank)
    records.append({
        "incident_id": f"TRF-{id_counter:06d}",
        "date": "2026-11-15",
        "country": "US",
        "customer_type": "B2C",
        "tracking_number": "",  # empty — invalid
        "carrier": "UPS",
        "category": "DELAYED_DELIVERY",
        "description": "Package missing tracking information cannot locate",
        "status": "OPEN",
        "customer_email": "test.user@gmail.com",
        "satisfaction_score": "",
    })
    id_counter += 1

    # 2. Carrier/country mismatch
    records.append({
        "incident_id": f"TRF-{id_counter:06d}",
        "date": "2026-11-16",
        "country": "US",
        "customer_type": "B2C",
        "tracking_number": "TRK12345678",
        "carrier": "MRW",  # MRW is ES-only — invalid for US
        "category": "LOST_PARCEL",
        "description": "Carrier does not operate in my country region",
        "status": "OPEN",
        "customer_email": "invalid.carrier@test.com",
        "satisfaction_score": "",
    })
    id_counter += 1

    # 3. Invalid or missing category
    records.append({
        "incident_id": f"TRF-{id_counter:06d}",
        "date": "2026-11-17",
        "country": "ES",
        "customer_type": "B2B",
        "tracking_number": "TRK87654321",
        "carrier": "SEUR",
        "category": "INVALID_CATEGORY",  # not valid — invalid
        "description": "Customer filed unknown issue type",
        "status": "OPEN",
        "customer_email": "bad.category@test.com",
        "satisfaction_score": "",
    })
    id_counter += 1

    # 4. Invalid or missing email
    records.append({
        "incident_id": f"TRF-{id_counter:06d}",
        "date": "2026-11-18",
        "country": "ES",
        "customer_type": "B2C",
        "tracking_number": "TRK11223344",
        "carrier": "DHL_ES",
        "category": "RETURN_REQUEST",
        "description": "Customer wants to return but email is invalid",
        "status": "OPEN",
        "customer_email": "no-at-symbol",  # no @ — invalid
        "satisfaction_score": "",
    })
    id_counter += 1

    # 5. CLOSED with no satisfaction_score
    records.append({
        "incident_id": f"TRF-{id_counter:06d}",
        "date": "2026-11-19",
        "country": "US",
        "customer_type": "B2B",
        "tracking_number": "TRK55667788",
        "carrier": "FEDEX",
        "category": "DAMAGE",
        "description": "Product damaged closed without satisfaction survey",
        "status": "CLOSED",
        "customer_email": "no.score@test.com",
        "satisfaction_score": "",  # CLOSED but no score — invalid
    })
    id_counter += 1

    return records

def main():
    try:
        os.makedirs(OUTPUT_DIR, exist_ok=True)
    except OSError:
        print("Error: could not prepare the output directory. Check permissions and available storage.", file=sys.stderr)
        return 1

    valid_records, next_id = build_valid_records()
    invalid_records = build_invalid_records(next_id)
    all_records = valid_records + invalid_records
    fieldnames = [
        "incident_id", "date", "country", "customer_type", "tracking_number",
        "carrier", "category", "description", "status", "customer_email", "satisfaction_score",
    ]

    try:
        with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(all_records)
    except OSError:
        print("Error: could not write the generated data. Check permissions and available storage.", file=sys.stderr)
        return 1

    print(f"✅ Generated {len(all_records)} records in the data/raw directory.")
    print(f"   Valid: {len(valid_records)}, Invalid: {len(invalid_records)}")
    return 0

if __name__ == "__main__":
    sys.exit(main())