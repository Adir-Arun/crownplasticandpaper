#!/usr/bin/env python3
"""Apply the site upgrades to the static snapshot in site/ (in place).

Runs on every Vercel build. The snapshot itself stays a faithful copy of the
WordPress site; every change we make lives here, so a fresh snapshot can be
taken at any time and the same upgrades are applied on top of it.

Usage: python3 upgrade/apply.py [site_dir]
"""
import html
import json
import os
import re
import shutil
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo  # noqa: E402
import locations  # noqa: E402
import catalog_page  # noqa: E402
import guides  # noqa: E402
import industries  # noqa: E402
import seo2  # noqa: E402
import materials
import samples_page
import location_data  # noqa: E402
import new_products  # noqa: E402
import black_nitrile_5mil  # noqa: E402
GUIDES = []
LOCATION_URLS = []
GUIDE_URLS = []
SITE_UPDATED = '2026-11-04'
FOOTER_BAND = seo2.footer_band(
    [('/locations/texas/%s/' % c if c in location_data.TEXAS else '/locations/%s/%s/' % (location_data.STATES[location_data.METROS[c][1]][1], c),
      '%s, %s' % ((location_data.TEXAS.get(c) or location_data.METROS[c])[0], (location_data.TEXAS.get(c) or location_data.METROS[c])[1]))
     for c in location_data.FOOTER_CITIES if c != 'houston'],
    [('/guides/%s/' % g, n) for g, n, _ in guides.GUIDES],
    [('/industries/%s/' % i['slug'], i['name']) for i in industries.INDUSTRIES])
import guides_buyer  # noqa: E402  (buying guides; added after the footer so the footer keeps the size charts only)
guides.GUIDES += guides_buyer.ENTRIES
guides.GROUPS.update(guides_buyer.GROUPS)
guides.PRIMARY.update(guides_buyer.PRIMARY)
# product pages link to the guide that actually covers them (first-come order picked e.g. a resale
# certificate guide for paper bags and the PET cup chart for deli containers)
guides.PRIMARY.update({'deli-containers': 'deli-container-sizes', 'portion-cups': 'portion-cup-sizes',
                       'black-containers': 'takeout-container-sizes', 'round-black-containers': 'takeout-container-sizes',
                       'register-roll-paper': 'thermal-vs-bond-paper-test',
                       'disposable-cutlery-kits': 'catering-disposables-per-100-guests'})

SITE = sys.argv[1] if len(sys.argv) > 1 else 'site'
HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, 'assets')
MARK = 'data-cpp-upgrade'
WRONG_INSTAGRAM_RE = re.compile(
    r'[ \t]*<span class="elementor-grid-item" role="listitem">\s*'
    r'<a [^>]*href="https?://(?:www\.)?instagram\.com/lunchtraysolutions/?"[^>]*>.*?</a>\s*</span>[ \t]*\n?',
    re.I | re.S)
# Brand palette refresh (chosen Oct 2026): the pale blue-grey and grey-teal become a warm
# stone and a deep blue that sit better with the navy and cream. Set to {} to switch off.
PALETTE = {'EEF5F8': 'F3F1EC', '1F4959': '163A5C', '64748B': '566275', 'F7FAFC': 'F9F8F5'}  # 64748B failed 4.5:1 on stone
PALETTE_RE = re.compile(r'#(%s)\b' % '|'.join(PALETTE), re.I) if PALETTE else None


# Contact form field icons: filled two-tone icons become thin line icons that match the site.
FORM_ICON_RE = re.compile(r'icn_crown_form_(full-name|company-name|email|phone|message)\.svg')


ICON_LINKS = ('<link rel="icon" href="/favicon.ico?v=3" sizes="48x48">'      # ?v= makes browsers drop the
              '<link rel="icon" href="/favicon.svg?v=3" type="image/svg+xml">'   # old WordPress logo they cached
              '<link rel="icon" href="/icon-192.png?v=3" type="image/png" sizes="192x192">'
              '<link rel="apple-touch-icon" href="/apple-touch-icon.png?v=3">')


def recolor(s):
    return PALETTE_RE.sub(lambda m: '#' + PALETTE[m.group(1).upper()], s) if PALETTE_RE else s


POLISH = True  # visual polish layer (upgrade/assets/polish.css); set False to switch it off
ORIGIN = 'https://crownplasticandpaper.com'  # primary host; www and crownpaperandplastic.com 308 here
INDEXNOW_KEY = '4926503e2eb4d675df74dc7347df8da2'

PHONE_TEXT = '(844) 900-0084'
PHONE_TEL = 'tel:+18449000084'
EMAIL = 'info@crownplasticandpaper.com'
CATALOG = '/catalog/'
CROWN_LINKEDIN = 'https://www.linkedin.com/company/crown-plastic-paper/'
DATE_ARCHIVES = {'2026/03/31': '/blog/', '2026/06/09': '/ways-high-quality-packaging-can-improve-customer-retention-for-restaurants/', '2026/09/16': '/choosing-the-right-register-rolls-for-retail-and-hospitality-businesses/', '2026/09/21': '/expanding-your-business-through-strategic-international-sourcing/', '2026/09/23': '/the-future-of-wholesale-distribution-in-a-competitive-marketplace/', '2026/09/28': '/best-practices-for-selecting-products-for-wholesale-distribution/', '2026/09/30': '/cost-effective-dinner-napkin-solutions-for-restaurants-and-catering-businesses/', '2026/10/02': '/how-wholesale-food-packaging-helps-restaurants-reduce-operating-costs/', '2026/10/14': '/a-complete-guide-to-choosing-the-right-takeout-bags-for-food-businesses/', '2026/10/16': '/how-to-keep-hot-and-cold-foods-at-the-right-temperature-during-delivery/', '2026/10/21': '/how-to-choose-the-right-portion-cups-for-sauces-dressings-and-condiments/', '2026/10/22': '/the-ultimate-guide-to-disposable-tableware-for-catering-companies/', '2026/10/23': '/how-to-select-the-right-food-storage-bags-for-commercial-kitchens/', '2026/10/26': '/why-tamper-evident-packaging-matters-for-restaurant-delivery-orders/'}   # WordPress day archive -> its post (vercel.json 301s the same paths)
DATE_LINK_RE = re.compile(r'<a href="(?:\.\./)*/?(?:https://crownplasticandpaper\.com/)?\d{4}/\d{2}/\d{2}/(?:index\.html)?">(.*?)</a>', re.S)
CROWN_FACEBOOK = 'https://www.facebook.com/profile.php?id=61596442587629'
CATALOG_OLD_RE = re.compile(r'href="https://(?:heyzine\.com/flip-book/0ee04dad9c\.html[^"]*|1drv\.ms/b/c/a9c21038c70541e1/[^"]*)"((?:\s+(?:target="_blank"|rel="[^"]*"))*)')
YEAR = '2026'

# Where the placeholder links (originally "#") should point, by link text.
PLACEHOLDER_TARGETS = {
    'about': 'about-us/',
    'aluminum products': 'products/product_cat-aluminum-products/',
    'food service supplies': 'products/product_cat-food-service-supplies/',
    'gloves': 'products/product_cat-gloves/',
    'miscellaneous': 'products/product_cat-miscellaneous/',
    'paper napkins': 'products/product_cat-paper-napkins/',
    'paper supply': 'products/product_cat-paper-supply/',
    'toilet tissue': 'products/product_cat-toilet-tissue/',
    'bulk': 'get-your-quote/',
}
PLACEHOLDER_RE = re.compile(
    r'href="((?:\.\./)*)(?:products/)?(?:product_cat-[^"/]*/)?\{\{data\.[a-z_]+\}\}\.html(#[^"]*)?"')
SEARCH_ACTION_RE = re.compile(
    r'action="((?:\.\./)*)(?:products/)?(?:product_cat-[^"/]*/)?\{\{data\.[a-z_]+\}\}\.html"')


VA_SNIPPET = ('<script>window.va = window.va || function () { (window.vaq = window.vaq || []).push(arguments); };</script>'
              '<script defer src="/_vercel/insights/script.js"></script>')
BRAND_OLD = 'AR Unlimited Supply'
BRAND_NEW = 'Crown Plastic & Paper'
LDJSON_RE = re.compile(r'(<script[^>]*application/ld\+json[^>]*>)(.*?)(</script>)', re.S)


BUSINESS_LD = {
    '@context': 'https://schema.org',
    '@type': 'WholesaleStore',
    '@id': ORIGIN + '/#business',
    'name': 'Crown Plastic & Paper',
    'url': ORIGIN + '/',
    'logo': ORIGIN + '/wp-content/uploads/2026/01/icn_crown_logo.svg',
    'telephone': '+1-844-900-0084',
    'email': EMAIL,
    'address': {'@type': 'PostalAddress', 'streetAddress': '7350 Langfield Rd', 'addressLocality': 'Houston',
                'addressRegion': 'TX', 'postalCode': '77092', 'addressCountry': 'US'},
    'areaServed': 'US',
    'description': 'Wholesale disposable food service packaging: cups, containers, foil, paper and gloves, shipped from Houston, Texas.',
}


# ---------------------------------------------------------------------------------------
# SEO audit fixes (Oct 2026 crawl of the live site)
CATEGORY_NAMES = {
    'aluminum-products': 'Aluminum Foil Products', 'food-service-supplies': 'Food Service Supplies',
    'gloves': 'Disposable Gloves', 'miscellaneous': 'Janitorial & Miscellaneous Supplies',
    'paper-napkins': 'Paper Napkins', 'paper-supply': 'Paper Supplies', 'toilet-tissue': 'Toilet Tissue',
}
# Near-copies of the AR Unlimited Supply legal pages: keep them out of Google, keep links followed.
NOINDEX_PAGES = {'/terms-conditions/', '/privacy-policy/', '/accessibility-statement/',
                 '/do-not-sell-my-personal-information/', '/category/uncategorized/'}
# Real articles that WordPress had set to noindex.
INDEX_PAGES = {'/choosing-the-right-food-packaging-for-your-business/',
               '/why-bulk-purchasing-saves-money-for-food-businesses/'}
# Two products shared one title; the latex page carried the nitrile copy.
FIX_TITLES = {
    '/applications/': ('Wholesale Business & Credit Application | Crown Plastic & Paper',
                       'Apply for a Crown Plastic & Paper wholesale business account: send your tax permit, request Net 30 credit terms and get case and pallet pricing from Houston.'),
    '/': ('Buy Wholesale Foodservice Supplies | Bulk Plastic Cups & Containers',
          'Houston wholesale distributor of food service disposables: cups, deli containers, foil pans, gloves, napkins and bags '
          'by the case or pallet. Ships in 1–2 business days, Net 30. Call (844) 900-0084.'),
    '/product/pet-cups/': ('Buy Clear PET Plastic Cups Wholesale | PET Drink Cups Bulk',
                           'Clear PET plastic cups wholesale from 9oz to 32oz, 1,000 per case (32oz: 500). Rims of 92mm, 98mm and 107mm '
                           'for iced coffee, tea and smoothies. Ships from Houston in 1–2 business days.'),
    '/product/latex-gloves/': ('Disposable Latex Gloves | Wholesale Bulk Supply USA',
                               'Disposable latex gloves in bulk cases for food handling, janitorial and commercial use. '
                               'Wholesale pricing from Crown Plastic & Paper in Houston, TX.'),
    # Striking-distance pages (Search Console, Oct 30 - Nov 26 2026): main query first, facts from each page's own copy.
    '/product/stretch-film/': ('Stretch Film Wrap, 18" 80 Gauge | Crown Plastic & Paper',
                               '18" x 1,000 ft, 80-gauge LLDPE stretch film wrap for pallets and bundling, 4 rolls per case. Wholesale '
                               'case pricing, Net 30 terms, ships from Houston in 1–2 days.'),
    '/product/c-fold-towel/': ('C-Fold Paper Towels 10x12, 2,400/Case | Crown Plastic & Paper',
                               'C-fold paper towels, 10" x 12" sheets, 2,400 per case (12 x 200) in kraft or white for '
                               'standard C-fold dispensers. Wholesale pricing and Net 30 terms.'),
    '/product/school-trays/': ('Disposable School Lunch Trays | Crown Plastic & Paper',
                               'Disposable school lunch trays: 5-compartment compostable bagasse, microwave safe, 500 per case. '
                               'Wholesale pricing for schools and cafeterias, Net 30 terms.'),
    '/product/black-containers/': ('Black Meal Prep Containers Wholesale | Crown Plastic & Paper',
                                   'Black meal prep containers with clear lids: 16–58oz rectangular and 16–48oz round, microwave '
                                   'safe, 150 sets per case. Wholesale pricing and Net 30 terms.'),
    '/product/foil-rolls/': ('Bulk Aluminum Foil Rolls, 12" & 18" | Crown Plastic & Paper',
                             'Bulk aluminum foil rolls: 12" x 1000\' standard plus 18" x 500\' and 18" x 1000\' in standard or '
                             'heavy duty. Wholesale pricing, Net 30, ships in 1–2 days.'),
    '/product/poly-bags/': ('Poly Bags Wholesale, Clear Gusseted | Crown Plastic & Paper',
                            'Clear polyethylene poly bags wholesale in 8x4x18, 12x6x24 and 23x17x34 gusset sizes, 1,000 per '
                            'case. Case pricing, Net 30 terms, ships from Houston.'),
    '/product/blue-nitrile-gloves/': ('Blue Nitrile Gloves Bulk, Powder-Free | Crown Plastic & Paper',
                                      'Blue nitrile gloves, powder-free and latex-free for food handling, S to XL, 1,000 per case '
                                      '(10 boxes of 100). Wholesale case pricing and Net 30 terms.'),
    '/product/black-nitrile-gloves/': ('Black Nitrile Gloves 3.5g & 5 Mil, S–XXL | Crown Plastic & Paper',
                                       'Black nitrile gloves wholesale in 3.5g and heavy-duty 5 mil: powder-free, latex-free, '
                                       'S to XXL, 10 boxes per case. Case and pallet pricing, Net 30, ships from Houston.'),
    '/product/vinyl-gloves/': ('Vinyl Gloves Bulk, Clear & Powder-Free | Crown Plastic & Paper',
                               'Clear vinyl gloves in bulk: powder-free, latex-free and food safe, 1,000 per case (10 boxes of '
                               '100). Wholesale case pricing and Net 30 terms.'),
    '/product/beverage-napkins/': ('Wholesale Beverage Napkins, 9" x 9" | Crown Plastic & Paper',
                                   'Wholesale beverage napkins, 9" x 9": white 1-ply at 4,000 per case and black 2-ply at 1,000 '
                                   'per case for bars and cafés. Case pricing and Net 30 terms.'),
    '/the-ultimate-guide-to-disposable-tableware-for-catering-companies/': (
        'Buying Catering Disposables in Bulk | Crown Plastic & Paper',
        'How to buy catering disposables in bulk: plates, cutlery, napkins, foil pans and containers by the case '
        'or mixed pallet, with Net 30 terms from Houston.'),
}
DEFAULT_OG_IMAGE = ORIGIN + '/wp-content/uploads/2026/01/img_crown_The_Trusted_Choice_of_Distributors.png'
INDEX_ROBOTS = 'follow, index, max-snippet:-1, max-video-preview:-1, max-image-preview:large'
SITEMAP_SKIP = re.compile(r'^/shop/|^/product/single-fold-napkins/|^/(?:\d{4}/|category/[^/]+/page/|products/page/|blog/page/|feed/)|-or-|-[23]/$')


def set_robots(s, value):
    s, n = re.subn(r"<meta name=[\"']robots[\"'] content=[\"'][^\"']*[\"']\s*/?>", '<meta name="robots" content="%s">' % value, s)
    if not n:
        s = s.replace('</head>', '<meta name="robots" content="%s">\n</head>' % value, 1)
    return s


def set_title(s, title, desc=None):
    t = html.escape(title, quote=True)
    s = re.sub(r'<title>[^<]*</title>', lambda m: '<title>%s</title>' % t, s, count=1)
    s = re.sub(r'(<meta (?:property|name)="(?:og:title|twitter:title)" content=")[^"]*', lambda m: m.group(1) + t, s)
    if desc:
        d = html.escape(desc, quote=True)
        if re.search(r'<meta name="description"', s):
            s = re.sub(r'(<meta name="description" content=")[^"]*', lambda m: m.group(1) + d, s)
        else:
            s = s.replace('</head>', '<meta name="description" content="%s">\n</head>' % d, 1)
        s = re.sub(r'(<meta (?:property|name)="(?:og:description|twitter:description)" content=")[^"]*', lambda m: m.group(1) + d, s)
    return s


def page_n_title(s, n):
    """Archive pages 2, 3... repeated page 1's title and description; give each its own."""
    t = re.search(r'<title>([^<]*)</title>', s)
    if not t or ('Page %s' % n) in t.group(1):
        return s
    title = html.unescape(t.group(1))
    head, sep, brand = title.rpartition(' | ')
    title = '%s – Page %s | %s' % (head, n, brand) if sep else '%s – Page %s' % (title, n)
    d = re.search(r'<meta name="description" content="([^"]*)"', s)
    desc = ('Page %s. %s' % (n, html.unescape(d.group(1)))) if d else None
    return set_title(s, title, desc)


def drop_ratings(s):
    """No reviews are shown on the site, so star ratings in Google data are not allowed."""
    def clean(o):
        if isinstance(o, dict):
            return {k: clean(v) for k, v in o.items() if k not in ('aggregateRating', 'review')}
        if isinstance(o, list):
            return [clean(v) for v in o]
        return o

    def fix(m):
        if 'aggregateRating' not in m.group(2):
            return m.group(0)
        try:
            data = json.loads(m.group(2))
        except ValueError:
            return m.group(0)
        return m.group(1) + json.dumps(clean(data), ensure_ascii=False) + m.group(3)
    return LDJSON_RE.sub(fix, s)


def seo(s, url):
    cat = re.match(r'^/products/product_cat-([a-z-]+)/$', url)
    if cat and '-or-' not in url:
        slug = cat.group(1)
        name = CATEGORY_NAMES.get(slug, slug.replace('-', ' ').title())
        s = set_robots(s, INDEX_ROBOTS)
        s = set_title(s, 'Wholesale %s | Crown Plastic & Paper' % name,
                      'Buy %s wholesale from Crown Plastic & Paper in Houston, TX. Bulk cases and pallets for '
                      'distributors, restaurants and food service businesses. Request a quote.' % name.lower())
    blogcat = re.match(r'^/category/([a-z-]+)/$', url)
    if blogcat and url not in NOINDEX_PAGES and not re.search(r'<meta name="description"', s):
        name = blogcat.group(1).replace('-', ' ')
        s = set_title(s, '%s Articles | Crown Plastic & Paper' % name.title(),
                      'Guides and articles on %s for food service and wholesale buyers, from Crown Plastic & Paper.' % name)
    if url in FIX_TITLES:
        s = set_title(s, *FIX_TITLES[url])
    pg = re.match(r'^/.+/page/(\d+)/$', url)
    if pg:
        s = page_n_title(s, pg.group(1))
    if url in NOINDEX_PAGES:
        s = set_robots(s, 'noindex, follow')
    if url in INDEX_PAGES:
        s = set_robots(s, INDEX_ROBOTS)
    if 'og:image' not in s:
        s = s.replace('</head>', '<meta property="og:image" content="%s">\n<meta name="twitter:card" content="summary_large_image">\n</head>' % DEFAULT_OG_IMAGE, 1)
    # One description per page (some pages had two from different plugins).
    seen = []
    s = re.sub(r'<meta name="description"[^>]*>\s*', lambda m: '' if seen else (seen.append(1) or m.group(0)), s)
    s = fix_product_ld(s, url)
    if url == '/faqs/':
        s = faq_ld(s)
    return drop_ratings(s)


def fix_product_ld(s, url):
    """Product data for Google: drop blocks copied from another product (the PET Cups page
    described an aluminum item), and drop placeholder prices ($59.99, $1.00): Crown quotes
    wholesale prices on request, so no price is published."""
    if not url.startswith('/product/'):
        return s
    slug = url.split('/')[2]

    def foreign(it):
        o = it.get('offers') or {}
        if isinstance(o, list):
            o = o[0] if o else {}
        for u in (it.get('url') or '', o.get('url') or ''):
            if '/product/' in u and '/product/%s/' % slug not in u:
                return True
            if 'aluminum-packaging' in u:
                return True
        return False

    title = re.search(r'<h1[^>]*class="[^"]*product_title[^"]*"[^>]*>(.*?)</h1>', s, re.S)
    title = html.unescape(strip_tags(title.group(1))) if title else ''

    def clean(it):
        it.pop('offers', None)
        if title:
            it['name'] = title  # some entries carried the category name
        it['url'] = ORIGIN + url
        return it

    def fix(m):
        if '"Product"' not in m.group(2):
            return m.group(0)
        try:
            data = json.loads(m.group(2))
        except ValueError:
            return m.group(0)
        if isinstance(data, dict) and '@graph' in data:
            data['@graph'] = [clean(it) if it.get('@type') == 'Product' else it
                              for it in data['@graph'] if not (it.get('@type') == 'Product' and foreign(it))]
        elif isinstance(data, dict) and data.get('@type') == 'Product':
            if foreign(data):
                return ''
            clean(data)
        return m.group(1) + json.dumps(data, ensure_ascii=False) + m.group(3)
    s = LDJSON_RE.sub(fix, s)
    if '"@type": "Product"' not in s and '"@type":"Product"' not in s:
        # this page's only product data described another product: describe this one
        name = re.search(r'<h1[^>]*class="[^"]*product_title[^"]*"[^>]*>(.*?)</h1>', s, re.S)
        img = re.search(r'<meta property="og:image" content="([^"]*)"', s)
        desc = re.search(r'<meta name="description" content="([^"]*)"', s)
        if name:
            ld = {'@context': 'https://schema.org', '@type': 'Product', 'name': html.unescape(strip_tags(name.group(1))),
                  'url': ORIGIN + url, 'brand': {'@type': 'Brand', 'name': 'Crown Plastic & Paper'},
                  'manufacturer': {'@id': ORIGIN + '/#business'}}
            if img:
                ld['image'] = img.group(1)
            if desc:
                ld['description'] = html.unescape(desc.group(1))
            s = s.replace('</head>', '<script type="application/ld+json">%s</script>\n</head>' % json.dumps(ld, ensure_ascii=False), 1)
    return s


def faq_ld(s):
    """FAQPage data from the FAQ accordion, so search and AI answers can quote it."""
    items = []
    for m in re.finditer(r'<details[^>]*class="e-n-accordion-item"[^>]*>(.*?)</details>', s, re.S):
        q = re.search(r'e-n-accordion-item-title-text">(.*?)</div>', m.group(1), re.S)
        a = m.group(1).split('</summary>', 1)[-1]
        q, a = strip_tags(q.group(1)) if q else '', strip_tags(a)
        if q and a and q.rstrip().endswith('?') and q not in [i['name'] for i in items]:
            items.append({'@type': 'Question', 'name': html.unescape(q),
                          'acceptedAnswer': {'@type': 'Answer', 'text': html.unescape(a)}})
    if not items:
        return s
    ld = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': items}
    return s.replace('</head>', '<script type="application/ld+json">%s</script>\n</head>' % json.dumps(ld, ensure_ascii=False), 1)


def indexable(s, url):
    r = re.search(r"<meta name=[\"']robots[\"'] content=[\"']([^\"']*)", s)
    return not (r and 'noindex' in r.group(1)) and not SITEMAP_SKIP.search(url)


TILE_NAMES = ['Cups', 'Containers', 'Foil Products', 'Napkins', 'Cutlery', 'Paper Bags', 'School Trays',
              'Register Paper', 'Toilet Tissue', 'Paper Towels', 'Can Liners', 'Gloves']


def div_span(s, start):
    """(start, end) of the <div> element that opens at `start` (end is after its </div>)."""
    depth, i = 0, start
    tag = re.compile(r'<(/?)div\b[^>]*>')
    for m in tag.finditer(s, start):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return start, m.end()
    return start, start

CUSTOMER_TILES = {
    'Wholesalers': 'Pallets of Crown PET lids stacked in the Houston warehouse',
    'Food Distributors': 'Food distributor receiving a Crown supply order',
    'Cash and Carry': 'Cash and carry store aisle stocked with food service supplies',
    'Hospitals': 'Hospital receiving a delivery of disposable supplies',
    'Schools': 'School cafeteria serving lunch with disposable trays',
    'Chain Restaurants': 'Chain restaurant staff serving guests',
    'Catering Services': 'Catering line plated for an event',
    'More Businesses': 'Assorted Crown food service packaging',
}
# the About Us grid still carried the old site's labels
CUSTOMER_LEGACY = {'Restaurants': 'Wholesalers', 'Hospitality': 'Food Distributors', 'Food and Beverage': 'Cash and Carry',
                   'Retail': 'Hospitals', 'Clean Restaurants': 'Chain Restaurants',
                   'and more businesses across various industries': 'More Businesses'}


# category page headers: (name, line, photo, alt)
CAT_HEADERS = {
    'gloves': ('Disposable Gloves', 'Nitrile, vinyl and latex gloves by the case for food service, janitorial and healthcare buyers.',
               'crown-cat-gloves', 'Cases of Crown disposable vinyl gloves stacked on pallets in the Houston warehouse'),
    'food-service-supplies': ('Food Service Supplies', 'PET and portion cups with lids, deli and take-out containers, cutlery kits, food film and paper bags.',
                              'crown-cat-food-service-supplies', 'Pallets of Crown 28 oz rectangular black containers in the Houston warehouse'),
    'paper-napkins': ('Paper Napkins', 'Interfold, tall fold, dinner, lunch and beverage napkins in bulk cases.',
                      'crown-cat-paper-napkins', 'Stacked cases of Crown white tall fold napkins'),
    'paper-supply': ('Paper Supply', 'Kitchen roll towels, C-fold towels, multi-fold and single-fold napkins.',
                     'crown-cat-paper-supply', 'Racks of Crown paper cases along a warehouse aisle'),
    'aluminum-products': ('Aluminum Products', 'Foil rolls and sheets, round and steam table pans, lids and plates.', None, None),
    'miscellaneous': ('Janitorial & Miscellaneous', 'Trash liners, poly bags, stretch film, wax and deli papers, register rolls and school trays.',
                      'crown-cat-miscellaneous', 'Pallets of can liners on warehouse racking'),
    'toilet-tissue': ('Toilet Tissue', 'Jumbo roll and individually wrapped bath tissue by the case.', None, None),
}


def cat_header(slug, count, spec=None):
    name, line, photo, alt = spec or CAT_HEADERS[slug]
    img = ('<div class="cpp-cat-hero-media"><img src="/wp-content/uploads/2026/10/%s.webp" width="900" height="600" alt="%s" '
           'fetchpriority="high" decoding="async"></div>' % (photo, html.escape(alt))) if photo else ''
    return ('<section class="cpp-cat-hero%s" data-cpp-upgrade aria-labelledby="cpp-cat-title"><div class="cpp-cat-hero-in">'
            '<div class="cpp-cat-hero-copy">'
            '<nav class="cpp-cat-crumbs" aria-label="Breadcrumb"><a href="/">Home</a><span aria-hidden="true">/</span>'
            '<a href="/products/">Products</a><span aria-hidden="true">/</span><span aria-current="page">%s</span></nav>'
            '<h1 id="cpp-cat-title">%s</h1><p class="cpp-cat-line">%s</p>'
            '<p class="cpp-cat-meta">%d products</p>' + geo.FACT_STRIP +
            '<div class="cpp-cat-actions"><a class="cpp-hbtn cpp-hbtn--main" href="/get-your-quote/">Request a Quote'
            '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg></a>'
            '<a class="cpp-hbtn cpp-hbtn--line" href="/get-your-quote/" data-price-sheet>Get the Price Sheet</a>'
            '<a class="cpp-cat-tel" href="tel:+18449000084">or call (844) 900-0084</a></div>'
            '</div>%s</div></section>') % (' cpp-cat-hero--photo' if photo else '', html.escape(name),
                                          html.escape(name if spec else 'Wholesale ' + name), html.escape(line), count, img)


def combo_header_spec(url):
    """Header text for the all-products page and multi-category filter pages, so the header
    changes in place (instead of disappearing) when a buyer adds or removes a category."""
    if url == '/products/':
        return ('All Products', 'Food service packaging, paper, foil, gloves and janitorial supplies. Filter by material or category to narrow the list.', None, None)
    m = re.match(r'^/products/product_cat-([a-z-]+-or-[a-z-]+)/$', url)
    if not m:
        return None
    names = [CAT_HEADERS[k][0] for k in m.group(1).split('-or-') if k in CAT_HEADERS]
    if len(names) < 2:
        return None
    title = ' + '.join(names) if len(names) == 2 else ', '.join(names[:-1]) + ' & ' + names[-1]
    return (title, 'Showing %d categories. Tap a category below to add or remove it.' % len(names), None, None)


def close_open_styles(s):
    """A few WordPress pages have a <style> block that is never closed (an HTML widget with custom CSS),
    so the browser treats the rest of the page - footer, scripts - as CSS. Close it where the CSS ends."""
    out, pos = [], 0
    for m in re.finditer(r'<style\b[^>]*>', s):
        if m.start() < pos:
            continue
        close = s.find('</style>', m.end())
        tag = re.search(r'\n\s*<(?!/?style\b)[a-zA-Z!/]', s[m.end():])
        if tag and (close < 0 or m.end() + tag.start() < close):
            cut = m.end() + tag.start()
            out.append(s[pos:cut] + '</style>')
            pos = cut
    out.append(s[pos:])
    return ''.join(out)


SPEC_MAP_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'spec-map.json')
SPEC_MAP = json.load(open(SPEC_MAP_PATH, encoding='utf-8')) if os.path.exists(SPEC_MAP_PATH) else {}
# Corrections confirmed by Adir on 2026-11-27, applied on top of the generated spec map (build_map.py
# regenerates spec-map.json from WordPress product data, which still has the old figures).
# (product slug, {attr: value that identifies the entry} or None for every entry, {attr: new value}, new file or None)
SPEC_OVERRIDES = [
    ('poly-bags', None, {'pack-size': '1,000/Case'}, None),
    # pallet counts from the 2026 catalog
    ('poly-bags', {'bag-size': '8" x 4" x 18"'}, {'ti-x-hi': '8 x 11', 'cases-pallets': '88'}, None),
    ('paper-boat-trays', {'tray-size-capacity': '5 lb'}, {'ti-x-hi': '8 x 5', 'cases-pallets': '40'}, None),
    ('deep-steam-table-pans', {'pan-size': 'Full Size'}, {'ti-x-hi': '6 x 5', 'cases-pallets': '30'}, None),
    # 11 more items from the 2026 catalog (food film: the catalog gives no Ti x Hi)
    ('black-hinged-containers', {'size': '8" x 8"', 'compartments': '3-Compartment'}, {'ti-x-hi': '12 x 4', 'cases-pallets': '48'}, None),
    ('black-hinged-containers', {'size': '9" x 9"', 'compartments': '1-Compartment'}, {'ti-x-hi': '10 x 4', 'cases-pallets': '40'}, None),
    ('deli-containers', {'size': '16oz'}, {'ti-x-hi': '9 x 6', 'cases-pallets': '54'}, None),
    ('deli-containers', {'size': '12oz'}, {'ti-x-hi': '9 x 6', 'cases-pallets': '54'}, None),
    ('deli-containers', {'size': '8oz'}, {'ti-x-hi': '9 x 6', 'cases-pallets': '54'}, None),
    ('deli-containers', {'size': '24oz'}, {'ti-x-hi': '9 x 5', 'cases-pallets': '45'}, None),
    # food film is King's brand (2026-12-02): new item numbers, pallet counts and spec sheets
    ('food-film', {'size': '12" x 2000\''}, {'ti-x-hi': '21 x 17', 'cases-pallets': '357'}, '12-x2000-kings-food-film-kff122000-spec-sheet.pdf'),
    ('food-film', {'size': '18" x 2000\''}, {'ti-x-hi': '63 x 4', 'cases-pallets': '252'}, '18-x2000-kings-food-film-kff182000-spec-sheet.pdf'),
    ('food-film', {'size': '24" x 2000\''}, {'ti-x-hi': '62 x 3', 'cases-pallets': '186'}, '24-x2000-kings-food-film-kff242000-spec-sheet.pdf'),
    ('pet-cups', {'size': '32oz'}, {'ti-x-hi': '9 x 3', 'cases-pallets': '27'}, None),
    ('portion-cups', {'size-oz': '1oz', 'color': 'Clear'}, {'ti-x-hi': '15 x 7', 'cases-pallets': '105'}, None),
    ('portion-cups-lids', {'size': '1oz'}, {'ti-x-hi': '15 x 7', 'cases-pallets': '105'}, None),
    ('register-roll-paper', {'roll-size': '3 1/8" x 273\''}, {'ti-x-hi': '8 x 10', 'cases-pallets': '80'}, None),
    ('stretch-film', None, {}, '18-x1000x80g-spec-sheet.pdf'),
    # napkin pallet counts from the 2026 catalog
    ('beverage-napkins', {'color': 'White'}, {'ti-x-hi': '13 x 8', 'cases-pallets': '104'}, None),
    ('interfold-napkins', {'color': 'White'}, {'ti-x-hi': '9 x 5', 'cases-pallets': '45'}, None),
    ('interfold-napkins', {'color': 'Kraft'}, {'ti-x-hi': '9 x 5', 'cases-pallets': '45'}, None),
    ('single-fold-napkins', {'napkin-type': 'Multifold'}, {'ti-x-hi': '8 x 6', 'cases-pallets': '48'}, None),
    ('single-multi-and-c-fold-napkins', {'napkin-type': 'Multifold'}, {'ti-x-hi': '8 x 6', 'cases-pallets': '48'}, None),
]
# Spec sheets for options WordPress doesn't have (added on the page by the upgrade layer).
SPEC_ADDITIONS = {
    # 5.0 mil black nitrile (2026-12-08, black_nitrile_5mil.py): pallet figures not confirmed yet ("Ask us")
    'black-nitrile-gloves': [
        {'match': {'color': 'Black', 'size': _size, 'weight': '5.0 mil', 'pack-configuration': _pack,
                   'ti-x-hi': 'Ask us', 'cases-pallets': 'Ask us'},
         'file': '5-0-mil-black-nitrile-gloves-%s-case-%s-spec-sheet.pdf' % (_pk, _code),
         'label': 'Black · 5.0 mil · %s' % _size}
        for _size, _code, _pk, _pack in [
            ('Small', 's', '10-100', '10/100 (100 gloves per box, 10 boxes per case)'),
            ('Medium', 'm', '10-100', '10/100 (100 gloves per box, 10 boxes per case)'),
            ('Large', 'l', '10-100', '10/100 (100 gloves per box, 10 boxes per case)'),
            ('Extra Large', 'xl', '10-100', '10/100 (100 gloves per box, 10 boxes per case)'),
            ('XX-Large', 'xxl', '10-90', '10/90 (90 gloves per box, 10 boxes per case)')]],
}
for _e in SPEC_MAP.get('black-nitrile-gloves', []):   # say which thickness the 3.5g sheets are for
    if _e.get('match', {}).get('weight') == '3.5g' and '3.5g' not in _e.get('label', ''):
        _e['label'] = _e['label'].replace('Black · ', 'Black · 3.5g · ')
for _slug, _adds in SPEC_ADDITIONS.items():
    _have = {_e['file'] for _e in SPEC_MAP.get(_slug, [])}
    SPEC_MAP.setdefault(_slug, []).extend(_a for _a in _adds if _a['file'] not in _have)
for _slug, _when, _set, _file in SPEC_OVERRIDES:
    for _e in SPEC_MAP.get(_slug, []):
        if _when and any(_e.get('match', {}).get(k) != v for k, v in _when.items()):
            continue
        if _e.get('match'):
            _e['match'].update(_set)
        if _file:
            _e['file'] = _file

# The same corrections in the WordPress snapshot's own copy of each product page (variation data, option
# swatches, spec tables, descriptions and FAQs). Applied to the raw pages before anything reads them.
_Q = r'(?<=[>"\';])'      # value starts right after a tag, quote or &quot;
_E = r'(?=[<"\'&])'       # ...and ends right before one
SPEC_TEXT_FIXES = {
    '/product/poly-bags/': [
        (r'(?<![\d,.])100(\\?/Case)', r'1,000\1'),
        (r'variable-item-100-case', 'variable-item-1000-case'),
        (r'(?<![\d,.])100( bags)? per case', r'1,000\1 per case'),
        # 8x4x18 pallet: 8 x 11 = 88 (2026 catalog)
        (_Q + '9 x 10' + _E, '8 x 11'), (_Q + '90' + _E, '88'),
        (r'variable-item-9-x-10\b', 'variable-item-8-x-11'), (r'variable-item-90\b', 'variable-item-88'),
    ],
    '/product/beverage-napkins/': [
        (_Q + '108' + _E, '104'), (_Q + '12 x 9' + _E, '13 x 8'), (r'variable-item-12-x-9\b', 'variable-item-13-x-8'),
    ],
    '/product/interfold-napkins/': [
        (_Q + '(?:54|72)' + _E, '45'), (_Q + '(?:9 x 6|12 x 6)' + _E, '9 x 5'),
        (r'variable-item-(?:9|12)-x-6\b', 'variable-item-9-x-5'), (r'variable-item-(?:54|72)\b', 'variable-item-45'),
    ],
    '/product/single-multi-and-c-fold-napkins/': [
        (_Q + '49' + _E, '48'), (_Q + '7 ?x ?7' + _E, '8 x 6'),
        (r'variable-item-7-x-7\b', 'variable-item-8-x-6'), (r'variable-item-49\b', 'variable-item-48'),
    ],
    '/product/single-fold-napkins/': [
        (_Q + '49' + _E, '48'), (_Q + '7 ?x ?7' + _E, '8 x 6'),
        (r'variable-item-7-x-7\b', 'variable-item-8-x-6'), (r'variable-item-49\b', 'variable-item-48'),
    ],
    # round plates are molded fiber (bagasse), not clear plastic
    # visible breadcrumb: round plates and school trays are food service items (see seo2.CAT_OVERRIDE)
    '/product/school-trays/': [
        (r'(Material</th>\s*<td class="spec-details">)Plastic(?=</td>)', r'\1Molded Fiber (Bagasse)'),
        (r'(&quot;Material&quot;,&quot;details&quot;:&quot;)Plastic(?=&quot;)', r'\1Molded Fiber (Bagasse)'),
        (r'(<nav class="woocommerce-breadcrumb".*?)product_cat-miscellaneous/index\.html">Miscellaneous<',
         r'\1product_cat-food-service-supplies/index.html">Food Service Supplies<'),
    ],
    '/product/round-plates/': [
        (r'(<nav class="woocommerce-breadcrumb".*?)product_cat-aluminum-products/index\.html">Aluminum Products<',
         r'\1product_cat-food-service-supplies/index.html">Food Service Supplies<'),
        (r'(Material</th>\s*<td class="spec-details">)Plastic(?=</td>)', r'\1Molded Fiber (Bagasse)'),
        (r'<tr>\s*<th class="spec-feature">Color</th>\s*<td class="spec-details">Clear</td>\s*</tr>', ''),
        (r'(&quot;Material&quot;,&quot;details&quot;:&quot;)Plastic(?=&quot;)', r'\1Molded Fiber (Bagasse)'),
        (r'\{&quot;feature&quot;:&quot;Color&quot;,&quot;details&quot;:&quot;Clear&quot;\},?', ''),
    ],
}


# One variation of a WooCommerce product changes while its siblings keep the old value (the 5 lb boat
# tray shares 9 x 7 / 63 with the 1-3 lb trays). Edit that variation's data, its per-variation spec
# table, and the option lists: add the new value as an option, and drop the old one if nothing uses it.
# (url, {attribute: value} picks the variation, {attribute: new value}, label shown in its spec table's Sizes row)
VARIANT_FIXES = [
    ('/product/paper-boat-trays/', {'tray-size-capacity': '5 lb'}, {'ti-x-hi': '8 x 5', 'cases-pallets': '40'}, '5 lb'),
    ('/product/deep-steam-table-pans/', {'pan-size': 'Full Size'}, {'ti-x-hi': '6 x 5', 'cases-pallets': '30'}, 'Full Size'),
    ('/product/black-hinged-containers/', {'size': '8" x 8"', 'compartments': '3-Compartment'}, {'ti-x-hi': '12 x 4', 'cases-pallets': '48'}, '8" x 8"'),
    ('/product/black-hinged-containers/', {'size': '9" x 9"', 'compartments': '1-Compartment'}, {'ti-x-hi': '10 x 4', 'cases-pallets': '40'}, '9" x 9"'),
    ('/product/deli-containers/', {'size': '16oz'}, {'ti-x-hi': '9 x 6', 'cases-pallets': '54'}, '16oz'),
    ('/product/deli-containers/', {'size': '12oz'}, {'ti-x-hi': '9 x 6', 'cases-pallets': '54'}, '12oz'),
    ('/product/deli-containers/', {'size': '8oz'}, {'ti-x-hi': '9 x 6', 'cases-pallets': '54'}, '8oz'),
    ('/product/deli-containers/', {'size': '24oz'}, {'ti-x-hi': '9 x 5', 'cases-pallets': '45'}, '24oz'),
    ('/product/food-film/', {'size': '12" x 2000\''}, {'ti-x-hi': '21 x 17', 'cases-pallets': '357'}, '12&quot;x2000&#039;'),
    ('/product/food-film/', {'size': '18" x 2000\''}, {'ti-x-hi': '63 x 4', 'cases-pallets': '252'}, '18&quot;x2000&#039;'),
    ('/product/food-film/', {'size': '24" x 2000\''}, {'ti-x-hi': '62 x 3', 'cases-pallets': '186'}, '24&quot;x2000&#039;'),
    ('/product/pet-cups/', {'size': '32oz'}, {'ti-x-hi': '9 x 3', 'cases-pallets': '27'}, '32oz'),
    ('/product/portion-cups/', {'size-oz': '1oz', 'color': 'Clear'}, {'ti-x-hi': '15 x 7', 'cases-pallets': '105'}, '1oz'),
    ('/product/portion-cups-lids/', {'size': '1oz'}, {'ti-x-hi': '15 x 7', 'cases-pallets': '105'}, '1oz'),
    ('/product/register-roll-paper/', {'roll-size': '3 1/8" x 273\''}, {'ti-x-hi': '8 x 10', 'cases-pallets': '80'}, '3 1/8&quot; x273&#039;'),
]
_SPEC_FEATURE = {'ti-x-hi': ('Ti x Hi', 'Ti X Hi'), 'cases-pallets': ('Cases/Pallets', 'Cases / Pallets')}


def _opt_slug(v):
    return re.sub(r'[^a-z0-9]+', '-', v.lower()).strip('-')


def fix_variant(s, when, changes, size_label):
    olds = {}

    def fix_json(m):
        vs = json.loads(html.unescape(m.group(1)))
        for v in vs:
            a = v.get('attributes', {})
            if all(a.get('attribute_' + k) == val for k, val in when.items()):
                for k, new in changes.items():
                    olds[k] = a.get('attribute_' + k)
                    olds[k + ':had'] = any(w is not v and w.get('attributes', {}).get('attribute_' + k) == new for w in vs)
                    a['attribute_' + k] = new
                    for sp in v.get('specifications') or []:
                        if sp.get('feature') in _SPEC_FEATURE.get(k, ()):
                            sp['details'] = new
        for k in changes:
            olds.setdefault(k + ':kept', any(v.get('attributes', {}).get('attribute_' + k) == olds.get(k) for v in vs))
        return 'data-product_variations="%s"' % html.escape(json.dumps(vs).replace('/', '\\/'), quote=True)
    s = re.sub(r'data-product_variations="([^"]*)"', fix_json, s)

    for k, new in changes.items():
        old = olds.get(k)
        if not old or old == new:
            continue
        keep = olds.get(k + ':kept')
        had = olds.get(k + ':had')   # a sibling variation already offers the new value
        an = 'attribute_' + k

        def swap(el, keep=keep, had=had, old=old, new=new):
            if had:
                return el if keep else ''
            el2 = el.replace('variable-item-%s ' % _opt_slug(old), 'variable-item-%s ' % _opt_slug(new))
            el2 = re.sub(r'(?<=[>"\'])%s(?=[<"\'])' % re.escape(old), new, el2)
            return el + el2 if keep else el2

        def in_select(m):
            return re.sub(r'<option value="%s" >%s</option>' % (re.escape(old), re.escape(old)), lambda o: swap(o.group(0)), m.group(0))
        s = re.sub(r'<select[^>]*name="%s".*?</select>' % an, in_select, s, flags=re.S)

        def values(m):
            vals = json.loads(html.unescape(m.group(2)))
            if had:
                vals = vals if keep else [x for x in vals if x != old]
            else:
                vals = (vals + [new]) if keep else [new if x == old else x for x in vals]
            return m.group(1) + html.escape(json.dumps(vals).replace('/', '\\/'), quote=True) + m.group(3)
        s = re.sub(r'(data-attribute_name="%s" data-attribute_values=")([^"]*)(")' % an, values, s)
        s = re.sub(r'<li [^>]*data-attribute_name="%s"[^>]*data-value="%s".*?</li>' % (an, re.escape(old)),
                   lambda m: swap(m.group(0)), s, flags=re.S)

        def in_cfvsw(m):
            return re.sub(r"<div class='cfvsw-swatches-option[^']*' data-slug='%s'.*?</div></div>" % re.escape(old),
                          lambda o: swap(o.group(0)), m.group(0), flags=re.S)
        s = re.sub(r"<div class='cfvsw-swatches-container[^']*' swatches-attr='%s'>.*?</div></div></div>" % an, in_cfvsw, s, flags=re.S)

    # the static spec table WordPress printed for this variation
    def table(m):
        t = m.group(0)
        if not re.search(r'<td class="spec-details">%s</td>' % re.escape(size_label), t):
            return t
        for k, new in changes.items():
            for feat in _SPEC_FEATURE.get(k, ()):
                t = re.sub(r'(<th class="spec-feature">%s</th>\s*<td class="spec-details">)[^<]*(</td>)' % re.escape(feat), r'\g<1>%s\2' % new, t)
        return t
    s = re.sub(r'<table[^>]*>(?:(?!</table>).)*?spec-feature(?:(?!</table>).)*</table>', table, s, flags=re.S)
    return s


# Food film is sold under the King's brand (2026-12-02). WordPress still has the old green "Cling Film"
# box photos, FF item numbers and no brand or temperature rating, so the snapshot is corrected here.
KINGS_FF = {  # size -> (item #, photo file stem on the page)
    '12" x 2000\'': ('KFF122000', 'Kings-Food-Film-12x2000'),
    '18" x 2000\'': ('KFF182000', 'Kings-Food-Film-18x2000'),
    '24" x 2000\'': ('KFF242000', 'Kings-Food-Film-24x2000'),
}
KINGS_FF_ROWS = [('Brand', "King's"), ('Temperature Range', '0°F (-18°C) to 150°F (66°C)')]


def kings_food_film_photos():
    """King's box photos under NEW file names in uploads/2026/12 (photos are cached for a week, so reusing
    the old names would keep the green box on screen), and every page pointed at them: the 12" box leads
    the page and the product grids, 18"/24" show when that size is picked. The roll photo that led the
    gallery moves into the old 12" box slot, so the gallery keeps one roll shot and no duplicate."""
    src = os.path.join(ASSETS, 'kings-food-film')
    up = os.path.join(SITE, 'wp-content', 'uploads')
    if not os.path.isdir(src) or not os.path.isdir(os.path.join(up, '2026', '02')):
        return
    dst = os.path.join(up, '2026', '12')
    os.makedirs(dst, exist_ok=True)
    for name in os.listdir(src):
        shutil.copy(os.path.join(src, name), os.path.join(dst, name))
    old = os.path.join(up, '2026', '02')
    for name in os.listdir(old):     # the roll photo, renamed with it
        if name.startswith('Food_Film_Product-12x2000-1'):
            shutil.copy(os.path.join(old, name), os.path.join(dst, name.replace('Food_Film_Product-12x2000-1', 'Food-Film-Roll-12x2000')))
    n = kings_food_film_refs()
    print("king's food film photos: %d files point at the new photos" % n)


# category bar (Best Sellers ... Deli Containers): its items carry WordPress menu-item classes
_KFF_MENU_RE = re.compile(r'(<li class="[^"]*menu-item-11013[^"]*">\s*<a href="([^"]*?)deli-containers/(?:index\.html)?"([^>]*)>Deli Containers</a>\s*</li>)(?!\s*<li[^>]*>\s*<a href="[^"]*food-film/)')
# Products dropdown, Miscellaneous column (with the other wraps), desktop and phone
_KFF_SUB_RE = re.compile(r'<li><a href="([^"]*?)stretch-film/((?:index\.html)?)">Stretch Film</a></li>(?!<li><a href="[^"]*food-film/)')
_KFF_CARD_RE = re.compile(r'<div class="product-card">\s*<a href="(?:\.\./)*product/stretch-film/(?:index\.html)?">.*?</a>\s*</div>', re.S)
_KFF_FF_CARD_RE = re.compile(r'<div class="product-card">\s*<a href="(?:\.\./)*product/food-film/(?:index\.html)?">.*?</a>\s*</div>', re.S)


def kings_food_film_menu():
    """Food Film in the top category bar and in the Products dropdown's Miscellaneous column on every
    page, and a Food Film card after Stretch Film on the Miscellaneous page. Safe to run twice."""
    changed = 0
    ff_card = None
    fss = os.path.join(SITE, 'products', 'product_cat-food-service-supplies', 'index.html')
    if os.path.exists(fss):
        m = _KFF_FF_CARD_RE.search(open(fss, encoding='utf-8').read())
        ff_card = m.group(0) if m else None
    for root, _, files in os.walk(SITE):
        for f in files:
            if not f.endswith('.html'):
                continue
            p = os.path.join(root, f)
            try:
                s = open(p, encoding='utf-8').read()
            except (UnicodeDecodeError, OSError):
                continue
            if 'Deli Containers</a>' not in s and 'Stretch Film</a>' not in s:
                continue
            s2 = _KFF_MENU_RE.sub(lambda m: m.group(1) + m.group(1).replace('deli-containers/', 'food-film/').replace(
                '>Deli Containers<', '>Food Film<').replace('menu-item-11013', 'menu-item-food-film'), s)
            s2 = _KFF_SUB_RE.sub(lambda m: m.group(0) + '<li><a href="%sfood-film/%s">Food Film</a></li>' % (m.group(1), m.group(2)), s2)
            if ff_card and os.path.join('product_cat-miscellaneous', 'index.html') in p and not _KFF_FF_CARD_RE.search(s2):
                s2 = _KFF_CARD_RE.sub(lambda m: m.group(0) + '\n                ' + ff_card, s2, count=1)
            if s2 != s:
                open(p, 'w', encoding='utf-8').write(s2)
                changed += 1
    return changed


_KFF_STEMS = {
    'Food_Film_Product-12x2000-1': 'Kings-Food-Film-12x2000',
    'Food_Film-12x2000-1': 'Food-Film-Roll-12x2000',
    'Food_Film-18x2000-1': 'Kings-Food-Film-18x2000',
    'Food_Film-24x2000-1': 'Kings-Food-Film-24x2000',
    '12x2000_-Food-Film': '12x2000-kings',
    '18x2000_-Food-Film': '18x2000-kings',
    '24x2000_-Food-Film': '24x2000-kings',
}
_KFF_RE = re.compile(r'(uploads(\\?/))2026\2(?:02)\2(%s)(?=[-.])' % '|'.join(re.escape(k) for k in _KFF_STEMS))


def kings_food_film_refs():
    """Point every reference to the old food film photos (src, srcset, data-*, JSON with \\/ slashes) at
    uploads/2026/12. The new names never match the old ones, so running it twice changes nothing."""
    changed = 0
    for root, _, files in os.walk(SITE):
        for f in files:
            if not f.endswith(('.html', '.json', '.xml', '.txt', '.js')):
                continue
            p = os.path.join(root, f)
            try:
                s = open(p, encoding='utf-8').read()
            except (UnicodeDecodeError, OSError):
                continue
            if 'Food' not in s and 'food' not in s:
                continue
            s2 = _KFF_RE.sub(lambda m: m.group(1) + '2026' + m.group(2) + '12' + m.group(2) + _KFF_STEMS[m.group(3)], s)
            if s2 != s:
                open(p, 'w', encoding='utf-8').write(s2)
                changed += 1
    return changed


def kings_food_film_page(s):
    """Item numbers, per-size photos, brand and temperature rows on /product/food-film/ (the brand in Google's
    product data is set in seo2.BRANDS)."""
    def fix_json(m):
        vs = json.loads(html.unescape(m.group(1)))
        for v in vs:
            size = v.get('attributes', {}).get('attribute_size')
            if size not in KINGS_FF:
                raise RuntimeError("king's food film: unknown size %r" % size)
            sku, stem = KINGS_FF[size]
            v['sku'] = sku
            if stem != 'Kings-Food-Film-12x2000':   # photo refs already moved to the new names
                v['image'] = json.loads(json.dumps(v['image']).replace('Kings-Food-Film-12x2000', stem))
                v['variation_gallery_images'] = [g for g in v.get('variation_gallery_images') or []
                                                 if 'Kings-Food-Film-12x2000' not in json.dumps(g)]
            sp = [x for x in (v.get('specifications') or []) if x.get('feature') not in dict(KINGS_FF_ROWS)]
            at = next((i for i, x in enumerate(sp) if x.get('feature') == 'Storage'), len(sp))
            sp.insert(at, {'feature': KINGS_FF_ROWS[1][0], 'details': KINGS_FF_ROWS[1][1]})
            sp.insert(0, {'feature': KINGS_FF_ROWS[0][0], 'details': KINGS_FF_ROWS[0][1]})
            v['specifications'] = sp
        return 'data-product_variations="%s"' % html.escape(json.dumps(vs).replace('/', '\\/'), quote=True)
    s, n = re.subn(r'data-product_variations="([^"]*)"', fix_json, s)
    if n != 1:
        raise RuntimeError("king's food film: variation data not found")

    def row(feat, val):
        return '<tr><th class="spec-feature">%s</th><td class="spec-details">%s</td></tr>' % (html.escape(feat), html.escape(val))
    s, a = re.subn(r'(<tr>\s*<th class="spec-feature">Material</th>)', lambda m: row(*KINGS_FF_ROWS[0]) + m.group(1), s)
    s, b = re.subn(r'(<tr>\s*<th class="spec-feature">Storage</th>)', lambda m: row(*KINGS_FF_ROWS[1]) + m.group(1), s)
    if not (a and b):
        raise RuntimeError("king's food film: spec rows not found (%d %d)" % (a, b))   # brand markup: seo2.BRANDS
    return s


def fix_spec_text():
    p = os.path.join(SITE, black_nitrile_5mil.URL.strip('/'), 'index.html')
    if os.path.exists(p):
        s = open(p, encoding='utf-8', errors='ignore').read()
        open(p, 'w', encoding='utf-8').write(black_nitrile_5mil.page(s))
        print('black nitrile: 5 mil options added')
    p = os.path.join(SITE, 'product', 'food-film', 'index.html')
    if os.path.exists(p):
        s = open(p, encoding='utf-8', errors='ignore').read()
        open(p, 'w', encoding='utf-8').write(kings_food_film_page(s))
        print("king's food film: page updated")
    for url, when, changes, label in VARIANT_FIXES:
        p = os.path.join(SITE, url.strip('/'), 'index.html')
        if os.path.exists(p):
            s = open(p, encoding='utf-8', errors='ignore').read()
            s2 = fix_variant(s, when, changes, label)
            open(p, 'w', encoding='utf-8').write(s2)
            print('variant fix: %s %s' % (url, 'changed' if s2 != s else 'unchanged'))

    for url, rules in SPEC_TEXT_FIXES.items():
        p = os.path.join(SITE, url.strip('/'), 'index.html')
        if not os.path.exists(p):
            continue
        s = open(p, encoding='utf-8', errors='ignore').read()
        n = 0
        for pat, rep in rules:
            s, k = re.subn(pat, rep, s)
            n += k
        open(p, 'w', encoding='utf-8').write(s)
        print('spec text fixes: %s (%d)' % (url, n))


def spec_script(url):
    """Per-product list of spec sheet PDFs for upgrade.js (matched to the size/option picked)."""
    m = re.match(r'^/product/([a-z0-9-]+)/$', url)
    entries = SPEC_MAP.get(m.group(1)) if m else None
    if not entries:
        return ''
    data = [{'match': e['match'], 'url': '/spec-sheets/' + e['file'], 'label': e['label']} for e in entries]
    return '<script>window.CPP_SPECS=%s;</script>' % json.dumps(data, ensure_ascii=False).replace('</', '<\\/')


_FAKE_IMAGES = None


def fake_images():
    """Image files the mirror saved as web pages (the server returned an HTML page instead of the picture)."""
    global _FAKE_IMAGES
    if _FAKE_IMAGES is None:
        _FAKE_IMAGES = set()
        up = os.path.join(SITE, 'wp-content', 'uploads')
        for d, _, names in os.walk(up):
            for n in names:
                if not re.search(r'\.(png|jpe?g|gif|webp)$', n, re.I):
                    continue
                p = os.path.join(d, n)
                try:
                    with open(p, 'rb') as fh:
                        head = fh.read(64).lstrip().lower()
                except OSError:
                    continue
                if head.startswith(b'<!doctype html') or head.startswith(b'<html'):
                    _FAKE_IMAGES.add('/' + os.path.relpath(p, SITE).replace(os.sep, '/'))
    return _FAKE_IMAGES


def image_ok(url):
    if not isinstance(url, str):
        return True
    m = re.match(r'^(?:https?://(?:www\.)?crownplasticandpaper\.com)?(/wp-content/[^?#]+)$', url)
    if not m:
        return True
    path = m.group(1)
    return path not in fake_images() and os.path.exists(os.path.join(SITE, path.lstrip('/')))


def prune_ld_images(s):
    """Structured data must not point Google at images that are missing or not images."""
    def clean(node):
        if isinstance(node, list):
            out = []
            for x in node:
                if isinstance(x, str) and not image_ok(x):
                    continue
                if isinstance(x, dict) and x.get('@type') == 'ImageObject' and not image_ok(x.get('contentUrl') or x.get('url')):
                    continue
                out.append(clean(x))
            return out
        if isinstance(node, dict):
            out = {}
            for k, v in node.items():
                if k in ('image', 'logo', 'thumbnailUrl', 'contentUrl', 'url') and isinstance(v, str) and not image_ok(v) and re.search(r'\.(png|jpe?g|gif|webp)$', v, re.I):
                    continue
                out[k] = clean(v)
            return out
        return node

    def repl(m):
        try:
            data = json.loads(m.group(2))
        except ValueError:
            return m.group(0)
        new = clean(data)
        if new == data:
            return m.group(0)
        return m.group(1) + json.dumps(new, ensure_ascii=False) + m.group(3)
    return re.sub(r'(<script type="application/ld\+json"[^>]*>)(.*?)(</script>)', repl, s, flags=re.S)


def render_location(shell, url, title, desc, body):
    """Put a location page into a finished page's header/footer shell."""
    m = re.search(r'<div id="content"[^>]*>', shell)
    start = m.start()
    end = div_span(shell, start)[1]
    strip_ld = lambda x: re.sub(r'<script type="application/ld\+json"[^>]*>.*?</script>\s*', '', x, flags=re.S)
    page = strip_ld(shell[:m.end()]) + body + '</div>' + strip_ld(shell[end:])
    page = geo.org_ld(page)
    page = re.sub(r'<title>.*?</title>', '<title>%s</title>' % html.escape(title), page, count=1, flags=re.S)
    page = re.sub(r'<meta name="description" content="[^"]*"', '<meta name="description" content="%s"' % html.escape(desc), page, count=1)
    for prop, val in (('og:title', title), ('og:description', desc), ('og:url', ORIGIN + url)):
        page = re.sub(r'<meta property="%s" content="[^"]*"' % prop, '<meta property="%s" content="%s"' % (prop, html.escape(val)), page, count=1)
    page = re.sub(r'<meta name="twitter:(title|description)" content="[^"]*"',
                  lambda k: '<meta name="twitter:%s" content="%s"' % (k.group(1), html.escape(title if k.group(1) == 'title' else desc)), page)
    page = re.sub(r'<link rel="canonical" href="[^"]*"', '<link rel="canonical" href="%s"' % (ORIGIN + url), page, count=1)
    page = set_robots(page, INDEX_ROBOTS)
    page = re.sub(r'<meta property="og:type" content="[^"]*"', '<meta property="og:type" content="website"', page, count=1)
    page = re.sub(r'<meta property="article:[^>]*>\s*', '', page)
    # the shell comes from /faqs/ (one level deep): its "../x" links mean "/x" from any depth
    page = re.sub(r'(?<=["\'(\s,=])\.\./(?!\.\./)', '/', page)
    page = page.replace('href="./#"', 'href="#"')
    return seo2.fix_images(seo2.faqs(page, url, SPEC_MAP), url, SITE)


def filter_combo(s, url):
    """Multi-category filter pages (/products/product_cat-a-or-b/) were saved with every
    category on them: keep only the categories in the URL."""
    m = re.match(r'^/products/product_cat-([a-z-]+-or-[a-z-]+)/$', url)
    if not m:
        return s
    wanted = {w.replace('-', ' ').title() for w in m.group(1).split('-or-')}
    out, pos = [], 0
    for t in re.finditer(r'<h2 class="ts-category-title">([^<]*)</h2>', s):
        g = s.find('<div class="ts-category-product-grid"', t.end())
        if g < 0 or g - t.end() > 200:
            continue
        end = div_span(s, g)[1]
        if html.unescape(t.group(1)).strip().title() not in wanted:
            out.append(s[pos:t.start()])
            pos = end
    out.append(s[pos:])
    return ''.join(out)


def section_span(s, el_id):
    m = re.search(r'<div class="elementor-element elementor-element-%s ' % el_id, s)
    return div_span(s, m.start()) if m else None


HOME_FAQ = ['How can I place an order?', 'Do you offer bulk pricing?', 'Do you supply eco-friendly or compostable products?',
            'Where do you deliver?', 'How long does delivery take?', 'Do you offer credit terms?']
BEST_SELLERS = ['pet-cups', 'portion-cups', 'deli-containers', 'round-foil-pans', 'blue-nitrile-gloves', 'paper-bags',
                'dinner-napkins', 'trash-liners']


def home_faq(s):
    items = []
    for m in re.finditer(r'<details[^>]*class="e-n-accordion-item"[^>]*>(.*?)</details>', s, re.S):
        q = re.search(r'e-n-accordion-item-title-text">(.*?)</div>', m.group(1), re.S)
        q = strip_tags(q.group(1)) if q else ''
        if q in HOME_FAQ and q not in [x[0] for x in items]:
            items.append((q, strip_tags(m.group(1).split('</summary>', 1)[-1])))
    items.sort(key=lambda x: HOME_FAQ.index(x[0]))
    rows = ''.join('<details class="cpp-faq-item"%s><summary>%s<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></summary><p>%s</p></details>'
                   % (' open' if i == 0 else '', html.escape(html.unescape(q)), html.escape(html.unescape(a))) for i, (q, a) in enumerate(items))
    data = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': html.unescape(q), 'acceptedAnswer': {'@type': 'Answer', 'text': html.unescape(a)}} for q, a in items]}
    rows += geo.ld(data)
    return ('<section class="cpp-faq" data-cpp-upgrade aria-labelledby="cpp-faq-title"><div class="cpp-wrap">'
            '<h2 id="cpp-faq-title">Frequently Asked Questions</h2>'
            '<p class="cpp-faq-lead">' + html.escape(geo.QUICK_ANSWER) + '</p><div class="cpp-faq-list">%s</div>'
            '<p class="cpp-faq-more"><a href="/faqs/">See all questions<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg></a></p>'
            '</div></section>') % rows


def rebrand(s):
    """This is Crown's site: replace the AR Unlimited Supply name (titles, Google data, text)."""
    # leftovers the exact-case replace missed: a WordPress CSS comment and lower-case
    # mentions in the credit-application terms
    s = s.replace('/* ar unlimited supply product Details icon list */', '/* product Details icon list */')
    s = re.sub(r'\bAR unlimited supply\b', html.escape(BRAND_NEW), s)
    s = re.sub(r'\bapproved by AR unlimited\.', 'approved by ' + html.escape(BRAND_NEW) + '.', s)
    if BRAND_OLD not in s:
        return s
    # JSON-LD is JSON, not HTML: a literal "&" there.
    s = LDJSON_RE.sub(lambda m: m.group(1) + m.group(2).replace(BRAND_OLD, BRAND_NEW) + m.group(3), s)
    return s.replace(BRAND_OLD, html.escape(BRAND_NEW))


def fix_ldjson(s):
    """Google structured data: remove /* comments */ (invalid JSON, the aluminum product
    pages had them) and turn root-relative URLs back into absolute ones."""
    def fix(m):
        body = re.sub(r'/\*.*?\*/', '', m.group(2), flags=re.S)
        body = re.sub(r'((?:[:\[,])\s*)"/(?!/)', r'\1"' + ORIGIN + '/', body)
        return m.group(1) + body + m.group(3)
    return LDJSON_RE.sub(fix, s)


def strip_tags(s):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', s)).strip()


def rel_prefix(path):
    depth = os.path.relpath(path, SITE).count(os.sep)
    return '../' * depth


def page_url(path):
    rel = os.path.relpath(path, SITE).replace(os.sep, '/')
    if rel == 'index.html':
        return '/'
    if rel.endswith('/index.html'):
        return '/' + rel[:-len('index.html')]
    return '/' + rel


# Links that were left as "#" in WordPress (blog keywords, a hidden old footer): give them
# real destinations. Internal links from articles to products also help search engines.
DEAD_LINKS = {
    'disposable napkins': '/products/product_cat-paper-napkins/',
    'wholesale food packaging': '/products/',
    'takeout bags for restaurants': '/product/paper-bags/',
    'disposable tableware': '/product/round-plates/',
    'food storage bags for restaurants': '/product/poly-bags/',
    'wholesale distribution': '/business-partnership/',
    'disposable portion cups': '/product/portion-cups/',
    'food delivery packaging': '/products/product_cat-food-service-supplies/',
    'international sourcing': '/about-us/',
    'tamper evident food packaging': '/product/deli-containers/',
    'contact us': '/contact-us/',
    'request a quote': '/get-your-quote/',
    'browse products': '/products/',
    'products': '/products/',
    'privacy policy': '/privacy-policy/',
    'terms &amp; conditions': '/terms-conditions/',
    'accessibility statement': '/accessibility-statement/',
    'do not sell my personal information': '/do-not-sell-my-personal-information/',
}


WP_HEAD_DEAD = re.compile(r"""<link\b(?=[^>]*(?:application/rss\+xml|json\+oembed|xml\+oembed|api\.w\.org|href=["']/wp-json|rel=["'](?:shortlink|EditURI|wlwmanifest|pingback)["']))[^>]*>\s*""", re.I)


# Send visitors who reach the Vercel production alias to the real domain (vercel.json host redirects
# do not fire for *.vercel.app on this project). Preview URLs are left alone.
HOST_GUARD = ('<script>(function(h){if(h==="crownplasticandpaper-topaz.vercel.app"||h==="crownplasticandpaper.vercel.app")'
              'location.replace("https://crownplasticandpaper.com"+location.pathname+location.search+location.hash)})(location.hostname)</script>')


def strip_wp_head(s):
    """Static snapshot has no feeds, oEmbed or REST API: drop head links that would 404."""
    return WP_HEAD_DEAD.sub('', s)


def fix_dead_links(s):
    def repl(m):
        text = re.sub(r'<[^>]+>|\s+', ' ', m.group(3)).strip().lower()
        target = DEAD_LINKS.get(text)
        return m.group(1) + target + m.group(2) + m.group(3) + '</a>' if target else m.group(0)
    s = re.sub(r'(<a [^>]*href=")#("[^>]*>)(.{1,2500}?)</a>', repl, s, flags=re.S)
    # the header logo linked to "#" on many pages: it goes home
    return re.sub(r'(data-widget_type="theme-site-logo\.default">\s*<a href=")#(")', r'\1/\2', s)


# WordPress "#" placeholders and self-links were saved as "index.html#" / "index.html" and end up
# as "./#" and "./". On the FAQs page (the shell every location, guide, industry and catalog page
# is built from) that turned the menu and footer into links back to the same page. Point them at
# the real pages by link text; any leftover "./#" becomes a plain "#".
SELF_LINK_TARGETS = {
    'about': '/about-us/', 'about us': '/about-us/',
    'bulk & wholesale orders': '/get-your-quote/', 'bulk &#038; wholesale orders': '/get-your-quote/',
    'food service supplies': '/products/product_cat-food-service-supplies/',
    'aluminum products': '/products/product_cat-aluminum-products/',
    'paper napkins': '/products/product_cat-paper-napkins/',
    'paper supply': '/products/product_cat-paper-supply/',
    'toilet tissue': '/products/product_cat-toilet-tissue/',
    'gloves': '/products/product_cat-gloves/', 'disposable gloves': '/products/product_cat-gloves/',
    'miscellaneous': '/products/product_cat-miscellaneous/',
    'janitorial & miscellaneous': '/products/product_cat-miscellaneous/',
    'products': '/products/', 'all products': '/products/',
    'faqs': '/faqs/', 'contact us': '/contact-us/', 'login': '/contact-us/',
    'customer support': '/contact-us/', 'business inquiries': '/contact-us/',
    'get your quote': '/get-your-quote/', 'get a quote': '/get-your-quote/',
    'privacy policy': '/privacy-policy/', 'terms & conditions': '/terms-conditions/',
    'terms &amp; conditions': '/terms-conditions/', 'accessibility statement': '/accessibility-statement/',
    'do not sell my personal information': '/do-not-sell-my-personal-information/',
    'home': '/', 'catalog': CATALOG, 'blog': '/blog/', 'latest insights': '/blog/',
}


def fix_self_links(s):
    def repl(m):
        text = html.unescape(re.sub(r'<[^>]+>|\s+', ' ', m.group(4))).strip().lower()
        target = SELF_LINK_TARGETS.get(text) or SELF_LINK_TARGETS.get(text.replace('&', '&amp;'))
        if target:
            return m.group(1) + target + m.group(3) + m.group(4) + '</a>'
        if m.group(2) == './#':
            return m.group(1) + '#' + m.group(3) + m.group(4) + '</a>'
        return m.group(0)
    return re.sub(r'(<a\b[^>]*?href=")(\./#?)("[^>]*>)(.{0,2500}?)</a>', repl, s, flags=re.S)


# Blog cards linked to WordPress draft/short URLs (?p=ID), saved as "index.html@p=ID.html".
# Those copies are stale, and the live server sent them to the homepage. Link the real articles.
ARTICLE_IDS = {
    '11285': 'why-bulk-purchasing-saves-money-for-food-businesses',
    '11287': 'choosing-the-right-food-packaging-for-your-business',
    '12260': 'ways-high-quality-packaging-can-improve-customer-retention-for-restaurants',
    '12273': 'choosing-the-right-register-rolls-for-retail-and-hospitality-businesses',
    '12282': 'expanding-your-business-through-strategic-international-sourcing',
    '12290': 'the-future-of-wholesale-distribution-in-a-competitive-marketplace',
    '12321': 'best-practices-for-selecting-products-for-wholesale-distribution',
    '12328': 'cost-effective-dinner-napkin-solutions-for-restaurants-and-catering-businesses',
    '12329': 'cost-effective-dinner-napkin-solutions-for-restaurants-and-catering-businesses',
    '12330': 'cost-effective-dinner-napkin-solutions-for-restaurants-and-catering-businesses',
    '12331': 'how-wholesale-food-packaging-helps-restaurants-reduce-operating-costs',
    '12332': 'how-wholesale-food-packaging-helps-restaurants-reduce-operating-costs',
    '12339': 'a-complete-guide-to-choosing-the-right-takeout-bags-for-food-businesses',
    '12345': 'how-to-keep-hot-and-cold-foods-at-the-right-temperature-during-delivery',
    '12346': 'how-to-choose-the-right-portion-cups-for-sauces-dressings-and-condiments',
    '12347': 'the-ultimate-guide-to-disposable-tableware-for-catering-companies',
    '12351': 'how-to-select-the-right-food-storage-bags-for-commercial-kitchens',
    '12352': 'why-tamper-evident-packaging-matters-for-restaurant-delivery-orders',
}


def fix_article_links(s):
    def repl(m):
        slug = ARTICLE_IDS.get(m.group(1))
        return 'href="/%s/"' % slug if slug else 'href="/blog/"'
    return re.sub(r'href="(?:\.\./|\./|/)*index\.html@p=(\d+)\.html"', repl, s)


def remove_div(s, marker):
    """Remove every <div> whose opening tag contains `marker`, with everything inside it."""
    while True:
        i = s.find(marker)
        if i < 0:
            return s
        start = s.rfind('<div', 0, i)
        if start < 0 or s.find('>', start) < i:
            return s
        depth, pos = 0, start
        for m in re.finditer(r'<div\b|</div>', s[start:]):
            depth += 1 if m.group(0) == '<div' else -1
            if depth == 0:
                pos = start + m.end()
                break
        else:
            return s
        s = s[:start] + s[pos:]


# The homepage "What Our Customers Say" slider used placeholder testimonials, not real customers:
# take it out until real reviews replace it.
TESTIMONIAL_BLOCKS = ('elementor-element-39b69fe ', 'data-elementor-id="4381"')


def fix_placeholders(s):
    def repl(m):
        prefix = m.group(1)
        frag = m.group(2) or ''
        if len(frag) > 1:  # a real in-page anchor such as the skip link's #content
            return 'href="%s"' % frag
        tail = s[m.end():m.end() + 900]
        text = strip_tags(tail.split('</a>', 1)[0].split('>', 1)[-1]).lower()
        if 'catalog' in text:
            return 'href="%s"' % CATALOG
        if text == 'home':  # product-page breadcrumb
            return 'href="/"'
        for key, target in PLACEHOLDER_TARGETS.items():
            if text.startswith(key):
                return 'href="/%s"' % target
        return 'href="#"' if frag == '#' else 'href="/"'  # the logo and other bare links go home
    s = PLACEHOLDER_RE.sub(repl, s)
    s = SEARCH_ACTION_RE.sub('action="/products/"', s)
    # anything the mirror still pointed at its {{data.*}} template stubs goes home
    s = re.sub(r'href="(?:https?://[^"]*)?[^"]*\{\{data\.[^"]*"', 'href="/"', s)
    return s


def nice_alt(m):
    attr, val = m.group(1), m.group(2)
    v = val
    if re.match(r'^(icn|element|ic|icon)[_-]', v, re.I):
        return '%s=""' % attr
    if re.match(r'^img[_-]', v, re.I):
        v = re.sub(r'^img[_-]+', '', v, flags=re.I)
        v = re.sub(r'^(crown|arus?|aru|home|blog|post|our[_ -]customers)[_-]+', '', v, flags=re.I)
        v = re.sub(r'^(crown|arus?|aru|home|blog|post|our[_ -]customers)[_-]+', '', v, flags=re.I)
        v = re.sub(r'[_-]+', ' ', v)
        v = re.sub(r'\b(Raw|new|copy space|\d+)$', '', v, flags=re.I).strip()
        return '%s="%s"' % (attr, html.escape(v[:1].upper() + v[1:], quote=True))
    return m.group(0)


def webp_swap(s, page_dir):
    """Point img/srcset/background URLs at the .webp sibling when one exists."""
    def swap_url(u):
        base = u.split('?')[0].split('#')[0]
        if not re.search(r'\.(png|jpe?g)$', base, re.I):
            return u
        if base.startswith('/'):
            fs = os.path.join(SITE, base.lstrip('/'))
        elif base.startswith('http'):
            return u
        else:
            fs = os.path.normpath(os.path.join(page_dir, base))
        return u.replace(base, base + '.webp') if os.path.exists(fs + '.webp') else u

    def attr_repl(m):
        name, val = m.group(1), m.group(2)
        if 'srcset' in name:
            parts = []
            for item in val.split(','):
                bits = item.strip().split(' ')
                if bits and bits[0]:
                    bits[0] = swap_url(bits[0])
                parts.append(' '.join(bits))
            return '%s="%s"' % (name, ', '.join(parts))
        return '%s="%s"' % (name, swap_url(val))

    s = re.sub(r'\b((?:data-lazy-)?src(?:set)?|data-src|data-srcset)="([^"]+)"', attr_repl, s)
    s = re.sub(r'url\(\s*([\'"]?)([^)\'"]+\.(?:png|jpe?g))\1\s*\)',
               lambda m: 'url(%s%s%s)' % (m.group(1), swap_url(m.group(2)), m.group(1)), s)
    return s


def upgrade_html(path, snippets, search_items, sitemap):
    s = open(path, encoding='utf-8', errors='ignore').read()
    if MARK in s:
        return False
    prefix = rel_prefix(path)
    url = page_url(path)
    s = new_products.link(s)   # list products added after the snapshot in menus and grids

    # --- content consistency -------------------------------------------------
    # One phone number everywhere: (844) 900-0084 (the WordPress pages also showed 900-8801).
    s = re.sub(r'\(844\) 900-(?:8801|8804)', PHONE_TEXT, s)
    s = re.sub(r'tel:[^"]*?844[^"]*?900(?:%20|[-. ])?(?:0084|8801|8804)', PHONE_TEL, s)
    s = re.sub(r'href="tell?:[^"]*?844[^"]*?900[^"]*?(?:0084|8801|8804)"', 'href="%s"' % PHONE_TEL, s)
    s = re.sub(r'844-900-(?:8801|8804)', '844-900-0084', s)  # plain text and schema.org "telephone"
    s = CATALOG_OLD_RE.sub('href="%s"' % CATALOG, s)   # the flipbook now lives on our own domain
    # post dates linked to WordPress day archives (copies of the homepage): keep the date, drop the link
    s = DATE_LINK_RE.sub(r'<span class="elementor-post-info__item-link">\1</span>', s)
    # the footer's LinkedIn icon pointed at the sister company; Crown has its own page
    s = re.sub(r'https?://(?:www\.)?linkedin\.com/company/ar-unlimited-supply/?', CROWN_LINKEDIN, s)
    s = re.sub(r'https?://(?:www\.)?facebook\.com/Lunchtraysolutions/?', CROWN_FACEBOOK, s)
    # the footer's Instagram icon pointed at another brand and Crown has no confirmed account yet:
    # drop the whole icon item (re-add it here once Crown has a confirmed Instagram)
    s = WRONG_INSTAGRAM_RE.sub('', s)
    s = geo.faq_rewrite(s)
    s = re.sub(r'(<li class="menu-item[^"]*menu-item-5750"><a href="[^"]*" class="elementor-item"[^>]*>Latest Insights</a></li>)',
               r'\1<li class="menu-item cpp-menu-locations"><a href="/locations/" class="elementor-item">Service Areas</a></li>'
               r'<li class="menu-item cpp-menu-guides"><a href="/guides/" class="elementor-item">Size Guides</a></li>'
               r'<li class="menu-item cpp-menu-industries"><a href="/industries/" class="elementor-item">Who We Supply</a></li>', s)
    s = re.sub(r'Sales@www\.crownplasticandpaper\.com', EMAIL, s, flags=re.I)
    s = re.sub(r'sales@arunlimitedsupply\.com', EMAIL, s, flags=re.I)  # header link went to AR's inbox
    s = rebrand(s)
    s = recolor(s)
    s = fix_ldjson(s)
    s = seo(s, url)
    s = geo.org_ld(s)
    s = s.replace('@www.crownplasticandpaper.com', '@crownplasticandpaper.com')
    s = s.replace('Copyright © 2025 AR Unlimited Supply', 'Copyright © %s Crown Plastic &#038; Paper' % YEAR)
    s = re.sub(r'Copyright © 2025 Crown', 'Copyright © %s Crown' % YEAR, s)
    s = s.replace('View 2025 Catalog', 'View 2026 Catalog')
    s = re.sub(r'<li[^>]*>\s*<a[^>]*page_id=66[^>]*>\s*Home old\s*</a>\s*</li>', '', s)

    # --- About Us video still showed an AR Unlimited Supply truck: use the Crown warehouse photo
    s = s.replace('/wp-content/uploads/2026/01/img_arus_about_bg.png', '/wp-content/uploads/2026/10/crown-video-cover.webp')  # Crown warehouse: 12 oz PET cup aisle
    s = FORM_ICON_RE.sub(r'icn_crown_form_\1-line.svg', s)

    # --- testimonial titles mixed straight and curly quotes: use curly everywhere
    s = re.sub(r'(<h5 class="elementor-heading-title elementor-size-default">)"([^"<]{3,120})"(</h5>)', '\\1\u201c\\2\u201d\\3', s)

    # --- labels say what happens (HIG writing.md): form buttons, contact title
    s = s.replace('<span class="elementor-button-text">Submit</span>', '<span class="elementor-button-text">Send Message</span>')
    s = s.replace('>Get In Contact<', '>Get in Touch<')

    # --- product page: the button says what it does (HIG writing.md: labels are actions)
    s = re.sub(r'(id="product-detail-quote">.*?<span class="elementor-button-text">)Price Upon Request(</span>)',
               r'\1Request a Quote\2', s, count=1, flags=re.S)

    # --- heading levels: product tiles are items, not sections (H2 -> H3); card, testimonial and
    #     footer titles skipped from H2 to H5 (H5 -> H3). Styling comes from classes, so nothing moves.
    if url == '/':
        s = re.sub(r'<h2 class="elementor-heading-title elementor-size-default">(%s)</h2>' % '|'.join(TILE_NAMES),
                   r'<h3 class="elementor-heading-title elementor-size-default">\1</h3>', s)
    s = re.sub(r'<h5( class="elementor-heading-title[^"]*">)(.*?)</h5>', r'<h3\1\2</h3>', s, flags=re.S)

    # --- category bar: "New Arrivals" (it only linked to the shop page) becomes Disposable Gloves
    gloves = '/products/product_cat-gloves/'
    active = url == gloves
    s = re.sub(r'(menu-item-4234"><a href=")[^"]*(" class="elementor-item)("[^>]*>)New Arrivals</a>',
               lambda m: m.group(1) + gloves + m.group(2) + (' elementor-item-active" aria-current="page' if active else '') + m.group(3) + 'Disposable Gloves</a>', s)

    s = filter_combo(s, url)
    # variation gallery templates: the mirror glued the page path onto the image placeholders
    # (src="/product/x/{{data.src}}"), so every image shown after picking a size or option 404'd
    s = re.sub(r'((?:src|srcset|data-src|data-large_image|href)=")[^"{]*?(\{\{\s*data\.)', r'\1\2', s)
    s = close_open_styles(s)
    s = prune_ld_images(s)
    # blog author box: the avatar file was saved as a web page; use the Crown logo tile
    s = re.sub(r'(?:(?:\.\./)+|/)?wp-content/uploads/2026/02/cropped-fav-1(?:-\d+x\d+)?\.png(?:\.webp)?(?:\.html)?', '/icon-512.png', s)
    # gallery slides with no picture attached (Latex Gloves 1/2) showed empty boxes
    s = re.sub(r'<div class="wvg-gallery-image"><div><div class="wvg-single-gallery-image-container"><img\b[^>]*\ssrc="index\.html"[^>]*>(?:<noscript>.*?</noscript>)?</div></div></div>', '', s, flags=re.S)
    s = re.sub(r'<div class="wvg-gallery-thumbnail-image"><div>(?:<div>)?<img\b[^>]*\ssrc="index\.html"[^>]*>(?:<noscript>.*?</noscript>)?(?:</div>)?</div></div>', '', s, flags=re.S)
    if url.startswith('/products/product_cat-') and '-or-' in url:
        s = set_robots(s, 'noindex, follow')  # filter combinations are not pages of their own

    # --- broken links ----------------------------------------------------------
    s = fix_placeholders(s)
    s = fix_dead_links(s)
    s = strip_wp_head(s)
    s = re.sub(r'href="([^"#?:]*?)index\.html(#[^"]*)?"',
               lambda m: 'href="%s"' % m.group(2) if not m.group(1) and m.group(2) and len(m.group(2)) > 1
               else 'href="%s%s"' % (m.group(1) or './', m.group(2) or ''), s)
    s = fix_self_links(s)
    s = fix_article_links(s)
    for marker in TESTIMONIAL_BLOCKS:
        s = remove_div(s, marker)
    # image title tooltips stuffed with a keyword phrase ("Reliable Paper Products Wholesaler in the USA 25")
    s = re.sub(r'\s+title="Reliable Paper Products Wholesaler[^"]*"', '', s)
    # footer links to the old ".html" copies (they only redirect): link the real pages
    s = re.sub(r'href="(?:https?://crownplasticandpaper\.com)?(?:\.\./|\./|/)*(business-partnership|contact-us|applications)\.html"',
               r'href="/\1/"', s)
    s = re.sub(r'(https?:)?//www\.crownplasticandpaper\.com', lambda m: ORIGIN if m.group(1) else '//crownplasticandpaper.com', s)
    s = s.replace('http://crownplasticandpaper.com', ORIGIN)
    s = re.sub(r'(%2F%2F|\\/\\/)www\.crownplasticandpaper\.com', r'\1crownplasticandpaper.com', s, flags=re.I)  # encoded / JSON-escaped
    canonical = ORIGIN + url
    s = re.sub(r'<link rel="canonical" href="[^"]*"', '<link rel="canonical" href="%s"' % canonical, s)
    if not re.search(r'<link rel=["\']canonical["\']', s):  # 9 pages had none
        s = s.replace('</head>', '<link rel="canonical" href="%s" />\n</head>' % canonical, 1)
    s = re.sub(r'<meta property="og:url" content="[^"]*"', '<meta property="og:url" content="%s"' % canonical, s)
    s = re.sub(r'(<meta (?:property|name)="(?:og:image|twitter:image)(?::secure_url)?" content=")/', r'\1' + ORIGIN + '/', s)

    # --- accessibility ---------------------------------------------------------
    s = re.sub(r'\b(alt)="([^"]*)"', nice_alt, s)
    # "Skip to content" had no target: mark the page body as the main landmark.
    if 'id="content"' not in s:
        s = re.sub(r'<div data-elementor-type="(?!header|footer|popup)([^"]+)"',
                   r'<div id="content" role="main" tabindex="-1" data-elementor-type="\1"', s, count=1)
    # Slider pages repeat <h1> per slide; keep the first, the rest become <h2>
    # (sizes come from Elementor classes, so they look the same).
    h1s = [m.start() for m in re.finditer(r'<h1[\s>]', s)]
    if len(h1s) > 1:
        out, last = [], 0
        for n, pos in enumerate(h1s):
            if n == 0:
                continue
            end = s.find('</h1>', pos)
            if end < 0:
                continue
            out.append(s[last:pos]); out.append('<h2' + s[pos + 3:end] + '</h2>'); last = end + 5
        out.append(s[last:]); s = ''.join(out)
    # Every page gets exactly one H1 (category and contact pages had none).
    if not re.search(r'<h1[\s>]', s):
        title = re.search(r'<title>([^<]*)</title>', s)
        t = html.unescape(title.group(1)).split('|')[0].strip() if title else ''
        cat = re.match(r'^/products/product_cat-([a-z-]+)/$', url)
        if cat and '-or-' not in url:
            t = 'Wholesale ' + cat.group(1).replace('-', ' ').title()
        if cat and '-or-' not in url and POLISH and cat.group(1) in CAT_HEADERS:
            h1 = cat_header(cat.group(1), s.count('class="product-card"'))
            s = re.sub(r'(<div id="content"[^>]*>)', lambda m: m.group(1) + h1, s, count=1)
        elif POLISH and combo_header_spec(url):
            h1 = cat_header(None, s.count('class="product-card"'), combo_header_spec(url))
            s = re.sub(r'(<div id="content"[^>]*>)', lambda m: m.group(1) + h1, s, count=1)
        elif t:
            h1 = '<h1 class="cpp-sr-only">%s</h1>' % html.escape(t)
            s = re.sub(r'(<div id="content"[^>]*>)', r'\1' + h1, s, count=1)

    # --- GEO: real spec tables on product pages, buyer FAQ on category pages -----------------
    if POLISH:
        pm = re.match(r'^/product/([a-z0-9-]+)/$', url)
        if pm and pm.group(1) in SPEC_MAP:
            t = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
            title = strip_tags(t.group(1)) if t else pm.group(1).replace('-', ' ').title()
            block = geo.spec_table(pm.group(1), SPEC_MAP[pm.group(1)], html.unescape(title))
            if block:
                s = geo.insert_after_specs_heading(s, block, div_span)
        cm = re.match(r'^/products/product_cat-([a-z-]+)/$', url)
        if cm and '-or-' not in url and cm.group(1) in CAT_HEADERS:
            prods = []
            for m in re.finditer(r'<div class="product-card">\s*<a href="[^"]*?/product/([a-z0-9-]+)/"[^>]*>.*?woocommerce-loop-product__title">([^<]*)<', s, re.S):
                slug, name = m.group(1), html.unescape(m.group(2)).strip()
                if slug not in [x[1] for x in prods]:
                    prods.append((name, slug, geo.product_sizes(SPEC_MAP.get(slug, []))))
            sp = section_span(s, 'a0d096e')
            if sp:
                s = s[:sp[1]] + geo.category_block(CAT_HEADERS[cm.group(1)][0], prods) + s[sp[1]:]
    if re.search(r'<meta property="article:section"', s) and indexable(s, url) and url.count('/') == 2 \
            and url not in ('/applications/', '/contact-us/', '/get-your-quote/', '/about-us/', '/faqs/', '/business-partnership/'):
        t = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
        if t:
            GUIDES.append((html.unescape(strip_tags(t.group(1))), url, ''))

    # --- performance -----------------------------------------------------------
    s = webp_swap(s, os.path.dirname(path))
    s = re.sub(r'<img(?![^>]*\bdecoding=)', '<img decoding="async"', s)

    # --- homepage: shipping map ---------------------------------------------
    if url == '/':
        i = s.find('Frequently Asked Questions')
        j = s.rfind('e-parent', 0, i)
        k = s.rfind('<div', 0, j)
        if i > 0 and k > 0:
            s = s[:k] + snippets['map'] + s[k:]

    # --- industrial additions (POLISH layer): trust strip under the homepage hero, quote band before the footer
    if POLISH:
        if url == '/':
            i = s.find('About Us</h2>')
            j = s.rfind('e-parent', 0, i)
            k = s.rfind('<div', 0, j)
            if i > 0 and k > 0:
                s = s[:k] + snippets['trust'] + s[k:]
        if url not in ('/', '/get-your-quote/', '/contact-us/') and 'cpp-pre' not in s:
            foot = s.find('<footer data-elementor-type="footer"')
            i = s.find('Join Our Newsletter')
            # the homepage has its newsletter band just above the footer: go above that
            k = s.rfind('<div', 0, s.rfind('e-parent', 0, i)) if 0 < i < foot else -1
            if k < 0:
                k = foot
            if k > 0:
                s = s[:k] + snippets['pre'] + s[k:]

    # --- quote page: the bulk-quote plugin shortcode never rendered; use our quote builder
    s = s.replace('<div class="elementor-shortcode">[dppq_bulk_products]</div>',
                  '<div class="elementor-shortcode">%s</div>' % snippets['quote'])

    # --- browser tab icon: the crown mark alone, transparent, white in dark tabs
    s = re.sub(r'<link rel="(?:icon|apple-touch-icon)"[^>]*>\s*', '', s)
    s = re.sub(r'<meta name="msapplication-TileImage"[^>]*>\s*', '', s)
    s = s.replace('</head>', ICON_LINKS + '\n</head>', 1)

    # --- brand colour for mobile browser chrome, and business details for Google --------
    if 'name="theme-color"' not in s:
        s = s.replace('</head>', '<meta name="theme-color" content="#011425">\n</head>', 1)
    if url in ('/', '/contact-us/'):
        s = s.replace('</head>', '<script type="application/ld+json">%s</script>\n</head>' % json.dumps(BUSINESS_LD), 1)

    # --- homepage round 2: static hero, best sellers, ordering steps, short FAQ, no newsletter
    if url == '/' and POLISH:
        sp = section_span(s, '0aac01e')            # slider hero (3 slides, 2 hidden) -> static hero
        if sp:
            s = s[:sp[0]] + snippets['hero'] + s[sp[1]:]
        sp = section_span(s, '5be266d')            # after the product categories
        if sp:
            s = s[:sp[1]] + snippets['home_x'] + s[sp[1]:]
        sp = section_span(s, '5219eb1')            # 26-question tabbed FAQ -> 5 key questions + link
        if sp:
            s = s[:sp[0]] + home_faq(s[sp[0]:sp[1]]) + s[sp[1]:]
        sp = section_span(s, '2e1d291')            # newsletter: low value for wholesale buyers
        if sp:
            s = s[:sp[0]] + s[sp[1]:]

    # customer photos were shuffled (Schools showed catering, Hospitals a store delivery...):
    # each tile gets the photo file named after its own title
    def match_photo(m):
        block = m.group(0)
        t = re.search(r'(elementor-image-box-title">)([^<]*)<', block)
        if not t:
            return block
        title = html.unescape(t.group(2)).strip()
        title = CUSTOMER_LEGACY.get(title, title)
        if title not in CUSTOMER_TILES:
            return block
        src = '/wp-content/uploads/2026/03/img_crown_home_our_customers-%s.png.webp' % title.replace(' ', '-')
        block = block[:t.start(2)] + html.escape(title) + block[t.end(2):]
        def fix_img(im):
            tag = im.group(0)
            tag = re.sub(r'\s(?:data-lazy-)?(?:srcset|sizes)="[^"]*"', '', tag)
            tag = re.sub(r'(\s(?:data-lazy-)?src=")(?!data:)[^"]*"', r'\g<1>%s"' % src, tag)
            tag = re.sub(r'\salt="[^"]*"', ' alt="%s"' % html.escape(CUSTOMER_TILES[title]), tag)
            return re.sub(r'\stitle="[^"]*"', '', tag)
        return re.sub(r'<img\b[^>]*>', fix_img, block)
    s = re.sub(r'<div class="elementor-element[^"]*elementor-widget-image-box".*?elementor-image-box-title">[^<]*<', match_photo, s, flags=re.S)
    # Wholesalers gets a Crown warehouse photo (pallets of PET lids)
    s = re.sub(r'(?:\.\./)*/?wp-content/uploads/2026/03/img_crown_home_our_customers-Wholesalers[^"\' ,]*?\.png(?:\.webp)?',
               '/wp-content/uploads/2026/10/crown-customers-wholesalers.webp', s)
    s = re.sub(r'(crown-customers-wholesalers\.webp) \d+w(?:, [^"]*)?"', r'\1 540w"', s)

    # --- Nov 2026 SEO/GEO spec: one business entity, FAQs, related products, blog -> product links, footer links
    day_ = re.match(r'^/(\d{4}/\d{2}/\d{2})/$', url)
    if day_:   # WordPress day archive: a copy of the homepage. Vercel 301s it; if served anyway, it stays out of Google
        target_ = DATE_ARCHIVES.get(day_.group(1), '/blog/')
        s = set_robots(s, 'noindex, follow')
        s = re.sub(r'<link rel="canonical" href="[^"]*"\s*/?>', '<link rel="canonical" href="%s%s" />' % (ORIGIN, target_), s)
        s = set_title(s, 'Posts from %s | Crown Plastic & Paper' % day_.group(1), 'Blog posts published on %s.' % day_.group(1))
    if POLISH:
        s = seo2.normalize_ld(s, url)
        s = seo2.faqs(s, url, SPEC_MAP)
        s = seo2.related(s, url)
        s = seo2.blog_links(s, url)
        s = seo2.add_footer_band(s, FOOTER_BAND)
        s = seo2.fix_images(s, url, SITE)
        if url == '/':
            s = s.replace('</head>', '<link rel="preload" as="image" href="/wp-content/uploads/2026/10/crown-warehouse-aisle-1600.webp" '
                          'imagesrcset="/wp-content/uploads/2026/10/crown-warehouse-aisle-800.webp 800w, /wp-content/uploads/2026/10/crown-warehouse-aisle-1600.webp 1600w" imagesizes="100vw" fetchpriority="high">\n</head>', 1)

        # --- free samples + price sheet links, shop by material (Dec 2026)
        s = materials.apply(s, url)
        s = re.sub(r'<li class="menu-item[^"]*menu-item-food-film">\s*<a href="[^"]*"([^>]*)>Food Film</a>\s*</li>',
                   lambda m: m.group(0) + '<li class="menu-item menu-item-type-custom menu-item-object-custom menu-item-samples"><a href="%s"%s>Free Samples</a></li>'
                   % (samples_page.URL, m.group(1)), s)
        if url.startswith('/product/'):
            i = s.find('id="product-detail-quote"')
            j = s.find('</a>', i) + 4 if i > 0 else 0
            if j > 4:
                t_ = re.search(r'<h1[^>]*product_title[^>]*>(.*?)</h1>', s, re.S)
                q_ = '?product=' + urllib.parse.quote(html.unescape(strip_tags(t_.group(1))).strip()) if t_ else ''
                s = (s[:j] + '<p class="cpp-pdp-links"><a href="%s%s">Request Free Samples</a><a href="/get-your-quote/" data-price-sheet>Get the Full Price Sheet</a></p>'
                     % (samples_page.URL, html.escape(q_)) + s[j:])

    # --- injected layer ---------------------------------------------------------
    head = ('<link rel="stylesheet" href="/upgrade/upgrade.css" %s>' % MARK)
    if POLISH:
        head += '<link rel="stylesheet" href="/upgrade/polish.css"><link rel="stylesheet" href="/upgrade/price-sheet.css">'
    s = s.replace('</head>', head + '</head>', 1)
    tail = snippets['bar'] + spec_script(url) + '<script src="/upgrade/upgrade.js" defer></script>'
    if POLISH:
        tail += '<script src="/upgrade/price-sheet.js" defer></script>'
    s = s.replace('</body>', tail + '</body>', 1)
    s = re.sub(r'href="(?:\.\./)*/?login/"', 'href="/contact-us/"', s)  # hidden old Login button: no such page
    s = s.replace('href="./#"', 'href="#"')  # leftover placeholder buttons: not a link to this page
    open(path, 'w', encoding='utf-8').write(s)
    if os.path.basename(path) == 'index.html' and indexable(s, url):
        mod = (re.search(r'<meta property="(?:article:modified_time|og:updated_time)" content="([^"]+)"', s)
               or re.search(r'"dateModified":\s*"([^"]+)"', s))
        lm = mod.group(1) if mod else None
        if POLISH and (url == '/' or url.startswith('/product/') or url in seo2.TOUCHED):
            lm = max(lm or '', SITE_UPDATED)    # content changed in this build
        sitemap.append((url, lm))

    # --- search index -------------------------------------------------------------
    kind = None
    if url.startswith('/product/'):
        kind = 'Product'
    elif url.startswith('/products/product_cat-') and '-or-' not in url:
        kind = 'Category'
    if kind and url.endswith('/'):
        t = re.search(r'<h1[^>]*>(.*?)</h1>', s, re.S)
        name = strip_tags(t.group(1)) if t else ''
        cat = re.match(r'^/products/product_cat-([a-z-]+)/$', url)
        if kind == 'Category' and cat:
            name = cat.group(1).replace('-', ' ').title()
        if not name:
            tt = re.search(r'<title>([^<]*)</title>', s)
            name = html.unescape(tt.group(1)).split('|')[0].strip() if tt else ''
        img = re.search(r'<meta property="og:image" content="([^"]*)"', s)
        img = img.group(1).replace(ORIGIN, '') if img else ''
        if img and os.path.exists(os.path.join(SITE, img.lstrip('/')) + '.webp'):
            img += '.webp'
        desc = re.search(r'<meta name="description" content="([^"]*)"', s)
        if name:
            search_items.append({'n': html.unescape(name), 'u': url, 'k': kind, 'i': img,
                                 'd': html.unescape(desc.group(1))[:140] if desc else ''})
    return True


def upgrade_css(path):
    s = open(path, encoding='utf-8', errors='ignore').read()
    t = FORM_ICON_RE.sub(r'icn_crown_form_\1-line.svg', recolor(webp_swap(s, os.path.dirname(path))))
    if t != s:
        open(path, 'w', encoding='utf-8').write(t)
        return True
    return False


def main():
    if not os.path.isdir(SITE):
        print('no site dir: %s' % SITE)
        return 1
    # products added after the snapshot: built from a similar product's page, then upgraded like the rest
    photo_src = os.path.join(ASSETS, 'new-products')
    photo_dst = os.path.join(SITE, 'wp-content', 'uploads', '2026', '10')
    os.makedirs(photo_dst, exist_ok=True)
    for name in os.listdir(photo_src):
        shutil.copy(os.path.join(photo_src, name), os.path.join(photo_dst, name))
    print('food film in the menus: %d pages' % kings_food_film_menu())
    kings_food_film_photos()   # King's box photos under new file names (also in the card added above)
    fix_spec_text()   # corrected figures in the snapshot's product pages, before anything reads them
    print('new products: %s' % (', '.join(new_products.add_pages(SITE)) or 'none'))
    seo2.init(SITE)
    snippets = {
        'map': open(os.path.join(ASSETS, 'map-section.html'), encoding='utf-8').read(),
        'bar': open(os.path.join(ASSETS, 'action-bar.html'), encoding='utf-8').read(),
        'quote': open(os.path.join(ASSETS, 'quote-form.html'), encoding='utf-8').read(),
        'trust': open(os.path.join(ASSETS, 'trust-strip.html'), encoding='utf-8').read(),
        'pre': open(os.path.join(ASSETS, 'prefooter.html'), encoding='utf-8').read(),
        'hero': open(os.path.join(ASSETS, 'hero.html'), encoding='utf-8').read(),
        'home_x': open(os.path.join(ASSETS, 'home-extras.html'), encoding='utf-8').read(),
    }
    out = os.path.join(SITE, 'upgrade')
    os.makedirs(out, exist_ok=True)
    for name in ('upgrade.css', 'upgrade.js', 'polish.css', 'price-sheet.css', 'price-sheet.js'):
        src = open(os.path.join(ASSETS, name), encoding='utf-8').read()
        open(os.path.join(out, name), 'w', encoding='utf-8').write(recolor(src))

    pages = css = 0
    items, sitemap = [], []
    for d, dirs, files in os.walk(SITE):
        if os.path.abspath(d).startswith(os.path.abspath(out)):
            continue
        for f in files:
            p = os.path.join(d, f)
            if f.endswith('.html'):
                pages += upgrade_html(p, snippets, items, sitemap)
            elif f.endswith('.css') or '.css@' in f:
                css += upgrade_css(p)
    seen, uniq = set(), []
    for it in sorted(items, key=lambda x: (x['k'] != 'Category', x['n'].lower())):
        if it['u'] not in seen:
            seen.add(it['u'])
            uniq.append(it)
    json.dump(uniq, open(os.path.join(out, 'search-index.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
    # homepage best sellers: real product cards from the search index
    home = os.path.join(SITE, 'index.html')
    hs = open(home, encoding='utf-8').read()
    if '<!--cpp-bestsellers-->' in hs:
        by = {it['u']: it for it in uniq}
        cards = []
        for slug in BEST_SELLERS:
            it = by.get('/product/%s/' % slug)
            if not it:
                continue
            cards.append('<li class="cpp-best-card"><a class="cpp-best-link" href="%s"><span class="cpp-best-img"><img src="%s" alt="%s" loading="lazy" decoding="async" width="240" height="240"></span><span class="cpp-best-name">%s</span></a>'
                         '<a class="cpp-best-quote" href="/get-your-quote/?product=%s">Request a Quote</a></li>'
                         % (it['u'], it['i'], html.escape(it['n']), html.escape(it['n']), urllib.parse.quote(it['n'])))
        open(home, 'w', encoding='utf-8').write(hs.replace('<!--cpp-bestsellers-->', ''.join(cards)))

    # --- location pages (service areas) -------------------------------------------------------
    LOCATION_URLS[:] = []
    GUIDE_URLS[:] = []
    shell_path = os.path.join(SITE, 'faqs', 'index.html')
    if POLISH and os.path.exists(shell_path):
        shell = open(shell_path, encoding='utf-8').read()
        prodmap = {i['u'].strip('/').split('/')[-1]: (i['n'], i['u'], i.get('d', '')) for i in uniq if i['k'] == 'Product'}
        pages_, redirects_, locs_ = locations.all_pages(prodmap, ORIGIN, lambda slug: geo.product_sizes(SPEC_MAP.get(slug, [])))
        for url_, title_, desc_, body_ in pages_:
            d = os.path.join(SITE, url_.strip('/'))
            os.makedirs(d, exist_ok=True)
            page_ = render_location(shell, url_, title_, desc_, body_)
            parts_ = url_.strip('/').split('/')
            weak_ = len(parts_) == 3 and parts_[2] not in location_data.INDEXED_CITIES
            if weak_:   # P1: near-duplicate city copy stays out of Google until it has its own copy
                page_ = set_robots(page_, 'noindex, follow')
            with open(os.path.join(d, 'index.html'), 'w', encoding='utf-8') as f:
                f.write(page_)
            if not weak_:
                sitemap.append((url_, locations.UPDATED))
                LOCATION_URLS.append((url_, title_))
        # states with a single city have no hub page: send that address to the city
        for old_, new_ in redirects_:
            d = os.path.join(SITE, old_.strip('/'))
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, 'index.html'), 'w', encoding='utf-8') as f:
                f.write('<!doctype html><meta charset="utf-8"><title>Moved</title>' + ICON_LINKS + '<link rel="canonical" href="%s%s">'
                        '<meta name="robots" content="noindex, follow"><meta http-equiv="refresh" content="0; url=%s">'
                        '<a href="%s">%s</a>' % (ORIGIN, new_, new_, new_, new_))
        print('location pages: %d (+%d state redirects)' % (len(pages_), len(redirects_)))

    # --- /guides/ (size charts from our spec sheets) and /industries/ (who we supply) -----------
    if POLISH and os.path.exists(shell_path):
        spec_all = {k: v for k, v in SPEC_MAP.items()}
        made = guides.all_pages(spec_all, prodmap, ORIGIN) + industries.all_pages(prodmap, ORIGIN)
        for url_, title_, desc_, body_ in made:
            d = os.path.join(SITE, url_.strip('/'))
            os.makedirs(d, exist_ok=True)
            with open(os.path.join(d, 'index.html'), 'w', encoding='utf-8') as f:
                f.write(render_location(shell, url_, title_, desc_, body_))
            sitemap.append((url_, guides.UPDATED))
            GUIDE_URLS.append((url_, title_.split(' | ')[0]))
        # product pages point to the size chart that covers them
        linked = 0
        for slug, (gurl, gname) in guides.PRODUCT_GUIDE.items():
            pp = os.path.join(SITE, 'product', slug, 'index.html')
            if not os.path.exists(pp):
                continue
            ps = open(pp, encoding='utf-8').read()
            if 'cpp-guide-link' in ps:
                continue
            i = ps.find('cpp-skus-table')
            j = ps.find('</table>', i) if i >= 0 else -1
            if j < 0:
                # no size table on this page: put the guide first in the related-links line instead
                k = ps.find('<p class="cpp-related-links">')
                if k < 0:
                    continue
                k += len('<p class="cpp-related-links">')
                ps = ps[:k] + '<a class="cpp-guide-link" href="%s">%s guide</a> · ' % (gurl, html.escape(gname)) + ps[k:]
                open(pp, 'w', encoding='utf-8').write(ps)
                linked += 1
                continue
            j += len('</table>')
            grp = guides.GROUPS.get(gurl.strip('/').split('/')[-1], guides.CHART_GROUP)
            if grp == guides.CHART_GROUP:
                line = 'Compare every size: <a href="%s">%s chart</a>' % (gurl, html.escape(gname))
            elif grp == 'Product buying guides':
                line = 'Compare every size: <a href="%s">%s guide</a>' % (gurl, html.escape(gname))
            else:
                line = 'Buying guide: <a href="%s">%s</a>' % (gurl, html.escape(gname))
            ps = ps[:j] + '<p class="cpp-guide-link">%s</p>' % line + ps[j:]
            open(pp, 'w', encoding='utf-8').write(ps)
            linked += 1
        print('guides + industries: %d pages, %d product pages linked to a size chart' % (len(made), linked))

    # --- /request-samples/: free samples for businesses --------------------------------------------
    if POLISH and os.path.exists(shell_path):
        d = os.path.join(SITE, samples_page.URL.strip('/'))
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(render_location(shell, samples_page.URL, samples_page.TITLE, samples_page.DESC,
                                    samples_page.body([i['n'] for i in uniq if i['k'] == 'Product'], ORIGIN)))
        sitemap.append((samples_page.URL, samples_page.UPDATED))

    # --- /catalog/: the product catalog as a flipbook on our own domain --------------------------
    cat_src = os.path.join(ASSETS, 'catalog')
    if POLISH and os.path.exists(shell_path) and os.path.isdir(cat_src):
        cat_dir = os.path.join(SITE, 'catalog')
        os.makedirs(os.path.join(cat_dir, 'pages'), exist_ok=True)
        for name in os.listdir(os.path.join(cat_src, 'pages')):
            shutil.copy(os.path.join(cat_src, 'pages', name), os.path.join(cat_dir, 'pages', name))
        for name in ('catalog.css', 'catalog.js', 'page-flip.min.js', 'crown-product-catalog-2026.pdf', 'crown-catalog-2026-share.jpg'):
            shutil.copy(os.path.join(cat_src, name), os.path.join(cat_dir, name))
        page_ = render_location(shell, catalog_page.URL, catalog_page.TITLE, catalog_page.DESC,
                                catalog_page.body(catalog_page.load(ASSETS), ORIGIN))
        page_ = re.sub(r'<meta property="og:image" content="[^"]*"', '<meta property="og:image" content="%s/catalog/crown-catalog-2026-share.jpg"' % ORIGIN, page_, count=1)
        with open(os.path.join(cat_dir, 'index.html'), 'w', encoding='utf-8') as f:
            f.write(page_)
        sitemap.append((catalog_page.URL, catalog_page.UPDATED))
        print('catalog: /catalog/ flipbook (%d pages)' % len(catalog_page.load(ASSETS)))

    # sitemap.xml and robots.txt (WordPress's were not part of the copy)
    # Pages with no date of their own (category and list pages) take the newest date of the
    # products or articles they link to.
    dated = {u: m for u, m in sitemap if m}
    filled = []
    for u, m in sitemap:
        if not m:
            try:
                page = open(os.path.join(SITE, u.lstrip('/'), 'index.html'), encoding='utf-8', errors='ignore').read()
            except OSError:
                page = ''
            linked = set(re.findall(r'href="(?:%s)?(/[^"#?]*/)"' % re.escape(ORIGIN), page))
            linked |= {'/' + os.path.normpath(os.path.join(u, h)).strip('/') + '/' for h in re.findall(r'href="((?:\.\./)+[^"#?:]*/)"', page)}
            articles = {g[1] for g in GUIDES}
            cards = re.findall(r'class="product-card">\s*<a href="[^"]*?(/product/[a-z0-9-]+/)"', page)
            if cards:            # category and shop pages: only the products in their own grid
                pick = set(cards)
            elif u == '/':
                pick = set()
            else:                # blog list pages: only the articles they list
                pick = {x for x in linked if x in articles}
            dates = sorted(dated[x] for x in pick if x in dated and x != u)
            m = dates[-1] if dates else max(dated.values())
        filled.append((u, m))
    urls = sorted(filled, key=lambda x: (x[0] != '/', x[0].count('/'), x[0]))
    with open(os.path.join(SITE, 'sitemap.xml'), 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n')
        for u, mod in urls:
            imgs = ''.join('<image:image><image:loc>%s</image:loc></image:image>' % html.escape(src) for src, _ in seo2.IMAGES.get(u, []))
            f.write('  <url><loc>%s%s</loc>%s%s</url>\n' % (ORIGIN, html.escape(u), '<lastmod>%s</lastmod>' % mod if mod else '', imgs))
        f.write('</urlset>\n')
    with open(os.path.join(SITE, 'robots.txt'), 'w', encoding='utf-8') as f:
        f.write(geo.ROBOTS)
    with open(os.path.join(SITE, INDEXNOW_KEY + '.txt'), 'w', encoding='utf-8') as f:
        f.write(INDEXNOW_KEY)
    cats = []
    for i in uniq:
        if i['k'] != 'Category':
            continue
        slug = i['u'].split('product_cat-')[-1].strip('/')
        name, line = CAT_HEADERS[slug][:2] if slug in CAT_HEADERS else (i['n'], i.get('d', ''))
        cats.append((name, i['u'], line))
    prods = sorted([(i['n'], i['u'], i.get('d', '')) for i in uniq if i['k'] == 'Product'], key=lambda x: x[0])
    articles_ = sorted(set(GUIDES), key=lambda x: x[0])
    for name, full in (('llms.txt', False), ('llms-full.txt', True)):
        text = geo.llms_txt(cats, prods, articles_, SPEC_MAP, full)
        if GUIDE_URLS:
            text += '\n## Size guides and who we supply\n\n' + '\n'.join('- [%s](%s%s)' % (t, ORIGIN, u) for u, t in GUIDE_URLS) + '\n'
        text += ('\n## Key pages\n\n'
                 '- [Products](%(o)s/products/): full catalog by category\n'
                 '- [Service areas](%(o)s/locations/): cities and transit times\n'
                 '- [Houston](%(o)s/locations/texas/houston/)\n'
                 '- [Free samples for businesses](%(o)s/request-samples/)\n'
                 '- [About](%(o)s/about-us/)\n'
                 '- [Contact / quote](%(o)s/contact-us/)\n') % {'o': ORIGIN}
        if full:
            qa_ = seo2.BASE_FAQ + guides.FAQS
            text += '\n## Frequently asked questions\n\n' + '\n'.join('Q: %s\nA: %s\n' % (q, a) for q, a in qa_)
        text += '\n## Catalog\n\n- [2026 product catalog (flipbook)](%s/catalog/) · [PDF](%s/catalog/crown-product-catalog-2026.pdf)\n' % (ORIGIN, ORIGIN)
        if LOCATION_URLS:
            text += '\n## Service areas (shipped from Houston)\n\n' + '\n'.join(
                '- [%s](%s%s)' % (t.split(' | ')[0].replace('Wholesale Food Service Disposables in ', ''), ORIGIN, u) for u, t in LOCATION_URLS) + '\n'
        with open(os.path.join(SITE, name), 'w', encoding='utf-8') as f:
            f.write(text)
    print('sitemap: %d urls' % len(urls))
    for name in os.listdir(os.path.join(ASSETS, 'icons')):
        shutil.copy(os.path.join(ASSETS, 'icons', name), os.path.join(SITE, name))
    # the old WordPress site icon (crown + wordmark) is still cached by browsers and Google under this name
    for name in ('cropped-fav-1.png',):
        old_icon = os.path.join(SITE, 'wp-content', 'uploads', '2026', '02', name)
        if os.path.exists(old_icon):
            shutil.copy(os.path.join(ASSETS, 'icons', 'icon-512.png'), old_icon)
    # wget saved the homepage HTML under image filenames; drop any that are still
    # HTML after the icon replacement so they 404 instead of being served as images
    # with leftover www canonicals.
    dropped = 0
    for rel in list(fake_images()):
        path = os.path.join(SITE, rel.lstrip('/'))
        try:
            with open(path, 'rb') as fh:
                head = fh.read(64).lstrip().lower()
        except OSError:
            continue
        if head.startswith(b'<!doctype html') or head.startswith(b'<html'):
            os.remove(path)
            dropped += 1
    if dropped:
        print('removed %d html-as-image snapshot files' % dropped)
    spec_src = os.path.join(ASSETS, 'spec-sheets')
    if os.path.isdir(spec_src):
        spec_dir = os.path.join(SITE, 'spec-sheets')
        os.makedirs(spec_dir, exist_ok=True)
        for name in os.listdir(spec_src):
            shutil.copy(os.path.join(spec_src, name), os.path.join(spec_dir, name))
    photo_dir = os.path.join(SITE, 'wp-content', 'uploads', '2026', '10')
    os.makedirs(photo_dir, exist_ok=True)
    for name in os.listdir(os.path.join(ASSETS, 'photos')):
        shutil.copy(os.path.join(ASSETS, 'photos', name), os.path.join(photo_dir, name))
    icon_dir = os.path.join(SITE, 'wp-content', 'uploads', '2026', '03')
    if os.path.isdir(icon_dir):
        for name in os.listdir(os.path.join(ASSETS, 'form-icons')):
            shutil.copy(os.path.join(ASSETS, 'form-icons', name),
                        os.path.join(icon_dir, 'icn_crown_form_%s-line.svg' % name[:-4]))
    # Branded "page not found" (Vercel serves /404.html for unknown paths).
    open(os.path.join(SITE, '404.html'), 'w', encoding='utf-8').write(
        recolor(open(os.path.join(ASSETS, '404.html'), encoding='utf-8').read()))
    # Vercel Web Analytics (static-site snippet), once in the <head> of every generated page
    va_pages = 0
    for root, _, files in os.walk(SITE):
        for name in files:
            if not name.endswith('.html'):
                continue
            path = os.path.join(root, name)
            page = open(path, encoding='utf-8', errors='surrogateescape').read()
            if VA_SNIPPET in page or '</head>' not in page:
                continue
            page = page.replace('</head>', VA_SNIPPET + '</head>', 1)
            if HOST_GUARD not in page:
                page = re.sub(r'(<head\b[^>]*>)', lambda m: m.group(1) + HOST_GUARD, page, count=1)
            open(path, 'w', encoding='utf-8', errors='surrogateescape').write(page)
            va_pages += 1
    print('web analytics: snippet added to %d pages' % va_pages)
    kings_food_film_refs()   # pages generated after the first pass
    kings_food_film_menu()
    print('upgraded %d pages, %d stylesheets, %d search entries' % (pages, css, len(uniq)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
