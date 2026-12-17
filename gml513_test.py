"""Offline synthetic cases for the CNP research comparator."""
from datetime import date
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

import gml513 as study


class StudyTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.xml, self.js = Path(tmp.name)/'a.zip', Path(tmp.name)/'b.zip'
        self.day = date(2026, 12, 17)
        self.props = dict(PERMIT_NO='GW-TEST-26', ISSUE_ON='2026-12-04',
                          VALIDITY='2026-12-05 - 2026-12-24', PERMIT_TYPE_CHIN='一般建築工程',
                          SITE_ADDRESS_ENG='Example', SITE_ADDRESS_CHIN='', DISTRICT_CHIN='',
                          LAT='22.3000003', LONG='114.11', EXCLUDED='private-field')
        fields = ''.join(f'<gt:{k}>{v}</gt:{k}>' for k, v in self.props.items())
        self.gml = f"""<gml:FeatureCollection xmlns:gml="http://www.opengis.net/gml"
                          xmlns:gt="https://geodata.gov.hk/gt/">
          <gml:boundedBy><gml:Envelope srsName="{study.SRS}">
            <gml:lowerCorner>22.2 114.12</gml:lowerCorner><gml:upperCorner>22.5 114.2</gml:upperCorner>
          </gml:Envelope></gml:boundedBy>
          <gml:featureMember><gt:geotagging>
            <gml:pointProperty><gml:Point srsName="{study.SRS}" srsDimension="2">
              <gml:pos>22.3000003 114.11</gml:pos>
            </gml:Point></gml:pointProperty>{fields}
          </gt:geotagging></gml:featureMember>
        </gml:FeatureCollection>"""
        self.feature = dict(properties=self.props, geometry=dict(type='Point', coordinates=[114.11, 22.3]))
        self.doc = dict(type='FeatureCollection', name='geotagging', features=[self.feature])
        self.atlas = dict(ok='2026-12-17', received=1, bad={}, status='fallback',
                          rows=[dict(id='GW-TEST-26', issue='2026-12-04', start='2026-12-05',
                                     end='2026-12-24', kind='一般建築工程', title='Example',
                                     x=114.11, y=22.3000003, first='2026-12-11', new=True)])

    def run_comparison(self):
        with ZipFile(self.xml, 'w') as z:
            z.writestr('noise.gml', self.gml)
        with ZipFile(self.js, 'w') as z:
            z.writestr('geotagging.geojson', json.dumps(self.doc))
        return study.audit(self.xml, self.js, self.atlas, self.day)

    def test_rounding_extent_privacy_and_history(self):
        before = json.dumps(self.atlas)
        result = self.run_comparison()
        self.assertEqual(before, json.dumps(self.atlas))
        self.assertTrue(result['same_within_1m'])
        self.assertEqual(result['outside_gml_envelope'], 1)
        self.assertEqual(result['raw_comparison']['moved'], 1)
        self.assertLess(result['raw_comparison']['max_m'], .04)
        self.assertEqual(result['atlas_recent'], 1)
        self.assertNotIn('private-field', str(study.parse_gml(self.gml)))
        self.assertNotIn('private-field', str(study.parse_json(json.dumps(self.doc))))
        self.assertNotIn('GW-TEST-26', str(result))
        self.atlas['rows'][0]['first'] = '2026-12-10'
        self.assertEqual(self.run_comparison()['atlas_recent'], 0)

    def test_reject_unverified_xml(self):
        for bad in (self.gml.replace('22.3000003 114.11', '114.11 22.3000003'),
                    self.gml.replace('4326', '2326'), self.gml.replace('ISSUE_ON', 'UNKNOWN'),
                    '<!DOCTYPE example>'+self.gml, self.gml.replace('featureMember', 'unexpected')):
            with self.assertRaises(ValueError):
                study.parse_gml(bad)

    def test_reject_partial_and_duplicate(self):
        for rows in ([], [self.feature, self.feature]):
            with self.assertRaises(ValueError):
                study.index(rows)
        self.doc['exceededTransferLimit'] = True
        with self.assertRaises(ValueError):
            self.run_comparison()

    def test_detect_drift_and_missing_ids(self):
        self.props['VALIDITY'] = '2026-12-05 - 2026-12-25'
        self.feature['geometry']['coordinates'][1] += .0001
        result = self.run_comparison()
        self.assertFalse(result['same_within_1m'])
        self.assertEqual(result['raw_comparison']['changed']['VALIDITY'], 1)
        self.assertEqual(result['raw_comparison']['over_1m'], 1)
        self.props['PERMIT_NO'] = 'GW-OTHER-26'
        result = self.run_comparison()
        self.assertEqual(result['raw_comparison']['left_only'], 1)
        self.assertEqual(result['raw_comparison']['right_only'], 1)

    def test_both_downloads_short_or_wrong_day(self):
        self.atlas['received'] = 2
        self.assertFalse(self.run_comparison()['same_within_1m'])
        self.atlas['ok'] = '2026-12-16'
        with self.assertRaises(ValueError):
            self.run_comparison()


if __name__ == '__main__':
    unittest.main()
