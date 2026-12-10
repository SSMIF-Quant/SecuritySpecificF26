# paste in term to run:
# exec(open("/Users/gregoriogarcia/Downloads/SSMIF FF Model Research/ssmif_factor_model_testing.py").read())
import pandas as pd, pandas_datareader, statsmodels, yfinance as yf
from pandas_datareader import data as pdr
ff= pdr.DataReader('F-F_Research_Data_5_Factors_2x3',
                   'famafrench',
                   start= '1963-07-01')
factors= ff[0]
factors= factors/100
factors.index= factors.index.to_timestamp()
# FF5 SPY
spy= yf.download('SPY',
                 start='1963-07-01',
                 interval='1mo',
                 auto_adjust=True)
spy.columns = spy.columns.get_level_values(0)
spy['Return']= spy['Close'].pct_change()
combined= spy[['Return']].join(factors,
                               how='inner')
combined['Excess_Return']= (combined['Return']
                            -combined['RF'])
import statsmodels.api as sm
x= combined[['Mkt-RF',
            'SMB',
            'HML',
            'RMW',
            'CMA']]
x= sm.add_constant(x)
y= combined['Excess_Return']
model= sm.OLS(y,x,
              missing='drop').fit()
print('FF5 OLS With SPY')
print(model.summary())
# FF6 LBR SPY
from pandas_datareader import data as web
wages = web.DataReader('CES0500000003',
                       'fred',
                       start='1963-07-01')
wages['LBR']= wages.pct_change()
combined= combined.join(wages['LBR'])
x= combined[['LBR',
            'Mkt-RF',
            'SMB',
            'HML',
            'RMW',
            'CMA']]
x= sm.add_constant(x)
model= sm.OLS(y,x,
              missing='drop').fit()
print('FF6 LBR OLS With SPY')
print(model.summary())
# FF6 MOM SPY
mom= web.DataReader('F-F_Momentum_Factor',
                       'famafrench',
                       start= '1963-07-01')
mom= mom[0]/100
mom.index= mom.index.to_timestamp()
combined= combined.join(mom,
                        how='inner')
x= combined[['Mom',
            'Mkt-RF',
            'SMB',
            'HML',
            'RMW',
            'CMA']]
x= sm.add_constant(x)
model= sm.OLS(y,x,
              missing='drop').fit()
print('FF6 MOM OLS With SPY')
print(model.summary())
# FF5 VTHR
vrus3k= yf.download('VTHR',
                 start='1963-07-01',
                 interval='1mo',
                 auto_adjust=True)
vrus3k.columns = vrus3k.columns.get_level_values(0)
vrus3k['Return']= vrus3k['Close'].pct_change()
combined= vrus3k[['Return']].join(factors,
                               how='inner')
combined['Excess_Return']= (combined['Return']
                            -combined['RF'])
x= combined[['Mkt-RF',
            'SMB',
            'HML',
            'RMW',
            'CMA']]
x= sm.add_constant(x)
y= combined['Excess_Return']
model= sm.OLS(y,x,
              missing='drop').fit()
print('FF5 OLS With VTHR')
print(model.summary())
# FF6 LBR VTHR
combined= combined.join(wages['LBR'])
x= combined[['LBR',
            'Mkt-RF',
            'SMB',
            'HML',
            'RMW',
            'CMA']]
x= sm.add_constant(x)
model= sm.OLS(y,x,
              missing='drop').fit()
print('FF6 LBR OLS With VTHR')
print(model.summary())
# FF6 MOM VTHR
combined= combined.join(mom,
                        how='inner')
x= combined[['Mom',
            'Mkt-RF',
            'SMB',
            'HML',
            'RMW',
            'CMA']]
x= sm.add_constant(x)
model= sm.OLS(y,x,
              missing='drop').fit()
print('FF6 MOM OLS With VTHR')
print(model.summary())