import unittest
from runpy import run_path
select_artifacts=run_path('score-bank-pro.py')['select_artifacts']
class ArtifactSelection(unittest.TestCase):
    def test_evaluation_uses_candidate_memory_map_and_staged_image(self):
        config=select_artifacts(303,649,'pro','candidate')
        self.assertTrue(str(config[1]).endswith('candidate-pro/smk37/x0x.elf'))
        self.assertEqual(config[3],'8aa84e321f1f05d5a802aea49257490c65a4c28641525e0288c65f229961ea8b')
    def test_elite_uses_its_own_linked_memory_map(self):
        config=select_artifacts(826,419,'elite',None)
        self.assertTrue(str(config[1]).endswith('stock-elite/smk37-elite/x0x.elf'))
        self.assertEqual(config[2],'de79f6736422b6e25736062d9df0267f1ff33c8067684cb4e4bd1e7da8e42f57')
    def test_refuses_unpinned_reference_variant(self):
        with self.assertRaises(ValueError): select_artifacts(303,649,'elite','candidate')
        with self.assertRaises(ValueError): select_artifacts(17,346,'pro','candidate')
