from radar.models import Opportunity
from radar.prefilter import keep

FILTERS = {
    "title_include": [" ai", "ml", "machine learning", "intern", "research"],
    "title_exclude": ["senior", "staff", "manager", "sr."],
    "location_include": ["india", "remote"],
}


def op(title, location="", source="ashby"):
    return Opportunity(id="x", title=title, org="o", url="u", source=source, location=location)


def test_keeps_relevant_junior_roles():
    assert keep(op("Machine Learning Intern", "Bengaluru, India"), FILTERS)
    assert keep(op("AI/ML Engineer", "Remote"), FILTERS)
    assert keep(op("Research Engineer"), FILTERS)  # no location -> kept


def test_drops_senior_and_irrelevant():
    assert not keep(op("Senior ML Engineer", "Remote"), FILTERS)
    assert not keep(op("Sr. Research Scientist", "India"), FILTERS)
    assert not keep(op("Account Executive", "India"), FILTERS)
    assert not keep(op("HTML Developer", "India"), FILTERS)  # "ml" must start a word


def test_location_filter():
    assert not keep(op("ML Intern", "San Francisco, CA"), FILTERS)


def test_hn_and_web_skip_title_filter():
    assert keep(op("Acme | Backend | Remote", source="hn"), FILTERS)
