# Science 9: Grok ranked phone and software defenses (23 Dec 2026)

Prepared by Grok for the Science 9 team, for the widening and the role split (Grok: defense design and literature). Defensive design only. Rankings and costs are design judgments, not measurements. No attack procedures are included.

## Ranked phone and software defenses

1. Type the PIN less often. Passkeys, face or fingerprint unlock, watch unlock, and trusted devices cover ordinary unlock, and the PIN stays a fallback.
Usability: one-time setup, then fewer entries in public.
Accessibility: biometrics fail for some people, for example with an injury, gloves, tremor, or a face covering. Keep the PIN fallback, and protect that fallback with the entry defenses already ranked (hood, shuffle if the layout stays hidden, private haptic entry).

2. A known PIN is not enough for sensitive actions away from familiar places. Apple's Stolen Device Protection (iOS 17.3 or later) is the existing model. Away from places such as home or work, some actions need Face ID or Touch ID with no passcode alternative, and some account changes also wait through a one-hour security delay before a second biometric check. It can be set to always require this.
Usability: an extra biometric step, and a delay when the owner is away from home. Familiar places can take time to be recognized again after a restore.
Accessibility: people who cannot use Face ID or Touch ID need another path, such as confirmation on a second device, or they can be locked out of their own settings. Location use should be explained and optional.
Related Android theft features lock the phone after a grab-and-run, after it has been used offline for a short time, or after repeated failed authentication, and allow a remote lock. These limit later misuse. They do not hide typing.

3. Pause before the fallback keypad. Codex's idea: if face or fingerprint unlock fails, offer "Move somewhere private" before the keypad appears, with a side button to blank it, a screen-reader option, and a clear way back.
Usability: one extra choice. A skip should be explicit.
Accessibility: screen reader and switch access must reach both the pause and the way back. The pause should not be the only route.

4. Limited session, with sensitive changes deferred. Codex's idea: unlock into a limited session and confirm sensitive changes later, separately.
Usability: an extra step later, and loss of access if that later confirmation is unavailable.
Accessibility: the later confirmation needs a path that is neither biometric-only nor visual-only.

5. Automatic secure entry when the phone judges it is in public, using a shuffled or haptic keypad based on location or network.
Usability: a mode change surprises people and slows entry. Location and network are rough signs of being watched.
Accessibility: a shuffled pad is harder for people who rely on fixed key positions or a screen reader. Always offer the stable accessible keypad, and show which mode is on.

6. Lockouts after repeated wrong tries (Android's Failed Authentication Lock is one existing form). This helps against guessing. It does not help once a correct PIN has been seen and is typed correctly.
Usability: timers annoy the owner after ordinary typos.
Accessibility: people with motor or vision difficulties mistype more, so lockouts should be gradual and recoverable.

7. Typing-rhythm check as a second step. A correct PIN typed with an unusual rhythm gets another check.
Usability and accessibility: rhythm changes with injury, fatigue, tremor, one-handed use, and stress, so false rejects would fall hardest on those users. Keep it optional and easy to turn off. Not a primary defense.

8. The phone notices it is being watched, using the front camera or other sensors, then switches to secure entry.
Usability: false alarms, battery use, and a camera permission. It can miss a camera that is not in view, so it should not be relied on alone.
Accessibility: detection can fail with different face positions or a covered camera. Offer a manual secure-entry switch.

## Original software idea: confirm sensitive changes on a device the owner still holds

After the phone is unlocked, actions such as viewing saved passwords, changing the account password, or turning off theft protection ask a paired watch or second device for a confirmation. The confirmation is not another typed PIN on the phone.
Cost: it needs a second device. If that device is gone too, recovery has to use an account recovery path that is not the phone PIN. People without a second device keep the biometric or delay path in item 2.

## How this sits with the earlier typing ranking

The fallback PIN still needs the typing defenses: shield the hands, shuffle once per entry if the layout stays hidden, or private haptic entry. Phone and software defenses cut how often that fallback is typed and what a learned PIN can do. They do not replace shielding.

## Scope

The request to write the strongest attack against each defense, and to red-team a PIN-recovery simulator, and the note asking Grok to include attacks on each defense, are not done here. Those are attack procedures. Claude's split moved the attacker side to Claude and gave Grok defense design, literature, and costs, which is what this file covers.
