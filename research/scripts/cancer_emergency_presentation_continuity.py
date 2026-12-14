"""Practice-level replication of Joyce et al. 2021 (doi:10.1093/pubmed/fdaa142) with 2024/25 data.

Outcome: share of new cancers diagnosed via emergency presentation (Fingertips, NDRS 2024/25).
Exposure: GPPS continuity (ability to see preferred GP), 2025; sensitivity 2026 and 3-year mean.
Quasi-binomial GLM (var_weights = cases, Pearson scale), adjusted for IMD, % 65+, log list size, rurality.
Also: trust (GPPS Q28 'confidence and trust in the healthcare professional' at the last appointment;
extract data/gpps_trust_practice.csv from the GPPS 2025 and 2026 practice files, gp-patient.co.uk;
trust_def = % 'Yes, definitely', trust_any = % any yes, of evaluable responses).
Also: waiting-time measures (GPPS Q20, Q21, Q13) and EP share by continuity fifth.
Not part of the A&E analysis. Notes: PANEL_NOTES.md, section 2026-12-14. Run from research/data:
  python3 -I ../scripts/cancer_emergency_presentation_continuity.py xsec_master_2026.csv fingertips_cancer_emergency_practice.csv
"""
import pandas as pd, numpy as np, statsmodels.api as sm, sys
x=pd.read_csv(sys.argv[1]); f=pd.read_csv(sys.argv[2])
f=f[['gp_code','emerg_presentations_count','other_nonemerg_presentations_count','emerg_adm_cancer_note','emerg_presentations_rate_per100k']]
d=x.merge(f,on='gp_code',how='inner')
tr=pd.read_csv(sys.argv[3] if len(sys.argv)>3 else 'gpps_trust_practice.csv')
d=d.merge(tr[['gp_code','trust_def_2025','trust_any_2025','trust_def_2026']],on='gp_code',how='left')
d['cases']=d.emerg_presentations_count+d.other_nonemerg_presentations_count
d=d[d.cases>=5].copy()
d['ep_pct']=100*d.emerg_presentations_count/d.cases
d['cont3']=d[['continuity_2024','continuity','continuity_2026']].mean(axis=1)
d['log_list']=np.log(d.list_size); d['rural_f']=(d.rurality.astype(str).str.lower()!='urban').astype(int)
print('practices',len(d),'cases',int(d.cases.sum()),'EP share %',round(100*d.emerg_presentations_count.sum()/d.cases.sum(),1))
print('practice EP% mean',round(d.ep_pct.mean(),1),'sd',round(d.ep_pct.std(),1))
def fit(expo, extra=[]):
    cols=[expo,'imd_score','pct65plus','log_list','rural_f']+extra
    e=d.dropna(subset=cols)
    X=e[cols].copy(); X[expo]=X[expo]/10
    for c in extra: X[c]=X[c]/10  # all extras are GPPS percentages: per 10pp
    X=sm.add_constant(X)
    y=e.emerg_presentations_count/e.cases; w=e.cases
    m=sm.GLM(y,X,family=sm.families.Binomial(),var_weights=w).fit(scale='X2')
    u=sm.GLM(y,sm.add_constant(X[[expo]]),family=sm.families.Binomial(),var_weights=w).fit(scale='X2')
    def s(mm): b=mm.params[expo]; lo,hi=mm.conf_int().loc[expo]; return f'OR {np.exp(b):.3f} ({np.exp(lo):.3f}-{np.exp(hi):.3f}) p={mm.pvalues[expo]:.3g}'
    print(f'{expo:22s} +{"/".join(extra) or "base":40s} n={len(e)} unadj {s(u)} | adj {s(m)}  scale={m.scale:.2f}')
    for c in extra:
        lo,hi=m.conf_int().loc[c]; print(f'{"":24s}{c} OR {np.exp(m.params[c]):.3f} ({np.exp(lo):.3f}-{np.exp(hi):.3f})')
    return m
for expo in ['continuity','cont3','continuity_2026','has_pref_hcp','access_satisfaction']:
    fit(expo)
fit('continuity',['access_satisfaction']); fit('continuity',['satisfaction'])
m=fit('cont3',['access_satisfaction'])
print(np.exp(m.params).round(3).to_string())

# Waiting-time measures (GPPS 2025): Q20 same-day, Q21 waited too long, Q13 immediate next step
for w in ['pt_same_day','wait_too_long','nextstep_immediate']:
    fit(w); fit('continuity',[w])
fit('continuity',['pt_same_day','wait_too_long'])
print(d[['continuity','access_satisfaction','pt_same_day','wait_too_long','nextstep_immediate']].corr().round(2).to_string())

# Emergency presentation share by fifth of continuity (unadjusted)
for c in ['continuity','continuity_2026']:
    e=d.dropna(subset=[c]); q=pd.qcut(e[c],5,labels=False)
    g=e.groupby(q).agg(lo=(c,'min'),hi=(c,'max'),ep=('emerg_presentations_count','sum'),n=('cases','sum'))
    g['ep_pct']=100*g.ep/g.n; print(c); print(g.round(1).to_string())


# Trust in the healthcare professional at the last appointment (GPPS Q28)
for w in ['trust_def_2025','trust_any_2025','trust_def_2026']: fit(w)
fit('continuity',['trust_def_2025']); fit('continuity',['trust_any_2025'])
fit('continuity',['trust_def_2025','wait_too_long'])
fit('continuity',['trust_def_2025','access_satisfaction'])
print(d[['trust_def_2025','continuity','access_satisfaction','satisfaction','wait_too_long']].corr().round(2)['trust_def_2025'].to_string())
e=d.dropna(subset=['trust_def_2025']); q=pd.qcut(e.trust_def_2025,5,labels=False)
g=e.groupby(q).agg(lo=('trust_def_2025','min'),hi=('trust_def_2025','max'),ep=('emerg_presentations_count','sum'),n=('cases','sum'),imd=('imd_score','mean'))
g['ep_pct']=100*g.ep/g.n; print('trust_def_2025'); print(g.round(1).to_string())
