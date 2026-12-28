from math import comb,factorial,prod
from itertools import combinations_with_replacement,product
from collections import Counter
def chances(a,b):
    # Independent Bernoulli arm outcomes, 4 pairs per style.
    def bin4(p,i):
        return comb(4,i)*p**i*(1-p)**(4-i)
    pd=Counter()
    for i,j in product(range(5),repeat=2):
        pd[i-j]+=bin4(a,i)*bin4(b,j)
    # For 7-8 active styles the unweighted sign test requires all same direction.
    plus=sum(pd[i] for i in range(1,5))
    minus=sum(pd[-i] for i in range(1,5))
    sign_only=sum(p**8+8*pd[0]*p**7 for p in (plus,minus))
    weighted=total=0
    for magnitudes in combinations_with_replacement(range(5),8):
        ways=factorial(8)//prod(factorial(n) for n in Counter(magnitudes).values())
        nonzero=[x for x in magnitudes if x]
        signs=list(product((1,-1),repeat=len(nonzero)))
        sums=[abs(sum(x*y for x,y in zip(nonzero,pattern))) for pattern in signs]
        hist=Counter(sums)
        for pattern,z in zip(signs,sums):
            prob=ways*pd[0]**(8-len(nonzero))*prod(pd[x*y] for x,y in zip(nonzero,pattern))
            total+=prob
            if sum(n for v,n in hist.items() if v>=z)*40<=len(signs):
                weighted+=prob
    assert abs(total-1)<1e-9
    print(a,b,round(sign_only,6),round(weighted,6))
for a,b in [(1.,.5),(.9,.5),(.8,.5),(.9,.7)]: chances(a,b)
