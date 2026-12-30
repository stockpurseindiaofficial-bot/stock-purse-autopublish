# Stock Purse (@stockpurseindia) — 100% ₹0 Cloud Auto-Publish Setup Guide

Runs completely on **GitHub Actions (Free Tier)** even when your **MacBook Air is OFF**. Zero paid subscriptions.

## 1. Create Free GitHub Repo (2 mins)
1. Sign in to [github.com](https://github.com) (you can use `stockpurseindiaofficial@gmail.com`).
2. Create a new repository named `stock-purse-autopublish` (Private or Public; Private gets 2,000 free mins/month, Public gets unlimited).
3. Upload/push all files from this ZIP into the repository.

## 2. Get Your 4 Free API Keys (10 mins — One-Time Only)

### A. Gemini API Key (100% Free Tier — News Verification & Telugu/English Copy)
1. Go to [aistudio.google.com/apikey](https://aistudio.google.com/apikey).
2. Click **Create API key** → copy it as `GEMINI_API_KEY`.

### B. Meta Graph API (100% Free — Instagram `@stockpurseindia` + Facebook Page `Stock Purse`)
1. Go to [developers.facebook.com](https://developers.facebook.com) → **My Apps → Create App → Business**.
2. Add **Instagram Graph API** and **Pages API** products.
3. In Graph API Explorer, generate a **Page Access Token** with permissions:
   `pages_manage_posts`, `pages_read_engagement`, `instagram_basic`, `instagram_content_publish`.
4. Exchange it for a **Long-Lived Token** (valid 60 days, or create a permanent System User token in Meta Business Suite).
5. Save as GitHub Secrets: `META_ACCESS_TOKEN`, `IG_BUSINESS_ACCOUNT_ID`, `FB_PAGE_ID` (`61598304689163`).

### C. Threads API (100% Free — `@stockpurseindia`)
1. In the same Meta Developer App, add the **Threads API** product.
2. Generate your Threads token with `threads_basic`, `threads_content_publish`.
3. Save as GitHub Secrets: `THREADS_ACCESS_TOKEN`, `THREADS_USER_ID`.

### D. X (Twitter) API v2 Free Tier (100% Free — 500 posts/month)
1. Go to [developer.x.com](https://developer.x.com) → sign up for the **Free** tier.
2. Create a Project & App → set **User authentication settings** to **Read and Write**.
3. Copy `API Key`, `API Secret`, `Access Token`, `Access Token Secret` into GitHub Secrets:
   `X_API_KEY`, `X_API_SECRET`, `X_ACCESS_TOKEN`, `X_ACCESS_SECRET`.

## 3. Add Secrets in GitHub & Go Live (2 mins)
1. Open your GitHub repo → **Settings → Secrets and variables → Actions → New repository secret**.
2. Add all keys above.
3. Go to **Actions → Stock Purse Cloud Auto-Publish → Run workflow** to test with `premarket` or `fii_dii`!
4. Once verified, it runs automatically **Mon–Fri 9:08 AM to 6:30 PM IST** even with your MacBook completely shut down.

## Editorial & Branding Safeguards Built Into Code
- **Zero-Miss State (`state/seen_items.json`):** Stores `last_bse_filing_id` and event hashes so no filing is skipped or duplicated.
- **Clickbait Filter (`config/trusted_sources.json`):** Blocks low-tier clickbait domains and ranks BSE/NSE official filings first.
- **Strict Smart Money Filter (`config/marquee_investors.json`):** Only posts Promoters, Marquee Investors, and Top Mutual Funds.
- **Zero "AI content" Policy (`src/analyzer.py` + `src/card_renderer.py`):** Programmatic HTML/CSS → PNG renders carry zero AI metadata, and the sanitizer strips any forbidden AI phrases.
