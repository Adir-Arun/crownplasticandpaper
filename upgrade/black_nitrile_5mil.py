"""5.0 mil black nitrile gloves (added 2026-12-08), sold on /product/black-nitrile-gloves/ next to the 3.5g glove.

WordPress has no 5 mil variations, so this adds them to the snapshot page: the size / weight / pack / pallet
menus (raw <select>, both swatch plugins), the variation data the swatches read, and the page copy. The spec
sheets (one per size, from the 2026-12-08 spec sheet PDF) are listed in apply.SPEC_ADDITIONS.

Pallet figures (Ti x Hi, cases per pallet) for 5 mil are not confirmed yet, so those menus show "Ask us".
"""
import html
import json
import re

URL = '/product/black-nitrile-gloves/'
THICK = '5.0 mil'
ASK = 'Ask us'
PACK_100 = '10/100 (100 gloves per box, 10 boxes per case)'
PACK_90 = '10/90 (90 gloves per box, 10 boxes per case)'
PHOTO = '/wp-content/uploads/2026/10/5-Mil-Black-Nitrile-Gloves'   # upgrade/assets/new-products
# (size label, short code, pack configuration, gloves per box)
SIZES = [('Small', 'S', PACK_100, 100), ('Medium', 'M', PACK_100, 100), ('Large', 'L', PACK_100, 100),
         ('Extra Large', 'XL', PACK_100, 100), ('XX-Large', 'XXL', PACK_90, 90)]
NEW_VALUES = {'size': ['XX-Large'], 'weight': [THICK], 'pack-configuration': [PACK_90],
              'ti-x-hi': [ASK], 'cases-pallets': [ASK]}

# page copy: (old, new); every old string must be on the page
COPY = [
    ('3.5 mil thickness. 10 boxes x 100 = 1000 per case. Available in S, M, L, XL for premium food handling and catering.',
     'Two thicknesses: everyday 3.5g and heavy-duty 5 mil. 10 boxes x 100 = 1000 per case (5 mil XXL: 10 x 90). '
     'Sizes S, M, L, XL, plus XXL in 5 mil, for food handling, BBQ, catering, auto and janitorial work.'),
    ('black nitrile protective gloves at 3.5 mil thickness offering',
     'black nitrile protective gloves in an everyday 3.5g weight or a heavy-duty 5 mil thickness, offering'),
    ('Available in Small, Medium, Large, and Extra-Large for proper sizing across diverse food service workforces.',
     'Available in Small, Medium, Large, and Extra-Large for proper sizing across diverse food service workforces. '
     'The heavy-duty 5 mil glove also comes in XX-Large, 10 boxes of 90 (900 gloves) per case.'),
    ('Black nitrile gloves (3.5 mil) deliver', 'Black nitrile gloves (3.5g and 5 mil) deliver'),
    ('<div class="key-feature-text">3.5 mil Black Nitrile Construction</div>',
     '<div class="key-feature-text">3.5g &amp; Heavy-Duty 5 mil Nitrile</div>'),
    ('<div class="key-feature-text">Sizes S, M, L, XL</div>', '<div class="key-feature-text">Sizes S–XL, 5 mil up to XXL</div>'),
    ('<td class="spec-details">3.5 mil, 5 mil</td>', '<td class="spec-details">3.5g, 5.0 mil</td>'),
    ('<p>Yes identical 3.5 mil puncture resistance and latex-free nitrile protection in a black finish.</p>',
     '<p>Yes, the same latex-free nitrile protection in a black finish. For tougher jobs choose the 5 mil glove, '
     'which is thicker and more puncture resistant.</p>'),
    ('Powder-free black nitrile gloves at 3.5 mil in sizes S, M, L, and XL sold 1000 per case.',
     'Powder-free black nitrile gloves in 3.5g (S, M, L, XL) and heavy-duty 5 mil (S, M, L, XL, XXL), sold 1000 per '
     'case (5 mil XXL: 900 per case).'),
    ('<label for="weight">Weight</label>', '<label for="weight">Weight / Thickness</label>'),
]
FAQS = [
    ('Do you carry 5 mil black nitrile gloves?',
     'Yes. Heavy-duty 5 mil black nitrile gloves in Small, Medium, Large, Extra Large and XX-Large: powder-free, '
     'latex-free, ambidextrous and non-sterile, for general purpose and food service use. Pick 5.0 mil above to '
     'download the spec sheet for your size.'),
    ('3.5g or 5 mil: which should I buy?',
     'The 3.5g glove suits prep lines and quick tasks with frequent glove changes. The 5 mil glove is thicker for raw '
     'meat, BBQ, cleaning chemicals, auto work and long tasks where a thinner glove tears.'),
]


def _rep(s, old, new):
    if old not in s:
        raise RuntimeError('black nitrile 5 mil: copy not found %r' % old[:80])
    return s.replace(old, new)


def _slug(v):
    return re.sub(r'[^a-z0-9]+', '-', v.lower()).strip('-')


def _menus(s):
    """Add the new values to every menu: the hidden <select>, the WVS <ul> and the CartFlows swatches."""
    for attr, vals in NEW_VALUES.items():
        name = 'attribute_' + attr
        # raw select
        m = re.search(r'(<select[^>]*\bname="%s"[^>]*>)(.*?)(</select>)' % re.escape(name), s, re.S)
        if not m:
            raise RuntimeError('black nitrile 5 mil: no menu for %s' % attr)
        opts = ''.join('<option value="%s" >%s</option>' % (html.escape(v), html.escape(v)) for v in vals)
        s = s[:m.end(2)] + opts + s[m.end(2):]
        # WVS button list(s)
        def ul(mm):
            vals_now = json.loads(html.unescape(mm.group(2))) + vals
            lis = ''.join(
                '<li aria-checked="false" tabindex="0" data-attribute_name="%s" class="variable-item button-variable-item '
                'button-variable-item-%s " title="%s" data-title="%s" data-value="%s" role="radio" tabindex="0">'
                '<div class="variable-item-contents"><span class="variable-item-span variable-item-span-button">%s</span>'
                '</div></li>' % (name, _slug(v), html.escape(v), html.escape(v), html.escape(v), html.escape(v)) for v in vals)
            return (mm.group(1) + html.escape(json.dumps(vals_now).replace('/', '\\/'), quote=True) + mm.group(3)
                    + mm.group(4) + lis + '</ul>')
        s, n = re.subn(r'(<ul [^>]*data-attribute_name="%s" data-attribute_values=")([^"]*)("[^>]*>)(.*?)</ul>'
                       % re.escape(name), ul, s, flags=re.S)
        if not n:
            raise RuntimeError('black nitrile 5 mil: no swatches for %s' % attr)
        # CartFlows swatches
        def cf(mm):
            divs = ''.join(
                "<div class='cfvsw-swatches-option cfvsw-label-option' data-slug='%s' data-title='%s' "
                "style=min-width:24px;min-height:24px;border-radius:3px;><div class=\"cfvsw-swatch-inner\">%s</div></div>"
                % (html.escape(v), html.escape(v), html.escape(v)) for v in vals)
            return mm.group(1) + divs + mm.group(2)
        s, n = re.subn(r"(<div class='cfvsw-swatches-container cfvsw-product-container' swatches-attr='%s'>"
                       r"(?:<div class='cfvsw-swatches-option[^>]*><div class=\"cfvsw-swatch-inner\">[^<]*</div></div>)+)(</div>)"
                       % re.escape(name), cf, s, count=1)
        if not n:
            raise RuntimeError('black nitrile 5 mil: no CartFlows swatches for %s' % attr)
    return s


def _image(alt):
    full, thumb = PHOTO + '.png', PHOTO + '-300x300.png'
    return {'title': alt, 'caption': '', 'url': full, 'alt': alt, 'src': full,
            'srcset': '%s 900w, %s 300w, %s-150x150.png 150w, %s-100x100.png 100w' % (full, thumb, PHOTO, PHOTO),
            'sizes': '(max-width: 900px) 100vw, 900px', 'full_src': full, 'full_src_w': 900, 'full_src_h': 900,
            'gallery_thumbnail_src': thumb, 'gallery_thumbnail_src_w': 300, 'gallery_thumbnail_src_h': 300,
            'thumb_src': thumb, 'thumb_src_w': 300, 'thumb_src_h': 300, 'src_w': 900, 'src_h': 900}


MAIN_PHOTO = '/wp-content/uploads/2026/02/img_ar_Black_Nitrile_Gloves_main'   # the pair of black gloves that leads the page


def _gallery_item(stem, w, h, image_id, title):
    """One slide in the variation gallery plugin's format (without it, picking a 5 mil option empties the gallery)."""
    full, thumb = stem + '.png', stem + '-300x300.png'
    return {'image_id': image_id, 'title': title, 'caption': '', 'url': full, 'alt': title,
            'full_src': full, 'full_src_w': str(w), 'full_src_h': str(h), 'full_class': 'attachment-full size-full',
            'gallery_thumbnail_src': thumb, 'gallery_thumbnail_src_w': '300', 'gallery_thumbnail_src_h': '300',
            'gallery_thumbnail_class': 'attachment-300x300 size-300x300',
            'archive_src': thumb, 'archive_src_w': '300', 'archive_src_h': '300',
            'archive_class': 'attachment-woocommerce_thumbnail size-woocommerce_thumbnail',
            'src': full, 'class': 'wp-post-image wvg-post-image attachment-woocommerce_single size-woocommerce_single ',
            'src_w': str(w), 'src_h': str(h), 'srcset': '%s %dw, %s 300w' % (full, w, thumb),
            'sizes': '(max-width: %dpx) 100vw, %dpx' % (w, w), 'extra_params': ''}


def _variations(s):
    def fix_json(m):
        vs = json.loads(html.unescape(m.group(1)))
        if any(v['attributes'].get('attribute_weight') == THICK for v in vs):
            return m.group(0)
        base = vs[0]
        for i, (size, code, pack, per_box) in enumerate(SIZES):
            v = json.loads(json.dumps(base))
            alt = '5.0 Mil Black Nitrile Gloves %s' % size
            v['attributes'] = {'attribute_color': 'Black', 'attribute_size': size, 'attribute_weight': THICK,
                               'attribute_pack-configuration': pack, 'attribute_ti-x-hi': ASK, 'attribute_cases-pallets': ASK}
            v.update({'sku': '', 'variation_id': 990801 + i, 'image_id': 990800, 'image': _image(alt),
                      'dimensions': {'length': '', 'width': '', 'height': ''}, 'dimensions_html': 'N/A',
                      'weight': '', 'weight_html': 'N/A',
                      'variation_gallery_images': [_gallery_item(PHOTO, 900, 900, 990800, alt),
                                                   _gallery_item(MAIN_PHOTO, 572, 440, 990799, 'Black Nitrile Gloves')],
                      'variation_description': '<p>5.0 Mil Black Nitrile Gloves-10/%d/case-%s</p>\n' % (per_box, code)})
            v['specifications'] = [
                {'feature': 'Material', 'details': 'Nitrile'}, {'feature': 'Color', 'details': 'Black'},
                {'feature': 'Thickness', 'details': THICK}, {'feature': 'Sizes', 'details': size},
                {'feature': 'Types', 'details': 'Nitrile Gloves'},
                {'feature': 'Usage', 'details': 'General purpose / food service (non-medical, single use, non-sterile)'},
                {'feature': 'Food Safe', 'details': 'Yes'}, {'feature': 'Powder Free', 'details': 'Yes'},
                {'feature': 'Latex Free', 'details': 'Yes'},
                {'feature': 'Packaging', 'details': '10 boxes of %d gloves per case' % per_box},
                {'feature': 'Storage', 'details': 'Store in a cool, dry place away from direct sunlight'}]
            vs.append(v)
        return 'data-product_variations="%s"' % html.escape(json.dumps(vs).replace('/', '\\/'), quote=True)
    s, n = re.subn(r'data-product_variations="([^"]*)"', fix_json, s)
    if n != 1:
        raise RuntimeError('black nitrile 5 mil: variation data not found')
    return s


def _faqs(s):
    m = re.search(r'(<div class="faq-list">\s*)(<div class="faq-item">.*?</div>\s*</div>\s*)', s, re.S)
    if not m:
        raise RuntimeError('black nitrile 5 mil: FAQ list not found')
    tpl = m.group(2)
    items = ''
    for q, a in FAQS:
        t = re.sub(r'(<button class="faq-question">\s*<span>).*?(</span>)', lambda x: x.group(1) + html.escape(q) + x.group(2), tpl, count=1, flags=re.S)
        t = re.sub(r'(<div class="faq-answer">\s*<p>).*?(</p>)', lambda x: x.group(1) + html.escape(a) + x.group(2), t, count=1, flags=re.S)
        items += t
    s = s[:m.end(1)] + items + s[m.end(1):]
    # the same questions in the page's FAQ structured data, so search engines see them too
    ld = ''.join('{"@type": "Question", "name": %s, "acceptedAnswer": {"@type": "Answer", "text": %s}},\n'
                 % (json.dumps(q, ensure_ascii=False), json.dumps(a, ensure_ascii=False)) for q, a in FAQS)
    s, n = re.subn(r'("@type":\s*"FAQPage",\s*"mainEntity":\s*\[\s*)', lambda x: x.group(1) + ld, s, count=1)
    if not n:
        raise RuntimeError('black nitrile 5 mil: FAQ structured data not found')
    s = re.sub(r'("keywords":\s*\[\s*)(?="wholesale black nitrile gloves")',
               lambda x: x.group(1) + '"5 mil black nitrile gloves", "heavy duty 5 mil nitrile gloves", ', s, count=1)
    return s


# The theme's swatch script picks the FIRST variation that has the clicked value and fills every menu from it.
# With two choices (size and thickness) that loses the other one (Medium, then 5.0 mil, would jump to Small),
# so here it picks the variation that keeps the most of what is already chosen.
AUTO_OLD = 'var bestMatch = matching[0];'
AUTO_NEW = ('var cpCur = {}; allAttributes.forEach(function(a) { cpCur[a] = String($(\'select[name="\' + a + \'"]\').val() || \'\'); });'
            ' var cpScore = function(v) { var n = 0; allAttributes.forEach(function(a) {'
            ' if (a !== triggerAttr && cpCur[a] && String(v.attributes[a]) === cpCur[a]) n++; }); return n; };'
            ' var bestMatch = matching.reduce(function(b, v) { return cpScore(v) > cpScore(b) ? v : b; }, matching[0]);')


def page(s):
    if THICK in s and 'Do you carry 5 mil' in s:
        return s
    s = _variations(s)
    s = _menus(s)
    s = _rep(s, AUTO_OLD, AUTO_NEW)
    for old, new in COPY:
        s = _rep(s, old, new)
    return _faqs(s)
