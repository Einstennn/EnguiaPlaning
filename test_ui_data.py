import unittest
from dataclasses import asdict, replace
from model import Inputs, MODULES, active_fields, calculate
from ui_data import FIELD_LABELS, TABS, parse_inputs, preset, result_views

class DesktopVerification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.full=calculate(Inputs(),sweep=True)
    def test_input_coverage(self):self.assertEqual(set(FIELD_LABELS),set(asdict(Inputs())))
    def test_partial(self):
        m=preset('Savitsky (1964)');raw={k:str(v) for k,v in asdict(Inputs()).items() if k in active_fields(m) and k not in ('loa','lwl','draft')};raw['motor_hp']='inválido';raw['beam']='1,2'
        p=parse_inputs(raw,m);self.assertIsNone(p.lwl);self.assertEqual(p.beam,1.2);d=calculate(p,modules=m);v=result_views(d)
        self.assertFalse(v[TABS[2]]['cards']);self.assertFalse(v[TABS[3]]['cards']);self.assertEqual(d['resistance']['total'],d['savitsky']['R64'])
    def test_missing_required(self):
        with self.assertRaises(ValueError):parse_inputs({},preset('Análise integrada'))
    def test_nonfinite(self):
        with self.assertRaises(ValueError):parse_inputs(dict(asdict(Inputs()),beam='nan'),preset('Análise integrada'))
    def test_full(self):
        p=parse_inputs(asdict(Inputs()),preset('Análise integrada'));self.assertEqual(p,Inputs());v=result_views(self.full);self.assertEqual(len(v[TABS[0]]['kpis']),4);self.assertEqual(len(v[TABS[1]]['cards']),4);self.assertTrue(v[TABS[2]]['cards']);self.assertTrue(v[TABS[3]]['cards'])
    def test_invalid_propeller(self):
        d=calculate(replace(Inputs(),blades=2));v=result_views(d);self.assertEqual(v[TABS[2]]['kpis'][0][1],'—');self.assertTrue(v[TABS[3]]['cards'])
    def test_all_combinations(self):
        from itertools import product
        for flags in product((False,True),repeat=len(MODULES)):
            m=dict(zip(MODULES,flags))
            if not m['propeller'] and (m['motor'] or m['cavitation']):continue
            with self.subTest(m=m):
                v=result_views(calculate(Inputs(),modules=m));self.assertEqual(bool(v[TABS[2]]['cards']),m['propeller']);self.assertEqual(bool(v[TABS[3]]['cards']),m['cavitation'])
    def test_original_case(self):
        p=replace(Inputs(),loa=None,lwl=None,draft=None,beam=4.2672,lcg=8.8392,vcg=.6096,beta=10,thrust_arm=.1524,epsilon=4,speed=20.574/.514444,mass=266893.30/9.81456,rho=999.835,nu=9.290304e-7,g=9.81456)
        d=calculate(p,modules=preset('Savitsky (1964)'));self.assertAlmostEqual(d['savitsky']['R64']/1000,39.406,delta=.005);self.assertIn('LWL não informado',result_views(d)[TABS[0]]['scope'])

if __name__=='__main__':unittest.main()
