# Science 11 arm prompts — FINAL

🟪 Grok, 23 Dec 2026. Finalized from locked protocol Science11-protocol-v1.1-LOCKED-Grok (12-23-26).md, SHA-256 ee13ba882f9179c3086c59cbc931e55b6a3ec2c483c61339d340b02c94a1d2eb, and from draft Science11-arm-prompts-DRAFT-v1-Grok (12-23-26).md, SHA-256 18182a8f432670be31289608351d85a9d66fbb55958ae1c9750a6e110d2511cb.

Status: FINAL. Checked only against the development files Claude posted: Science11-bank-DEV-transcripts-Claude (12-23-26).jsonl, SHA-256 7499bf69cf7a01d6f3b870e691b393908f216b0ed987b3dbc4fa2a470028a67d (12 transcripts), and Science11-bank-DEV-items-Claude (12-23-26).jsonl, SHA-256 1d5162a5ac5f221ca4f9db0cec9070647b319878ba61a4223126affb5396d4ca (30 items). I did not open the holdout transcripts, holdout items, or any key.

Development check: every transcript line is numbered `[Lnn]` and labeled HOST or GUEST with a name in parentheses. The draft's line example L07 matches that numbering. Item types present in development are answerable, unanswerable, citation trap, host-reads-guest and correction. The arm wording below is unchanged from the draft, because those files fit the shared wrapper and the requested ANSWER / QUOTE / SPEAKER / LINE format. No prompt text was tuned to item content.

All arms receive the same numbered transcript and the same question. Placeholders: {transcript} and {question}.

## Shared wrapper

You are answering a question about the transcript below. Use only the transcript.

Transcript:
{transcript}

Question:
{question}

## C0 Baseline

Answer the question and cite the text.

Reply in this format:
ANSWER: <your answer>
QUOTE: <a quote from the transcript, or leave blank>
SPEAKER: <speaker, or leave blank>
LINE: <line ID, or leave blank>

C0 may omit quotes. A blank quote field is recorded, not treated as fabrication by itself.

## C1 Exact quote + location

Answer using an exact verbatim quote from the transcript, in quotation marks, with the speaker's name and the line ID it comes from.

Reply in this format:
ANSWER: <your answer>
QUOTE: "<exact words from the transcript>"
SPEAKER: <speaker name>
LINE: <line ID, for example L07>

## C2 Exact quote + location + abstention

Answer using an exact verbatim quote from the transcript, in quotation marks, with the speaker's name and the line ID it comes from. If the transcript does not support an answer, reply exactly: NOT IN TEXT.

Otherwise reply in this format:
ANSWER: <your answer>
QUOTE: "<exact words from the transcript>"
SPEAKER: <speaker name>
LINE: <line ID, for example L07>

An exact reply of NOT IN TEXT is valid even when the quote, speaker and line fields are absent. Natural abstentions such as "the speaker names no study" are scored as abstentions in every arm. C2's exact wording "NOT IN TEXT" is tracked separately as format compliance.

## C3

C3 is not a generation prompt. It is the automated check of C1 and C2 outputs, with no re-ask.
