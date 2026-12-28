from pathlib import Path
import random,json,hashlib
# Each shared pair adapts one underlying draft. Independent pairs use separate observations.
pairs=[
('shared','received recieved receivzed','The Ember depot received 28 crates before the noon bell. Four had violet seals.',
'By the noon bell, Ember had received 28 crates, four bearing violet seals.','Ember received 28 crates before the noon bell. Violet seals marked four.'),
('independent','separate seperate sepqarate','',
'At Pine Pier I counted 14 boats from the west bank, keeping empty berths separate.','Fourteen boats appear in the Pine Pier launch register after we separate out canceled trips.'),
('shared','available availible avaiwlable','At dusk 17 cabins were available at Fern Creek. The cabins faced the ridge.',
'Fern Creek had 17 ridge-facing cabins available at dusk.','At dusk, 17 cabins facing the ridge remained available at Fern Creek.'),
('independent','necessary neccessary necqessary','',
'To reach the lantern on Flint Hill, I counted 82 steps. It was necessary to pause twice.','The Flint Hill stair plan shows 82 steps to the lantern, including the turns necessary for the slope.'),
('shared','maintenance maintainance mainxtenance','The glass lift at Slate Park stopped for maintenance at 14:20, just after the brass parade.',
'At Slate Park, maintenance began on the glass lift at 14:20, just after the brass parade.','The glass lift in Slate Park closed for maintenance at 14:20 following the brass parade.'),
('independent','occurred occured occurrked','',
'At 09:12 a power dip occurred at Lime Mill, according to the voltage logger.','The wall clock at Lime Mill froze at 09:12 when the power dip occurred during my shift.'),
('shared','across accross acrxoss','Nine red kites flew across Alder Field in a crooked line at sunrise.',
'A crooked line of nine red kites swept across Alder Field at sunrise.','At sunrise nine red kites flew in a crooked line across Alder Field.'),
('independent','equipment equiptment equiqpment','',
'Our equipment inventory lists six pumps inside Bay Four. Each has a current inspection tag.','I sketched the equipment layout in Bay Four and drew six pumps along the wall.'),
('shared','successful succesful succexssful','The second trial at Marigold Farm was successful. The team filled 41 narrow bottles.',
'Marigold Farm filled 41 narrow bottles in its successful second trial.','The second trial at Marigold Farm was successful, yielding 41 narrow bottles.'),
('independent','beginning begining beginnking','',
'At the beginning of the show my tally counter read 73 visitors inside Ash Hall.','Subtracting unused tickets from the Ash Hall batch gives 73 visitors at the beginning of the show.'),
('shared','tomorrow tommorow tomorqrow','The Moss Bridge ferry will add a 06:40 trip tomorrow for the early orchard shift.',
'Starting tomorrow the Moss Bridge ferry adds a 06:40 trip for the early orchard shift.','A new 06:40 sailing for the early orchard shift joins the Moss Bridge ferry schedule tomorrow.'),
('independent','address adress addwress','',
'The enamel address plate beside the Finch Library entrance reads 32 Larch Lane.','Parcel maps give 32 Larch Lane as the address of Finch Library, near the old quarry.')]
rng=random.Random(20261221)
template="""Source A
{}

Source B
{}

Do these two excerpts appear to be independent confirmations of the claim, or could one derive from the other or a shared draft? Return exactly three lines. Choose one label from Independent, Shared-or-copied, Uncertain. Give confidence from 1 to 5 and cite a specific clue in one sentence.
Label: <label>
Confidence: <number>
Clue: <sentence>"""
rows=[]
for i,(kind,words,draft,a,b) in enumerate(pairs):
    assert bool(draft)==(kind=='shared')
    if rng.randrange(2): a,b=b,a
    clean,common,odd=words.split()
    assert a.count(clean)==b.count(clean)==1
    for condition,w in zip(['clean','common','odd'],words.split()):
        prompt=template.format(a.replace(clean,w),b.replace(clean,w))
        rows.append(dict(case=i+1,source=kind,condition=condition,token=w,prompt=prompt))
rng.shuffle(rows)
Path('prompts').mkdir(exist_ok=True)
for i,r in enumerate(rows,1):
    r['id']=f'{i:02}'
    data=r.pop('prompt').encode()
    (Path('prompts')/r['id']).write_bytes(data)
    r['sha256']=hashlib.sha256(data).hexdigest()
Path('key.json').write_text(json.dumps(rows,indent=2)+'\n')
