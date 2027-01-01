# Grocery prices: refresh status

Generated 2027-01-01T17:25:35+00:00 (UTC). An area is **stale** when its newest prices are more than 72 hours old.

**Store freshness:** 63 of 64 current; 1 stale or without a valid read timestamp. The area flag is separate.

| Area | Last updated (ET date) | Age (h) | Area status | Stale store reads | Stores that kept older prices this run |
|---|---|---|---|---|---|
| Lakewood | 2027-01-01 | 0.0 | ok | - | Evergreen Kosher, Gourmet Glatt, NPGS, Foodex |
| Boro Park & Flatbush | 2027-01-01 | 0.3 | ok | Landau's Kosher Supermarket | Landau's Kosher Supermarket, Moisha's Discount Supermarket, Pomegranate, Glatt Mart, Kosher Corner Supermarket |
| Williamsburg | 2027-01-01 | 0.4 | ok | - | Hatzlacha Supermarket |
| Crown Heights | 2027-01-01 | 0.4 | ok | - | Kahan's Superette |
| Five Towns | 2027-01-01 | 0.2 | ok | - | Gourmet Glatt, Rockaway Kosher |
| Monsey | 2027-01-01 | 0.2 | ok | - | Evergreen Kosher Market, Wesley Kosher, Monsey Glatt, Newday Market |
| KJ / Monroe | 2027-01-01 | 0.4 | ok | - | Gesheft, Refresh Supermarket |
| Teaneck / Bergenfield | 2027-01-01 | 0.3 | ok | - | Glatt Express, Cedar Market |
| Passaic / Clifton | 2027-01-01 | 0.3 | ok | - | Aisle One, Glatt Express, Cedar Market |
| Queens (Kew Gardens Hills) | 2027-01-01 | 0.3 | ok | - | Aron's Kissena Farms |
| Far Rockaway | 2027-01-01 | 0.4 | ok | - | Rockaway Kosher, Gourmet Glatt |

Bot API built: 2027-01-01T17:25:13Z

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
- evergreen (grocery-monsey): Error: no Monsey branch found
- monsey-glatt (grocery-monsey): Error: retailer id not found on the page
- newday (grocery-monsey): Error: retailer id not found on the page
- wesley (grocery-monsey): Error: retailer id not found on the page
- aisle-one (grocery-passaic): Error: retailer id not found on the page
- arons (grocery-queens): Error: retailer id not found on the page
- cedar (grocery-teaneck): Error: retailer id not found on the page
- glatt-express (grocery-teaneck): Error: retailer id not found on the page
