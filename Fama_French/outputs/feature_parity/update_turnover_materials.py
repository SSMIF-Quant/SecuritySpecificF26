"""Preserve previous artifacts and reconcile docs with confirmed TUR methodology."""
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[2];out=ROOT/'outputs/presentation'
archive=ROOT/'outputs/archive/before_turnover_definition_clarified'
if not archive.exists():shutil.copytree(out,archive,ignore=shutil.ignore_patterns('.build'))
p=ROOT/'README.md';t=p.read_text(encoding='utf-8').split('## Workbook feature parity')[0]
t+='''## Workbook feature parity

`python -m src.feature_parity` inventories every populated workbook cell/formula/cache, refits all ten historical model summaries, and audits coefficient and correlation outputs. It also runs at the end of `python main.py`. See `outputs/feature_parity/feature_parity_report.md`.

The user confirms TUR as a 15-stock turnover-sorted return spread: rank previous-month share volume divided by shares outstanding; this month's equal-weighted top-five return minus bottom-five return. Each stock used one most-recent yfinance shares value across the entire history. This supersedes the tentative CVX-growth explanation. Negative TUR returns are expected. The old volume-growth diagnostic is superseded and says nothing about this factor's validity.

The most-recent denominator introduces hindsight if its snapshot postdates historical formation months. It must not be presented as point-in-time research. Exact legacy reconstruction requires the original 15 shares values, retrieval date and consistent split basis. A separate historical-as-of shares version would be a robustness construction. Cached TUR alone cannot supply memberships or leave-one-out TUR. Do not substitute today's shares for the missing original snapshot.

`src/turnover_factor.py` implements lagged equal-weight sorting and target exclusion with explicit inputs, group sizes, no missing-shares imputation and a matching share-basis contract. It does not validate historical availability merely because supplied rows have monthly dates. Independent reconstruction remains blocked by missing original inputs.

`python -m src.turnover_factor --cached-exploratory` runs 15 separately labeled, retrospective cached-TUR fits. The parity audit also produces these when `run_cached_exploratory` is enabled. They use current provisional stock total excess returns over the same 71 months, HAC inference, a new TUR15 BH/BY family, and a separately labeled combined90 sensitivity. Existing original75/revised75 results are unchanged. The additional 15 cached fits are separate from the 450 existing fits. Self-inclusion, hindsight, post-selection and stock-return validation prevent final conclusions.

M9 uses original VOL; M10 uses target-specific leave-one-out VOL with the same published factors. No TUR hypothesis is inserted into their configuration or old testing families. All 49 tests pass. The incomplete Exposures FF5+VOL+QMJ label and stored TUR numerical discrepancies remain documented gaps. See data/reference/tur_user_provenance.json for user-supplied methodology versus independent verification.
''';p.write_text(t,encoding='utf-8')
p=ROOT/'docs/progress.md';p.write_text(p.read_text(encoding='utf-8')+'''

## Confirmed TUR portfolio definition (supersedes tentative growth interpretation)

The user confirms the same 15 stocks, equal-weighted top-five minus bottom-five current-month returns, sorted on previous-month volume/shares outstanding. Each stock used a fixed most-recent yfinance shares value. Negative factor returns are expected; the CVX-growth diagnostic is withdrawn as irrelevant. Missing original snapshot values/date block reconstruction and LOO membership. Later-dated fixed denominators introduce hindsight in historical ranks; a lagged numerator does not eliminate it.

Implemented turnover portfolio constructor and six additional tests; full suite 49 passed. Separately computed 15 cached-TUR exploratory fits and 90-test sensitivity, leaving original75/revised75 and primary tables unchanged. Cached TUR improves adjusted R² in 10/15 and has nine HAC/BH survivors in both TUR15 and combined90. These are retrospective associations, not independently validated or point-in-time factor evidence. Original published-factor/VOL survivor counts do not change in combined90. Presentation caveats updated to explain the fixed-denominator risk; current stock-return limits remain.
''',encoding='utf-8')
p=out/'speaker_notes.md';t=p.read_text(encoding='utf-8')
t=t.replace('450 regression fits and 42 passing tests','450 existing regression fits, 15 separate cached-TUR fits and 49 passing tests')
old=' M9 uses original VOL; M10 uses target-specific leave-one-out VOL. The parity audit also recovered an omitted TUR regression. Its stored results differ slightly from our refit, and its source and units remain unknown, so TUR is excluded from cross-stock conclusions.'
new='M9 uses original VOL; M10 uses target-specific leave-one-out VOL. TUR is another lagged high-minus-low return spread, sorted by volume over shares outstanding. Its fixed most-recent shares denominators introduce hindsight risk. Its cached results remain exploratory; original rankings and leave-one-out TUR cannot yet be verified.'
t=t.replace(old,new)
t=t.split('## Feature-parity audit qualification')[0]+'''## Feature-parity audit qualification

The original 450 fits exclude TUR; 15 additional cached-TUR exploratory fits are separately labeled. TUR15 and combined90 sensitivity are new test families, not replacements for original75/revised75. All 49 tests pass. Current primary model results and significance tables are unchanged.

The user confirms TUR uses the 15-stock universe, previous-month turnover ranks, equal-weight top five minus bottom five this-month returns, and a fixed most-recent yfinance shares-outstanding value for each stock. Negative TUR values are portfolio losses, not evidence of turnover growth. The previous CVX-growth interpretation and diagnostic are superseded.

With cached TUR, 10/15 stocks improve adjusted R² and nine survive HAC/BH in TUR15 and combined90. Original published-factor/VOL survivor counts are unchanged in combined90. Do not lead with these TUR counts as validated discoveries: the shares snapshot may postdate formation months, introducing hindsight, and the target can enter its own factor. The stock-return inputs remain provisional. Raw snapshot values/date and memberships are unavailable, so construction replication and LOO TUR cannot be computed. Historical-as-of shares would define a different robustness version. Do not replace the original snapshot with today's values.

The historical CVX refit still has N=71, R²=.635212637 and adjusted R²=.601013822, differing slightly from stored values. Numerical OLS replication is distinct from validating inputs or economic meaning. No final trading or predictive conclusion is justified.
'''
p.write_text(t,encoding='utf-8')
changes={
 'TUR excluded pending provenance; sources: current regression, replication and data-quality outputs.':'Cached TUR uses fixed recent shares: hindsight risk; original inputs and rankings remain unverified.',
 'Next: verify TUR provenance and stock actions, then rerun robustness before stock-analysis use.':'Next: recover TUR shares snapshot, test as-of shares and exclusions, and resolve stock-action gaps.'}
for file in [out/'.build/build_deck.py',out/'slide_content.md']:
    t=file.read_text(encoding='utf-8')
    for old,new in changes.items():t=t.replace(old,new)
    file.write_text(t,encoding='utf-8')
for name in ['audit_claims.py','write_sources.py','finalize_package.py']:
    p=out/'.build'/name;t=p.read_text(encoding='utf-8').replace('42 passed','49 passed').replace("'tests_passed':42","'tests_passed':49").replace('42 passing','49 passing').replace('Tests: 42','Tests: 49')
    p.write_text(t,encoding='utf-8')
print('Archived previous presentation; corrected current methodology, hindsight caveats and documentation.')
