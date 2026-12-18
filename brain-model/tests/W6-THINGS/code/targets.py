"""Targets: CLIP ViT-B/32 TEXT embeddings of THINGS concept names ('a photo of a {name}'), plus the
nonsense-target twin (character 3-gram TF-IDF -> SVD 64, orthography only)."""
import os, sys, glob
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tcommon as T


def main():
    import torch
    from transformers import CLIPModel, CLIPTokenizer
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.decomposition import TruncatedSVD
    concepts = set()
    for f in sorted(glob.glob(f"{T.CACHE}/sub-*_meta.npz")):
        concepts |= set(np.load(f)["concept"].tolist())
    concepts = sorted(concepts)
    print(len(concepts), "concepts")
    tok = CLIPTokenizer.from_pretrained("openai/clip-vit-base-patch32")
    model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32").eval()
    texts = [f"a photo of a {T.concept_text(c)}" for c in concepts]
    embs = []
    with torch.no_grad():
        for i in range(0, len(texts), 256):
            b = tok(texts[i:i + 256], padding=True, return_tensors="pt")
            e = model.get_text_features(**b)
            e = e if torch.is_tensor(e) else (e.text_embeds if getattr(e, "text_embeds", None) is not None else model.text_projection(e.pooler_output))
            embs.append(torch.nn.functional.normalize(e, dim=-1).numpy())
    clip = np.concatenate(embs).astype(np.float32)
    tf = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 3)).fit_transform([T.concept_text(c) for c in concepts])
    ortho = TruncatedSVD(64, random_state=0).fit_transform(tf).astype(np.float32)
    np.savez(f"{T.CACHE}/targets.npz", concepts=np.array(concepts), clip=clip, ortho=ortho, texts=np.array(texts))
    print("saved", clip.shape, ortho.shape)


if __name__ == "__main__":
    main()
