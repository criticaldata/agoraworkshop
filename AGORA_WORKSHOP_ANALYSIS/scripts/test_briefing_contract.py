import unittest
from briefing_contract import HTMLTree, check_observations, LIMIT, profiles

class BriefingContractTests(unittest.TestCase):
    def setUp(self):
        p=HTMLTree()
        p.feed("<section><blockquote>reported <em>words</em></blockquote><p>D1a–d</p><script>not evidence</script></section>")
        self.deck={1:p.stack[0].all("section")[0]}
        self.row=dict(record="one",workshop="D1",stage="public_discussion",round=5,slot=None,
            model=None,briefing_slide=1,quote="reported words",reported_ids="D1a–d",
            primary_span_verified=False,evidence_class=LIMIT)

    def test_source_anchoring_and_missing_slot(self):
        self.assertEqual(check_observations([self.row],self.deck),{"one"})
        for change in ({"quote":"in scrip"+"t"}, {"reported_ids":"D1g"}, {"primary_span_verified":True}):
            with self.assertRaises(ValueError):check_observations([self.row|change],self.deck)

    def test_stage_boundary(self):
        for change in ({"stage":"original_draft"}, {"stage":"unknown"},{"stage":"original_revision","round":None,"workshop":"C1"}):
            with self.assertRaises(ValueError):check_observations([self.row|change],self.deck)

    def test_no_duplicate_or_missing_coverage(self):
        with self.assertRaises(ValueError):check_observations([self.row,self.row],self.deck)
        with self.assertRaises(ValueError):profiles(self.deck)
