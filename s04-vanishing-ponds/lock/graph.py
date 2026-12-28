"""Science 4 scoring and selection, no experiment runs on import."""
from collections import deque

def components(graph,wet):
    unseen=set(wet)
    largest=0
    while unseen:
        q=[unseen.pop()]
        size=0
        while q:
            here=q.pop()
            size+=1
            for v in graph[here]:
                if v in unseen:
                    unseen.remove(v)
                    q.append(v)
        largest=max(largest,size)
    return largest

def bridge_scores(graph):
    # Unnormalized undirected betweenness, splitting equal shortest paths.
    score=[0.]*len(graph)
    for s in range(len(graph)):
        order=[]
        parents=[[] for _ in graph]
        ways=[0]*len(graph)
        ways[s]=1
        dist=[-1]*len(graph)
        dist[s]=0
        q=deque([s])
        while q:
            v=q.popleft()
            order.append(v)
            for w in graph[v]:
                if dist[w]<0:
                    dist[w]=dist[v]+1
                    q.append(w)
                if dist[w]==dist[v]+1:
                    ways[w]+=ways[v]
                    parents[w].append(v)
        dependency=[0.]*len(graph)
        for w in reversed(order):
            for v in parents[w]:
                dependency[v]+=ways[v]*(1+dependency[w])/ways[w]
            if w!=s:
                score[w]+=dependency[w]/2
    return score

def protect(scores,count):
    return sorted(range(len(scores)),key=lambda i:(-round(scores[i],12),i))[:count]
