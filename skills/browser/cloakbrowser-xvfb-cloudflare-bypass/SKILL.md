---
name: cloakbrowser-xvfb-cloudflare-bypass
description: Bypass Cloudflare "Just a moment" challenge using CloakBrowser + xvfb-run headed mode
triggers:
  - cloakbrowser blocked by cloudflare
  - just a moment cloudflare
  - cloakbrowser headless fails
---

# CloakBrowser + xvfb-run Cloudflare Bypass

## When to Use
CloakBrowser fails with headless mode against OpenAI/custom Cloudflare configs that show "Just a moment..." challenge. Use this technique when stealth browser still gets blocked.

## The Problem
- CloakBrowser headless mode → Cloudflare still shows challenge
- `humanize=True` → `TypeError: unexpected keyword argument 'extra_args'`
- Standard wait times (3-8s) not enough

## The Solution
Use xvfb-run for headed mode with virtual display:

```bash
source /root/cloak_venv/bin/activate
xvfb-run -a python3 -c "
from cloakbrowser import launch

browser = launch(headless=False)
page = browser.new_page()
page.set_viewport_size({'width': 1920, 'height': 1080})

page.goto('https://TARGET_URL', timeout=45000)
page.wait_for_timeout(8000)

print('Title:', page.title())
print('URL:', page.url)
print(page.inner_text('body')[:3000])

browser.close()
" 2>&1
```

## Why It Works
- xvfb creates virtual X display (headed mode without physical monitor)
- Cloudflare's bot detection treats headed mode as more "real"
- Longer wait times (8s) allow JS challenge to fully resolve

## Prerequisites
```
/root/cloak_venv/          # CloakBrowser venv (uv pip install -e .)
/usr/bin/xvfb-run         # Xvfb virtual framebuffer

# Activate venv first:
source /root/cloak_venv/bin/activate
```

## Use Case: Scraping Notion Pages (Client-Side Rendered)

Notion pages use heavy client-side JS rendering. Standard approaches fail — use xvfb + CloakBrowser with these specifics:

### Extracting Code Blocks from Notion

Notion code blocks are accessible via CSS selector `[class*="code"]`:
```python
source /root/cloak_venv/bin/activate
xvfb-run -a python3 << 'PYEOF' 2>&1
from cloakbrowser import launch

browser = launch(headless=False)
page = browser.new_page()
page.set_viewport_size({'width': 1920, 'height': 1080})

page.goto('NOTION_PAGE_URL', timeout=45000)
page.wait_for_timeout(12000)  # Notion needs longer to hydrate

# Scroll to load all content
for _ in range(3):
    page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
    page.wait_for_timeout(2000)

# Extract all code blocks
elements = page.query_selector_all('[class*="code"]')
for i, el in enumerate(elements):
    print(f'=== CODE {i} ===')
    print(el.inner_text())

browser.close()
PYEOF
```

### Key Findings
- **Wait time**: 12s minimum for Notion (vs 8s for Cloudflare)
- **CSS selector**: `[class*="code"]` catches all Notion code blocks
- **Heredoc `<<'PYEOF'`**: Better than inline Python strings for multi-line scripts
- **Scroll to bottom**: Required to lazy-load remaining content

## Test Sites
- OpenAI Codex form: https://openai.com/form/codex-for-oss/
- Cloudflare challenge check: any site with cloudflare in body
- Notion: any Notion page with code blocks

## Pitfalls
- Don't use extra_args in launch() — causes TypeError
- headless=False required with xvfb-run (headed mode)
- xvfb-run -a flag auto-assigns display number
- pipx packages NOT available in execute_code environment — use `pip install --break-system-packages` or activate the venv directly
- heredoc `<<'PYEOF'` (quote the delimiter) prevents shell variable expansion of `$` in Python code