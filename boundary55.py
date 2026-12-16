"""Offline C/D/E laboratory. Synthetic plans only, never imported by the site.

No network, dataset reader, production permissions or export path. The caller
supplies already normalised decision evidence, independent reference polygons
and synthetic review attestations. Spatial inputs are planar metres (2326).
"""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from hashlib import sha256
from math import isfinite
import re

from shapely import STRtree, to_wkb
from shapely.geometry import Polygon, MultiPolygon, Point, box

import sources54


@dataclass(frozen=True)
class Case:
    number: str
    section: str
    decided: str
    result: str
    district: str
    revision: str  # identity of the full application content, not upload time


@dataclass(frozen=True)
class Feature:
    case: Case
    geometry: object
    wkid: int = 2326
    review_or_appeal: bool = False


@dataclass(frozen=True)
class Review:
    reference: Feature
    subject_hash: str  # exact geometry independently checked for this case


def digest(geometry):
    # Ignore starting vertex, ring orientation and part ordering, never round.
    return sha256(to_wkb(geometry.normalize(), byte_order=1)).hexdigest()


def parts(g):
    return (g,) if isinstance(g, Polygon) else tuple(g.geoms)


def valid(feature):
    """Reject wrong units, axes, dimensions, invalid rings and empty areas.
    The broad test envelope is a unit sanity check, not a district lookup.
    """
    g = feature.geometry
    if feature.wkid != 2326 or not isinstance(g, (Polygon, MultiPolygon)) or g.is_empty:
        return False
    for part in parts(g):
        for ring in (part.exterior, *part.interiors):
            for xy in ring.coords:
                if len(xy) != 2 or not all(700000 <= u <= 900000 for u in xy):
                    return False
    return g.is_valid and g.area > 0


def iou(a, b):
    """Intersection over union on valid, non-empty polygons."""
    overlap = a.intersection(b).area
    return overlap / (a.area + b.area - overlap)


def concordant(a, b):
    # A good aggregate score can conceal a missing outlying part or a hole.
    def aligned(left, right):
        return len(left) == len(right) and all(
            sum(iou(x, y) >= .90 for y in right) == 1 for x in left)
    pa, pb = parts(a), parts(b)
    ha = [Polygon(r) for p in pa for r in p.interiors]
    hb = [Polygon(r) for p in pb for r in p.interiors]
    return iou(a, b) >= .90 and aligned(pa, pb) and aligned(ha, hb)


def hold(case, layer, item, review):
    if case.result in ('withdraw', 'no', 'expired'):
        return 'closed'
    if case.result not in ('yes', 'cond', 'partial'):
        return 'decision_pending'
    try:
        if date.fromisoformat(case.decided).isoformat() != case.decided:
            return 'date'
    except (TypeError, ValueError):
        return 'date'
    family = {'16': 'APP', '17': 'APP', '12A': 'AMEND'}.get(case.section)
    if family != layer.split('_')[0] or (case.number.startswith('Y/') != (family == 'AMEND')):
        return 'section'
    if not case.district or not case.revision or item.case != case or item.review_or_appeal is not False:
        return 'identity'
    if not valid(item):
        return 'geometry'
    if not isinstance(review, Review) or not isinstance(review.reference, Feature):
        return 'no_review'
    ref = review.reference
    if ref.case != case or ref.review_or_appeal is not False or not valid(ref):
        return 'reference'
    if review.subject_hash != digest(item.geometry):
        return 'changed'
    if not concordant(item.geometry, ref.geometry):
        return 'overlap'
    return None


class Scene:
    """Index one entry per matched case. Only return identifiers or distances."""

    def __init__(self, items, held, scopes, asof, fallback):
        self._items = items
        self.held = held
        self.asof, self.fallback = asof, fallback
        self._scopes = scopes
        self._ids = sorted(items)
        self._tree = STRtree([items[k][1].geometry for k in self._ids])

    def _query(self, area):
        if 'outline' not in self._scopes:
            raise PermissionError('Synthetic display disabled')
        return sorted(self._ids[i] for i in self._tree.query(area, predicate='intersects'))

    def viewport(self, west, south, east, north):
        if not west < east or not south < north or not all(map(isfinite, (west, south, east, north))):
            raise ValueError('Invalid viewport')
        return self._query(box(west, south, east, north))

    def pick(self, x, y):
        if not isfinite(x) or not isfinite(y):
            raise ValueError('Invalid point')
        return self._query(Point(x, y))

    def nearby(self, x, y, radius):
        if 'measure' not in self._scopes:
            raise PermissionError('Synthetic measurement disabled')
        if not isfinite(radius) or radius < 0:
            raise ValueError('Invalid radius')
        ids = self.viewport(x-radius, y-radius, x+radius, y+radius) if radius else self.pick(x, y)
        point = Point(x, y)
        rows = [(self._items[k][1].geometry.distance(point), k) for k in ids]
        return sorted((d, k) for d, k in rows if d <= radius)

    def changes(self, old):
        result = {}
        for k in sorted(self._items.keys() | old._items.keys()):
            if k not in old._items:
                result[k] = 'added'
            elif k not in self._items:
                result[k] = 'withheld'
            else:
                before, a = old._items[k]
                after, b = self._items[k]
                differences = []
                if a.case != b.case:
                    differences.append('record')
                if digest(a.geometry) != digest(b.geometry):
                    differences.append('geometry')
                if before != after:
                    differences.append('layer')
                if differences:
                    result[k] = '+'.join(differences)
        return result


def stage(cases, scans, reviews, day, *, scopes=(), previous=None):
    """Build a replacement snapshot without mutating the old one.

    scans=None explicitly simulates a timeout. Reuse requires a fresh matching
    review and unchanged case AND revision. Partial scans never imply deletion.
    A revoked scope is enforced even during outages. No real TPB grants exist.
    """
    sources54.guard(sources54.public())
    policy = frozenset(scopes)
    if not policy <= {'outline', 'measure'}:
        raise PermissionError('Unsupported synthetic operation')
    index = {}
    for case in cases:
        if not re.fullmatch(r'[AY]/TEST/[0-9]+', case.number) or case.number in index:
            raise ValueError('Unique synthetic IDs only')
        index[case.number] = case
    outage = scans is None
    asof = previous.asof if outage and previous else None if outage else day

    def withheld(reason):
        return Scene({}, dict.fromkeys(index, reason), policy, None, False)

    if 'outline' not in policy:
        return withheld('disabled')
    if previous and previous.asof and day < previous.asof:
        return withheld('older_snapshot')
    pairs = defaultdict(list)
    if outage:
        if previous is None or previous.asof is None:
            return withheld('outage')
        for k, pair in previous._items.items():
            pairs[k].append(pair)
    else:
        if not isinstance(scans, dict) or set(scans) != set(sources54.LAYERS):
            return withheld('incomplete')
        for layer, rows in scans.items():
            if not isinstance(rows, (list, tuple)):
                return withheld('schema')
            for row in rows:
                if not isinstance(row, Feature) or not isinstance(row.case, Case):
                    return withheld('schema')
                pairs[row.case.number].append((layer, row))
    active, held = {}, {}
    for k, case in index.items():
        evidence = pairs[k]
        if len(evidence) != 1:
            held[k] = 'ambiguous' if evidence else 'absent'
            continue
        layer, row = evidence[0]
        reason = hold(case, layer, row, reviews.get(k))
        if reason:
            held[k] = reason
        else:
            active[k] = (layer, row)
    return Scene(active, held, policy, asof, outage and bool(active))
