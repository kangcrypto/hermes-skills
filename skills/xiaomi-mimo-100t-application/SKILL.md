---
name: xiaomi-mimo-100t-application
description: Filling out the Xiaomi MiMo Orbit 100T Token Creator Incentive Program application form at 100t.xiaomimimo.com
trigger: "xiaomi mimo 100t application form"
tags:
  - xiaomi
  - mimo
  - llm
  - api
  - developer-program
  - token
---

# Xiaomi MiMo 100T Application — Form Filling Guide

## Context
Xiaomi MiMo Orbit 百万亿 Token 创造者激励计划 (100 Trillion Token Creator Incentive Program) offers free API tokens to developers. Applications submitted at `https://100t.xiaomimimo.com/`.

## Form URL
https://100t.xiaomimimo.com/

## Key Observations (Trial & Error)

### Page Behavior
- **Default language is Chinese** — click "EN" button (top-right) to switch to English
- The form is hidden on the landing page — click **"立即申请"** (Apply Now) button to reveal it
- **Form state is NOT persisted** — clicking "返回" (Back) or refreshing the page WIPES all data immediately. Do NOT navigate away.
- Countdown timer shows remaining days; tokens still available while countdown > 0

### Form Fields

| # | Field | Type | Mandatory | Notes |
|---|---|---|---|---|
| 01 | Email | text input | ✅ | Used for evaluation results + platform registration. Suggest GitHub-associated email. |
| 02 | AI Dev/Agent Tools | multi-select buttons | ✅ | Options: OpenClaw, Claude Code, Codex, Hermes Agent, OpenCode, KiloCode, Cursor, Windsurf, Aider, Cline, 其他 (Other) |
| 03 | Underlying Model Series | multi-select buttons | ✅ | Options: Claude, Gemini, GPT, MiMo, DeepSeek, 豆包 (Doubao), MiniMax, 其他 |
| 04 | Project Description | textarea | ✅ | **1,200 character HARD LIMIT** — text truncates silently at limit. Write concise, impactful prose. Min 100 words. Include: (1) core pain point solved, (2) core logic flow (long-chain reasoning, multi-agent, etc.) |
| 05 | Proof Materials | file upload + URL field | Optional | Upload: bills, logs, screenshots (jpg/png/gif/webp/mp4/mov/wmv, max 5 files, 20MB each). URL field: GitHub link or live demo. |

### How to Fill
1. Navigate to `https://100t.xiaomimimo.com/`
2. Click "EN" for English (or use Chinese if preferred)
3. Click "立即申请" button to open form
4. Fill fields in order — email first, then click tool buttons (they toggle), then model buttons, then description
5. **Write description in a text editor first** to check character count before pasting into the 1,200-char limit field
6. Skip or fill optional fields
7. Click "提交" (Submit)

### File Upload Limitation
The file upload input is **hidden** (`type="file"` with CSS `display:none`). It cannot be programmatically populated via browser console or JS in headless Browserbase sessions. **Manual upload required** — click the drag-drop button and select files from filesystem. Supported: jpg, jpeg, png, gif, webp, mp4, mov, wmv. Max 5 files, 20MB each.

### Proof URL Field Note
If providing a GitHub link in field 05, ensure it **matches the project described** in field 04. Mismatched links (e.g., describing a Flutter Video Clipper but linking to an unrelated blockchain repo) may reduce credibility. Link the actual project repo when possible.

### Selection Behavior
- Tool buttons and model buttons are **toggle multi-select** — click to select, click again to deselect
- Selected state visually highlights the button

### After Submit
- Evaluation takes **3 working days**
- Approved applicants receive email with instructions to register on the MiMo platform using the same email
- If no email received after 3 days, resubmit the form

## Links
- Application form: https://100t.xiaomimimo.com/
- API Platform: https://platform.xiaomimimo.com/
- Documentation: https://platform.xiaomimimo.com/#/docs/welcome
- MiMo homepage: https://mimo.xiaomi.com/
- AI Studio: https://aistudio.xiaomimimo.com

## Campaign Period
28 April – 28 May 2026 (or until tokens run out)