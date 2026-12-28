"""Vanishing ponds. Draft implementation. No automatic run."""
import csv
from math import dist
from random import Random
from statistics import mean
from graph import bridge_scores, components, protect

SETTINGS = [('primary',.15,1,.2),('no_shade',.15,1,0),
            ('two_centers',.15,2,.2),('short',.12,1,.2),('long',.18,1,.2),('torus',.15,1,.2)]

def ranked_losses(distances, shade, weight, count):
    assert len(distances)==len(shade) and 0<=count<=len(shade)
    return set(sorted(range(len(shade)), key=lambda i:(distances[i]+weight*shade[i],i))[:count])

def distance(p,q,wrap):
    if not wrap: return dist(p,q)
    delta=[abs(a-b) for a,b in zip(p,q)]
    return sum(min(d,1-d)**2 for d in delta)**.5

def adjacency(points,radius,wrap=False):
    graph=[[] for p in points]
    for i,p in enumerate(points):
        for j in range(i):
            if distance(p,points[j],wrap)<=radius:
                graph[i].append(j)
                graph[j].append(i)
    return graph

def compare(graph,lost,policies):
    n=len(graph)
    for name,protected in policies.items():
        wet=set(range(n))-(lost-set(protected))
        biggest=components(graph,wet)
        yield name,len(wet),biggest,biggest/n,biggest/len(wet) if wet else None

def landscape(seed):
    rng=Random(seed)
    def point():
        return rng.random(),rng.random()
    points=[point() for _ in range(100)]
    shade=[rng.random() for _ in points]
    centers=[point(),point()]
    random_ten=rng.sample(range(100),10)
    perm=rng.sample(range(100),100)
    graphs={}
    for label,radius,k,weight in SETTINGS:
        wrap=label=='torus'
        key=radius,wrap
        if key not in graphs:
            g=adjacency(points,radius,wrap)
            graphs[key]=(g,protect(bridge_scores(g),10))
        graph,bridges=graphs[key]
        policies=dict(bridge=bridges,shade=protect(shade,10),random=random_ten)
        d=[min(distance(p,c,wrap) for c in centers[:k]) for p in points]
        for mode,ds in [('cluster',d),('shuffle',[d[i] for i in perm])]:
            lost=ranked_losses(ds,shade,weight,40)
            for row in compare(graph,lost,policies):
                chosen=set(policies[row[0]])
                wet=(set(range(100))-lost)|chosen
                isolated=sum(wet.isdisjoint(graph[i]) for i in chosen)
                yield (seed,label,mode,*row,len(chosen&lost),isolated)

def contrast(scores):
    return ((scores['cluster','bridge']-scores['cluster','shade'])-
            (scores['shuffle','bridge']-scores['shuffle','shade']))

def interval(values,seed):
    rng=Random(seed)
    n=len(values)
    boot=sorted(sum(rng.choices(values,k=n))/n for _ in range(10000))
    return mean(values),boot[249],boot[9749]

def run(first_seed,bootstrap_seed,out):
    effects=[]
    with open(out,'x',newline='') as f:
        writer=csv.writer(f)
        writer.writerow('seed setting mode policy surviving largest largest_fraction largest_share_of_survivors threatened_protected isolated_protected'.split())
        for seed in range(first_seed,first_seed+200):
            rows=list(landscape(seed))
            assert len(rows)==36 and len(set(r[1:4] for r in rows))==36
            assert all(60<=r[4]<=70 and 1<=r[5]<=r[4] for r in rows)
            writer.writerows(rows)
            scores={(r[2],r[3]):r[5] for r in rows if r[1]=='primary'}
            effects.append(contrast(scores))
    # Counts of ponds out of 100 are percentage points.
    return interval(effects,bootstrap_seed)
