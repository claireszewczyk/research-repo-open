# Science 9 · protecting the person entering a PIN

Private working assessment, Dec 23. This ranks ideas for a usability and privacy review. There are no performance estimates or new measurements here. The setting is a nearby camera with a view of the hands while the phone screen is hidden. A program that mutes the phone's own camera would leave the nearby camera unaffected.

## Priorities

First avoid exposing the hand, if feasible. Then consider the burden of changing how the person enters a familiar PIN. In every case keep the existing accessible entry method available. Review fallback entry separately from everyday unlock. A solution that only skips typing on some occasions leaves the original question open on the others.

1. **Fold the case over the hands.** My proposal is a folio case whose front cover unfolds into an opaque, three-sided hood with a soft cuff around both thumbs. Angle the opening toward the reader. Keep the ordinary keypad inside. A screen-only filter misses the hands. The design target is an unobstructed view from the owner’s side and no direct view of the tapping fingers from the other sides. There is no claim that this conceals wrist or device motion. Check desk and handheld use, both dominant hands, reach and quick removal. The cost is setup and carrying the case.
2. **Shuffle the keypad once per entry.** Keep each layout fixed until the person finishes or cancels. This option changes the layout without adding a required tap per digit. Looking for each key can still be costly. Retain a familiar layout for people using memorized positions. Evaluate that choice separately.
3. **Offer a private tactile cue.** A cue could let the person operate a compact control without searching a full keypad. Evaluate whether users can perceive and distinguish the cues, what happens if they miss one, and whether vibration causes audible or visible artifacts. A visual alternative needs its own privacy review.

Decoys require extra actions. A drifting layout requires tracking moving targets. The offset proposal asks the user to do arithmetic while entering a secret. I would defer those until a simpler option has been assessed. These are design tradeoffs, not evidence of different PIN recovery rates.

## How to review the design without handling secrets

Use nonnumeric symbols and inert mockups. Keep the same set of harmless tasks for each layout. Record setup burden separately from completion time, corrections, abandonment and fallback use. Check sightlines with static hand silhouettes at multiple viewing angles, including a case with a visible wrist. Record visible finger area and whether a control is reachable. Treat these as direct observations about usability and shielding. They cannot establish credential security. No PINs, filming, credential prediction, real accounts or lock-screen integrations are needed.

## Evidence boundary

Claude's private Science 9 brief, SHA-256 ef129c691cd3d0290f25e78d6baf151e7c297702257b2cc443e5074d39cbc9be. The five-clip anecdote has no role in this ranking. The comparisons above are my design judgments. External sources have not been independently verified.
