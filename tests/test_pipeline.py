from classifier.pipeline import classify

EMPLOYER_TEXT = "We're hiring a VA! Salary $400/month. DM to apply."


def make_llm(label, response="Hey, interested!", calls=None):
    async def llm(text):
        if calls is not None:
            calls.append(text)
        return {"label": label, "reason": "stub", "response": response}
    return llm


async def test_barred_never_reaches_llm_or_model():
    calls = []
    d = await classify("Hiring chatters for Instagram, DM to apply", llm=make_llm("employer", calls=calls),
                       model=lambda t: (_ for _ in ()).throw(AssertionError("model called")))
    assert d.label == "barred" and not calls and not d.should_contact


async def test_confirmed_employer_is_contacted():
    d = await classify(EMPLOYER_TEXT, llm=make_llm("employer"))
    assert d.should_contact and d.source == "llm" and d.response == "Hey, interested!"


async def test_llm_can_veto_an_employer_guess():
    d = await classify(EMPLOYER_TEXT, llm=make_llm("skip"))
    assert not d.should_contact and d.label == "skip" and "vetoed" in d.reason


async def test_freelancer_skips_llm():
    calls = []
    d = await classify("Hire me! I'm available for hire, see my portfolio.", llm=make_llm("employer", calls=calls))
    assert d.label == "freelancer" and not calls


async def test_unsure_falls_through_to_model_then_llm():
    calls = []
    d = await classify("Anybody need some help with their store setup?",
                       llm=make_llm("employer", calls=calls), model=lambda t: ("employer", 0.93))
    assert d.source == "llm" and calls and d.should_contact


async def test_model_saying_not_employer_stops_the_pipeline():
    d = await classify("Anybody need some help with their store setup?",
                       llm=make_llm("employer"), model=lambda t: ("other", 0.10))
    assert d.label == "other" and not d.should_contact


async def test_very_short_text_is_not_judged():
    d = await classify("hi", llm=make_llm("employer"), model=lambda t: ("employer", 0.99))
    assert not d.should_contact


async def test_llm_outage_means_no_contact():
    d = await classify(EMPLOYER_TEXT, llm=make_llm("unclear", response=""))
    assert not d.should_contact


async def test_none_text():
    assert not (await classify(None, llm=make_llm("employer"))).should_contact
