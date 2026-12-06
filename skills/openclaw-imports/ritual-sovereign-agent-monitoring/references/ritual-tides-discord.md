# Ritual Tides Discord — How to Read It Without a Token

## The only place Ritual publishes missions/announcements

Boss's question pattern: "ada task baru dari tim Ritual?" or "dari
ritual suruh apa?" — answer always lives in **Ritual Tides** Discord,
nowhere else. The public web (blog, docs, explorer) has **no** task
list.

## Server metadata (verified 2026-07-03)

| Field | Value |
|---|---|
| Server name | Ritual Tides |
| Guild ID | `1160934379468636230` |
| Members | 2,729 |
| Online | 357 |
| Invite (permanent) | `https://discord.gg/ritualtides` (handle slug) |
| Invite API URL | `https://discord.com/api/v10/invites/ritualtides?with_counts=true` |
| Widget JSON | `https://discord.com/api/v10/guilds/1160934379468636230/widget.json` (public member list, NO message history) |
| Default invite channel | `💡｜welcome` (`1301178947526070272`) |

## What we can and cannot pull from VPS

**Can:**
- Server metadata (name, count, online) via invite API — works without auth
- Widget member list (top 100 online only, **no messages**) — works without auth
- Join server if Boss shares a one-time MFA-bypass token (don't ask for this)

**Cannot (without Boss's Discord OAuth token):**
- Read channel message history (the `Ritual Tides` archive is the actual mission list)
- See which channels exist (only the invite-default `welcome` channel is publicly named)
- Search messages
- React, post, or use the chat surface

So from VPS the answer to "ada task baru?" is necessarily **incomplete**.
Three ways Boss can fix that, in order of friction:

1. **Paste a screenshot** of the relevant Discord channel into Telegram.
   I can vision-analyze it and act on it.

2. **Drop a `.txt` / `.json` export** from DiscordChatExporter
   (https://github.com/Tyrrrz/DiscordChatExporter) into
   `/root/DISCORD EXPORT/`. Naming convention:
   `RitualTides_#announcements_2026-07.txt` — multiple files fine,
   one per channel. Once dropped, tell me "cek `/root/DISCORD EXPORT/`"
   and I'll parse them.

3. **Hand me a Discord token**. Don't do this unsolicited — tokens are
   as sensitive as the wallet key, and we shouldn't normalize asking
   for them. Only mention this option if Boss explicitly says "I want
   you to log into Discord."

## What NOT to do

- Don't try to bypass the auth wall by scraping the Discord client web
  app via headless Chrome — Discord serves an empty SPA shell without
  auth, the JS fetches messages from authenticated endpoints, and the
  browser fingerprinting will get the headless session flagged.
- Don't claim "I checked Discord" when you didn't. The check was the
  invite API call + widget JSON, which gives metadata, not history.
  Be explicit: "I can see the server exists; I can't see the channel
  contents from VPS."

## Likely channel names (unverified, educated guesses based on Discord
## conventions + ritualfoundation's bilingual community)

If Boss drops an export and asks "which channels matter?", these are
the candidates worth prioritizing:

- `📣｜announcements` — Ritual team official drops (most likely home of missions)
- `🤖｜sovereign-agents` — agent-specific channels, bug reports, deployments
- `💧｜faucet` — faucet codes / daily drops
- `🛠｜dev-help` — community technical support
- `🌊｜general` — anything else

Don't pre-filter — read the export and let content decide.