# VARTA

**`main` holds the old app. Current work is on other branches.** Check which branch you're on before changing anything.

| Branch | What it is |
|---|---|
| `main` | GeoSentinel Terminal, the Streamlit class project submitted in May 2026, plus the manual Heroku deploy workflow for v2. Kept as is. |
| `claude/varta-v2-ec24da` | Vārtā v2: FastAPI and Next.js finance app, live demo at https://demo.vaartha.tech. Not merged into `main`. |
| `feat/geo-card-rewards` | Newest direction (Dec 2026), cut from v2: which card and membership to use when you arrive at a store. |

For v2 or card-rewards work, start from that branch, not from `main`. Then read its own `CLAUDE.md` and `docs/superpowers/STATUS.md`, which is the up-to-date status.

If this file conflicts with a v2 branch's `CLAUDE.md` in a merge, keep the v2 one.

## The old app on `main`

Run it with `streamlit run app.py`. Only change it when Tarun asks for the old app by name.

- Constants live in `config.py`.
- It must keep working offline in demo mode, from the committed files in `data/demo/`.
- Report out-of-sample results only, never in-sample accuracy.

## Rules

- Never read, print or log secrets. Never commit `.env`, `data/raw/`, `data/processed/` or `outputs/`.
- Conventional Commits, no AI attribution, never force-push.
- When data is missing or unverified, say so. Never invent numbers.
