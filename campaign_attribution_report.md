# Campaign Attribution Report

Data set: **5,000 visitors**, **334 leads**, **88 customers** (simulated).

## 1. Executive summary

- Best lead quality: **LinkedIn Ads** (average score 81.8).
- Overall visitor-to-lead conversion is 6.7%; lead-to-customer is 26.3%.
- Biggest leak after lead capture: **engaged -> opportunity**.
- Traffic without results: **Search-Generic** (Google Ads): 669 visitors, 5 customers.
- Traffic without results: **Influencer** (Instagram): 470 visitors, 1 customers.
- Traffic without results: **Reels-Giveaway** (Instagram): 461 visitors, 0 customers.
- Traffic without results: **Retarget-Cart** (Facebook Ads): 318 visitors, 1 customers.
- Traffic without results: **Broad-Awareness** (Facebook Ads): 298 visitors, 0 customers.

## 2. Channel attribution

| Channel | Visitors | Leads | Visitor→Lead | Customers | Lead→Customer | Avg score | Est. spend (₹) | Cost per customer (₹) |
|---|---|---|---|---|---|---|---|---|
| LinkedIn Ads | 574 | 33 | 5.75% | 19 | 57.6% | 81.8 | 54,530 | 2870 |
| Email | 516 | 78 | 15.12% | 28 | 35.9% | 78.6 | 2,580 | 92 |
| Organic SEO | 1069 | 69 | 6.45% | 19 | 27.5% | 72.0 | 8,552 | 450 |
| Google Ads | 1294 | 115 | 8.89% | 20 | 17.4% | 65.7 | 49,172 | 2459 |
| Facebook Ads | 616 | 18 | 2.92% | 1 | 5.6% | 41.0 | 11,088 | 11088 |
| Instagram | 931 | 21 | 2.26% | 1 | 4.8% | 37.4 | 20,482 | 20482 |

## 3. Campaign attribution

| Campaign | Channel | Visitors | Leads | Customers | Per 1,000 visitors | Verdict | Basis |
|---|---|---|---|---|---|---|---|
| Search-Generic | Google Ads | 669 | 39 | 5 | 7.5 | **Pause or rework** | 0.42x the overall customer rate per visitor |
| Search-Brand | Google Ads | 625 | 76 | 15 | 24.0 | **Scale** | 1.36x the overall customer rate per visitor |
| Pricing-Page | Organic SEO | 556 | 30 | 7 | 12.6 | **Fix** | 0.72x the overall customer rate per visitor |
| Blog-Guides | Organic SEO | 513 | 39 | 12 | 23.4 | **Scale** | 1.33x the overall customer rate per visitor |
| Influencer | Instagram | 470 | 16 | 1 | 2.1 | **Pause or rework** | 0.12x the overall customer rate per visitor |
| Reels-Giveaway | Instagram | 461 | 5 | 0 | 0.0 | **Pause or rework** | 0.0x the overall customer rate per visitor |
| Retarget-Cart | Facebook Ads | 318 | 15 | 1 | 3.1 | **Pause or rework** | 0.18x the overall customer rate per visitor |
| Broad-Awareness | Facebook Ads | 298 | 3 | 0 | 0.0 | **Pause or rework** | 0.0x the overall customer rate per visitor |
| ABM-Enterprise | LinkedIn Ads | 288 | 23 | 15 | 52.1 | **Scale** | 2.96x the overall customer rate per visitor |
| Thought-Leadership | LinkedIn Ads | 286 | 10 | 4 | 14.0 | **Fix** | 0.79x the overall customer rate per visitor |
| Newsletter | Email | 261 | 40 | 15 | 57.5 | **Scale** | 3.27x the overall customer rate per visitor |
| Webinar-Invite | Email | 255 | 38 | 13 | 51.0 | **Scale** | 2.9x the overall customer rate per visitor |

## 4. Funnel

| Step | Count | Conversion | Drop-off |
|---|---|---|---|
| visitors → lead | 334 | 6.7% | 93.3% |
| lead → engaged | 223 | 66.8% | 33.2% |
| engaged → opportunity | 130 | 58.3% | 41.7% |
| opportunity → customer | 88 | 67.7% | 32.3% |

## 5. Recommended actions

- **Pause or rework Search-Generic** (Google Ads): no meaningful customers for the traffic it brings.
- **Pause or rework Influencer** (Instagram): no meaningful customers for the traffic it brings.
- **Pause or rework Reels-Giveaway** (Instagram): no meaningful customers for the traffic it brings.
- **Pause or rework Retarget-Cart** (Facebook Ads): no meaningful customers for the traffic it brings.
- **Pause or rework Broad-Awareness** (Facebook Ads): no meaningful customers for the traffic it brings.
- **Scale Search-Brand** (Google Ads): 1.36x the overall customer rate per visitor.
- **Scale Blog-Guides** (Organic SEO): 1.33x the overall customer rate per visitor.
- **Scale ABM-Enterprise** (LinkedIn Ads): 2.96x the overall customer rate per visitor.
- **Scale Newsletter** (Email): 3.27x the overall customer rate per visitor.
- **Scale Webinar-Invite** (Email): 2.9x the overall customer rate per visitor.
- Re-engage stalled leads using `/analytics/reengagement`; each recommendation lists its basis.

## 6. Method and assumptions

- Verdict compares a campaign's customers per visitor with the overall rate (Scale ≥1.3x, Fix <0.8x, Pause <0.5x, needs ≥150 visitors).
- Lead scores are explainable (budget, intent, engagement, channel, industry, requirement); see `app/scoring.py`.
- Spend is an assumed cost per visitor per channel and is illustrative, not real billing data.