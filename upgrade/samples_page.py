"""The /request-samples/ page: free samples for businesses, sent through the same form delivery as the quote form."""
import html

import locations

URL = '/request-samples/'
UPDATED = '2026-12-23'
TITLE = 'Free Product Samples for Businesses | Crown Plastic & Paper'
DESC = ('Request free samples of cups, lids, takeout containers, foil, napkins and gloves before you order by the case. '
        'Tell us the products and sizes to test, and our Houston sales team will confirm.')


def form(products):
    opts = ''.join('<option value="%s">' % html.escape(n) for n in products)
    return '''<form class="cpp-quote-form cpp-samples" name="samples" data-cpp-upgrade novalidate>
  <div class="cpp-grid">
    <div class="cpp-f cpp-f--wide"><label for="cpp-s-products">Products and sizes to test <span aria-hidden="true">*</span></label><input id="cpp-s-products" name="products" type="text" list="cpp-s-list" placeholder="e.g. 16oz PET cups with 98mm flat lids" required><datalist id="cpp-s-list">%s</datalist></div>
    <div class="cpp-f"><label for="cpp-s-company">Business name <span aria-hidden="true">*</span></label><input id="cpp-s-company" name="company" type="text" autocomplete="organization" required></div>
    <div class="cpp-f"><label for="cpp-s-name">Full name <span aria-hidden="true">*</span></label><input id="cpp-s-name" name="name" type="text" autocomplete="name" required></div>
    <div class="cpp-f"><label for="cpp-s-email">Work email <span aria-hidden="true">*</span></label><input id="cpp-s-email" name="email" type="email" autocomplete="email" required></div>
    <div class="cpp-f"><label for="cpp-s-phone">Phone</label><input id="cpp-s-phone" name="phone" type="tel" inputmode="tel" autocomplete="tel"></div>
    <div class="cpp-f cpp-f--wide"><label for="cpp-s-address">Ship-to address <span aria-hidden="true">*</span></label><input id="cpp-s-address" name="address" type="text" autocomplete="street-address" placeholder="Street, city, state, ZIP" required></div>
  </div>
  <input type="text" name="_honey" class="cpp-hp" tabindex="-1" autocomplete="off" aria-hidden="true">
  <div class="cpp-q-actions">
    <button type="submit" class="elementor-button cpp-q-submit"><span class="elementor-button-text">Request Free Samples</span></button>
    <p class="cpp-q-fine">Prefer to message? <a href="https://wa.me/17135975320?text=Hi%%20Crown%%2C%%20I%%27d%%20like%%20free%%20samples%%20of%%3A%%20" target="_blank" rel="noopener">Ask on WhatsApp</a> or call <a href="tel:+18449000084">(844) 900-0084</a>.</p>
  </div>
</form>''' % opts


def body(products, origin):
    crumb, ld = locations.crumbs([('Home', '/'), ('Free Samples', None)], origin)
    head = ('<section class="cpp-cat-hero" data-cpp-upgrade aria-labelledby="cpp-loc-title"><div class="cpp-cat-hero-in"><div class="cpp-cat-hero-copy">%s'
            '<h1 id="cpp-loc-title">Free Samples for Your Business</h1>'
            '<p class="cpp-cat-line">Check the fit, the weight and the feel before you order by the case. Tell us what to send and where, and our sales team will confirm.</p>'
            '</div></div></section>') % crumb
    faq = [('Who can request free samples?', 'Restaurants, distributors, caterers, schools and other businesses that buy food service or janitorial supplies. Include your business name and ship-to address.'),
           ('Which products can I sample?', 'Samples are available on the lines we stock in Houston: cups, lids, containers, foil, napkins, towels, gloves and more.'),
           ('How do I check that a lid fits?', 'Ask for the cup and the lid together. Our size guides list which lid goes with each cup.')]
    return (ld + head + '<div class="cpp-loc" data-cpp-upgrade><div class="cpp-wrap"><section class="cpp-loc-sec">'
            '<h2>What would you like to test?</h2>%s</section></div></div>%s') % (form(products), locations.faq_block('Sample questions', faq))
