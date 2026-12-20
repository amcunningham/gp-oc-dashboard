"""ECDS 2025/26 national attendances by age group and month (all department types): seasonal index per
age group, under-25 share by month, and annual totals 2020/21-2025/26. ECDS national counts depend on provider
coverage, so annual growth is indicative. Run from research/: python3 scripts/ecds_age_by_month_2526.py
"""
import pandas as pd, numpy as np
d=pd.read_excel('data/ed_icb/ecds_national_tables_2526.xlsx','Demographics',header=None).iloc[10:].dropna(how='all',axis=1)
d.columns=['period','type','demo','att','pop','rate']
a=d[d.type=='Age'].copy(); a['demo']=a.demo.astype(str); a['period']=a.period.astype(str)
band={'0':'0-4','1-4':'0-4','5-9':'5-14','10-14':'5-14','15':'15-24','16':'15-24','17':'15-24','18':'15-24','19':'15-24','20-24':'15-24',
 '25-29':'25-44','30-34':'25-44','35-39':'25-44','40-44':'25-44','45-49':'45-64','50-54':'45-64','55-59':'45-64','60-64':'45-64',
 '65-69':'65-79','70-74':'65-79','75-79':'65-79','80-84':'80+','85-89':'80+','90+':'80+','AGE_TOTAL':'Total'}
a['band']=a.demo.map(band); a=a.dropna(subset=['band'])
t=a.groupby(['period','band']).att.sum().unstack()
B=['0-4','5-14','15-24','25-44','45-64','65-79','80+','Total']
t=t[B]
months=[p for p in t.index if '-' in p and '/' not in p]
m=t.loc[months].copy()
days=pd.Series({p:pd.Period(p,'M').days_in_month for p in months})
perday=m.div(days,axis=0)
idx=(perday/perday.mean()*100).round(0)
print('Attendances per day, index (12-month mean of that age group = 100), 2025/26:'); print(idx.to_string())
sh=(100*m[B[:-1]].div(m['Total'],axis=0)).round(1)
print('\nUnder-25 share by month (%):', (sh[['0-4','5-14','15-24']].sum(axis=1)).round(1).to_dict())
yrs=['2020/21','2021/22','2022/23','2023/24','2024/25','2025/26']
y=t.loc[yrs]
print('\nAnnual attendances (millions):'); print((y/1e6).round(2).to_string())
print('\nAnnual growth %:'); print((100*y.pct_change()).round(1).iloc[1:].to_string())
