"""Shop by material: which material each product is filed under on /products/.

From the "Material" row on each product page. Round foil pan lids are foil-laminated board, so they are in
both Paper and Aluminum. Gloves (nitrile, latex, vinyl) are not one of the four materials: they stay under
their own category. The deli paper page's "PVC Food Wrap" row is a data-entry error: it is paper.
"""
import html
import re

MATERIALS = [
    ('paper', 'Paper', '2-Kraft'),
    ('plastic', 'Plastic', '9oz-PET-cups'),
    ('aluminum', 'Aluminum', 'Half-Size-Deep-1'),
    ('molded-fiber', 'Molded Fiber', '6_x6_'),
]
BY_MATERIAL = {
    'paper': '''paper-bags paper-boat-trays round-foil-pan-lids interfold-napkins beverage-napkins tall-fold-napkins
        dinner-napkins lunch-napkins kraft-white-kitchen-roll-towels single-multi-and-c-fold-napkins c-fold-towel
        single-fold-napkins jumbo-roll-tissue individual-wrapped-bath-tissue register-roll-paper interfold-wax-paper
        checker-deli-paper-wrap patty-wax-paper menu-tissue-paper bakery-tissue''',
    'plastic': '''pet-cups pet-cup-lids portion-cups portion-cups-lids deli-containers disposable-cutlery-kits food-film
        black-containers round-black-containers black-hinged-containers trash-liners poly-bags stretch-film''',
    'aluminum': '''foil-rolls foil-sheets round-foil-pans deep-steam-table-pans round-foil-pan-lids
        foil-lids-for-steam-table-pans cushion-foil-wrap''',
    'molded-fiber': 'bagasse-hinged-containers round-plates school-trays',
}
OF = {}
for _m, _names in BY_MATERIAL.items():
    for _s in _names.split():
        OF.setdefault(_s, []).append(_m)
OTHER = {'blue-nitrile-gloves', 'black-nitrile-gloves', 'vinyl-gloves', 'synmax-vinyl-black-gloves', 'latex-gloves'}

CARD_RE = re.compile(r'<div class="product-card">(\s*<a href="[^"]*?/?product/([a-z0-9-]+)/")')
ANCHOR = '<div class="elementor-element elementor-element-530f9de '


def bar():
    btn = '<button type="button" class="cpp-mat-b" data-material="%s" aria-pressed="%s">%s<span>%s</span><small></small></button>'
    out = [btn % ('all', 'true', '', 'All')]
    for key, name, pic in MATERIALS:
        out.append(btn % (key, 'false', '<img src="/wp-content/uploads/2026/02/%s-300x300.png.webp" alt="" width="40" height="40" decoding="async">' % pic,
                          html.escape(name)))
    return ('<div class="cpp-mat" data-cpp-upgrade role="group" aria-labelledby="cpp-mat-t"><h2 id="cpp-mat-t">Shop by Material</h2>'
            '<div class="cpp-mat-row">%s</div><p class="cpp-mat-note" role="status"></p></div>' % ''.join(out))


def apply(s, url):
    """Product list pages: tag each product card with its material and put the material row above the list."""
    if not url.startswith('/products/') or ANCHOR not in s:
        return s

    def tag(m):
        slug = m.group(2)
        if slug not in OF and slug not in OTHER:
            print('materials: %s has no material (add it to upgrade/materials.py)' % slug)
        return '<div class="product-card" data-material="%s">%s' % (' '.join(OF.get(slug, [])), m.group(1))
    s = CARD_RE.sub(tag, s)
    return s.replace(ANCHOR, bar() + ANCHOR, 1)
