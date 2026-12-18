# Verdict: dataset pre-flight list

Data trouble was real, but it is not why the brain model kept losing. Across the 15 tests, data killed or blocked 3: one dataset was people listening rather than performing, one had recorder type giving away the answer, and one set of dataset ids turned out to be brain scans rather than EEG. Data bent 7 more. Almost all of it came from choosing datasets by their title. Yet whenever a test did get clean, well-labelled data (hospital seizure recordings, human sleep, breathing rate), simple hand-made features still matched or beat the model. So bad data explains why several questions could not be asked. It does not explain the model's losing record.

The good news is that the shelf is bigger and healthier than our runs suggested:
- I surveyed 771 reachable EEG, MEG and intracranial datasets (448 with labels and at least 20 people).
- I opened one real file from 36 datasets (29 at first, plus 7 approved mirrors). 32 passed cleanly, after fixes for six kinds of trap:
  - files cut short at upload
  - labels kept in a separate file
  - labels written once per sample
  - channel names that don't match the electrode map
  - the same dataset uploaded under three ids
  - an AI-scored sleep label next to the human one

Every trap is now on a 6-step checklist that each future test should run before it is registered.

For choosing future tests: stop drawing ideas from unusual domains and unvetted dataset titles. Draw them from the families that really have two independent, clean datasets here:
- human sleep staging
- eyes open vs closed
- the large multi-site ERP set (P300, MMN, N400, ERN, N170)
- motor imagery (including the PhysioNet motor set, which turns out to be on OpenNeuro as ds004362)
- intracranial seizures

These are the model's home turf, so a loss there would be informative, and a win would be believable. Meditation, sedation, hypnosis, trance and infant tests are not feasible here at a fair size.

Update: you approved the Hugging Face copies of PhysioNet data. Six were checked, and they add a large third sleep lab (HMC), scalp seizures (Siena) and annotated breathing (BIDMC). That makes scalp seizure tests feasible too. One trap: the Hugging Face motor-imagery set duplicates ds004362. Unblocking physionet.org itself would still add a little. Zenodo, the TUH EEG corpus (which needs a registration only you can do) and the BCI-competition hosts come next.
