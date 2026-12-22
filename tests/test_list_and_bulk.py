from datetime import datetime

from tracker.dates import monday_of, start_of_day, today


def test_weeks_start_on_monday_at_midnight_in_the_company_time_zone():
    assert monday_of("2026-12-27") == "2026-12-21"
    assert monday_of("2026-12-21") == "2026-12-21"
    assert start_of_day("2026-12-21", "Asia/Kolkata") == "2026-12-20T18:30:00.000Z"
    assert today(datetime.fromisoformat("2026-12-20T20:00:00Z"), "Asia/Kolkata") == "2026-12-21"
