#!/bin/sh
set -eu
python votes.py
python jobs.py
python stars.py
python stress.py
python verify.py
