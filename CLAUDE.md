# VARTA

**`main` holds the old app. Current work is on other branches.** Check which branch you're on before changing anything.

| Branch | What it is |
|---|---|
| `main` | GeoSentinel Terminal, the Streamlit class project submitted in May 2026, plus the manual Heroku deploy workflow for v2. Kept as is. |
| `claude/varta-v2-ec24da` | Vārtā v2: FastAPI and Next.js finance app, live demo at https://demo.vaartha.tech. Not merged into `main`. |
| `docs/geo-card-research` | v2 plus research for the newest direction (Dec 2026): which card and membership to use when you arrive at a store. The design isn't approved, so don't build it yet. |
| `feat/geo-card-rewards` | Only on Tarun's Mac, on purpose. Don't push it or recreate it. |

For v2 work, start from `claude/varta-v2-ec24da`. For card-rewards work, start from `docs/geo-card-research`. Never start either from `main`. Then read its own `CLAUDE.md` and `docs/superpowers/STATUS.md`, which is the up-to-date status.

If this file conflicts with a v2 branch's `CLAUDE.md` in a merge, keep the v2 one.

## The old app on `main`

Run it with `streamlit run app.py`. Only change it when Tarun asks for the old app by name.

- Constants live in `config.py`.
- It must keep working offline in demo mode, from the committed files in `data/demo/`.
- Report out-of-sample results only, never in-sample accuracy.

## Rules

- This repo is public. Never commit real transactions, balances or bank details, not even in tests. Use made-up data.
- Never read, print or log secrets. Never commit `.env`, `data/raw/`, `data/processed/` or `outputs/`.
- Conventional Commits, no AI attribution, never force-push.
- When data is missing or unverified, say so. Never invent numbers.
