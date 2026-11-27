import unittest
from history import History

class HistoryTests(unittest.TestCase):
    def test_restoration_and_branch(self):
        h=History();h.reset({'rows':[1,2],'contrast':'1'})
        h.record({'rows':[2,1],'contrast':'2'})
        state=h.undo();self.assertEqual(state['rows'],[1,2])
        state['rows'].append(3)
        self.assertEqual(h.current['rows'],[1,2])
        self.assertEqual(h.redo()['contrast'],'2')
        h.undo();h.record({'rows':[1],'contrast':''})
        self.assertIsNone(h.redo())
        self.assertEqual(h.undo()['contrast'],'1')

    def test_limit_noop_and_reset(self):
        h=History(20);h.reset(0)
        for value in range(1,31):h.record(value)
        self.assertFalse(h.record(30))
        self.assertEqual(len(h.past),20)
        for _ in range(20):h.undo()
        self.assertEqual(h.current,10)
        self.assertIsNone(h.undo())
        h.reset(100);self.assertIsNone(h.redo());self.assertIsNone(h.undo())
