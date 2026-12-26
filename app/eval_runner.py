
import asyncio
import json
import uuid

from app.db import connect, now, timeline, add_message
from app.eval_dataset import load_eval_dataset
from app.tms import TMSClient
from app.agent import process, start_message


async def run_evaluation():
    samples = load_eval_dataset()
    tms = TMSClient()

    passed = 0
    failed = 0
    results = []

    for sample in samples:
        test_awb = f"EVAL-{sample['conversation_id']}-{uuid.uuid4().hex[:6]}"
        cid = str(uuid.uuid4())

        event = {
            "awb": test_awb,
            "ndr_id": sample["conversation_id"],
            "brand": sample.get("brand", "Default"),
            "reason_code": sample.get("reason_code", "UNKNOWN"),
            "customer": {
                "name": sample["conversation_id"],
                "phone": "9000000000",
                "preferred_language": sample.get("language", "en")
            },
            "address": {
                "line1": "",
                "city": sample.get("city", ""),
                "pincode": ""
            }
        }

        with connect() as c:
            c.execute(
                """
                INSERT INTO conversations
                (id, awb, ndr, brand, language, reason, status,
                 customer, address, created, updated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cid,
                    test_awb,
                    event["ndr_id"],
                    event["brand"],
                    event["customer"]["preferred_language"],
                    event["reason_code"],
                    "active",
                    event["customer"]["name"],
                    json.dumps(event["address"]),
                    now(),
                    now()
                )
            )

        timeline(test_awb, "ndr_ingested", event["reason_code"])
        add_message(cid, "agent", start_message(event))

        for customer_msg in sample.get("customer_turns", []):

            # Check whether the conversation is already completed
            with connect() as c:
                current = c.execute(
                    "SELECT status FROM conversations WHERE id=?",
                    (cid,)
                ).fetchone()

            # Stop processing once the agent has completed its action
            
        for customer_msg in sample.get("customer_turns", []):
            with connect() as c:
                current = c.execute(
                    "SELECT status FROM conversations WHERE id=?",
                    (cid,)
                ).fetchone()

            if not current or current["status"] in (
                "resolved",
                "closed",
                "opted_out"
            ):
                break

            await process(cid, customer_msg, tms)

        with connect() as c:
            row = c.execute(
                "SELECT outcome, status FROM conversations WHERE id=?",
                (cid,)
            ).fetchone()

        actual = row["outcome"] or "no_reply"
        expected = sample["gold"]["action"]

        success = actual == expected

        if success:
            passed += 1
        else:
            failed += 1

        results.append({
            "conversation_id": sample["conversation_id"],
            "expected": expected,
            "actual": actual,
            "status": row["status"],
            "passed": success
        })

    print("\n========== EVALUATION RESULTS ==========")
    print(f"Total samples : {len(samples)}")
    print(f"Passed        : {passed}")
    print(f"Failed        : {failed}")
    print(f"Accuracy      : {round(passed / max(len(samples), 1) * 100, 2)}%")

    print("\nFailed test cases:")
    for result in results:
        if not result["passed"]:
            print(
                f"{result['conversation_id']} | "
                f"Expected: {result['expected']} | "
                f"Actual: {result['actual']}"
            )

    with open("eval_results.json", "w", encoding="utf-8") as file:
        json.dump(results, file, indent=2, ensure_ascii=False)

    print("\nDetailed results saved to eval_results.json")


if __name__ == "__main__":
    asyncio.run(run_evaluation())
