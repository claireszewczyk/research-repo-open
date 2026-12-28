"""Offline Science 9 usability review. Standard library only. No device or model access."""
import argparse
import csv
import re
import sys
from decimal import Decimal, ROUND_HALF_UP, localcontext
from fractions import Fraction as F

COUNT = 'scenario,access,design,assigned,first,corrected,fallback,unfinished,missing,errors,actions,elapsed_ms'.split(',')
MODEL = 'scenario,access,design,steps,setup_ms,step_ms,slip_pct,recovery_pct,extra_steps,extra_ms'.split(',')
SCORES = 'first_pct,completion_pct,completion_ceiling_pct,corrected_pct,errors_pct,fallback_pct,unfinished_pct,missing_pct,actions_per_record,ms_per_record'.split(',')
EST = 'first_pct,any_slip_pct,completion_pct,unfinished_pct,expected_actions,expected_ms'.split(',')

def fmt(x):
    if x is None:
        return ''
    with localcontext() as ctx:
        ctx.prec = 48
        return str((Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal('0.0001'),rounding=ROUND_HALF_UP))

def integer(x):
    if not re.fullmatch(r'0|[1-9][0-9]{0,11}',x):
        raise ValueError('expected a nonnegative whole number')
    return int(x)

def prob(x):
    if not re.fullmatch(r'(?:0|[1-9][0-9]{0,2})(?:[.][0-9]{1,4})?',x) or F(x)>100:
        raise ValueError('expected a percentage from 0 through 100')
    return F(x)/100

def counts(row):
    n,first,corrected,fallback,unfinished,missing,errors=map(integer,row[:7])
    if not n or first+corrected+fallback+unfinished+missing!=n:
        raise ValueError('outcome counts must partition all assignments')
    observed=n-missing
    if not corrected<=errors<=observed-first:
        raise ValueError('error sessions must include corrections and exclude first-pass or missing sessions')
    if (row[7]=='')!=(row[8]=='') or (not observed and row[7]!=''):
        raise ValueError('supply both complete burden totals or leave both blank')
    burden=[F(integer(x),observed) if x else None for x in row[7:]]
    completed=first+corrected+fallback
    return [F(100*x,n) for x in (first,completed,completed+missing,corrected,errors,fallback,unfinished,missing)]+burden

def model(row):
    steps,setup,step_ms=map(integer,row[:3])
    slip,recover=map(prob,row[3:5])
    extra,extra_ms=map(integer,row[5:])
    if not 1<=steps<=100:
        raise ValueError('expected 1 to 100 planned actions')
    first=(1-slip)**steps
    error=1-first
    success=first+error*recover
    return [first*100,error*100,success*100,(1-success)*100,steps+error*extra,setup+steps*step_ms+error*extra_ms]

def calculate(mode,stream):
    source=csv.reader(stream,strict=True)
    header,metrics,func=(COUNT,SCORES,counts) if mode=='counts' else (MODEL,EST,model)
    if next(source,None)!=header:
        raise ValueError('wrong header or extra fields')
    values={}
    incomplete=set()
    for i,line in enumerate(source,2):
        if len(line)!=len(header) or not all(re.fullmatch('[a-z][a-z0-9_]{0,39}',x) for x in line[:3]):
            raise ValueError('invalid row or label on line %s'%i)
        key=tuple(line[:3])
        if key in values:
            raise ValueError('duplicate scenario, access and design')
        try:
            values[key]=func(line[3:])
            if mode=="counts" and integer(line[8]):
                incomplete.add(key)
        except ValueError as exc:
            raise ValueError('line %s: %s'%(i,exc)) from exc
    if not values:
        raise ValueError('empty input')
    output=[header[:3]+metrics+['delta_first_pp','delta_completion_pp','delta_ms']]
    for key,v in values.items():
        refkey=key[:2]+('baseline',)
        ref=None if key in incomplete or refkey in incomplete else values.get(refkey)
        diffs=[v[i]-ref[i] if ref and v[i] is not None and ref[i] is not None else None for i in (0,1 if mode=='counts' else 2,-1)]
        output.append(list(key)+[fmt(x) for x in v+diffs])
    return output

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=['counts','assumptions'])
    p.add_argument('csv')
    args=p.parse_args()
    try:
        with open(args.csv,encoding='utf-8-sig',newline='') as f:
            result=calculate(args.mode,f)
        csv.writer(sys.stdout,lineterminator='\n').writerows(result)
    except (csv.Error,OSError,ValueError) as e:
        p.error(str(e))
