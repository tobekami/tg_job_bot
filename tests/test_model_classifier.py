from classifier.model_classifier import EMPLOYER_THRESHOLD, classify_message_model, predict_proba


def test_model_loads_from_any_cwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)           # old code used a relative 'models/...' path
    assert set(predict_proba("hiring a VA")) == {"employer", "freelancer", "other"}


def test_clear_employer_post_is_a_candidate():
    label, p = classify_message_model("We are hiring a virtual assistant, DM to apply. Salary $500")
    assert label == "employer" and p >= EMPLOYER_THRESHOLD


def test_chatter_is_not_a_candidate():
    label, p = classify_message_model("Look at the engagement rate bro")
    assert label != "employer" and p < EMPLOYER_THRESHOLD


def test_threshold_is_respected():
    text = "Looking for a React developer, paid, remote"
    assert classify_message_model(text, employer_threshold=0.0)[0] == "employer"
    assert classify_message_model(text, employer_threshold=1.01)[0] != "employer"
