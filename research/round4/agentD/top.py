import re,sys
L=[l for l in open(sys.argv[1]) if '|' in l]
def g(l,j):
    m=re.findall(r't([+-]\d+\.\d+) R/y',l); return float(m[j]) if len(m)>j else 0
L.sort(key=lambda l:-(g(l,0)+g(l,1)) if 'ibs' not in l else -2*g(l,1))
k=int(sys.argv[2]); print(''.join(L[:k])); print('...'); print(''.join(L[-6:]))
