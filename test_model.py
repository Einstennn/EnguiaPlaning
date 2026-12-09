import unittest
from dataclasses import replace
from model import Inputs, calculate, MODULES, active_fields

class ProjectCaseVerification(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.d=calculate(Inputs(),sweep=True)
    def test_reference_values(self):
        d=self.d
        # Valores publicados no estudo de caso do TCC, arredondados.
        for section,key,expected,tol in [
            ('savitsky','tau',4.017,.0005),('savitsky','lam',3.7863,.00005),
            ('savitsky','R64',2445.17,.005),('resistance','spray',47.51,.005),
            ('resistance','air',37.13,.005),('resistance','lower',134.50,.005),
            ('resistance','total',2664.31,.005),('resistance','pe',30.15,.005),
            ('propeller','J',.87373,.000005),('propeller','eta',.7139,.00005),
            ('propeller','kt',.13836,.000005),('propeller','kq',.02695,.000005),
            ('propeller','power',42.24,.005),('propeller','rpm',2158.59,.005),
            ('propeller','Q',186.85,.005),('propeller','engine_rpm',6476,.5),
            ('propeller','engine_q',64.21,.005),('propeller','engine_power',43.54,.005),
            ('cavitation','sigma',.23138,.000005),('cavitation','tau',.10266,.000005),
            ('cavitation','limit',.10581,.000005)]:
            with self.subTest(key=key): self.assertAlmostEqual(d[section][key],expected,delta=tol)
    def test_flags(self):
        d=self.d
        self.assertTrue(d['savitsky']['valid'])
        self.assertEqual(d['porpoising']['status'],'Estável')
        self.assertEqual(d['cavitation']['status'],'Atende')
        self.assertLessEqual(d['propeller']['engine_rpm'],Inputs().motor_rpm)
        self.assertLess(abs(d['propeller']['residual']),.001)
        self.assertTrue(all(c['ok'] is True for c in d['checks']))
    def test_operational_limits(self):
        d=calculate(replace(Inputs(),motor_rpm=5500,motor_hp=50))
        checks={c['label']:c['ok'] for c in d['checks']}
        self.assertFalse(checks['Rotação máxima do motor'])
        self.assertFalse(checks['Potência nominal do motor'])
        self.assertEqual(d['verdict'],'Não atende aos critérios ativos')
    def test_extrapolation_flag(self):
        d=calculate(replace(Inputs(),lcg=3.3))
        self.assertFalse(d['savitsky']['empirical_valid'])
        self.assertGreater(d['savitsky']['lam'],4)
        self.assertNotEqual(d['verdict'],'Atendimento preliminar')
    def test_sweep(self): self.assertEqual(len(self.d['sweep']),21)
    def test_changed_input(self): self.assertNotEqual(calculate(replace(Inputs(),speed=24))['resistance']['total'],self.d['resistance']['total'])
    def test_invalid_geometry(self): self.assertFalse(calculate(replace(Inputs(),blades=2))['propeller']['valid'])
    def test_bad_input(self):
        with self.assertRaises(ValueError): calculate(replace(Inputs(),speed=0))
class ModularVerification(unittest.TestCase):
    def config(self,*enabled):return {k:k in enabled for k in MODULES}
    def test_original_only(self):
        m=self.config();p=replace(Inputs(),loa=None,lwl=None,draft=None,motor_rpm=None,diameter=None,pv=None,lower_length=None,rho_air=None)
        d=calculate(p,modules=m,sweep=True)
        self.assertEqual(d['resistance']['total'],d['savitsky']['R64'])
        self.assertIsNone(d['savitsky']['geometry_valid'])
        for key in ('porpoising','interaction','propeller','cavitation'): self.assertNotIn(key,d)
        self.assertNotIn('motor_rpm',d['inputs']);self.assertNotIn('spray',d['resistance'])
        self.assertTrue(all(not v['valid'] for v in d['sweep']))
    def test_no_fake_geometry(self):
        p=replace(Inputs(),loa=None,lwl=None,draft=None,beam=4.2672,lcg=8.8392,vcg=.6096,beta=10,thrust_arm=.1524,epsilon=4,speed=20.574/.514444,mass=266893.30/9.81456,rho=999.835,nu=9.290304e-7,g=9.81456)
        d=calculate(p,modules=self.config('porpoising'))
        self.assertAlmostEqual(d['savitsky']['R64']/1000,39.406,delta=.005)
        self.assertIsNone(d['savitsky']['valid']); self.assertEqual(d['verdict'],'Indeterminado / revisar domínio')
    def test_individual_resistances(self):
        full=calculate(Inputs())
        for k in ('spray','air','lower'):
            with self.subTest(k=k):
                d=calculate(Inputs(),modules=self.config(k))
                self.assertAlmostEqual(d['resistance']['total'],full['savitsky']['R64']+full['resistance'][k])
                self.assertEqual(set(d['resistance']) & {'spray','air','lower'},{k})
    def test_propeller_without_motor_or_cavitation(self):
        d=calculate(replace(Inputs(),motor_rpm=None,motor_hp=None,depth=None),modules=self.config('propeller'))
        self.assertTrue(d['propeller']['valid']);self.assertNotIn('engine_rpm',d['propeller']);self.assertNotIn('cavitation',d)
        self.assertFalse(any('motor' in x['label'] for x in d['checks']))
    def test_cavitation_without_motor(self):
        d=calculate(Inputs(),modules=self.config('propeller','cavitation'))
        self.assertIn('cavitation',d);self.assertNotIn('engine_rpm',d['propeller'])
    def test_motor_without_cavitation(self):
        d=calculate(Inputs(),modules=self.config('propeller','motor'))
        self.assertIn('engine_rpm',d['propeller']);self.assertNotIn('cavitation',d)
    def test_dependencies(self):
        for k in ('motor','cavitation'):
            with self.assertRaises(ValueError):calculate(Inputs(),modules=self.config(k))
    def test_enabled_fields_required(self):
        with self.assertRaises(ValueError):calculate(replace(Inputs(),rho_air=None),modules=self.config('air'))
        with self.assertRaises(ValueError):calculate(replace(Inputs(),beam=None),modules=self.config())
    def test_all_supported_combinations(self):
        from itertools import product
        for flags in product((False,True),repeat=len(MODULES)):
            m=dict(zip(MODULES,flags))
            if not m['propeller'] and (m['motor'] or m['cavitation']):continue
            with self.subTest(m=m):
                p=replace(Inputs(),**{k:None for k in vars(Inputs()) if k not in active_fields(m)})
                d=calculate(p,modules=m)
                self.assertEqual(d['modules'],m)
                self.assertAlmostEqual(d['resistance']['total'],d['savitsky']['R64']+sum(d['resistance'].get(k,0) for k in ('spray','air','lower')))
                self.assertEqual('propeller' in d,m['propeller'])
                self.assertEqual('cavitation' in d,m['cavitation'])
                self.assertEqual('porpoising' in d,m['porpoising'])


if __name__=='__main__':unittest.main()
