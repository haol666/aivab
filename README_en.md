# AI Video Analysis Base (aivab)

**Neutral-brand, self-hostable video AI analysis base** — multi-stream ingestion, real-time object detection (D-FINE, Apache-2.0), polygon rule engines, and optional LLM re-verification via OpenAI-compatible endpoints.

- **Open source compliance**: derived from an MIT-licensed project. The upstream copyright and MIT license text are preserved verbatim in `LICENSE`; see `NOTICE.md`. No AGPL components or unauthorized commercial fonts are shipped; a CI license gate blocks any reintroduction.
- **Private deployment**: fully air-gapped capable; all data stays on your network.
- **Dual platform**: x86_64 / ARM64 ZLMediaKit binaries, statically linked against OpenSSL 3.5.9 (no dynamic libssl dependency).

## Quick start

```bash
pip install -r requirements-linux.txt        # or requirements-windows.txt
python manage.py runserver 0.0.0.0:10001
```

Default account `admin` / `admin888` — change it immediately after first login.

Requires Python 3.10+, FFmpeg, and `libsrtp2-1`. Full documentation (scenarios, deployment, CI pipeline) is in the [Chinese README](README.md).

## License

MIT — see `LICENSE`. Redistribution must retain the copyright and license notice; see `NOTICE.md` for provenance.
