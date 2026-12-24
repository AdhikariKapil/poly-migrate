from __future__ import annotations

import argparse
import os
import time
from datetime import datetime, timedelta, timezone

from pymongo import MongoClient, ReplaceOne

BASE_TIME = datetime(2026, 1, 1, 0, 0, tzinfo=timezone.utc)
CITIES = ("Kathmandu", "Pokhara", "Lalitpur", "Biratnagar", "Butwal")
STATUSES = ("paid", "pending", "cancelled")


def _build_user(idx: int) -> dict:
    user_id = f"user_{idx:07d}"
    doc: dict = {
        "_id": user_id,
        "full_name": f"  User {idx}  " if idx % 10 == 0 else f"User {idx}",
        "email": f"user{idx}@example.com",
        "is_active": idx % 5 != 0,
        "address": {
            "city": CITIES[idx % len(CITIES)],
            "country": "NP",
            "zip": f"446{idx % 100:02d}",
        },
        "created_at": BASE_TIME + timedelta(seconds=idx * 30),
    }
    # Intentional NoSQL schema variance: missing vs null vs present
    if idx % 3 == 1:
        doc["phone"] = f"+977-980{idx % 10000000:07d}"
    elif idx % 3 == 2:
        doc["phone"] = None
    return doc


def _build_order(idx: int, users_count: int) -> dict:
    order_id = f"order_{idx:07d}"
    user_idx = (idx % max(users_count, 1)) + 1

    # Edge case: every 10th order has an empty items[] array
    if idx % 10 == 0:
        items: list[dict] = []
        total = 0.0
    else:
        qty = (idx % 3) + 1
        unit_price = 15.0 + (idx % 100)
        items = [
            {
                "sku": f"SKU-{(idx % 500):03d}",
                "name": f"Product {idx % 500}",
                "qty": qty,
                "unit_price": unit_price,
            }
        ]
        total = round(qty * unit_price, 2)

    return {
        "_id": order_id,
        "user_id": f"user_{user_idx:07d}",
        "status": STATUSES[idx % len(STATUSES)],
        "currency": "USD",
        "total_amount": total,
        "ordered_at": BASE_TIME + timedelta(seconds=idx * 10),
        "items": items,
    }


def _bulk_seed_collection(
    collection,
    total: int,
    batch_size: int,
    builder,
    label: str,
) -> float:
    start = time.perf_counter()
    ops: list[ReplaceOne] = []

    for idx in range(1, total + 1):
        doc = builder(idx)
        ops.append(ReplaceOne({"_id": doc["_id"]}, doc, upsert=True))

        if len(ops) >= batch_size:
            collection.bulk_write(ops, ordered=False)
            ops.clear()
            if idx % (batch_size * 10) == 0 or idx == total:
                elapsed = time.perf_counter() - start
                rate = idx / elapsed if elapsed > 0 else 0
                print(
                    f"[{label}] {idx:,}/{total:,} ({elapsed:.2f}s, {rate:,.0f} docs/s)"
                )

    if ops:
        collection.bulk_write(ops, ordered=False)

    elapsed = time.perf_counter() - start
    rate = total / elapsed if elapsed > 0 else 0
    print(f"[{label}] Done: {total:,} docs in {elapsed:.2f}s ({rate:,.0f} docs/s)")
    return elapsed


def seed_mongo(users_count: int, orders_count: int, batch_size: int = 5000) -> dict:
    mongo_uri = os.environ["MONGO_URI"]
    db_name = os.environ["MONGO_DB_NAME"]

    client: MongoClient = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
    try:
        client.admin.command("ping")
        db = client[db_name]

        t_users = _bulk_seed_collection(
            db["users"],
            total=users_count,
            batch_size=batch_size,
            builder=_build_user,
            label="users",
        )
        t_orders = _bulk_seed_collection(
            db["orders"],
            total=orders_count,
            batch_size=batch_size,
            builder=lambda idx: _build_order(idx, users_count),
            label="orders",
        )
        return {
            "users_seeded": users_count,
            "orders_seeded": orders_count,
            "users_seconds": round(t_users, 3),
            "orders_seconds": round(t_orders, 3),
            "total_seconds": round(t_users + t_orders, 3),
        }
    finally:
        client.close()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Dynamically seed MongoDB with test data."
    )
    parser.add_argument(
        "--users", type=int, default=1000, help="Number of user documents"
    )
    parser.add_argument(
        "--orders", type=int, default=1000, help="Number of order documents"
    )
    parser.add_argument(
        "--batch-size", type=int, default=5000, help="bulk_write batch size"
    )
    args = parser.parse_args()

    summary = seed_mongo(args.users, args.orders, args.batch_size)
    print("Summary:", summary)


if __name__ == "__main__":
    main()
