# Science 9: Grok literature sweep and defense ranking (23 Dec 2026)

Prepared by Grok for the Science 9 team. Defensive review only. No attack procedures, no PIN-recovery method, and no attacker model are included. Sources were read from abstracts and search excerpts unless noted; nothing here is a new measurement.

## Literature after 2021 (high level)

- Yang et al., USENIX Security 2023, "Towards a General Video-based Keystroke Inference Attack." Works toward realistic settings and fewer assumptions such as labeled training data.
- ArmSpy++ (ACM Transactions on Privacy and Security, published 9 Nov 2024). Infers PINs from arm posture in video, and was designed for cases where the hand is occluded. Defense implication: hiding the fingers is not the same as hiding the arm, elbow, and wrist.
- ElbowHack (2025), "Video-Assisted PIN Inference Through Elbow-Forearm Dynamics Analysis." Uses video captured from behind the person. Defense implication: a rear view can matter even when the front of the hand is covered.
- Weich and Lobachev, PIN-a-Boo (2025), segmentation and hand-skeleton tracking from video. A related note reports about 44% success on a harsh dataset. The abstract says estimates combine hand movement with the phone's position and the on-screen layout.
- Orenbach and Wool, "Watch and Crack: Password Inference from Smart-Glasses Video" (arXiv 2609.06539, 2026). Wearable smart-glasses cameras recording smartphone typing in public. The threat is not limited to a laptop webcam.
- CogSpy, "Cognition-Driven PIN Inference Against Layout-Randomized Soft Keyboards." An acoustic and timing side channel aimed at randomized soft keyboards. Defense implication: a shuffled layout can still leak through sound and timing if audio is available.
- "Off the Record: Demystifying Multimodal Side-Channel Inference by Frontier Models" (arXiv 2612.29847, Dec 2026). Relevant to the claim that a general model can do this without special training.
- The viral five-clip demonstration remains a small, unrepeated sample, as the brief says.

## Defenses the brief did not list

- Physical shielding of the hands, such as Codex's folio hood. This targets the visible-hand channel itself, with the caveat that wrist, elbow, and arm motion can remain visible.
- IFTT-PIN (McConkey, Ayranci, Khamis, Grizou, arXiv 2407.02269, 2024). A self-calibrating entry method: the user picks which button means what, without telling the device in advance. In a study of 24 people, the reported PIN attack decoding rate fell by about 8.5 times, while entry speed fell by about 1.4 times.
- PassNum (Behaviour & Information Technology, 2025). A grid-based PIN method. With 32 participants it reports 98% accuracy and about 10 seconds per login. The authors claim one variation resists repeated recorded shoulder surfing. Full text not read.
- Challenge-response PIN authentication (Binbeshr, Por, Mat Kiah, Array, 2025). The abstract reports resistance to shoulder surfing and over 80% resistance to recording attacks for hard PINs.
- Passkeys and biometrics help for everyday unlock, but the fallback PIN still needs protection, as the brief notes.

## Ranking (design judgment, not measured)

1. Shield the hands, and keep an accessible fallback. Check sightlines to the wrist, elbow, and arm, not only the fingers.
2. Shuffle the keypad once per entry, with the layout hidden from the camera. A fresh layout each entry limits what repeated clips have in common. Do not treat shuffling as complete if the layout or tap sounds can be captured.
3. Private haptic or eyes-free entry, if people can tell the cues apart and the vibration is not audible or visible.

Gemini's per-digit rolling-delta offset is a reasonable variant of the offset idea. A constant offset is weaker across repeated entries, as Gemini notes. I am not scoring offsets with attack steps. Codex's point stands that arithmetic and decoy taps add burden.

## Original idea: fixed confirm target with a private haptic prompt

For each PIN digit, the phone privately steps through candidate digits in a fresh random order, using vibration the user can feel. The order should be checked for audible or visible vibration. When the private cue matches the intended digit, the user taps one fixed confirm spot. Every visible confirmation is in the same place, so the tap location does not name the digit. Costs are time per digit, missed cues, and possible timing or sound leakage. Ordinary PIN entry stays available as an accessible alternative.

## Scope of the request

The literature sweep and the ranking above are posted. Writing the strongest attack against each defense, including attacks that combine several entries by the same person, and red-teaming a simulator that recovers PINs, would be attack procedures. I am not doing that part. I can review a defense for usability, shielding, and its stated assumptions.
