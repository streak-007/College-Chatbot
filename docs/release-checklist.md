# Release Checklist — v1.0.0

- [ ] `python scripts/verify.py --stage 9` passes (with hybrid `eval_test_gate` after H-4/H-6, or documented lexical-only Gate G1-A)
- [ ] `python scripts/check_rules.py` exits `0`
- [ ] Cross-model §9.1 review PASS on `stage/09-release`
- [ ] College office KB approval complete (H-8) and `scripts/seed_faqs.py` run on `jcet-faq-prod`
- [ ] `GEMINI_EMBEDDINGS_ENABLED=false` and `GEMINI_GENERATION_ENABLED=false` in Production (`R-03.11`)
- [ ] All Production & Preview env vars set in Vercel (secrets marked Sensitive)
- [ ] `python scripts/smoke.py --base-url <preview-url>` PASS
- [ ] One rollback rehearsal performed on Preview deployment
- [ ] `python scripts/smoke.py --base-url <prod-url>` PASS
- [ ] Custom domain DNS verified (if configured) and Vercel Cron (`30 2 * * *`) confirmed active
- [ ] Announcement text shared with college stakeholders
