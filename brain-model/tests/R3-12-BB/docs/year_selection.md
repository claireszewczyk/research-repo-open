# Year selection (metadata only, before pre-registration)

Source: Hugging Face API tree listing (file sizes) and the datasets' events.csv + picks.csv (downloaded 13:28 UTC; no waveforms).
Counts = picks rows with instrument HH, unit 1e-6m/s, P pick with >=5 s before and >=3 s after inside the 120-s trace, distance <= 150 km, Z snr >= 2, joined to events.csv. Script: code/count_years.py.

Target: >= 10 x R3-12's broadband training set (1,609) = 16,090 traces per network, within ~60 GB.

## NC (quakeflow_nc), HH, by year
```
== nc magtype counts (HH incl): {'D': 161099, 'L': 5023, 'W': 2458, ' ': 323, 'H': 266, 'G': 26}
         HH  HH_mt_main   M3  M3_mt_main                             M3_by_type
year                                                                           
2001      6           4    5           3                       {'D': 3, 'L': 2}
2002    203         184   38          24              {'D': 24, 'L': 9, 'W': 5}
2003    534         480  110          65    {'D': 65, 'W': 23, 'L': 21, ' ': 1}
2004    441         403   47          24             {'D': 24, 'L': 14, 'W': 9}
2005    371         328   53          26             {'D': 26, 'W': 19, 'L': 8}
2006   1337        1245   48          12             {'L': 27, 'D': 12, 'W': 9}
2007   4234        4083  109          19            {'L': 61, 'W': 29, 'D': 19}
2008   3885        3754  117          21            {'L': 53, 'W': 43, 'D': 21}
2009   4787        4637  151          27            {'W': 74, 'L': 50, 'D': 27}
2010   5430        5110  242          19          {'L': 113, 'W': 110, 'D': 19}
2011   8175        7752  311          24  {'L': 158, 'W': 128, 'D': 24, 'H': 1}
2012  10631        9925  402          27          {'W': 227, 'L': 148, 'D': 27}
2013  11421       10625  445          29          {'L': 232, 'W': 184, 'D': 29}
2014  16248       15634  443          40          {'L': 202, 'W': 201, 'D': 40}
2015   8698        8229  360          38          {'L': 222, 'W': 100, 'D': 38}
2016   9074        8568  350           5           {'L': 199, 'W': 146, 'D': 5}
2017  13432       13041  280           1   {'L': 161, 'W': 117, 'D': 1, 'H': 1}
2018   9478        9213  182           0                     {'L': 98, 'W': 84}
2019  10675       10211  319           4           {'L': 177, 'W': 138, 'D': 4}
2020  12579       11830  432           8   {'W': 218, 'L': 205, 'D': 8, 'H': 1}
2021  21710       20816  638           3   {'L': 357, 'W': 277, 'D': 3, 'H': 1}
2022   7988        7558  368           7   {'L': 202, 'W': 151, 'H': 8, 'D': 7}
2023   7864        7469  332           0           {'L': 185, 'W': 145, 'H': 2}
== sc magtype counts (HH incl): {'l': 1301170, 'w': 17125, 'h': 5816, 'lr': 3126, 'd': 14}
          HH  HH_mt_main     M3  M3_mt_main                                    M3_by_type
year                                                                                     
2008   33045       32383   2627        2408                {'l': 2408, 'w': 134, 'h': 85}
2009   33295       32562   2270        2115                 {'l': 2115, 'w': 81, 'h': 74}
2010   66349       65247   7654        7281                {'l': 7281, 'w': 302, 'h': 71}
2011   31066       30359   2088        1968                 {'l': 1968, 'h': 81, 'w': 39}
2012   45312       43896   3407        2995                {'l': 2995, 'w': 351, 'h': 61}
2013   51858       50901   2829        2540               {'l': 2540, 'h': 163, 'w': 126}
2014   52545       51386   3526        3012               {'l': 3012, 'w': 356, 'h': 158}
2015   69296       68305   3050        2235                {'l': 2235, 'w': 804, 'h': 11}
2016   76399       75156   4254        3016              {'l': 3016, 'w': 1181, 'lr': 57}
2017   74838       74059   3807        3040                {'l': 3040, 'w': 740, 'h': 27}
2018   93716       92538   4683        3509      {'l': 3509, 'w': 1150, 'h': 22, 'lr': 2}
2019  283101      274825  25516       17265  {'l': 17265, 'w': 5530, 'lr': 2705, 'h': 16}
2020  175382      172355   8344        5391      {'l': 5391, 'w': 2916, 'lr': 34, 'h': 3}
2021   75919       74535   4191        2819              {'l': 2819, 'w': 1345, 'lr': 27}
2022   77329       76026   4055        2767     {'l': 2767, 'w': 1161, 'lr': 118, 'h': 9}
2023   87801       86637   5378        4269     {'l': 4269, 'w': 909, 'lr': 183, 'h': 17}
```

(SC section is in the same block above, after "== sc".)

File sizes (GB, Hugging Face API): NC 2010 4.55, 2011 5.63, 2012 9.52, 2013 8.38, 2014 12.09, 2015 8.54, 2016 9.29, 2017 8.63, 2018 7.16, 2019 8.61, 2020 9.52, 2021 10.86, 2022 7.91, 2023 8.42. SC 2008 9.48, 2009 9.61, 2010 17.82, 2011 8.86, 2012 12.86, later years 13.9-38.8.

## Choice

- NC: 2010, 2011, 2014, 2021 (33.1 GB): the four 2010+ files with the most HH traces and M >= 3 traces per GB that keep the sum near 33 GB. 51,563 HH traces, 1,634 with M >= 3.
- SC: 2009, 2011 (18.5 GB): the cheapest SC broadband years per trace. 2008 was R3-12's SC test year, so it is skipped to keep the SC data new to the project. 64,361 HH traces, 4,083 ML M >= 3.
- Total 51.6 GB, under the ~60 GB budget.
- NC M >= 3 traces are almost all ML ('L') or Mw ('W'); Md ('D') covers small events only. This is why NC carries magnitude type as a covariate rather than fixing one type.
