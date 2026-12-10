"""Compact, publication-oriented figures saved in raster and vector formats."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
from statsmodels.graphics.tsaplots import plot_acf
import statsmodels.api as sm
import numpy as np
import pandas as pd
import seaborn as sns

PALETTE = ['#235789','#d97240','#32936f','#8e6caa','#b08d22']
EXTRA = ['MOM','BAB','QMJ','LIQ','VOL']


def create_charts(out,config,a):
    sns.set_theme(style='whitegrid',context='paper',font='DejaVu Sans',font_scale=1.08)
    plt.rcParams.update({'svg.fonttype':'none','axes.titleweight':'bold','axes.spines.top':False,
                         'axes.spines.right':False,'savefig.facecolor':'white','axes.unicode_minus':False})
    out.mkdir(parents=True,exist_ok=True)
    stocks = config['tickers']
    models = list(config['models'])
    primary = a['primary']
    subtitle = 'Monthly cash-reinvestment return | Feb 2020–Dec 2025 | N = 71 per stock'
    files = []

    def save(fig,name,title,note=None,caption=None):
        fig.suptitle(title,fontsize=17,fontweight='bold',x=.03,ha='left',y=.995)
        height = fig.get_size_inches()[1]
        prefix='PROVISIONAL | ' if a.get('quality_gate',{}).get('results_provisional') else ''
        caption_artist = fig.text(.03,.995-.35/height,prefix+(caption or subtitle),fontsize=10,color='#555555',va='top')
        fig.tight_layout(rect=(.015,.045,.99,min(.91,.995-.70/height)))
        if note:
            fig.text(.03,.018,note,fontsize=8.2,color='#555555')
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        if fig._suptitle.get_window_extent(renderer).overlaps(caption_artist.get_window_extent(renderer)):
            raise ValueError(f'Overlapping figure title and subtitle: {name}')
        for fmt in config['output']['formats']:
            path = out/f'{name}.{fmt}'
            fig.savefig(path,dpi=config['output']['dpi'],bbox_inches='tight',metadata={'Creator':'Fama–French Python pipeline'})
            files.append(str(path.name))
        plt.close(fig)

    def pivot(frame,value,col='model'):
        return frame.pivot(index='stock',columns=col,values=value).reindex(stocks).reindex(columns=models if col=='model' else EXTRA)

    fig,axes = plt.subplots(1,2,figsize=(16,9),gridspec_kw={'width_ratios':[1.3,1]})
    adj = pivot(primary,'adj_r2')
    sns.heatmap(adj,annot=True,fmt='.2f',cmap='YlGnBu',ax=axes[0],cbar_kws={'label':'Adjusted R²'})
    axes[0].set_title('Adjusted R²'); axes[0].set_xlabel('Model'); axes[0].set_ylabel('Stock')
    ranking = adj.rank(axis=1,ascending=False,method='min')
    sns.heatmap(ranking,annot=True,fmt='.0f',cmap='YlGnBu_r',ax=axes[1],cbar=False,vmin=1,vmax=10)
    axes[1].set_title('Within-stock rank (1 = highest adjusted R²)'); axes[1].set_xlabel('Model'); axes[1].set_ylabel('')
    save(fig,'model_comparison','Additional factors: fit and model rankings','M9 uses original VOL. M10 replaces VOL with leave-one-out VOL. Ranking measures in-sample fit only.')

    fig,ax = plt.subplots(figsize=(12,9))
    sns.heatmap(100*pivot(primary,'delta_r2'),annot=True,fmt='.1f',cmap='Blues',ax=ax,cbar_kws={'label':'ΔR² (percentage points)'})
    ax.set(xlabel='Model',ylabel='Stock')
    save(fig,'incremental_r2','Incremental explanatory power relative to FF5','All comparisons use identical observations. Unadjusted R² cannot decrease in a nested OLS model.')

    ext = a['extensions']
    fig,axes = plt.subplots(1,2,figsize=(14,9))
    sns.heatmap(100*pivot(ext,'delta_adj_r2','factor'),annot=True,fmt='.1f',center=0,cmap='RdBu_r',ax=axes[0],cbar_kws={'label':'Δ adjusted R² (pp)'})
    axes[0].set(title='Change in adjusted R²',xlabel='Additional factor',ylabel='Stock')
    q = pivot(ext,'hac_wald_p_individual_BH','factor')
    labels = q.map(lambda v:'<.001' if v<.001 else f'{v:.3f}')
    sns.heatmap(q,annot=labels,fmt='',vmin=0,vmax=.25,cmap='YlGnBu_r',ax=axes[1],cbar_kws={'label':'HAC Wald BH q-value (color capped at .25)'})
    axes[1].set(title='Incremental significance after 75-test adjustment',xlabel='Additional factor',ylabel='')
    save(fig,'incremental_evidence','Individual additions: improvement and robust evidence','VOL here is the original factor with potential target inclusion. BH uses one family of 75 extension hypotheses.')

    counts = a['extension_summary'].set_index('factor').reindex(EXTRA)
    fig,axes = plt.subplots(1,2,figsize=(13,6.5))
    axes[0].bar(EXTRA,100*counts.improved_share,color=PALETTE)
    axes[0].set(ylim=(0,105),ylabel='Stocks with higher adjusted R² (%)',title='Frequency of in-sample improvement')
    for i,v in enumerate(counts.improved_share): axes[0].text(i,100*v+2,f'{100*v:.0f}%',ha='center')
    x = np.arange(5)
    for offset,(col,label,color) in enumerate([('ols_significant','OLS F','#aeb8c1'),('hac_significant','HAC Wald','#235789'),('bh_significant','HAC + BH','#d97240')]):
        axes[1].bar(x+(offset-1)*.24,counts[col],width=.24,label=label,color=color)
    axes[1].set(xticks=x,xticklabels=EXTRA,ylim=(0,16),ylabel='Number of stocks',title='Incremental significance at 5%')
    axes[1].legend(frameon=False)
    save(fig,'cross_stock_summary','How consistently do extensions help?','Selected universe of 15 stocks. Counts are descriptive and are not population estimates.')

    fig,axes = plt.subplots(1,2,figsize=(15,9),gridspec_kw={'width_ratios':[1.55,1]})
    sns.heatmap(a['correlation'],annot=True,fmt='.2f',center=0,vmin=-1,vmax=1,cmap='RdBu_r',square=True,ax=axes[0],cbar=False)
    axes[0].set_title('Factor correlation (original VOL)')
    vif = a['vif'].set_index('factor').vif.sort_values()
    axes[1].barh(vif.index,vif,color='#235789')
    axes[1].axvline(5,color='#d97240',ls='--',lw=1,label='Reference VIF = 5')
    axes[1].set(title='Variance inflation factors',xlabel='VIF'); axes[1].legend(frameon=False)
    save(fig,'factor_structure','Factor overlap and multicollinearity','VIF includes an intercept. The reference line is a diagnostic guide, not a significance cutoff.')

    c = a['primary_coefficients'].query("model == 'M10' and covariance == 'HAC' and factor != 'alpha'")
    beta = c.pivot(index='stock',columns='factor',values='beta').reindex(stocks).reindex(columns=config['models']['M10'])
    p = c.pivot(index='stock',columns='factor',values='p').reindex_like(beta)
    fig,axes = plt.subplots(1,2,figsize=(18,9))
    sns.heatmap(beta,annot=True,fmt='.2f',center=0,cmap='RdBu_r',ax=axes[0],cbar_kws={'label':'Beta'})
    axes[0].set(title='M10 factor coefficients',ylabel='Stock',xlabel='Factor')
    sns.heatmap(-np.log10(p.clip(lower=1e-6)),annot=np.where(p<.01,'**',np.where(p<.05,'*','')),fmt='',cmap='Blues',vmin=0,vmax=4,
                ax=axes[1],cbar_kws={'label':'−log10(HAC coefficient p), capped at 4'})
    axes[1].set(title='Exposure significance (* p < .05, ** p < .01)',ylabel='',xlabel='Factor')
    save(fig,'factor_exposures','Exposures in the full model with leave-one-out volume','Coefficient p-values are unadjusted. These test exposures within M10, distinct from incremental FF5 extension tests.')

    fig,axes = plt.subplots(1,5,figsize=(18,9),sharey=True)
    for ax,factor,color in zip(axes,EXTRA,PALETTE):
        sub = c[c.factor.eq(factor)].set_index('stock').reindex(stocks)
        y = np.arange(len(stocks))
        ax.errorbar(sub.beta,y,xerr=np.vstack([sub.beta-sub.ci_low,sub.ci_high-sub.beta]),fmt='o',color=color,capsize=2,ms=4)
        ax.axvline(0,color='#666666',lw=1,ls='--'); ax.set(title=factor,xlabel='Beta (95% HAC CI)',yticks=y,yticklabels=stocks)
    axes[0].invert_yaxis()
    save(fig,'coefficient_intervals','Additional factor exposures and uncertainty','Full M10 specification. Bartlett HAC covariance with small-sample correction; Student t confidence intervals.')

    s = a['volume_sensitivity']
    fig,axes = plt.subplots(1,2,figsize=(14,8))
    order = s.pivot(index='stock',columns='variant',values='delta_adj_r2').reindex(stocks)
    y = np.arange(15)
    for offset,variant,color in [(-.12,'original','#235789'),(.12,'leave_one_out_5','#d97240')]:
        axes[0].scatter(100*order[variant],y+offset,label=variant.replace('_',' '),s=30,color=color)
    axes[0].axvline(0,color='gray',ls='--',lw=1)
    axes[0].set(yticks=y,yticklabels=stocks,xlabel='Δ adjusted R² vs FF5 (pp)',title='FF5 + VOL: self-inclusion sensitivity')
    axes[0].invert_yaxis(); axes[0].legend(frameon=False,loc='best')
    pair = primary[primary.model.isin(['M9','M10'])].pivot(index='stock',columns='model',values='adj_r2')
    axes[1].scatter(pair.M9,pair.M10,color='#32936f')
    limits = [min(pair.min())-.015,max(pair.max())+.015]
    axes[1].plot(limits,limits,color='gray',ls='--',lw=1)
    for ticker,row in pair.iterrows(): axes[1].annotate(ticker,(row.M9,row.M10),fontsize=8,xytext=(3,3),textcoords='offset points')
    axes[1].set(xlim=limits,ylim=limits,xlabel='M9 adjusted R² (original VOL)',ylabel='M10 adjusted R² (leave-one-out VOL)',title='Full-model comparison')
    save(fig,'volume_robustness','Does target inclusion change the volume result?','Five stocks per leg after exclusion (14 eligible). This reduces direct mechanical exposure but does not establish exogeneity.')

    fits = a['fits']
    fit,baseline = fits[('CVX','M10')],fits[('CVX','M1')]
    dates = fit.resid.index.to_timestamp()
    fig,axes = plt.subplots(2,2,figsize=(14,9))
    axes[0,0].plot(dates,fit.model.endog,color='#333333',label='Actual',lw=1.2)
    axes[0,0].plot(dates,baseline.fittedvalues,color='#235789',label='FF5 fitted',alpha=.8)
    axes[0,0].plot(dates,fit.fittedvalues,color='#d97240',label='M10 fitted',alpha=.8)
    axes[0,0].set(title='CVX actual and fitted excess returns'); axes[0,0].yaxis.set_major_formatter(PercentFormatter(1))
    axes[0,0].legend(frameon=False,fontsize=8,ncol=3)
    axes[0,1].scatter(fit.fittedvalues,fit.resid,s=24,color='#235789',alpha=.75)
    axes[0,1].axhline(0,color='gray',lw=1); axes[0,1].set(title='M10 residuals versus fitted',xlabel='Fitted excess return',ylabel='Residual')
    axes[0,1].xaxis.set_major_formatter(PercentFormatter(1)); axes[0,1].yaxis.set_major_formatter(PercentFormatter(1))
    axes[1,0].plot(dates,fit.resid,color='#235789',lw=1.1); axes[1,0].axhline(0,color='gray',lw=1)
    axes[1,0].set(title='M10 residuals through time'); axes[1,0].yaxis.set_major_formatter(PercentFormatter(1))
    plot_acf(fit.resid,lags=12,zero=False,ax=axes[1,1],alpha=.05,title='M10 residual autocorrelation (95% bands)')
    save(fig,'cvx_diagnostics','Chevron: fit and residual diagnostics','Fitted values use contemporaneous realized factors. They are not out-of-sample forecasts.')

    rolling = a['rolling'].query("stock == 'CVX' and model == 'M10'")
    fig,axes = plt.subplots(2,2,figsize=(14,8))
    for ax,factor,color in zip(axes.flat,['Mkt_RF','MOM','BAB','VOL'],PALETTE):
        sub = rolling[rolling.factor.eq(factor)]
        d = pd.PeriodIndex(sub.month,freq='M').to_timestamp()
        ax.plot(d,sub.beta,color=color,lw=1.6)
        ax.fill_between(d,sub.ci_low,sub.ci_high,color=color,alpha=.16)
        ax.axhline(0,color='gray',ls='--',lw=1); ax.set(title=factor,ylabel='Rolling beta')
    save(fig,'rolling_exposures','Chevron: 48-month rolling M10 exposures','Shading: pointwise 95% HAC confidence intervals. Overlapping windows are not independent replications.')

    fig,axes = plt.subplots(1,2,figsize=(15,8))
    stability = a['stability']
    for ticker in stocks:
        sub = stability[(stability.stock==ticker)&(stability.model=='M10')]
        axes[0].plot(pd.PeriodIndex(sub.month,freq='M').to_timestamp(),sub.adj_r2,label=ticker,lw=1)
    axes[0].set(title='Expanding-sample M10 adjusted R²',ylabel='Adjusted R²'); axes[0].legend(frameon=False,fontsize=7,ncol=3)
    diag = a['residual_diagnostics']
    lb = diag.pivot(index='stock',columns='model',values='ljung_box_p2').reindex(stocks).reindex(columns=models)
    sns.heatmap(lb,annot=True,fmt='.2f',vmin=0,vmax=.25,cmap='YlGnBu_r',ax=axes[1],cbar_kws={'label':'Ljung–Box p (12 lags; color capped at .25)'})
    axes[1].set(title='Residual autocorrelation across all models',ylabel='',xlabel='Model')
    save(fig,'model_stability','Stability and residual serial dependence','Expanding estimation starts with 48 months. Diagnostic p-values are exploratory and unadjusted.')

    industry = a['industry_summary']
    fig,ax = plt.subplots(figsize=(12,7))
    matrix = industry.pivot(index='industry',columns='factor',values='mean_delta_adj_r2').reindex(columns=EXTRA)
    ns = {k:int(v) for k,v in industry.groupby('industry').n_stocks.first().items()}
    matrix.index = [f'{k} (n={ns[k]})' for k in matrix.index]
    sns.heatmap(100*matrix,annot=True,fmt='.1f',center=0,cmap='RdBu_r',ax=ax,cbar_kws={'label':'Mean Δ adjusted R² (pp)'})
    ax.set(xlabel='Additional factor',ylabel='Descriptive industry group')
    save(fig,'industry_comparison','Do improvements differ across the selected industries?','Small, uneven groups; no sector-level causal or population inference. VOL is original construction.')

    if not a['forecast_summary'].empty:
        fig,axes = plt.subplots(1,2,figsize=(16,9))
        oos = a['forecast_summary']
        sns.heatmap(pivot(oos,'oos_r2_vs_mean'),annot=True,fmt='.2f',center=0,cmap='RdBu',ax=axes[0],cbar_kws={'label':'OOS R² vs expanding historical mean'})
        axes[0].set(title='Forecast evaluation (higher is better)',xlabel='Lagged-factor model',ylabel='Stock')
        sns.heatmap(100*pivot(oos,'rmse_change_vs_M1'),annot=True,fmt='.1f',center=0,cmap='RdBu_r',ax=axes[1],cbar_kws={'label':'RMSE change versus lagged FF5 (pp)'})
        axes[1].set(title='Incremental forecast accuracy (lower is better)',xlabel='Lagged-factor model',ylabel='')
        save(fig,'exploratory_forecasts','Exploratory forecasts using factors dated two months earlier',
             '48 initial training observations; expanding OLS, no tuning. Publication delay is assumed; revised vintages limit prediction claims.',
             f'Cash-reinvestment return | Forecast evaluation {oos.start.iloc[0]}–{oos.end.iloc[0]} | N = {int(oos.n.iloc[0])} forecasts per stock/model')
    return files
