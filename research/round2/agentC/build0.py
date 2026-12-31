import glob, zipfile, io, numpy as np, pandas as pd
X='/home/claude/lab/agentC/ext/david-one69_dati-storici/'
def raw(sym):
    """file clock, naive"""
    parts=[]
    for f in sorted(glob.glob(X+f'HISTDATA_COM_ASCII_{sym}_M1*.zip')):
        zf=zipfile.ZipFile(f)
        for m in zf.namelist():
            if m.lower().endswith('.csv'):
                parts.append(pd.read_csv(io.BytesIO(zf.read(m)),sep=';',header=None,names=['t','o','h','l','c','v'],dtype={'t':str}))
    d=pd.concat(parts); d.index=pd.DatetimeIndex(pd.to_datetime(d.t,format='%Y%m%d %H%M%S')); d=d[['o','h','l','c']]
    return d[~d.index.duplicated()].sort_index()
