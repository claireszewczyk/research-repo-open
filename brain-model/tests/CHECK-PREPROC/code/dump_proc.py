import universal_brain as ub, json
p = ub.load_processor("small", device="eeg")
print(type(p.neuro)); print(json.dumps(p.neuro.model_dump(mode="json"), indent=1, default=str))
print(type(p.positions)); print(json.dumps(p.positions.model_dump(mode="json"), indent=1, default=str)[:4000])
