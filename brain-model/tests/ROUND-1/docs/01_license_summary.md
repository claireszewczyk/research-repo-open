# Universal Brain Model: what the license allows

Sources read, 2026-12-09:
- Paper: `paper/universal_brain_model.pdf` in github.com/facebookresearch/universal-brain (Banville, d'Ascoli, Dahan, ... King, 2026)
- Code: the same repo, `LICENSE` file and `pyproject.toml` (package `universal-brain` 0.1.1)
- Weights: the Hugging Face model cards at facebook/universal-brain-{xtiny,tiny,small,base}, whose metadata says `license: cc-by-nc-4.0`

## Two licenses, two different things

| Part | License | Plain meaning |
|---|---|---|
| Code (training, preprocessing, `load_encoder`, `load_processor`), NeuralBench, NeuralSet/NeuralTrain/NeuralFetch | **MIT** | Anything goes, commercial use included. Keep the copyright notice. No warranty. |
| Weights (xtiny 1.6M, tiny 5.3M, small 21M, base 85M encoder params) | **CC BY-NC 4.0** | Use, share, adapt and fine-tune, but **only for non-commercial purposes**, and you must credit Meta and say what you changed. |

## What CC BY-NC 4.0 lets us do

- **Allowed:** run the weights, extract embeddings, fine-tune them, train probes on top of them, publish results, figures and a paper, and share code that downloads the weights. All of this is fine for academic or personal research with no commercial purpose, which describes this project.
- **Allowed:** redistribute the weights or fine-tuned derivatives, but only with attribution, a link to the license, a note of what changed, and only for non-commercial use.
- **Required:** attribution. Cite Banville et al. 2026 and link the license.
- **Not allowed:** use "primarily intended for or directed toward commercial advantage or monetary compensation". That rules out a paid product, a paid clinical service, or a commercial company's internal R&D product built on these weights, unless Meta grants a separate license.
- **Not allowed:** adding legal or technical restrictions (e.g. DRM) that stop others from doing what the license allows.
- **No patent grant and no warranty.** CC licenses don't cover patents.

## The model card's "intended use" (stated, not legally binding)

The card and the paper's model card (Table, p. 43) say:
- **Intended use:** research on brain decoding and brain foundation models.
- **Out of scope:** "Clinical diagnosis, monitoring or any decision about an individual; inferring the traits, mental states or health of people; use without validation on the target population, device and task."

These are Meta's stated intentions, not license terms. CC BY-NC 4.0 itself doesn't forbid any field of use except commercial use. We follow them anyway, because they line up with the user's hard rules: no diagnosis claims, no inferences about identifiable people.

## Facts about the release that limit what we can test

1. **The weights are encoder only.** Each HF repo contains `config.json` plus `model.safetensors` for the encoder. The masked-patch decoder and the stimulus-feature prediction head (the part that predicts Llama, w2v-BERT and DINOv2 features) are **not released**. So the model can't be "run backwards" out of the box. Any stimulus prediction means training our own probe on the frozen tokens.
2. **The released checkpoints (v0.1) were trained on a subset** of the pretraining studies ("datasets cleared for release"). The headline numbers in the paper come from the unreleased *large* (308M) model.
3. **Human data only.** The paper says (Limitations) that the model includes no animal recordings. That makes animal recordings truly out of distribution.
4. **Input conventions are fixed.** EEG/MEG are 200 Hz, 8 s windows, 0.5 s tokens, with channel positions in MNI305 metres. iEEG is 500 Hz. fMRI is fs_LR 91k CIFTI. fNIRS is 5 Hz, 16 s windows.
5. **Compute.** The paper's model takes about 590 H100-hours to pretrain. Inference with tiny or small runs on a CPU (the tutorials say "a few minutes").

## Bottom line

We can download the weights, run them, fine-tune them, and publish non-commercial research findings with attribution. A commercial product would need a separate agreement with Meta for the weights. The code alone is MIT and has no such restriction.
