"""Search Console work plan, Dec 13 2026 (data Oct 29 - Dec 10). Runs at the end of apply.py, after every page
is written and before sitemap.xml: topic ownership with arunlimitedsupply.com (approved by Adir), exact rewrites,
owner-page work and the H1 formula for Crown-owned product pages.
Facts come from upgrade/assets/spec-map.json (our spec sheets) or the page's own copy. No invented specs or prices.

Fact conflicts with the AR site that ops must confirm before these numbers are touched (plan step 1):
poly bags per case (100 vs 1,000), C-fold colors (white vs kraft or white), bagasse sizes, foil roll lengths.
Pages below avoid stating the disputed figures in new copy."""
import html
import json
import os
import re

ORIGIN = 'https://crownplasticandpaper.com'
AR = 'https://www.arunlimitedsupply.com'
E = html.escape

CANONICAL_TO_AR = [
    ('/locations/', '/locations/'),
    ('/locations/alabama/birmingham/', '/locations/alabama/birmingham/'),
    ('/locations/arizona/phoenix/', '/locations/arizona/phoenix/'),
    ('/locations/arkansas/little-rock/', '/locations/arkansas/little-rock/'),
    ('/locations/florida/', '/locations/florida/'),
    ('/locations/florida/jacksonville/', '/locations/florida/jacksonville/'),
    ('/locations/florida/miami/', '/locations/florida/miami/'),
    ('/locations/georgia/atlanta/', '/locations/georgia/atlanta/'),
    ('/locations/illinois/chicago/', '/locations/illinois/chicago/'),
    ('/locations/louisiana/', '/locations/louisiana/'),
    ('/locations/louisiana/baton-rouge/', '/locations/louisiana/baton-rouge/'),
    ('/locations/louisiana/new-orleans/', '/locations/louisiana/new-orleans/'),
    ('/locations/mississippi/jackson/', '/locations/mississippi/jackson/'),
    ('/locations/missouri/', '/locations/missouri/'),
    ('/locations/new-mexico/albuquerque/', '/locations/new-mexico/albuquerque/'),
    ('/locations/north-carolina/', '/locations/north-carolina/'),
    ('/locations/north-carolina/charlotte/', '/locations/north-carolina/charlotte/'),
    ('/locations/oklahoma/', '/locations/oklahoma/'),
    ('/locations/oklahoma/oklahoma-city/', '/locations/oklahoma/oklahoma-city/'),
    ('/locations/tennessee/', '/locations/tennessee/'),
    ('/locations/tennessee/memphis/', '/locations/tennessee/memphis/'),
    ('/locations/tennessee/nashville/', '/locations/tennessee/nashville/'),
    ('/locations/texas/', '/locations/texas/'),
    ('/locations/texas/arlington/', '/locations/texas/arlington/'),
    ('/locations/texas/austin/', '/locations/texas/austin/'),
    ('/locations/texas/baytown/', '/locations/texas/baytown/'),
    ('/locations/texas/beaumont/', '/locations/texas/beaumont/'),
    ('/locations/texas/college-station/', '/locations/texas/college-station/'),
    ('/locations/texas/conroe/', '/locations/texas/conroe/'),
    ('/locations/texas/corpus-christi/', '/locations/texas/corpus-christi/'),
    ('/locations/texas/el-paso/', '/locations/texas/el-paso/'),
    ('/locations/texas/fort-worth/', '/locations/texas/fort-worth/'),
    ('/locations/texas/galveston/', '/locations/texas/galveston/'),
    ('/locations/texas/katy/', '/locations/texas/katy/'),
    ('/locations/texas/league-city/', '/locations/texas/league-city/'),
    ('/locations/texas/lubbock/', '/locations/texas/lubbock/'),
    ('/locations/texas/mcallen/', '/locations/texas/mcallen/'),
    ('/locations/texas/pasadena/', '/locations/texas/pasadena/'),
    ('/locations/texas/pearland/', '/locations/texas/pearland/'),
    ('/locations/texas/plano/', '/locations/texas/plano/'),
    ('/locations/texas/san-antonio/', '/locations/texas/san-antonio/'),
    ('/locations/texas/sugar-land/', '/locations/texas/sugar-land/'),
    ('/locations/texas/the-woodlands/', '/locations/texas/the-woodlands/'),
    ('/locations/texas/waco/', '/locations/texas/waco/'),
    ('/industries/convenience-stores-grocery/', '/industries/convenience-stores-grocery/'),
    ('/industries/distributors/', '/industries/distributors/'),
    ('/industries/food-trucks/', '/industries/food-trucks/'),
    ('/industries/restaurants/', '/industries/restaurants/'),
    ('/industries/schools-facilities/', '/industries/schools-facilities/'),
    ('/product/cushion-foil-wrap/', '/product/cushion-foil-wrap/'),
    ('/product/deep-steam-table-pans/', '/product/deep-steam-table-pans/'),
    ('/product/deli-containers/', '/product/deli-containers/'),
    ('/product/disposable-cutlery-kits/', '/product/disposable-cutlery-kits/'),
    ('/product/foil-lids-for-steam-table-pans/', '/product/foil-lids-for-steam-table-pans/'),
    ('/product/foil-sheets/', '/product/foil-sheets/'),
    ('/product/individual-wrapped-bath-tissue/', '/product/individual-wrapped-bath-tissue/'),
    ('/product/jumbo-roll-tissue/', '/product/jumbo-roll-tissue/'),
    ('/product/kraft-white-kitchen-roll-towels/', '/product/kraft-white-kitchen-roll-towels/'),
    ('/product/menu-tissue-paper/', '/product/menu-tissue-paper/'),
    ('/product/round-foil-pan-lids/', '/product/round-foil-pan-lids/'),
    ('/product/synmax-vinyl-black-gloves/', '/product/synmax-vinyl-black-gloves/'),
    ('/guides/foil-pan-sizes/', '/guides/aluminum-foil-pan-sizes/'),
]

# generated pages whose source changed for this plan (guides.py, guides_buyer.py, industries.py)
REGENERATED = ['/guides/deli-container-sizes/', '/guides/takeout-container-sizes/', '/guides/disposable-gloves-guide/',
               '/guides/microwave-safe-takeout-containers/', '/industries/catering/']

# url -> (title, meta description or None, H1 or None). Titles stay within about 60 characters, metas 155.
PAGES = {
    # owner pages and exact rewrites (section 2 of the plan)
    '/': ('Crown Plastic & Paper | Wholesale Food Service Disposables',
          'Houston wholesale distributor of cups, deli containers, foil pans, gloves, napkins and bags by the case or pallet. Ships in 1-2 business days, Net 30.',
          'Food service packaging, stocked deep and shipped fast'),
    '/products/': ('Wholesale Food Service & Paper Products | Crown Plastic & Paper',
                   'Wholesale cups, deli containers, foil pans, napkins, paper towels, gloves, liners and bags from Houston, by the case or pallet. Net 30 terms.',
                   'Wholesale food service and paper products'),
    '/faqs/': (None, 'Answers about wholesale ordering at Crown Plastic & Paper: case and pallet orders, Net 30 terms, shipping from Houston, samples and spec sheets.',
               'Wholesale ordering FAQs'),
    '/product/c-fold-towel/': ('C-Fold Paper Towels: 10" x 12", 2,400 per Case | Crown',
                               'C-fold paper towels, 10" x 12" sheets, 2,400 per case (12 x 200) for standard C-fold dispensers. Wholesale pricing, Net 30.',
                               'C-fold paper towels, 10" x 12", 2,400 per case'),
    '/product/paper-bags/': ('Paper Bag Supplier: Kraft Paper Bags Wholesale | Crown',
                             'Kraft paper bags wholesale from a Houston paper bag supplier: sizes, case packs and pallet counts for takeout, bakery and retail. Net 30 terms.',
                             'Paper bags wholesale from a Houston paper bag supplier'),
    '/product/bagasse-hinged-containers/': ('Compostable Bagasse Takeout Boxes | Crown Plastic & Paper',
                                            'Compostable sugarcane-fiber hinged takeout boxes for restaurants and food delivery: sizes, compartments and case packs. Net 30, ships from Houston.',
                                            'Compostable bagasse hinged takeout boxes'),
    '/product/latex-gloves/': ('Disposable Latex Gloves for Food Handling | Crown',
                               'Disposable latex gloves for food handling and janitorial use: sizes, case counts and when nitrile is the better choice. Net 30, ships from Houston.',
                               'Disposable latex gloves for food handling'),
    '/product/black-containers/': ('Black Meal Prep Containers Wholesale, 16-58 oz with Lids',
                                   'Black meal prep containers with clear lids: 16-58 oz rectangular and 16-48 oz round, microwave safe, 150 sets per case. Wholesale and Net 30.',
                                   'Black meal prep containers with lids, 16-58 oz'),
    '/product/school-trays/': ('Disposable School Lunch Trays: Compostable 5-Compartment',
                               'Disposable school lunch trays: 5-compartment compostable bagasse, microwave safe, 500 per case. Wholesale pricing for schools and cafeterias, Net 30.',
                               'Disposable school lunch trays, compostable 5-compartment'),
    '/product/stretch-film/': ('Pallet Stretch Film Wrap: 18" x 1,000 ft, 80 Gauge',
                               '18" x 1,000 ft, 80-gauge stretch film wrap for pallets and bundling, 4 rolls per case. Wholesale case pricing, Net 30, ships from Houston in 1-2 days.',
                               'Pallet stretch film wrap, 18" x 80 gauge'),
    '/product/black-nitrile-gloves/': ('Black Nitrile Gloves Bulk: 3.5g & 5 Mil, S-XXL | Crown',
                                       'Black nitrile gloves wholesale in 3.5g and heavy-duty 5 mil: powder-free, latex-free, S to XXL, 10 boxes per case. Case and pallet pricing, Net 30.',
                                       'Black nitrile gloves in bulk: 3.5g and 5 mil'),
    '/product/poly-bags/': ('Polyethylene Poly Bags: Clear Gusseted Sizes | Crown',
                            'Clear polyethylene gusseted poly bags in 8x4x18, 12x6x24 and 23x17x34: sizes and case packs for food storage and packing. Net 30, ships from Houston.',
                            'Polyethylene poly bags: clear gusseted, 8x4x18 to 23x17x34'),
    # 'compostable' is not used here: the spec sheets list these cups as clear plastic (PP), so the claim cannot stand
    '/product/portion-cups/': ('Portion Cups with Lids for Sauces | Crown Plastic & Paper',
                               'Clear portion cups with snap-on lids for sauces, condiments and dressings, 1oz to 5.5oz, 2,500 per case. Net 30, ships from Houston.',
                               'Portion cups with lids for sauces and dressings'),
    '/product/vinyl-gloves/': ('Clear Vinyl Gloves, Powder-Free & Food Safe | Crown',
                               'Clear vinyl gloves for food service: powder-free, latex-free and food safe, 1,000 per case (10 boxes of 100). Net 30 terms, ships from Houston.',
                               'Clear vinyl gloves: powder-free, latex-free, food safe'),
    '/product/foil-rolls/': (None, None, 'Bulk aluminum foil rolls, 12" and 18"'),
    '/cost-effective-dinner-napkin-solutions-for-restaurants-and-catering-businesses/': (
        'Disposable Napkins for Restaurants: Dinner Napkin Guide',
        'How restaurants and caterers choose disposable dinner napkins: sizes, ply and folds, how many to stock, and case counts for buying in bulk.',
        'Disposable napkins for restaurants and catering'),
    # city pages: AR owns the distributor/Texas intent, Crown keeps these six with a packaging angle
    '/locations/texas/houston/': ('Food Packaging Supplies in Houston, TX | Crown',
                                  'Cups, deli containers, foil pans, napkins and gloves for Houston food businesses, from our Langfield Rd warehouse. Pick-up or next-day delivery, Net 30.',
                                  'Food packaging supplies in Houston, TX'),
    '/locations/texas/dallas/': ('Food Packaging Supplies in Dallas, TX | Crown',
                                 'Cups, deli containers, foil pans, napkins and gloves for Dallas food businesses, shipped from Houston in 1 business day by LTL. Net 30.',
                                 'Food packaging supplies in Dallas, TX'),
    '/locations/texas/laredo/': ('Food Packaging Supplies in Laredo, TX | Crown',
                                 'Cups, deli containers, foil pans, napkins and gloves for Laredo food businesses, shipped from Houston in 1–2 business days by LTL. Net 30.',
                                 'Food packaging supplies in Laredo, TX'),
    '/locations/oklahoma/tulsa/': ('Food Packaging Supplies in Tulsa, OK | Crown',
                                   'Cups, deli containers, foil pans, napkins and gloves for Tulsa food businesses, shipped from Houston in 1–2 business days by LTL. Net 30.',
                                   'Food packaging supplies in Tulsa, OK'),
    '/locations/florida/orlando/': ('Food Packaging Supplies in Orlando, FL | Crown',
                                    'Cups, deli containers, foil pans, napkins and gloves for Orlando food businesses, shipped from Houston in 3–4 business days by LTL. Net 30.',
                                    'Food packaging supplies in Orlando, FL'),
    '/locations/florida/tampa/': ('Food Packaging Supplies in Tampa, FL | Crown',
                                  'Cups, deli containers, foil pans, napkins and gloves for Tampa food businesses, shipped from Houston in 3–4 business days by LTL. Net 30.',
                                  'Food packaging supplies in Tampa, FL'),
}

# step 7: Crown-owned product pages with a one- or two-word H1 get '{Product}, {one verified spec}' (spec sheets / page copy)
H1_FORMULA = {
    'bakery-tissue': ('Bakery tissue, 6" x 10.75" sheets', '1,000 sheets per box, 10 boxes per case'),
    'beverage-napkins': ('Beverage napkins, 9" x 9"', 'white 1-ply 4,000 per case, black 2-ply 1,000 per case'),
    'black-hinged-containers': ('Black hinged containers, 6" x 6" to 9" x 9"', '150 to 300 per case'),
    'blue-nitrile-gloves': ('Blue nitrile gloves, 3.5g, S to XL', '1,000 gloves per case (10 boxes of 100)'),
    'checker-deli-paper-wrap': ('Checkered deli paper, 12" x 12" sheets', '6 packs of 1,000 per case'),
    'dinner-napkins': ('Dinner napkins, 15" x 17", 2-ply', '3,000 per case'),
    'food-film': ('Food film, 35 gauge x 2,000 ft rolls', '12", 18" and 24" widths, one roll per case'),
    'interfold-napkins': ('Interfold napkins, 6.5" x 7.9"', '6,000 per case (24 packs of 250)'),
    'interfold-wax-paper': ('Interfold wax paper, 6" to 12" x 10.75"', '12 boxes of 500 sheets per case'),
    'lunch-napkins': ('Lunch napkins, 12" x 12"', '6,000 per case'),
    'paper-boat-trays': ('Paper boat trays, 1/4 lb to 5 lb', '500 per case'),
    'patty-wax-paper': ('Patty wax paper, 5.5" x 5.5" sheets', '24 boxes of 1,000 sheets per case'),
    'pet-cup-lids': ('PET cup lids, 98mm and 107mm', 'dome, flat and slip-thru lids, 500 to 1,000 per case'),
    'pet-cups': ('PET cups, clear, 9oz to 32oz', '1,000 per case (32oz: 500)'),
    'portion-cups-lids': ('Portion cup lids for 1oz to 5.5oz cups', '2,500 per case'),
    'register-roll-paper': ('Register rolls, thermal and bond', '50 rolls per case'),
    'round-black-containers': ('Round black containers, 16oz to 48oz', '150 sets per case'),
    'round-foil-pans': ('Round foil pans, 7" and 9"', '500 per case'),
    'round-plates': ('Bagasse round plates, 7" and 9"', '500 plates per case'),
    'single-multi-and-c-fold-napkins': ('Single fold and multifold towels', '4,000 per case'),
    'tall-fold-napkins': ('Tall fold napkins, 13" x 7", 1-ply', '10,000 per case'),
    'trash-liners': ('Trash liners, 60 gallon, 38" x 58"', '100 per case, 1.00 to 2.00 mil'),
}

CITY_INTRO = {
    'houston': 'Crown Plastic & Paper packs Houston kitchens, caterers and food trucks out of our own warehouse at 7350 Langfield Rd: cups and lids, deli containers, black-base and hinged takeout containers, foil pans, napkins and gloves. Pick up on weekdays or get next-day local delivery.',
    'dallas': 'Food packaging for Dallas restaurants, caterers and food businesses: cups and lids, deli containers, takeout containers, foil pans, napkins and gloves, shipped from our Houston warehouse in about 1 business day by LTL freight (I-45 North, about 240 miles).',
    'laredo': 'Food packaging for Laredo restaurants, taquerias and caterers: cups and lids, deli containers, takeout containers, foil pans, napkins and gloves, shipped from our Houston warehouse in 1–2 business days by LTL freight (about 315 miles).',
    'tulsa': 'Food packaging for Tulsa restaurants, caterers and food businesses: cups and lids, deli containers, takeout containers, foil pans, napkins and gloves, shipped from our Houston warehouse in 1–2 business days by LTL freight.',
    'orlando': 'Food packaging for Orlando restaurants, caterers and hospitality kitchens: cups and lids, deli containers, takeout containers, foil pans, napkins and gloves, shipped from our Houston warehouse in 3–4 business days by LTL freight.',
    'tampa': 'Food packaging for Tampa restaurants, caterers and food businesses: cups and lids, deli containers, takeout containers, foil pans, napkins and gloves, shipped from our Houston warehouse in 3–4 business days by LTL freight.',
}


def _read(site, url):
    p = os.path.join(site, url.strip('/'), 'index.html') if url != '/' else os.path.join(site, 'index.html')
    return p, (open(p, encoding='utf-8', errors='ignore').read() if os.path.exists(p) else None)


def _set_h1(s, h1):
    return re.sub(r'(<h1\b[^>]*>).*?(</h1>)', lambda m: m.group(1) + E(h1) + m.group(2), s, count=1, flags=re.S)


def _tbl(caption, head, rows, note=''):
    th = ''.join('<th scope="col">%s</th>' % E(h) for h in head)
    tr = ''.join('<tr>%s</tr>' % ''.join(('<th scope="row">%s</th>' if i == 0 else '<td>%s</td>') % c for i, c in enumerate(r)) for r in rows)
    return ('<div class="cpp-guide-table"><table class="cpp-skus-table"><caption>%s</caption><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>%s'
            % (E(caption), th, tr, '<p class="cpp-guide-note">%s</p>' % note if note else ''))


def _block(secs):
    return ('<!--dec13--><div class="cpp-loc cpp-guide" data-cpp-upgrade><div class="cpp-wrap">%s</div></div><!--/dec13-->'
            % ''.join('<section class="cpp-loc-sec"><h2>%s</h2>%s</section>' % (E(h), b) for h, b in secs))


def _spec(spec, slug):
    return [e.get('match') or {} for e in spec.get(slug, []) if e.get('match')]


def _num(x):
    m = re.search(r'[\d.]+', x or '')
    return float(m.group(0)) if m else 0


def product_sections(spec):
    out = {}
    out['c-fold-towel'] = [
        ('C-fold towel dimensions', '<p>Each C-fold towel is 10" x 12" unfolded and is folded in three into a C shape to fit standard C-fold dispensers. A case holds 2,400 towels in 12 packs of 200.</p>'),
        ('C-fold vs multifold', '<p>C-fold towels are larger and fold in three; multifold towels are smaller and fold in a Z. Which one fits depends on your dispenser. Sizes and counts side by side: <a href="/guides/c-fold-vs-multifold-towels/">C-fold vs multifold paper towels</a>.</p>')]
    bags = sorted(_spec(spec, 'paper-bags'), key=lambda a: (_num(a.get('size-bag-capacity')), a.get('color', '')))
    if bags:
        out['paper-bags'] = [
            ('Sizes, case packs and pallet counts', _tbl('Paper bags we stock', ['Size', 'Color', 'Case pack', 'Cases / pallet'],
                                                         [[E(a.get('size-bag-capacity', '')), E(a.get('color', '')), E(a.get('pack-size', '')), E(a.get('cases-pallets', ''))] for a in bags],
                                                         'From our spec sheets. Bag sizes by number and dimensions: <a href="/guides/paper-bag-sizes/">paper bag sizes</a>.')),
            ('Kraft or white', '<p>Kraft bags suit takeout, bakeries and natural or eco-styled brands; white bags print cleanly and suit retail and boutique bakeries. Both are flat-bottom bags that stand open for fast packing. Mix sizes and colors on one pallet.</p>')]
    bg = sorted(_spec(spec, 'bagasse-hinged-containers'), key=lambda a: (_num(a.get('size')), a.get('compartments', '')))
    if bg:
        out['bagasse-hinged-containers'] = [
            ('Bagasse food containers: sizes and case packs', _tbl('Bagasse hinged takeout boxes', ['Size', 'Compartments', 'Case pack', 'Cases / pallet'],
                                                                   [[E(a.get('size', '')), E(a.get('compartments', '')), E(a.get('pack-size', '')), E(a.get('cases-pallets', ''))] for a in bg], 'From our spec sheets.')),
            ('Bagasse vs foam clamshells', '<p>Bagasse is molded sugarcane fiber. It is compostable where commercial composting accepts it, our bagasse containers are PFAS-free, and they can go in the microwave for reheating. Foam (polystyrene) clamshells are lighter but are banned or restricted in a growing number of states and cities. '
                                           'See <a href="/guides/pfas-free-takeout-containers/">PFAS-free takeout containers</a> and <a href="/guides/styrofoam-alternatives/">styrofoam alternatives</a>.</p>')]
    lx = _spec(spec, 'latex-gloves')
    if lx:
        order = ['Small', 'Medium', 'Large', 'Extra Large']
        sizes = sorted({a['size'] for a in lx}, key=lambda x: order.index(x) if x in order else 9)
        out['latex-gloves'] = [
            ('Sizes and case counts', _tbl('Disposable latex gloves', ['Sizes', 'Weight', 'Pack', 'Gloves per case', 'Cases / pallet'],
                                          [[E(', '.join(sizes)), E(lx[0].get('weight', '')), '10 boxes of 100', '1,000', E(lx[0].get('cases-pallets', ''))]], 'From our spec sheets.')),
            ('Latex allergies: when to choose nitrile', '<p>Natural rubber latex can cause allergic reactions in some people, and some states and counties restrict latex gloves in food service. Where anyone on staff or any customer may be sensitive, choose latex-free <a href="/product/black-nitrile-gloves/">nitrile</a> or <a href="/product/vinyl-gloves/">vinyl</a>. Compare all three in the <a href="/guides/disposable-gloves-guide/">nitrile vs vinyl vs latex guide</a>.</p>')]
    bc = sorted(_spec(spec, 'black-containers'), key=lambda a: _num(a.get('size')))
    if bc:
        out['black-containers'] = [
            ('Sizes and case packs', _tbl('Black meal prep containers (base and lid sets)', ['Size', 'Shape', 'Case pack', 'Cases / pallet'],
                                         [[E(a.get('size', '')), E(a.get('shape', '')), E(a.get('pack-size', '')), E(a.get('cases-pallets', ''))] for a in bc], 'From our spec sheets. Round sizes: <a href="/product/round-black-containers/">round black containers</a>.')),
            ('Black food storage containers', '<p>The same containers work as black food storage containers in commercial kitchens and for meal prep: the lid snaps on, the base stacks, and you can label the lid. They are microwave safe for reheating; vent or remove the lid. More on reheating in <a href="/guides/microwave-safe-takeout-containers/">are takeout containers microwave safe</a>.</p>')]
    out['school-trays'] = [
        ('For school meal programs', '<p>Each 5-compartment tray separates the entrée, two sides, fruit and a dessert or roll. Trays pack 500 per case.</p>'
                                     '<p>Example calculation: a district serving 1,000 lunches a day uses 2 cases a day, 10 cases in a five-day week, and about 40 cases over four weeks. Ask for pallet pricing once you know the monthly count. '
                                     'More in <a href="/guides/school-lunch-trays/">school lunch trays</a> and <a href="/guides/school-cafeteria-disposables/">school cafeteria disposables</a>.</p>')]
    bn = _spec(spec, 'black-nitrile-gloves')
    pal = bn[0].get('cases-pallets', '') if bn else ''
    out['black-nitrile-gloves'] = [
        ('Case and pallet counts', _tbl('Black nitrile gloves', ['Weight', 'Sizes', 'Pack', 'Cases / pallet'],
                                       [['3.5g', 'S, M, L, XL', '10 boxes of 100 (1,000 per case)', E(pal) or 'Ask us'],
                                        ['5 mil', 'S, M, L, XL, XXL', '10 boxes of 100 (XXL: 10 of 90)', 'Ask us']], 'From our spec sheets; 5 mil pallet counts are being confirmed.')),
        ('Food service vs mechanic use', '<p><b>Food service:</b> the 3.5g glove is the everyday choice for prep lines, BBQ pits and open kitchens: black hides sauce and stains and looks clean in front of guests. '
                                         '<b>Mechanic, auto and janitorial work:</b> the heavier 5 mil glove holds up longer around grease, parts and cleaning chemicals. Both are powder-free and latex-free.</p>')]
    out['stretch-film'] = [
        ('Stretch wrap for beverage pallets', '<p>Beverage and food distributors wrap heavy, mixed pallets of cases every day. Start the wrap at the base, lock it to the pallet with two or three turns, then spiral up with overlap, and finish with extra turns at the top to hold the top tier. '
                                              '18" x 80-gauge hand film is the common size for this work; order it by the case of 4 rolls alongside your other supplies. More in the <a href="/guides/stretch-film-gauge-guide/">stretch film gauge guide</a>.</p>')]
    out['poly-bags'] = [
        ('Polyethylene bags for food storage and packing', '<p>Our poly bags are clear polyethylene with a gusset, so they open into a square bottom and hold bulky items: bread, produce, portioned food, bulk ingredients and packed parts. '
                                                          'Sizes run from 8" x 4" x 18" to 23" x 17" x 34". Compare sizes in the <a href="/guides/poly-bag-sizes/">poly bag sizes guide</a>.</p>')]
    out['portion-cups'] = [
        ('Portion cup sizes and lids', '<p>Sizes run from 1oz to 5.5oz, and three snap-on lid sizes cover them. Which lid fits which cup: <a href="/guides/portion-cup-sizes/">portion cup sizes and lid chart</a>.</p>')]
    return out


NAPKIN_POST = _block([('Dinner napkin sizes and ply', _tbl('Disposable napkins by type', ['Napkin', 'Size', 'Ply', 'Per case'], [
    ['Dinner napkins', '15" x 17"', '2-ply', '3,000'], ['Lunch napkins', '12" x 12"', '—', '6,000'],
    ['Beverage napkins (white)', '9" x 9"', '1-ply', '4,000'], ['Beverage napkins (black)', '9" x 9"', '2-ply', '1,000'],
    ['Tall fold (dispenser)', '13" x 7"', '1-ply', '10,000']],
    'From our spec sheets. All napkin types side by side: <a href="/guides/napkin-sizes/">napkin sizes chart</a>.')),
    ('How many to stock', '<p>A simple rule: one to two napkins per guest at the table, more for barbecue, wings and anything eaten by hand, and two per takeout order. A restaurant serving 300 guests a day at two dinner napkins each uses about 600 a day, so one case of 3,000 lasts five days. '
                          'See <a href="/product/dinner-napkins/">dinner napkins</a>, <a href="/product/lunch-napkins/">lunch napkins</a> and <a href="/product/tall-fold-napkins/">tall fold napkins</a>.</p>')])


def run(site, sitemap, set_title, set_robots):
    spec = json.load(open(os.path.join(os.path.dirname(__file__), 'assets', 'spec-map.json'), encoding='utf-8'))
    changed = []
    # 1) cross-domain canonicals (AR owns the topic); pages stay live, indexable and in the menus
    canon = dict(CANONICAL_TO_AR)
    for url, ar in CANONICAL_TO_AR:
        p, s = _read(site, url)
        if s is None:
            print('dec13: missing', url)
            continue
        s = re.sub(r'<link rel=["\']canonical["\'][^>]*>', '<link rel="canonical" href="%s%s" />' % (AR, ar), s)
        if 'rel="canonical"' not in s:
            s = s.replace('</head>', '<link rel="canonical" href="%s%s" />\n</head>' % (AR, ar), 1)
        s = re.sub(r'<meta property="og:url" content="[^"]*"', '<meta property="og:url" content="%s%s"' % (AR, ar), s)
        if re.search(r'<meta name="robots" content="[^"]*noindex', s):
            s = set_robots(s, 'follow, index')
        open(p, 'w', encoding='utf-8').write(s)
    sitemap[:] = [(u, m) for u, m in sitemap if u not in canon and u != '/my-quotes/']
    # 2) titles, metas, H1s
    for url, (title, desc, h1) in PAGES.items():
        p, s = _read(site, url)
        if s is None:
            print('dec13: missing', url)
            continue
        if title:
            s = set_title(s, title, desc)
        elif desc:
            s = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + E(desc), s, count=1)
        if h1:
            s = _set_h1(s, h1)
        open(p, 'w', encoding='utf-8').write(s)
        changed.append(url)
    for slug, (h1, pack) in H1_FORMULA.items():
        url = '/product/%s/' % slug
        p, s = _read(site, url)
        if s is None:
            continue
        title = h1[0].upper() + h1[1:] + ' | Crown Plastic & Paper'
        if len(title) > 60:
            title = h1[0].upper() + h1[1:] + ' | Crown'
        desc = '%s: %s. Wholesale case and pallet pricing, Net 30 terms, ships from Houston.' % (h1[0].upper() + h1[1:], pack)
        s = set_title(s, title, desc[:155].rsplit(' ', 1)[0] + '.' if len(desc) > 155 else desc)
        s = _set_h1(s, h1[0].upper() + h1[1:])
        open(p, 'w', encoding='utf-8').write(s)
        changed.append(url)
    # 3) content on owner pages, before the related-products band
    for slug, secs in product_sections(spec).items():
        p, s = _read(site, '/product/%s/' % slug)
        if s is None or '<!--dec13-->' in s:
            continue
        i = s.find('<section class="cpp-related"')
        if i < 0:
            print('dec13: no anchor on', slug)
            continue
        s = s[:i] + _block(secs) + s[i:]
        open(p, 'w', encoding='utf-8').write(s)
    p, s = _read(site, '/cost-effective-dinner-napkin-solutions-for-restaurants-and-catering-businesses/')
    if s and '<!--dec13-->' not in s:
        i = s.find('<section class="cpp-pre"')
        if i > 0:
            s = s[:i] + NAPKIN_POST + s[i:]
            if '"@type":"Article"' not in s.replace(' ', ''):
                art = {'@context': 'https://schema.org', '@type': 'Article', 'headline': 'Disposable napkins for restaurants and catering',
                       'url': ORIGIN + '/cost-effective-dinner-napkin-solutions-for-restaurants-and-catering-businesses/', 'dateModified': '2026-12-13',
                       'author': {'@type': 'Organization', 'name': 'Crown Plastic & Paper', '@id': ORIGIN + '/#org'}, 'publisher': {'@id': ORIGIN + '/#org'}}
                s = s.replace('</head>', '<script type="application/ld+json">%s</script>\n</head>' % json.dumps(art, ensure_ascii=False), 1)
            open(p, 'w', encoding='utf-8').write(s)
    # 4) city pages: packaging-angled intro
    for city, text in CITY_INTRO.items():
        url = [u for u in PAGES if u.startswith('/locations/') and u.rstrip('/').endswith('/' + city)][0]
        p, s = _read(site, url)
        if s:
            s = re.sub(r'(<p class="cpp-cat-line">).*?(</p>)', lambda m: m.group(1) + E(text) + m.group(2), s, count=1, flags=re.S)
            s = s.replace('<h2>Food service supply in ', '<h2>Food packaging supply in ', 1)
            open(p, 'w', encoding='utf-8').write(s)
    # 5) homepage: Houston paragraph and keyword links to the categories and Crown-owned pages
    p, s = _read(site, '/')
    if s and '<!--dec13-home-->' not in s:
        blk = ('<!--dec13-home--><section class="cpp-loc" data-cpp-upgrade><div class="cpp-wrap"><section class="cpp-loc-sec"><h2>Food packaging supplies in Houston</h2>'
               '<p>Crown Plastic &amp; Paper stocks food service packaging in our Houston warehouse at 7350 Langfield Rd and ships it by the case or pallet: '
               '<a href="/product/black-containers/">black meal prep containers</a>, <a href="/product/c-fold-towel/">C-fold paper towels</a>, '
               '<a href="/product/school-trays/">school lunch trays</a>, <a href="/product/paper-bags/">kraft paper bags</a>, <a href="/product/poly-bags/">polyethylene poly bags</a> '
               'and <a href="/product/black-nitrile-gloves/">black nitrile gloves</a>. Houston buyers can pick up or get local delivery: '
               '<a href="/locations/texas/houston/">food packaging supplies in Houston</a>.</p></section></div></section><!--/dec13-home-->')
        i = s.find('<section class="cpp-pre"')
        if i < 0:
            i = s.find('<section class="cpp-faq"')
        if i > 0:
            s = s[:i] + blk + s[i:]
            open(p, 'w', encoding='utf-8').write(s)
        else:
            print('dec13: no homepage anchor')
    # 6) /products/: one keyword line per category, CollectionPage data
    p, s = _read(site, '/products/')
    if s and '<!--dec13-products-->' not in s:
        cats = [('product_cat-food-service-supplies', 'Food service supplies', 'PET cups, takeout containers, hinged containers, portion cups and paper bags'),
                ('product_cat-aluminum-products', 'Aluminum products', 'foil pans, lids, foil sheets and foil rolls'),
                ('product_cat-paper-napkins', 'Paper napkins', 'beverage, lunch, dinner, interfold and tall fold napkins'),
                ('product_cat-paper-supply', 'Paper supply', 'C-fold towels, multifold towels and roll towels'),
                ('product_cat-toilet-tissue', 'Toilet tissue', 'bath tissue and jumbo rolls'),
                ('product_cat-gloves', 'Disposable gloves', 'nitrile, vinyl and latex gloves'),
                ('product_cat-miscellaneous', 'Janitorial and miscellaneous', 'deli paper, wax paper, trash liners, stretch film and food film')]
        cats = [c for c in cats if os.path.exists(os.path.join(site, 'products', c[0], 'index.html'))]
        blk = ('<!--dec13-products--><section class="cpp-loc" data-cpp-upgrade><div class="cpp-wrap"><section class="cpp-loc-sec"><h2>Shop by category</h2><ul class="cpp-guide-list">%s</ul></section></div></section>'
               % ''.join('<li><a href="/products/%s/">%s</a>: %s.</li>' % (u, E(n), E(d)) for u, n, d in cats))
        coll = {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': 'Wholesale food service and paper products', 'url': ORIGIN + '/products/',
                'mainEntity': {'@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': n, 'url': '%s/products/%s/' % (ORIGIN, u)} for i, (u, n, _) in enumerate(cats)]}}
        i = s.find('<section class="cpp-pre"')
        if i > 0:
            s = s[:i] + blk + s[i:]
        s = s.replace('</head>', '<script type="application/ld+json">%s</script>\n</head>' % json.dumps(coll, ensure_ascii=False), 1)
        open(p, 'w', encoding='utf-8').write(s)
    # 7) no links to /my-quotes/ (404)
    for d, _, files in os.walk(site):
        for f in files:
            if not f.endswith('.html'):
                continue
            fp = os.path.join(d, f)
            t = open(fp, encoding='utf-8', errors='ignore').read()
            if 'my-quotes' in t:
                n = re.sub(r'href="(?:https?://(?:www\.)?crownplasticandpaper\.com)?(?:\.\./)*/?my-quotes/(?:index\.html)?"', 'href="/get-your-quote/"', t)
                if n != t:
                    open(fp, 'w', encoding='utf-8').write(n)
    print('dec13: %d canonicals to AR, %d pages retitled' % (len(CANONICAL_TO_AR), len(changed)))
    return changed
