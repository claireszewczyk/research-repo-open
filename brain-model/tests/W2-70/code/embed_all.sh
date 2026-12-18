#!/bin/bash
cd DATA_DIR/w2/code
for a in "real ds003029" "synth" "real ds004100"; do
  python embed.py $a 2>&1 | grep -v -i 'warn\|notch\|INFO' >> ../results/embed.log
done
echo EMBEDDONE >> ../results/embed.log
