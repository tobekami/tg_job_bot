from market.analyze import category, flags, hourly, hours_per_day, is_job, pay, quoted_hourly


def test_self_adverts_are_not_jobs():
    assert is_job("We are hiring a Threads VA")
    assert not is_job("I am a Reddit VA looking for a job")


def test_hours_and_hourly_pay():
    ad = "Hiring VA. 4 hours a day, 6 days a week. Salary $260 per month"
    assert hours_per_day(ad) == 4
    assert hourly(ad) == 2.5
    assert hourly("Chatters wanted, $3/hr + 5%") == 3
    assert hourly("Hiring VA, $400 per month") is None
    assert hours_per_day("Shift duration: 8 hours") == 8
    assert hours_per_day("Reply within 24 hours a day") is None


def test_country_limits_and_quoted_wage():
    assert flags("Hiring FILIPINO APPLICANTS ONLY")["country_limited"]
    assert flags("150 UK-based chatters")["country_limited"]
    assert not flags("Female streamers only, work from anywhere")["country_limited"]
    assert quoted_hourly("2h daily, weekly pay $100") is None


def test_pay_period_before_the_amount():
    assert pay("Weekly pay: $100")["week"] == 100
    assert pay("Earn $5 bonus") == {}


def test_gear_and_category():
    ad = "Hiring Instagram VA with a jailbroken iPhone. No experience needed."
    f = flags(ad)
    assert f["jailbreak"] and f["iphone"] and f["no_experience_ok"] and not f["macbook"]
    assert category(ad) == "Threads / Instagram / X / TikTok VA"
    assert category("Need experienced chatter for OnlyFans") == "Chatter (paid chatting)"
