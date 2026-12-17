"""Build a reproducible TrueType subset of Noto Sans CJK HK for PDF reports."""
import sys, unicodedata, hashlib
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen

def makefont(text, dest, ttc):
    source = TTFont(ttc, fontNumber=4)
    if source['name'].getDebugName(6) != 'NotoSansCJKhk-Regular':
        raise ValueError('Expected Noto Sans CJK HK Regular')
    smap=source.getBestCmap()
    chars=set(range(32,127)) | {ord(ch) for ch in text if unicodedata.category(ch) not in ('Cc','Cf')}
    missing=sorted(chars-set(smap))
    # Unsupported private-use characters appear as [U+XXXX] in the report.
    if missing:print('PDF unsupported code points:', ' '.join(f'U+{c:04X}' for c in missing[:20]), file=sys.stderr)
    # One glyph per code point to maintain unambiguous ToUnicode mappings even for aliases.
    cmap={c:f'uni{c:04X}' if c<=0xffff else f'u{c:X}' for c in sorted(chars&set(smap))}
    order=['.notdef',*cmap.values()]
    src=source.getGlyphSet()
    outlines={}; metrics={}
    for target, original in [('.notdef','.notdef')]+[(name,smap[cp]) for cp,name in cmap.items()]:
        pen=TTGlyphPen(None)
        converter=Cu2QuPen(pen,0.7,reverse_direction=True)
        src[original].draw(converter)
        outlines[target]=pen.glyph()
        metrics[target]=source['hmtx'][original]
    b=FontBuilder(source['head'].unitsPerEm,isTTF=True)
    b.setupGlyphOrder(order)
    b.setupCharacterMap(cmap)
    b.setupGlyf(outlines)
    b.setupHorizontalMetrics(metrics)
    h=source['hhea']
    b.setupHorizontalHeader(ascent=h.ascent,descent=h.descent,lineGap=h.lineGap)
    ident=hashlib.sha256(str(cmap).encode()).hexdigest()[:10]
    family='District Report HK'
    b.setupNameTable({0:source['name'].getDebugName(0),1:family,2:'Regular',
        3:'DistrictReportHK-Regular-'+ident,4:family+' Regular',5:'Version 1.000',
        6:'DistrictReportHK-Regular',10:'TrueType subset derived from Noto Sans CJK HK Regular.',
        13:source['name'].getDebugName(13),14:source['name'].getDebugName(14)})
    os=source['OS/2']
    b.setupOS2(**{n:getattr(os,n) for n in ['sTypoAscender','sTypoDescender','sTypoLineGap',
        'usWinAscent','usWinDescent','sxHeight','sCapHeight','usWeightClass','usWidthClass','fsType']},fsSelection=64)
    b.setupPost()
    b.setupMaxp()
    # Set timestamps explicitly to keep successive releases byte-identical.
    b.font.recalcTimestamp=False
    b.font['head'].created=b.font['head'].modified=source['head'].modified
    b.save(str(dest))
    source.close()
    print('Cmap',len(cmap),'Size',dest.stat().st_size)
    with TTFont(str(dest)) as out:
        if set(out.getBestCmap())!=set(cmap):raise ValueError('Incomplete PDF font subset')
    return missing
