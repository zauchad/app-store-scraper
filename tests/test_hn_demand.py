"""Hacker News demand signal (offline, mocked HTTP)."""
from datetime import datetime

from src.scraper import hn_demand
from src.scraper.hn_demand import demand_scan, demand_sentence

NOW = datetime(2026, 12, 15)
RECENT, OLD = int(datetime(2026, 6, 1).timestamp()), int(datetime(2015, 1, 1).timestamp())


def test_demand_sentence_needs_phrase_and_topic_together():
    txt = ("I use Loop on Android.<p>I wish someone could pair a habit tracker "
           "with CalDAV. Also, is there an app for budgets?")
    assert demand_sentence(txt, "habit tracker").startswith("I wish someone")
    assert demand_sentence("Is there an app for this? My habit is bad.", "habit tracker") is None
    assert demand_sentence("I&#x27;d pay for a good invoice app.", "invoice") == \
        "I'd pay for a good invoice app."


class Resp:
    def __init__(self, hits):
        self.hits = hits

    def raise_for_status(self):
        pass

    def json(self):
        return {"hits": self.hits}


class Sess:
    def __init__(self, by_tag, fail=False):
        self.by_tag, self.fail = by_tag, fail

    def get(self, url, params=None, timeout=None):
        if self.fail:
            raise RuntimeError("down")
        return Resp(self.by_tag.get(params["tags"], []))


def test_scan_filters_off_topic_and_counts_recent():
    sess = Sess({
        "ask_hn": [
            {"objectID": "1", "title": "Ask HN: What invoice tool do you use?", "points": 30,
             "num_comments": 40, "created_at_i": RECENT},
            {"objectID": "2", "title": "Stripe closed us after one invoice", "points": 182,
             "created_at_i": RECENT},                       # not about tools
            {"objectID": "3", "title": "Ask HN: Best invoice software?", "points": 5,
             "created_at_i": OLD},
        ],
        "show_hn": [{"objectID": "4", "title": "Show HN: Invoice app for freelancers",
                     "points": 12, "created_at_i": RECENT}],
        "comment": [{"objectID": "5", "story_id": 99, "story_title": "Freelancing",
                     "comment_text": "Honestly I'd pay for an invoice app that just works.",
                     "created_at_i": RECENT},
                    {"objectID": "6", "comment_text": "My invoice was late.",
                     "created_at_i": RECENT}],
    })
    r = demand_scan("invoice", session=sess, now=NOW)
    assert [i.title for i in r.ask] == ["Ask HN: What invoice tool do you use?",
                                         "Ask HN: Best invoice software?"]
    assert r.ask_recent == 1 and r.show_recent == 1 and r.demand_recent == 1
    assert r.demand_comments[0].url.endswith("id=99")
    assert r.level == "niski"
    assert not r.error


def test_scan_failure_is_soft():
    r = demand_scan("invoice", session=Sess({}, fail=True), now=NOW)
    assert r.error and not r.ask


def test_topic_words_drop_generic_words():
    assert hn_demand._topic_words("habit tracker app") == ["habit"]
    assert hn_demand._topic_words("app") == ["app"]
