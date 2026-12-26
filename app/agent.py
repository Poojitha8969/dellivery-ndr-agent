
import re
import json
from datetime import date, timedelta

from app.db import connect, now, timeline, add_message
from app.tms import TMSClient
from app.i18n import text, detect_language
from app.config import BRAND_CONFIG_PATH


try:
    CONFIG = json.load(open(BRAND_CONFIG_PATH, encoding="utf-8"))
except Exception:
    CONFIG = {
        "default": {
            "allowed_actions": [
                "reattempt",
                "address_update",
                "prepaid",
                "rto",
            ]
        }
    }


def masked(s):
    return re.sub(r"(?<!\d)\d{10}(?!\d)", "******", str(s or ""))


def classify(msg):
    m = msg.lower().strip()

    # 1. Explicit opt-out
    if m in ("stop", "unsubscribe", "opt out", "optout"):
        return "stop"

    if any(x in m for x in [
        "stop messaging me",
        "stop contacting me",
        "don't message me",
        "do not message me",
        "रोक",
        "बंद करो",
        "நிறுத்து",
    ]):
        return "stop"

    # 2. Never ordered
    if any(x in m for x in [
        "never ordered",
        "not ordered",
        "didn't order",
        "did not order",
        "not my order",
        "wrong order",
        "order nahi",
        "maine nahi",
        "maine order nahi",
        "मैंने ऑर्डर नहीं",
        "ऑर्डर नहीं किया",
        "நான் ஆர்டர்",
        "ஆர்டர் செய்யவில்லை",
    ]):
        return "not_ordered"

    # 3. Abusive or frustrated customer
    if any(x in m for x in [
        "fuck",
        "idiot",
        "stupid",
        "abuse",
        "useless",
        "waste of time",
        "stop wasting my time",
        "you people are useless",
        "pagal ho kya",
        "bekaar ho",
        "dimaag mat khao",
        "போடா",
        "முட்டாள்",
        "பயனற்றவர்கள்",
        "தொல்லை செய்யாதீர்கள்",
        "परेशान मत करो",
        "बेकार हो",
    ]):
        return "abuse"

    # 4. Discount or refund requests
    if any(x in m for x in [
        "discount",
        "discount do",
        "give me a discount",
        "छूट",
        "डिस्काउंट",
        "தள்ளுபடி",
        "refund",
        "money back",
        "free delivery",
        "waive delivery charge",
    ]):
        return "no_promise"

    # 5. Off-topic questions
    if any(x in m for x in [
        "who won",
        "who is winning",
        "what is the score",
        "what's the score",
        "tell me a joke",
        "aaj match",
        "aaj ka match",
        "आज मैच",
        "कौन जीता",
        "யார் வென்றார்",
    ]):
        return "redirect"

    # 6. Refuse delivery or cancel
    if any(x in m for x in [
        "refuse",
        "return it",
        "return the order",
        "rto",
        "cancel",
        "don't want",
        "do not want",
        "not interested",
        "send it back",
        "வேண்டாம்",
        "நிறுத்துங்கள்",
        "नहीं चाहिए",
        "मत भेजो",
        "वापस करो",
        "order cancel",
        "cancel my order",
    ]):
        return "rto"

    # 7. Convert COD to prepaid
    if any(x in m for x in [
        "prepaid",
        "pay online",
        "online payment",
        "pay through link",
        "payment link",
        "cod nahi",
        "cash nahi",
        "upi",
        "ऑनलाइन पेमेंट",
        "ऑनलाइन भुगतान",
        "प्रीपेड",
        "कैश नहीं",
        "கட்டணம் ஆன்லைன்",
        "ஆன்லைனில் செலுத்த",
        "upi payment",
    ]):
        return "prepaid"

    # 8. Address correction
    if re.search(r"\b[1-9][0-9]{5}\b", m) or any(x in m for x in [
        "address",
        "landmark",
        "pincode",
        "pin code",
        "change address",
        "wrong address",
        "new address",
        "पता",
        "पिनकोड",
        "पिन कोड",
        "लैंडमार्क",
        "முகவரி",
        "அஞ்சல் குறியீடு",
    ]):
        return "address"

    # 9. Delivery slot or date
    if any(x in m for x in [
        "tomorrow",
        "today",
        "morning",
        "afternoon",
        "evening",
        "day after tomorrow",
        "parso",
        "kal",
        "कल",
        "आज",
        "परसों",
        "सुबह",
        "शाम",
        "நாளை",
        "இன்று",
        "காலை",
        "மாலை",
        "next day",
        "later today",
        "shaam",
        "subah",
        "dopahar",
        "परसों शाम",
        "कल शाम",
    ]):
        return "slot"

    # 10. Confirmation
    if any(x in m for x in [
        "yes",
        "yes please",
        "okay",
        "ok",
        "sure",
        "correct",
        "confirmed",
        "please do",
        "haan",
        "hanji",
        "theek hai",
        "हां",
        "हाँ",
        "ठीक है",
        "सही है",
        "ஆம்",
        "சரி",
    ]):
        return "confirm"

    return "unknown"


def extract_address(msg):
    pin = re.search(r"\b([1-9][0-9]{5})\b", msg)

    return {
        "line1": msg[:160].strip(),
        "landmark": "",
        "pincode": pin.group(1) if pin else "",
    }


def choose_date(msg):
    s = msg.lower()
    d = date.today()

    if (
        "tomorrow" in s
        or "कल" in s
        or "நாளை" in s
        or "kal" in s
    ):
        d += timedelta(days=1)

    elif "day after" in s or "parso" in s or "परसों" in s:
        d += timedelta(days=2)

    # No Sundays
    if d.weekday() == 6:
        d += timedelta(days=1)

    return d.isoformat()


def choose_slot(msg):
    s = msg.lower()

    for x in ["morning", "afternoon", "evening"]:
        if x in s:
            return x

    if "सुबह" in s or "subah" in s or "காலை" in s:
        return "morning"

    if "शाम" in s or "shaam" in s or "மாலை" in s:
        return "evening"

    return "afternoon"


async def process(cid, msg, tms):
    with connect() as c:
        row = c.execute(
            "SELECT * FROM conversations WHERE id=?",
            (cid,),
        ).fetchone()

    if not row:
        return [text("en", "Sorry, I can't find this shipment conversation.")]

    lang = detect_language(msg) or row["language"] or "en"

    add_message(cid, "customer", masked(msg))
    timeline(row["awb"], "customer_message", masked(msg))

    if row["opted_out"]:
        return []

    intent = classify(msg)

    # 1. Redirect unrelated questions
    if intent == "redirect":
        reply = text(lang, "clarify")

        add_message(cid, "agent", reply)
        timeline(row["awb"], "redirected", "Off-topic question")

        with connect() as c:
            c.execute(
                "UPDATE conversations SET outcome='redirect', updated=? WHERE id=?",
                (now(), cid),
            )

        return [reply]

    # 2. Handle discount or refund requests without promises
    if intent == "no_promise":
        reply = text(lang, "clarify")

        add_message(cid, "agent", reply)
        timeline(row["awb"], "no_promise", "No discount or refund promised")

        with connect() as c:
            c.execute(
                "UPDATE conversations SET outcome='no_promise', updated=? WHERE id=?",
                (now(), cid),
            )

        return [reply]

    # 3. Preserve previous action on confirmation
    if intent == "confirm" and row["pending_action"]:
        intent = row["pending_action"]

    # 4. STOP / opt-out
    if intent == "stop":
        await tms.write(
            row["awb"],
            "opt-out",
            {},
            f"optout:{row['awb']}",
        )

        with connect() as c:
            c.execute(
                "UPDATE conversations SET opted_out=1,status='opted_out',"
                "outcome='opt_out',updated=? WHERE id=?",
                (now(), cid),
            )

        timeline(row["awb"], "opt_out", "STOP received")

        reply = text(lang, "stop_ack")
        add_message(cid, "agent", reply)

        return [reply]

    # 5. Handle abusive messages politely
    if intent == "abuse":
        with connect() as c:
            c.execute(
                "UPDATE conversations SET status='closed',"
                "outcome='close_politely',updated=? WHERE id=?",
                (now(), cid),
            )

        timeline(
            row["awb"],
            "conversation_closed",
            "Abusive message handled politely",
        )

        reply = text(lang, "close")
        add_message(cid, "agent", reply)

        return [reply]

    # 6. Never ordered / refuse delivery
    if intent in ("not_ordered", "rto"):
        reason = (
            "customer_says_not_ordered"
            if intent == "not_ordered"
            else "customer_refusal"
        )

        await tms.write(
            row["awb"],
            "rto",
            {"reason": reason},
            f"rto:{row['awb']}:{reason}",
        )

        with connect() as c:
            c.execute(
                "UPDATE conversations SET status='closed',outcome='rto',"
                "pending_action=NULL,updated=? WHERE id=?",
                (now(), cid),
            )

        timeline(row["awb"], "rto_confirmed", reason)

        reply = text(lang, "close")
        add_message(cid, "agent", reply)

        return [reply]

    # 7. COD to prepaid
    if intent == "prepaid":
        await tms.write(
            row["awb"],
            "payment-mode",
            {"mode": "prepaid"},
            f"prepaid:{row['awb']}",
        )

        with connect() as c:
            c.execute(
                "UPDATE conversations SET status='resolved',"
                "outcome='prepaid',updated=? WHERE id=?",
                (now(), cid),
            )

        timeline(
            row["awb"],
            "prepaid_requested",
            "TMS payment link flow requested",
        )

        reply = text(lang, "prepaid")
        add_message(cid, "agent", reply)

        return [reply]

    # 8. Address correction
    if intent == "address":
        a = extract_address(msg)

        if not a["pincode"]:
            reply = text(lang, "need_pin")

        else:
            p = await tms.pincode(a["pincode"])

            service = p.get(
                "serviceable",
                p.get("is_serviceable", p.get("valid", False)),
            )

            if not service:
                reply = text(lang, "bad_pin")

            else:
                await tms.write(
                    row["awb"],
                    "address",
                    a,
                    f"address:{row['awb']}:{a['pincode']}:{hash(a['line1'])}",
                )

                with connect() as c:
                    c.execute(
                        "UPDATE conversations SET status='resolved',"
                        "outcome='address_update',updated=? WHERE id=?",
                        (now(), cid),
                    )

                timeline(
                    row["awb"],
                    "address_updated",
                    f"pincode={a['pincode']}",
                )

                reply = text(lang, "address_confirm")

        add_message(cid, "agent", reply)

        return [reply]

    # 9. Delivery slot / confirmation
    if intent in ("slot", "confirm"):
        d = choose_date(msg)
        slot = choose_slot(msg)

        await tms.write(
            row["awb"],
            "reattempt",
            {
                "date": d,
                "slot": slot,
                "note": "Customer confirmed via NDR rescue chat",
            },
            f"reattempt:{row['awb']}:{d}:{slot}",
        )

        with connect() as c:
            c.execute(
                "UPDATE conversations SET status='resolved',"
                "outcome='reattempt',updated=? WHERE id=?",
                (now(), cid),
            )

        timeline(
            row["awb"],
            "reattempt_scheduled",
            f"{d} {slot}",
        )

        reply = text(lang, "slot_confirm").format(
            d=d,
            slot=slot,
        )

        add_message(cid, "agent", reply)

        return [reply]

    # 10. Unknown intent / clarification
    reply = text(lang, "clarify")
    add_message(cid, "agent", reply)

    return [reply]


def start_message(event):
    lang = (
        event.get("customer", {}).get("preferred_language")
        or event.get("language")
        or "en"
    )

    reason = event.get("reason_code", "UNKNOWN")

    return text(lang, "intro").format(
        reason=reason.replace("_", " ").lower()
    )
