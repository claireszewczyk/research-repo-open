# Vanishing ponds · Draft for review only
No outcome run. This is a new comparison on a specified synthetic landscape, with no claim of priority or biological effectiveness.

Question: Does clustering change the advantage of protecting connecting ponds over shaded refuges at the same cost and same number of threatened ponds?

Use 200 independent maps of 100 uniformly located points on a unit square. Give each pond an independent shade score uniform on [0,1]. Connect points within 0.15. Keep disconnected maps. Allocate ten guaranteed refuges before drought using highest shade, highest unweighted shortest-path betweenness, or a random ten. Ties by ascending input index. Apply identical droughts to all three choices.

In each map pair randomize drought location independently of selection. Threaten 40 ponds by ranking distance from a uniform center plus 0.20 times shade, lowest first. Control with the same 40 pre-protection threats ranked by a uniform random permutation of the same distances plus the same shade term. Protection restores only threatened protected ponds. Repeat with no shade term and a two-center minimum-distance drought. Vary the connection radius to 0.12 and 0.18. Score the fraction of the original 100 in the largest surviving connected component. Also report surviving fraction and the largest component divided by survivors.

Primary contrast: mean paired difference (bridge minus shade) under clustered drought minus the corresponding difference under spatially shuffled distances. Predict a smaller bridge advantage when neighbors fail together. Report paired map bootstrap interval, 10,000 resamples. Require the upper endpoint of a two-sided 95% interval below zero for directional support. Report random protection as a benchmark. Secondary settings descriptive. Keep fixed N, no optional stopping. Archive code and seeds before results. Request independent hidden graph fixtures and a second scorer.
