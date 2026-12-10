"""Audit current results before any presentation authoring; archived runs are excluded."""
from pathlib import Path
import hashlib,json,subprocess,sys
import pandas as pd
import numpy as np
from statsmodels.stats.multitest import multipletests

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'outputs/presentation'
T=ROOT/'outputs/tables'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def rows(d,mask):return [int(i)+2 for i in d.index[mask]]


def audit():
    files=['README.md','docs/progress.md','docs/data-verification-plan.md','config.yaml',
        'outputs/reports/research_report.md','outputs/reports/independent_data_validation.md',
        'outputs/reports/data_quality_gate.json','src/regression.py','src/diagnostics.py','src/volume_factor.py',
        'src/independent_validation.py','main.py','Quant Team Updates.pptx']
    names=['regression_results','cvx_legacy_replication','extension_summary','individual_extensions',
        'individual_extensions_revised_volume','independent_source_classifications','independent_issues',
        'forecast_summary','primary_adj_r2','primary_hac_wald_p','factor_correlation','factor_spanning']
    d={name:pd.read_csv(T/(name+'.csv')) for name in names}
    files.extend('outputs/tables/'+name+'.csv' for name in names)
    r=d['regression_results'];p=r.query("return_type == 'total_return' and sample == 'common_primary'")
    assert len(r)==450 and len(p)==150 and p.n.eq(71).all()
    assert p.start.eq('2020-02').all() and p.end.eq('2025-12').all()
    assert p.analysis_status.eq('PROVISIONAL').all() and not p.final_conclusions_permitted.any()
    e=d['individual_extensions'];assert len(e)==75
    np.testing.assert_allclose(multipletests(e.hac_wald_p,method='fdr_bh')[1],e.hac_wald_p_individual_BH,atol=1e-10)
    revised=d['individual_extensions_revised_volume'];assert len(revised)==75
    np.testing.assert_allclose(multipletests(revised.hac_wald_p,method='fdr_bh')[1],revised.hac_q_BH_revised75,atol=1e-10)
    summary={}
    for name,g in e.groupby('factor',sort=False):
        s=d['extension_summary'].set_index('factor').loc[name]
        counts={'fit':int(g.delta_adj_r2.gt(0).sum()),'bh':int(g.hac_wald_p_individual_BH.lt(.05).sum()),
            'by':int(g.hac_wald_p_individual_BY.lt(.05).sum()),'mean_delta_adj_r2':float(g.delta_adj_r2.mean()),
            'significant_stocks':g.loc[g.hac_wald_p_individual_BH.lt(.05),'stock'].tolist(),
            'rows':rows(e,e.factor.eq(name)),'significant_rows':rows(e,e.factor.eq(name)&e.hac_wald_p_individual_BH.lt(.05))}
        assert counts['fit']==int(s.improved_count) and counts['bh']==int(s.bh_significant)
        summary[name]=counts
    revised_summary={}
    for name,g in revised.groupby('factor',sort=False):
        revised_summary[name]={'fit':int(g.delta_adj_r2.gt(0).sum()),'bh':int(g.hac_q_BH_revised75.lt(.05).sum()),
            'significant_stocks':g.loc[g.hac_q_BH_revised75.lt(.05),'stock'].tolist(),
            'significant_rows':rows(revised,revised.factor.eq(name)&revised.hac_q_BH_revised75.lt(.05)),
            'rows':rows(revised,revised.factor.eq(name))}
    legacy=d['cvx_legacy_replication'];b=legacy.set_index('model').loc['M1'];assert legacy.passed.all()
    assert abs(b.r2-.5797571406)<1e-9 and abs(b.adj_r2-.5474307668)<1e-9
    f=d['forecast_summary'];assert len(f)==150 and f.n.eq(21).all()
    assert f.start.eq('2024-04').all() and f.end.eq('2025-12').all()
    classes=d['independent_source_classifications'];gate=json.loads((ROOT/'outputs/reports/data_quality_gate.json').read_text())
    assert gate['requires_investigation_count']==int(classes.classification.eq('Requires investigation').sum())==13
    assert gate['results_provisional'] and not gate['final_conclusions_permitted']
    test=subprocess.run([sys.executable,'-m','pytest','-q','--tb=short'],cwd=ROOT,capture_output=True,text=True)
    (OUT/'.build/test_output.txt').write_text(test.stdout+test.stderr,encoding='utf-8')
    assert test.returncode==0 and '49 passed' in test.stdout
    result={'verified_date':'2026-11-12','slide_count':2,'team_slide_numbers':[34,35],
        'total_regressions':len(r),'groups':{str(k):int(v)for k,v in r.groupby(['return_type','sample']).size().items()},
        'primary_n':71,'legacy_cvx':{'n':int(b.n),'r2':float(b.r2),'adj_r2':float(b.adj_r2)},
        'original_family':summary,'revised_family':revised_summary,'tests_passed':49,
        'forecasts':{'comparisons':len(f),'n_each':21,'positive_vs_mean':int(f.oos_r2_vs_mean.gt(0).sum()),
            'positive_rows':rows(f,f.oos_r2_vs_mean.gt(0))},'quality_gate':gate,
        'classifications':classes.classification.value_counts().to_dict(),
        'source_hashes':{name:sha(ROOT/name)for name in files}}
    (OUT/'.build/audit.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    lines=['# Presentation evidence audit','',
        'Audit completed before slide authoring. Only the current outputs were used for empirical claims. The historical CVX checkpoint is explicitly labeled a price-return replication.',
        '',f'- Regressions: {len(r)} = 150 current common-sample + 150 legacy price common-sample + 150 maximum-available. The current primary analysis has 15 stocks × 10 specifications and 71 identical months, February 2020–December 2025.',
        '- Tests: 49 passed in a fresh run; full output in the private build directory.',
        f'- CVX legacy checkpoint: N={int(b.n)}, R²={b.r2:.9f}, adjusted R²={b.adj_r2:.9f}. This is not the current cash-reinvestment FF5 estimate.','',
        '## Current individual-addition family','', '| Factor | Higher adjusted R² | HAC + BH q < .05 | Surviving stocks |', '| --- | ---: | ---: | --- |']
    for k,v in summary.items():lines.append(f'| {k} | {v["fit"]}/15 | {v["bh"]}/15 | {", ".join(v["significant_stocks"]) or "none"} |')
    lines+=['','## Material qualifications','',
        '- All current return-based estimates are provisional. Main returns now compound daily cash-dividend reinvestment on a split-normalized share basis and subtract same-month RF. Full independent action completeness is unavailable for most companies.',
        '- Original-family BH correction includes 75 p-values: 15 stocks × five individual additions, including original VOL. It does not cover every number in the project.',
        '- The revised 75-test family replaces original VOL with target-specific leave-one-out VOL. LOO VOL improves adjusted R² for 10/15 and survives BH for 4/15 (JNJ, PG, KO, DUK). BAB then has one survivor, NEE, rather than two. The presentation must disclose the change in family.',
        '- Significance threshold is 5%. HAC uses Bartlett Newey–West covariance, small-sample correction, three lags at N=71, and an asymptotic Wald chi-square incremental test. Ordinary nested OLS F tests are distinct. BY sensitivity is more conservative.',
        '- The forecast experiment has 21 evaluation months, April 2024–December 2025, with 48 initial training observations and two-month-lagged factors. Only 1/150 stock/model comparisons beats the expanding historical mean. Revised vintages and assumed publication delay preclude a real-time prediction claim.',
        '- Thirteen stock input series require investigation. Two observed daily closing-price disagreements and incomplete independent dividend histories remain. Zero critical month-end contradictions does not mean fully validated total returns.',
        '- Headline counts remain unchanged from the previous summary despite the small estimate changes after cash-reinvestment methodology. Archived pre-validation results are not presented as current evidence.',
        '', '## Slide decision','',
        'Use the two reserved slides. Keep the existing section title and 16:9 Arial/white template. Slide 1 covers the question, factors and implementation. Slide 2 uses two editable count charts, with a visible provisional notice and next steps. No third slide is necessary for the 3–5-minute update. An optional validation expansion is outlined in speaker_notes.md.']
    (OUT/'evidence_audit.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print('Audit passed: current counts verified; BAB family change identified; provisional status required.')
    return result


if __name__=='__main__':audit()
