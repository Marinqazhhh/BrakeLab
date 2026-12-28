import unittest, tempfile, json, itertools
import xml.etree.ElementTree as ET
from pathlib import Path
from math import sqrt
from model import first_contact, Case, simulate
from reproduce import variant, inspect

ROOT=Path(__file__).resolve().parent
class Validation(unittest.TestCase):
    def test_static_oracle(self):
        # Threshold above initial TTC means immediate command, then 1 s delay.
        s,_=simulate(Case('static',20,55,1,5),4)
        self.assertAlmostEqual(s['t_end'],5-sqrt(2),places=7)
        self.assertAlmostEqual(s['closing_hit'],5*sqrt(2),places=7)
    def test_no_reverse_and_touch(self):
        for gap,expected in [(60,True),(65,False)]:
            s,h=simulate(Case('static',20,gap,1,5),4,trace=True)
            self.assertEqual(s['contact'],expected)
            self.assertAlmostEqual(s['min_gap'],gap-60,places=7)
            self.assertTrue(all(min(v,w)>=0 for t,x,y,v,w,g in h))
    def test_between_samples(self):
        # g(t)=1-5t+5t² has both endpoints positive on [0,1].
        self.assertAlmostEqual(first_contact(1,-5,10,1)[0],(5-sqrt(5))/10)
        self.assertAlmostEqual(first_contact(1,-2,2,2)[0],1)
        self.assertAlmostEqual(first_contact(2,-2,2,2)[1],1)
    def test_control(self):
        s,_=simulate(Case('steady'),2.5)
        self.assertIsNone(s['trigger'])
        self.assertEqual(s['min_gap'],24)
    def test_partial_lag(self):
        s,_=simulate(Case('static',20,50,.235,5),4,sample=.3)
        self.assertAlmostEqual(s['brake_on'],.235)
        self.assertAlmostEqual(s['min_gap'],50-20*.235-40)
    def test_c051(self):
        c=Case('hard',20,40,.2)
        a,_=simulate(c,2.5)
        self.assertAlmostEqual(a['trigger'],1.6)
        self.assertAlmostEqual(a['min_gap'],40+400/16-(20*1.8+400/14))
        b,_=simulate(c,1.5)
        self.assertAlmostEqual(b['closing_hit'],sqrt(400-14*(65-44)))
    def test_c247(self):
        c=Case('pulse',20,24,.2)
        self.assertAlmostEqual(simulate(c,None)[0]['min_gap'],8)
        self.assertIsNone(simulate(c,1.5)[0]['trigger'])
        self.assertAlmostEqual(simulate(c,2.5)[0]['brake_on'],2)
    def test_grid(self):
        spec=json.loads((ROOT/'grid.json').read_text())
        for kind,s,g,lag in itertools.product(*(spec[k] for k in ('kinds','speeds','gaps','lags'))):
            for threshold in [None]+spec['thresholds']:
                r,h=simulate(Case(kind,s,g,lag,spec['brake']),threshold,spec['sample'],spec['horizon'],True)
                self.assertTrue(all(b[0]>a[0] for a,b in zip(h,h[1:])))
                self.assertTrue(all(min(z[3],z[4],z[2]-z[1])>=-1e-6 for z in h))
                self.assertLessEqual(r['min_gap'],min(z[5] for z in h)+1e-6)
                if r['contact']: self.assertAlmostEqual(h[-1][2],h[-1][1],places=5)
                if r['brake_on'] is not None: self.assertAlmostEqual(r['trigger']+lag,r['brake_on'])
    def test_openx_structure_only(self):
        self.assertEqual(ET.parse(ROOT/'openx/straight.xodr').find('road').get('id'),'1')
        for p,t in [('late',3.2),('early',2.8)]:
            tree=ET.parse(ROOT/f'openx/C051_{p}.xosc')
            positions=[float(e.get('s')) for e in tree.findall('.//LanePosition')]
            self.assertEqual(positions[0]-positions[1]-4.5,40)
            self.assertEqual([float(q.get('value')) for q in tree.findall('.//Event//SimulationTimeCondition')],[1.,t])
    def test_variant_synthetic_xml_only(self):
        with tempfile.TemporaryDirectory() as d:
            src,out=Path(d)/'a.xml',Path(d)/'b.xml'
            src.write_text('<OpenSCENARIO><ParameterDeclarations><ParameterDeclaration name="HeadwayTime_Brake" value="0.7"/></ParameterDeclarations><TimeHeadwayCondition value="$HeadwayTime_Brake" rule="greaterThan"/></OpenSCENARIO>')
            variant(src,out)
            self.assertEqual(inspect(src)['parameters']['HeadwayTime_Brake'],'0.7')
            self.assertEqual(inspect(out)['parameters']['HeadwayTime_Brake'],'1.0')
            with self.assertRaises(ValueError): variant(out,src)
if __name__=='__main__': unittest.main()
