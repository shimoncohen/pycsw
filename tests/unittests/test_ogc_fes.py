# =================================================================
#
# Authors: Tom Kralidis <tomkralidis@gmail.com>
#
# Copyright (c) 2026 Tom Kralidis
#
# Permission is hereby granted, free of charge, to any person
# obtaining a copy of this software and associated documentation
# files (the "Software"), to deal in the Software without
# restriction, including without limitation the rights to use,
# copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the
# Software is furnished to do so, subject to the following
# conditions:
#
# The above copyright notice and this permission notice shall be
# included in all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
# EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES
# OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
# NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT
# HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY,
# WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
# FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR
# OTHER DEALINGS IN THE SOFTWARE.
#
# =================================================================
"""Unit tests for pycsw.ogc.fes spatial operators"""

from lxml import etree
import pytest

from pycsw.core import util
from pycsw.ogc.fes import fes1, fes2

pytestmark = pytest.mark.unit

NSMAP = {
    'fes20': 'http://www.opengis.net/fes/2.0',
    'gml': 'http://www.opengis.net/gml',
    'gml32': 'http://www.opengis.net/gml/3.2',
    'ogc': 'http://www.opengis.net/ogc',
}

FES2_DWITHIN = """
<fes20:DWithin xmlns:fes20="http://www.opengis.net/fes/2.0"
               xmlns:gml32="http://www.opengis.net/gml/3.2">
  <fes20:ValueReference>ows:BoundingBox</fes20:ValueReference>
  <gml32:Point srsName="urn:ogc:def:crs:EPSG::4326">
    <gml32:pos>37.974720 23.7342660</gml32:pos>
  </gml32:Point>
  <fes20:Distance{units}>50</fes20:Distance>
</fes20:DWithin>
"""

FES2_BEYOND = FES2_DWITHIN.replace('DWithin', 'Beyond')

FES1_DWITHIN = """
<ogc:DWithin xmlns:ogc="http://www.opengis.net/ogc"
             xmlns:gml="http://www.opengis.net/gml">
  <ogc:PropertyName>ows:BoundingBox</ogc:PropertyName>
  <gml:Point srsName="urn:ogc:def:crs:EPSG::4326">
    <gml:pos>37.974720 23.7342660</gml:pos>
  </gml:Point>
  <ogc:Distance{units}>50</ogc:Distance>
</ogc:DWithin>
"""

FES1_BEYOND = FES1_DWITHIN.replace('DWithin', 'Beyond')


def _fes2_query(xml, dbtype):
    element = etree.fromstring(xml)
    return fes2._get_spatial_operator(
        'geometry', element, dbtype, NSMAP)


def _fes1_query(xml, dbtype):
    element = etree.fromstring(xml)
    return fes1._get_spatial_operator(
        'geometry', element, dbtype, NSMAP)


@pytest.mark.parametrize('uom, expected', [
    (None, False),
    ('', False),
    ('degrees', False),
    ('kmi', False),
    ('m', True),
    ('M', True),
    ('metre', True),
    ('metres', True),
    ('meter', True),
    ('meters', True),
    (' meters ', True),
    ('urn:ogc:def:uom:epsg::9001', True),
    ('urn:ogc:def:uom:ogc:1.0:metre', True),
    ('http://www.opengis.net/def/uom/ogc/1.0/metre', True),
])
def test_is_metre_units(uom, expected):
    assert util.is_metre_units(uom) is expected


@pytest.mark.parametrize('template, units_attr', [
    (FES2_DWITHIN, ' uom="meters"'),
    (FES2_DWITHIN, ' units="meters"'),
    (FES2_DWITHIN, ' uom="m"'),
    (FES2_BEYOND, ' uom="meters"'),
])
@pytest.mark.parametrize('dbtype', [
    'postgresql+postgis+native', 'postgresql+postgis+wkt'])
def test_fes2_distance_metres_uses_geography(template, units_attr, dbtype):
    query = _fes2_query(template.format(units=units_attr), dbtype)
    assert query.count('::geography') == 2
    assert '50.000000' in query


@pytest.mark.parametrize('template, units_attr', [
    (FES2_DWITHIN, ''),
    (FES2_DWITHIN, ' uom="degrees"'),
    (FES2_BEYOND, ''),
])
@pytest.mark.parametrize('dbtype', [
    'postgresql+postgis+native', 'postgresql+postgis+wkt'])
def test_fes2_distance_default_stays_geometry(template, units_attr, dbtype):
    query = _fes2_query(template.format(units=units_attr), dbtype)
    assert '::geography' not in query
    assert '50.000000' in query


@pytest.mark.parametrize('template, units_attr', [
    (FES1_DWITHIN, ' units="meters"'),
    (FES1_DWITHIN, ' uom="meters"'),
    (FES1_BEYOND, ' units="meters"'),
])
@pytest.mark.parametrize('dbtype', [
    'postgresql+postgis+native', 'postgresql+postgis+wkt'])
def test_fes1_distance_metres_uses_geography(template, units_attr, dbtype):
    query = _fes1_query(template.format(units=units_attr), dbtype)
    assert query.count('::geography') == 2
    assert '50.000000' in query


@pytest.mark.parametrize('template, units_attr', [
    (FES1_DWITHIN, ''),
    (FES1_DWITHIN, ' units="degrees"'),
    (FES1_BEYOND, ''),
])
@pytest.mark.parametrize('dbtype', [
    'postgresql+postgis+native', 'postgresql+postgis+wkt'])
def test_fes1_distance_default_stays_geometry(template, units_attr, dbtype):
    query = _fes1_query(template.format(units=units_attr), dbtype)
    assert '::geography' not in query
    assert '50.000000' in query


@pytest.mark.parametrize('dbtype', [
    'postgresql+postgis+native', 'postgresql+postgis+wkt'])
def test_fes2_non_distance_predicate_unchanged(dbtype):
    xml = FES2_DWITHIN.replace('DWithin', 'Intersects')
    xml = xml.format(units=' uom="meters"')
    query = _fes2_query(xml, dbtype)
    assert '::geography' not in query
    assert 'st_intersects' in query
