# Grocery prices: refresh status

Generated 2027-01-01T00:58:54+00:00 (UTC). An area is **stale** when its newest prices are more than 72 hours old.

**Store freshness:** 40 of 64 current; 24 stale or without a valid read timestamp. The area flag is separate.

| Area | Last updated (ET date) | Age (h) | Area status | Stale store reads | Stores that kept older prices this run |
|---|---|---|---|---|---|
| Lakewood | 2026-12-31 | 0.0 | ok | Evergreen Kosher, Gourmet Glatt, NPGS, Foodex | Evergreen Kosher, Gourmet Glatt, NPGS, Foodex |
| Boro Park & Flatbush | 2026-12-31 | 0.3 | ok | Landau's Kosher Supermarket, Moisha's Discount Supermarket, Pomegranate, Glatt Mart, Kosher Corner Supermarket | Landau's Kosher Supermarket, Moisha's Discount Supermarket, Pomegranate, Glatt Mart, Kosher Corner Supermarket |
| Williamsburg | 2026-12-31 | 0.3 | ok | Hatzlacha Supermarket | Hatzlacha Supermarket |
| Crown Heights | 2026-12-31 | 0.4 | ok | Kahan's Superette | Kahan's Superette |
| Five Towns | 2026-12-31 | 0.2 | ok | Gourmet Glatt, Rockaway Kosher | Gourmet Glatt, Rockaway Kosher |
| Monsey | 2026-12-31 | 0.3 | ok | Rockland Kosher Supermarket, Evergreen Kosher Market, Wesley Kosher, Monsey Glatt, Newday Market | Rockland Kosher Supermarket, Evergreen Kosher Market, Wesley Kosher, Monsey Glatt, Newday Market |
| KJ / Monroe | 2026-12-31 | 0.3 | ok | Gesheft, Refresh Supermarket | Gesheft, Refresh Supermarket |
| Teaneck / Bergenfield | 2026-12-31 | 0.3 | ok | Glatt Express, Cedar Market | Glatt Express, Cedar Market |
| Passaic / Clifton | 2026-12-31 | 0.3 | ok | Aisle One, Glatt Express, Cedar Market | Aisle One, Glatt Express, Cedar Market |
| Queens (Kew Gardens Hills) | 2026-12-31 | 0.3 | ok | Aron's Kissena Farms | Aron's Kissena Farms |
| Far Rockaway | 2026-12-31 | 0.4 | ok | Rockaway Kosher, Gourmet Glatt | Rockaway Kosher, Gourmet Glatt |

Bot API built: 2027-01-01T00:58:33Z

Stores listed in the last column keep their previous prices and dates because a read failed its checks or the reader did not run. See the run log for details.

Store read errors this run:

- ocean-fruit (grocery-brooklyn): JSONDecodeError('Expecting value: line 1 column 1 (char 0)')
- food-expo (grocery-brooklyn): ConnectionError(MaxRetryError('HTTPSConnectionPool(host=\'www.shopfoodexpo.com\', port=443): Max retries exceeded with url: / (Caused by NameResolutionError("HTTPSConnection(host=\'www.shopfoodexpo.co
- the-corner (grocery-brooklyn): ConnectionError(MaxRetryError('HTTPSConnectionPool(host=\'www.cornerheyward.com\', port=443): Max retries exceeded with url: / (Caused by NameResolutionError("HTTPSConnection(host=\'www.cornerheyward.
- landaus (grocery-brooklyn): HTTPError('500 Server Error: Internal Server Error for url: https://landausmarket.com/proxy-api/AjaxFilter/JsonProductsList')
- moishas (grocery-brooklyn): RuntimeError('read failed https://shop.moishas.com/v2/retailers/1074/branches')
- glatt-mart (grocery-brooklyn): Error: retailer id not found on the page
- hatzlacha (grocery-brooklyn): Error: retailer id not found on the page
- kahans (grocery-brooklyn): Error: retailer id not found on the page
- kosher-corner (grocery-brooklyn): Error: retailer id not found on the page
- pomegranate (grocery-brooklyn): Error: retailer id not found on the page
- evergreen (grocery-compare): Error: no Lakewood-area branch found
- foodex (grocery-compare): Error: no Lakewood-area branch found
- gourmet-glatt (grocery-compare): Error: no Lakewood-area branch found
- npgs (grocery-compare): Error: no Lakewood-area branch found
- gg-cedarhurst (grocery-fivetowns): Error: no matching branch found
- rockaway-kosher (grocery-fivetowns): Error: retailer id not found on the page
- gesheft-sp (grocery-kj): Error: retailer id not found on the page
- refresh (grocery-kj): Error: retailer id not found on the page
- rockland (grocery-monsey): ValueError('catalog did not reconcile: 33085 unique products vs 36393 reported')
- evergreen (grocery-monsey): Error: no Monsey branch found
- monsey-glatt (grocery-monsey): Error: retailer id not found on the page
- newday (grocery-monsey): Error: retailer id not found on the page
- wesley (grocery-monsey): Error: retailer id not found on the page
- aisle-one (grocery-passaic): Error: retailer id not found on the page
- arons (grocery-queens): Error: retailer id not found on the page
- cedar (grocery-teaneck): Error: retailer id not found on the page
- glatt-express (grocery-teaneck): Error: retailer id not found on the page
