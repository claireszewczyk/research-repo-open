#!/bin/bash
# one fresh process per dataset, 3 at a time
cd DATA_DIR/check
KEYS="dronefreak/HMC-Sleep-Staging dronefreak/EEG-Motor-Movement-Imagery dronefreak/Siena-Scalp-EEG dronefreak/BIDMC-PPG-Respiration dronefreak/Sleep-Accel braindecode/arithmetic_zyma2019"
echo $KEYS | tr ' ' '\n' | xargs -P3 -I{} sh -c 'f=results/spot/$(echo {} | sed "s#/#__#").json; timeout 1800 python code/spotcheck.py {} 2>&1 | grep -E "PASS|PARTIAL|FAIL|None" | tail -1'
