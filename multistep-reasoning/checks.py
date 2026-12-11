import re


CLOCK = r"(?:[01]\d|2[0-3]):[0-5]\d"
SLOT = rf"({CLOCK})\s*(?:[-–—]|to)\s*({CLOCK})"
TRIP = rf"\b(?:leaves|begins|starts) at ({CLOCK}).*?\b(?:arrives|ends) at ({CLOCK})"
DURATION = r"(?:(\d+)\s*(?:hours?|hrs?|h))?(?:\s*(?:and\s+)?(\d+)\s*(?:minutes?|mins?|m))?"


def minutes(clock):
    hours, minutes = map(int, clock.split(":"))
    return hours * 60 + minutes


def time_check(question, answer):
    meeting = re.search(r"\bmeeting (?:needs|requires|lasts) (\d+) minutes?\b", question, re.I)
    free_time = re.search(r"\bfree slots(?:\s+are|\s*:)([^.!?]*)", question, re.I)
    slots = re.findall(SLOT, free_time[1], re.I) if meeting and free_time else []
    if slots and all(minutes(end) >= minutes(start) for start, end in slots):
        required = int(meeting[1])
        expected = [(start, end) for start, end in slots if minutes(end) - minutes(start) >= required]
        actual = re.findall(SLOT, answer, re.I)
        if actual or re.match(r"^(?:none|no (?:free )?slots?)\b", answer, re.I):
            passed = sorted(expected) == sorted(actual)
            labels = ", ".join(f"{start}-{end}" for start, end in expected) or "none"
            return {"check_name": "slot_lengths", "passed": passed,
                    "details": f"Qualifying slots for {required} minutes are {labels}."}

    asks_duration = re.search(r"\bhow (?:long|many (?:minutes|hours))\b", question, re.I)
    interval = re.search(TRIP, question, re.I) if asks_duration else None
    duration = re.fullmatch(DURATION, answer.strip().rstrip("."), re.I)
    if interval and duration and any(duration.groups()) and len(re.findall(CLOCK, question)) == 2:
        elapsed = minutes(interval[2]) - minutes(interval[1])
        if re.search(r"\b(?:next|following) day\b", question, re.I):
            elapsed += 24 * 60
        if elapsed >= 0:
            actual = 60 * int(duration[1] or 0) + int(duration[2] or 0)
            return {"check_name": "elapsed_time", "passed": actual == elapsed,
                    "details": f"The elapsed time is {elapsed} minutes."}
    return None
