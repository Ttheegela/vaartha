# Location-aware card rewards: market and feasibility

**Date:** 2026-12-22 · **Branch:** `feat/geo-card-rewards` (from v2, `956ea65`) · **Status:** research, no design approved yet

## Why pivot

Anthropic launched Personal Finance in Claude on 2026-11-05 (US beta, paid plans, accounts linked through Plaid): spending by category, upcoming bills, month-on-month comparison [1][2]. ChatGPT added a comparable feature earlier in 2026 [2]. That covers most of what v2's Spending, Bills and Advisor pages do. It does not cover card offers: Claude reads balances, credit limits and up to 24 months of transactions [30]. ChatGPT can show Amex offers through Amex's plugin [28].

## The idea

With location allowed at all times, notify on arrival at a store with (a) the best card in the wallet for that purchase and (b) any membership needed at the door, such as Costco.

## Who already does it

| App | Alert on arrival | Uses real transactions | Notes |
|---|---|---|---|
| CardPointers | Yes: arrival notification, plus AutoPilot on the lock screen, Apple Watch and CarPlay [3][4] | No, by design [5] | About $90/yr per reviews [5]; price not confirmed on its own site |
| SwipeCaddy | Yes: "Swipe Signal", Pro, in beta [6] | No bank linking [6] | Handles spend caps and store network rules |
| CardCred | Yes: on-device geofencing [7] | Not stated | Restaurants, groceries, gas |
| Pickr | Widget tap, then a notification [8] | No [8] | |
| MaxRewards | Best card by location; arrival alert not confirmed | Yes, by signing in to each issuer [9] | Free tier includes best card by location [9] |
| CardStack | Nearby recommendations; arrival alert not confirmed [10] | Yes, Plaid (paid tier) [10] | Earned vs missed points, AI agent |
| Kudos | No alert found; opening the app shows the best card nearby, card-linked offers included [19] | Yes, Plaid (optional) [20] | Nearby view is Premium |
| Costco app | Yes: membership card appears on the lock screen near a warehouse [11] | n/a | Not available in Apple Wallet [12] |

**Reading:** the basic idea is a shipped product several times over. CardPointers+ comes closest: it also syncs personal offers from six banks (Amex, Chase, Bank of America, Citi, U.S. Bank, Wells Fargo) by signing in to each bank's site from inside the app [18], and shows the best card at nearby stores [4]. What is left for Vārtā is narrow: getting offers without automating the bank's site, and counting real spending against bonus limits. That is a difference in method, not in what the user gets. This was a search, not an exhaustive survey; CardPointers+, MaxRewards and CardStack should be tried hands-on.

## How they get personal offers

None of the apps checked uses screenshots. They read the bank's **website** in a session the user has signed in to. The bank's own phone app is not read.

| App | Where it reads | Where a login is kept |
|---|---|---|
| CardPointers | Browser extension, or a web view inside its iPhone app that can sync every few days [18] | Optional, in the iPhone's Keychain (its claim) [18] |
| Kudos | Safari on iPhone, or a browser extension [21] | Optional; encrypted on the device, stored on its servers, which it says it cannot decrypt [22] |
| MaxRewards | Its own connectors [23]; for Chase and Amex it now shows the bank's login page [24] | Encrypted on its servers [23] |
| CardStack | Browser extension, Amex and Chase [25] | Not collected (its claim) [25] |

**The steps they share** (inferred from the pages above and from the source of Offers Camp, an open-source tool [26]):
1. The user signs in on the bank's site.
2. A reader written for that bank collects the offers. Offers Camp's Amex and Chase readers copy the data the bank sends to its own page, and can repeat that request for each card. Universal Offer Hub says it reads the page's layout and text instead [27].
3. Every bank's data becomes one format: shop, reward text, end date, categories, added or not, where it works, card.
4. It is saved on the device or synced to an account, then matched to a website or a place.

**What it costs them:** each bank needs its own reader, which breaks when the site changes; two-factor prompts stop unattended syncs [18]; and Amex's Offers terms ban unauthorised automated tools. Kudos tells users to check their bank's terms before saving a login [21].

**An official route may be opening.** Amex put its offers inside ChatGPT on 2026-12-11 [28]. Its developer kit (ACE) says members can link their account to participating third-party agents and see offers there, but access needs an application, a confidentiality agreement and Amex's approval, and some services may not be available yet [29]. Whether the kit's offers part is open to anyone else was not confirmed. No Chase equivalent was found.

## Constraints that shape the build

1. **Needs a native iPhone app for alerts.** An installed web app on iOS has no background location [13]. v2 is web only, its spec lists a mobile app as out of scope, and `web/next.config.mjs:14` disables geolocation entirely.
2. **20 places at a time.** iOS caps each app at 20 monitored regions. Apple's advice is to register only nearby ones and swap them as the user moves. iOS wakes a closed app when a boundary is crossed [14].
3. **Plaid does not say what a card earns.** Its docs list name, balance, limit and APR, not reward rates [15]. Rates need a second source: a small hand-checked file for the cards actually held, or a paid API.
4. **Card names need confirming.** Plaid's `name` and `official_name` are not reliable product names [15], so the user confirms each card once. v2 stores only `name` (`api/schema.sql`, `accounts`).
5. **Malls and plazas are ambiguous.** Many stores share one region. SwipeCaddy's release notes mention fixing drive-by alerts and busy plazas [6]. At a mall the alert should list the best card by category.
6. **Store rules override rates.** Visa is the only general credit card network Costco lists for its US warehouses [17], so the highest-earning card may not be accepted. An Amex, for example, is out.
7. **The Costco QR code stays in Costco's app.** Vārtā can remind and point to that app, not show the code.
8. **Installing on a phone.** A free Apple account works, but the app expires after 7 days and must be reinstalled [16]. The paid developer program removes that.

## Already in v2 and reusable

- Plaid link, encrypted tokens and sync, with a category on every transaction (`pfc_primary`, `pfc_detailed`)
- Alerts table and generator (`api/alerts.py`), advisor tool loop and eval harness
- Owner instance on the Mac over Tailscale with passkey lock; public demo with Plaid Sandbox data

`api/sync.py` drops any store location Plaid sends with a transaction. Keeping it could seed the list of places worth watching.

## Sources

1. https://chatgpt.ca/blog/claude-personal-finance-bank-data
2. https://www.online-tech-tips.com/anthropic-claude-personal-finance-plaid
3. https://cardpointers.com/apps/iphone/
4. https://cardpointers.com/pro/
5. https://offerbee.ai/blog/maxrewards-alternatives (a competitor's blog)
6. https://apps.apple.com/us/app/swipecaddy-which-card-to-use/id6791133361
7. https://apps.apple.com/us/app/cardcred/id6761225025
8. https://apps.apple.com/us/app/pickr-cards/id6759883915
9. https://www.joinkudos.com/blog/maxrewards-credit-card-app-review (a competitor's blog)
10. https://apps.apple.com/us/app/cardstack-credit-card-rewards/id6759270863
11. https://www.costco.com/f/-/costco-app
12. https://customerservice.costco.com/app/answers/answer_view/a_id/10294/~/digital-membership-card---general-faqs
13. https://frenchydigital.com/blog/pwa-vs-native-apps-2026
14. https://developer.apple.com/library/archive/documentation/UserExperience/Conceptual/LocationAwarenessPG/RegionMonitoring/RegionMonitoring.html
15. https://cardapi.dev/guides/plaid-credit-card-rewards (a vendor's guide)
16. https://developer.apple.com/support/compare-memberships/
17. https://customerservice.costco.com/app/answers/answer_view/a_id/719/~/what-payment-methods-are-accepted-at-costco
18. https://help.cardpointers.com/article/85-in-app-offer-syncing
19. https://play.google.com/store/apps/details?id=com.joinkudos.kudos_mobile
20. https://site.joinkudos.com/blog/kudos-vs-cardpointers-which-app-maximizes-your-rewards-better-2025
21. https://support.joinkudos.com/en/articles/13536890-overview-getting-started
22. https://www.joinkudos.com/privacy-policy
23. https://help.maxrewards.com/en/articles/5356681-how-does-maxrewards-secure-my-credentials-and-data
24. https://feedback.maxrewards.com/feature-requests/p/wont-connect-nor-sync-with-amex-or-chase
25. https://cardstack.money/app/features/auto-add-offers
26. https://github.com/yyss8/offers-camp (read: `providers/amex.js`, `providers/chase.js`, `schema.sql`)
27. https://github.com/pateljay134/Universal-Offer-Hub (README only)
28. https://www.nasdaq.com/press-release/american-expressr-launches-amex-offersr-plugin-chatgpt-2026-12-11
29. https://developer.americanexpress.com/products/nextgen-agentic-payments/overview
30. https://powerdrill.ai/blog/claude-personal-finance (quotes Anthropic's help article; the article itself was not read)
