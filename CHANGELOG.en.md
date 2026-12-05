# Rassarpa · Changelog

[中文](CHANGELOG.md) · English

> This repo carries no separate version number; see the README for the current main state. This log records date sections per push batch; a dated section is the state of main at that time.

## 2026-12-02

### naming gains its source line

- The README naming line now carries the Xie Lingyun / Mount Luofu source, the 罗列／浮沉 couplet and the snake's posture, so readers need not open a separate volume.

## 2026-11-27

### Disk reclaim: test-entry guard + read-only cache inventory

- **`tests/test_spacing.py` entry fixed**: printing and `sys.exit` used to live at module top level, so unittest discover hit SystemExit on import and halted the whole suite (cases all green yet gate red — collateral damage). Now guarded behind `__main__`, with a unittest entry added; both runners read the same CASES table (⛔ no second copy of assertions). Direct run: ALL OK; discover: 7 tests OK.
- **New `tools/cache_report.py`**: zero-dependency read-only inventory (kind / path / size / rebuild evidence / reclaim risk, computed live, no stored counts). node_modules carries package.json + lockfile as dual evidence; the `npm ci` reclaim route is a suggestion only, executed after human confirmation. Ignore coverage degrades silently when git is absent. ⛔ results/ truth and assets untouched.
- Per one task card; changes stay in the working tree for human sign-off, ⛔ no auto-commit.

### The cross-engine gate gains a static fallback

> Basis: one task card's — structural-analogy survey and graceful-degradation refit (2026-11-27).

- **Gap**: `check_engines.py` judges rendered readings — gap in em, element-boundary delta in px — which needs Node, Playwright and a `results/*-pw.json`. With any of the three missing the main gate could only report "could not run". Yet two of the three invariants were always judgeable from source.
- **New `tools/static_engines.py`**: standard library only, no browser, no network. ① the `.cjk` root container must declare `text-autospace: no-autospace` explicitly (not declaring means handing it to the engine default); ② `cjk_spacing.mix_text()` must return a string carrying an ASCII space unchanged, character for character; ③ the `.mx` box width must fold to 0.25em.
- **Fallback wiring**: when `check_engines.py` finds no `*-pw.json` / `safari*.json` it switches to the static tier, records "main gate could not run, static fallback", and lists the two `lost` items. Exit-code semantics are unchanged: 0 only when all three static invariants pass.
- **One set of truth**: the static tier judges source shape only and never produces a `gap_em` or `element_delta` number.
- **Comments are not declarations**: comments are stripped before the rule body is read — otherwise a paragraph of prose could feed the gate.
- **What is lost**: `gap_em` (0.25em in source is not 0.25em as painted), and `element_delta` / `empty_spans_delta` (pixel deltas that exist only once measured).
- **Untouched**: the measured readings under `results/`, the rule bodies in `cjk-typo.css`, and the A1–A4 assertion chain in `selfcheck.py`.

### Branch protection: add quality-gate aggregate

- **Problem**: no branch protection; anyone could push straight to main, so the remote never checked anything.
- **Change**: a `quality-gate` aggregate job at the end of `selfcheck.yml` (`needs: [checks, engines]`, `if: always()`): both must succeed; failure, cancellation, or skip turns it red.
- **Why not pin the matrix jobs**: engine matrix names change as engines come and go, which silently expires a required check.
- **Alongside**: main now requires `quality-gate`, `strict: true`, `enforce_admins: true`; everything goes through PRs.
- **Untouched**: criteria, `tools/selfcheck.py`, `tests/`, and the volumes.

## 2026-11-23

### Unreleased (2026-11-23)

External code review (GitHub Copilot CLI, read-only), 1 medium / 2 low:

- **Pure English text nodes no longer get a spacing element**: the leading group of `RE_BOUNDARY` was `[{ANS}]+`, so `<p>hello</p>` came back as `hell` + `o` with a `cjk-spacing` element inside the word. It now captures a single ideograph only.
- **README states what `.cjk` actually does**: it only disables the engine's automatic spacing; the quarter-em gap comes from `.mx` boxes or the `cjk-spacing` elements the script inserts.
- **`measure_pw.mjs` no longer passes on an unknown engine**: `--engine typo` used to skip every engine, leave `failed` empty and exit 0; it is now validated up front and exits 2.

### Unreleased (2026-11-23, second batch: CI gate)

CI review (GitHub Copilot CLI, read-only), 3 medium / 3 low, adopted as follows:

- **Fixed**: the mutation arm of `tools/selfcheck.py --self-test` edited the first occurrence of `CJKSpacing`, which sits in prose, so the real `new CJKSpacing(...)` call was untouched and the self-test could only ever report "the gate has teeth". It now mutates the call site and the mutant is rejected as it should be (locally `rc=0`, previously `rc=3`).
- **CI added**: `python3 tools/selfcheck.py --self-test` in the `checks` job, so a toothless self-check now fails.
- **CI added**: workflow-level `permissions: contents: read`, `concurrency` to cancel superseded runs, timeouts (20 min `checks`, 35 min `engines`), and `cache: npm` on both `setup-node` steps.
- **CI changed**: third-party actions pinned to commit SHAs with the version kept in a comment.
- **Not adopted**: dropping the darwin restriction in `check_engines.py`. Linux CI has no 苹方/宋体, so engines add no gap there by environment, not by regression; making that a gate would manufacture false reds.

## 0.1.1 (2026-11-20)

Fixes found the same day the first release went out, all in the "mangles the user's text" and "breaks on someone else's machine" categories.

- **Fixed**: `cjk_spacing.js` removed an existing ASCII space at the boundary (`中 a 中` → `中a中`), contradicting `cjk_spacing.py` and the rule book. Now an existing space is left alone: no box, no deleted characters.
- **Fixed**: the no-lookbehind fallback path wrapped the preceding ideograph inside the spacing box and advanced one character too far, swallowing the next character; punctuation squeezing had the same defect. It now slices the prefix and advances by the real match length.
- **Fixed**: `glyph_optical_correct.py` threw a full traceback when `fontTools` was missing; it now prints one line. That is the only tool here with an external dependency.
- **Tests**: added `tests/test_spacing_js.mjs` (jsdom, 14 checks), run in CI.
- **CI**: per-document checks switch to `git ls-files -z`, so filenames with spaces no longer break the loop.

## 0.1.0 (2026-11-20)

First public release. Directory, package and branch names are all `rassarpa`.

- **Default flipped**: the gap is now produced by `.mx` empty inline boxes at a quarter em; `text-autospace` is demoted to an opt-in class `.cjk--autospace`. Measured reasons: engines give 1/8 em, the spec offers no width parameter, and Safari adds on one side only.
- **Removed** the `@supports not (text-autospace: normal)` fallback: the property is recognized since Chrome 140, so the block never fired.
- **Added** the web-side hard rules (T01/T07/T08/T11/T11b/T13) and font-licensing rules (F03/F04/F06) to §9 of `SKILL.md`, keeping upstream rule IDs for later reconciliation.
- **Added three tools**: `cjk_spacing.js` (per-text-node wrapping, keeps `unicode-bidi: isolate`), `cjk_spacing.py` (same rules server-side), and `check_spacing_consistency.py` (numeral–measure-word consistency).
- **Added optical correction**: `glyph_optical_correct.py` aligns ink centres rather than advance boxes, fixing a `1` that floats and an `8` that sits left in a numeric grid.
- **Self-check**: `tools/selfcheck.py` runs five checks (API names, referenced files present, §9 IDs anchored, stylesheet red lines, consistency checker has teeth); CI runs it too.
- **Known gap**: Safari and Firefox are not measured locally. One-sided gaps and dropped gaps at element boundaries are cited from WebKit records and marked unverified.
