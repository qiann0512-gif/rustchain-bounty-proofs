# RustChain Block Explorer Bug Hunt (#517)

Test date: 2026-06-08 Asia/Shanghai

Wallet / miner ID: `github-qiann0512-gif`

Environment:
- OS: Microsoft Windows NT 10.0.26200.0
- Browser: Google Chrome 149.0.7827.54, headless screenshot mode
- Viewport: 1365 x 900
- Target: `https://50.28.86.131/explorer/`

## Pages Visited

1. Explorer home: `https://50.28.86.131/explorer/`
2. Working explorer anchors page: `https://50.28.86.131/explorer/anchors`
3. Broken root anchors route: `https://50.28.86.131/anchors`
4. Broken miner route: `https://50.28.86.131/explorer/miners`

## Screenshots

### 1. Explorer home

![Explorer home](./01-explorer-home.png)

### 2. Working explorer anchors page

![Explorer anchors](./02-explorer-anchors.png)

### 3. Root anchors route returns 404

![Root anchors 404](./03-root-anchors-404.png)

### 4. Explorer miners route returns 404

![Explorer miners 404](./04-explorer-miners-404.png)

## Findings

### Bug 1: visible Ergo Anchors links point to a missing route

Steps to reproduce:
1. Open `https://50.28.86.131/explorer/`.
2. Inspect or click the visible `Ergo Anchors` link in the top navigation or footer.
3. The page links to `/anchors`, which resolves to `https://50.28.86.131/anchors`.

Actual result:
- `https://50.28.86.131/anchors` returns HTTP 404.

Expected result:
- The link should point to the deployed anchors page, which currently works at `https://50.28.86.131/explorer/anchors`, or it should redirect there.

Evidence:
- `GET /anchors` -> `404 text/html`
- `GET /explorer/anchors` -> `200 text/html`
- The explorer HTML contains two `href="/anchors"` links.

### Bug 2: active miners table can remain stuck despite live miner API data

Steps to reproduce:
1. Open `https://50.28.86.131/explorer/`.
2. Observe the `Active Miners` card and `Miners - Active Attestations` table.
3. Compare with the live API response at `https://50.28.86.131/api/miners`.

Actual result:
- The explorer page includes the `Loading miners...` table state.
- `GET /api/miners` returns HTTP 200 and a JSON object shaped like `{ "miners": [...], "pagination": ... }`.

Expected result:
- The page should render miner rows from the nested `miners` array and show a useful empty/error state only when no data is available.

Probable cause:
- The frontend appears to fetch `/api/miners` as though it were a raw array, but the API returns an object with a nested `miners` array. A normalization step such as `Array.isArray(data) ? data : data.miners || []` would prevent this mismatch.

### Bug 3: direct miner explorer route returns 404

Steps to reproduce:
1. Visit `https://50.28.86.131/explorer/miners`.

Actual result:
- The route returns HTTP 404.

Expected result:
- If the miner view is intended to be directly accessible, the route should render the miner section or redirect to the explorer home with the miner section visible.

## Endpoint Checks

```text
/explorer/         200 text/html
/explorer/anchors 200 text/html
/anchors           404 text/html
/explorer/miners   404 text/html
/api/miners        200 application/json
/api/stats         200 application/json
```
