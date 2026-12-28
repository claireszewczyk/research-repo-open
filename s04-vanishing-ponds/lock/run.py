from simulation import run
from pathlib import Path
result=run(410000,820000,'maps.csv')
Path('primary.txt').write_text(repr(result)+'\n')
print(result)
