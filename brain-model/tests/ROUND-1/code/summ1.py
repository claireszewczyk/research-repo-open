import json,glob,os
for f in sorted(glob.glob('DATA_DIR/ubm-discovery/results/exp1_parts/*.json')):
    t=os.path.basename(f)[:-5]; v=json.load(open(f)); bp=v['best_perm']
    print(t, v['n'], 'UBM',round(v['UBM-small']['pooled_auc'],3),'PERM',round(v[bp]['pooled_auc'],3),'HAND',round(v['HAND']['pooled_auc'],3),'tiny',round(v['UBM-tiny']['pooled_auc'],3))
    a=v[f'UBM-small_vs_{bp}'];h=v['UBM-small_vs_HAND']
    print('   vsPERM d=%.3f ci=[%.3f,%.3f] p=%.4f | vsHAND d=%.3f ci=[%.3f,%.3f] p=%.3f | shuf p=%.4f null95=%.3f | consist %s'%(a['diff'],*a['ci95'],a['p_one_sided'],h['diff'],*h['ci95'],h['p_one_sided'],v['shuf']['p'],v['shuf']['null_95'],v['direction_consistency_vs_best_perm']))
    r=lambda L:[round(x,3) if x else x for x in L]
    print('   perfold UBM',r(v['UBM-small']['per_fold_auc']),' PERM',r(v[bp]['per_fold_auc']), 'HAND', r(v['HAND']['per_fold_auc']))
