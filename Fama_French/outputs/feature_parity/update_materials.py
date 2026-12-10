"""Archive pre-audit deliverables before adding explicit parity caveats."""
from pathlib import Path
import shutil,json,hashlib
ROOT=Path(__file__).resolve().parents[2]
archive=ROOT/'outputs/archive/before_feature_parity'
if not archive.exists():
    archive.mkdir(parents=True)
    for name in ['tables','reports','presentation']:
        shutil.copytree(ROOT/'outputs'/name,archive/name,ignore=shutil.ignore_patterns('.build'))
    shutil.copy2(ROOT/'outputs/research_results.xlsx',archive/'research_results.xlsx')
    hashes={str(p.relative_to(ROOT/'outputs')):hashlib.sha256(p.read_bytes()).hexdigest()
        for name in ['tables','reports'] for p in (ROOT/'outputs'/name).rglob('*') if p.is_file()}
    (archive/'result_hashes.json').write_text(json.dumps(hashes,indent=2))

p=ROOT/'README.md'
text=p.read_text(encoding='utf-8')
if '## Workbook feature parity'not in text:
    text+='''

## Workbook feature parity

`python -m src.feature_parity` inventories every populated legacy cell, formula and cached value, and refits all ten original model-summary rows. It also runs at the end of `python main.py`. See `outputs/feature_parity/feature_parity_report.md` and CSV comparison tables. The original workbook and existing research results remain preserved.

TUR in `Regression Data!O` was omitted from the original migration scope. Its 71-observation CVX regression is now independently recomputed numerically, with retained discrepancies against stored outputs. Its provenance, economic definition, units, construction and availability timing are unknown; TUR is quarantined and excluded from cross-stock research. No replacement history is inferred. The incomplete Exposures model label FF5+VOL+QMJ remains a documented gap.

M9 uses original VOL; M10 uses target-specific leave-one-out VOL with the same published factors. Existing original75 and revised75 BH/BY families are unchanged; no TUR hypotheses have been appended. The full suite now includes four parity tests (42 total). The presentation explicitly notes the incomplete TUR migration and source validation.
'''
    p.write_text(text,encoding='utf-8')
p=ROOT/'docs/progress.md'
t=p.read_text(encoding='utf-8')
if 'Feature-parity correction'not in t:
    t+='''

## Feature-parity correction

The original migration omitted TUR as a research specification, despite importing its cached observations. Full inventory and comparisons now reside in outputs/feature_parity. The summary loader formerly accepted repeated coefficient rows based on model-label prefixes; it now selects numeric N summary rows. All ten historical summaries and all populated coefficient rows are independently refitted. TUR is numerically reproducible but its stored results differ slightly and its source is unidentified. No TUR cross-stock conclusions are permitted. Seven correlation formulas reference the wrong displayed factor pair; the workbook also mixes sample windows. Existing same-sample Python results remain supported for their defined families, not as complete coverage of every workbook label.

Prior tables/reports/presentation were copied to outputs/archive/before_feature_parity. Primary regression tables remain untouched. M9 original VOL / M10 target-specific LOO VOL identities are explicit in config. The complete suite passes 42 tests. Presentation caveats updated only after this audit; no speculative histories or test-family changes.
'''
    p.write_text(t,encoding='utf-8')
out=ROOT/'outputs/presentation'
p=out/'speaker_notes.md';t=p.read_text(encoding='utf-8').replace('450 regression fits and 38 passing tests','450 regression fits and 42 passing tests')
insert=' M9 uses original VOL; M10 uses target-specific leave-one-out VOL. The parity audit also recovered an omitted TUR regression. Its stored results differ slightly from our refit, and its source and units remain unknown, so TUR is excluded from cross-stock conclusions.'
if 'The parity audit also recovered'not in t:t=t.replace('## Slide 2 script',insert+'\n\n## Slide 2 script')
t+='\n\n## Feature-parity audit qualification\n\nThe 450 existing fits exclude TUR. Their results remain unchanged, within the original stated hypothesis families. The original 38-test suite is preserved and four new parity tests bring the total to 42. TUR numerical replication is separate from independent source validation. Its historical refit has N=71, R²=.635212637 and adjusted R²=.601013822; stored R²=.6351882 does not match within stored precision. No claim that the workbook has been fully migrated is warranted. See outputs/feature_parity for all summary, coefficient and correlation checks. The original incomplete FF5+VOL+QMJ Exposures label remains unimplemented.\n'
p.write_text(t,encoding='utf-8')
# Synchronize exact slide wording with the reproducible native-chart builder.
changes={
 'Monthly excess returns. OLS estimates, HAC inference and FDR adjustments.':'M9: original VOL; M10: leave-one-out VOL. Monthly excess returns; OLS, HAC and FDR.',
 'Sources: current regression, replication and data-quality outputs.':'TUR excluded pending provenance; sources: current regression, replication and data-quality outputs.',
 'Next: resolve action coverage and price gaps, then rerun before stock-analysis use.':'Next: verify TUR provenance and stock actions, then rerun robustness before stock-analysis use.'}
for file in [out/'.build/build_deck.py',out/'slide_content.md']:
    t=file.read_text(encoding='utf-8')
    for old,new in changes.items():t=t.replace(old,new)
    file.write_text(t,encoding='utf-8')
for name in ['audit_claims.py','write_sources.py','finalize_package.py']:
    p=out/'.build'/name;t=p.read_text(encoding='utf-8').replace('38 passed','42 passed').replace("'tests_passed':38","'tests_passed':42").replace('38 passing','42 passing').replace('Tests: 38','Tests: 42')
    # Frozen primary research files must stay unchanged; updated config is intentional.
    p.write_text(t,encoding='utf-8')
print('Archived original results/presentation; updated audit documentation and presentation caveats.')
