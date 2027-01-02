---
hide:
  - navigation
---
# Multifactor authentication

Message diagrams of five authentication mechanisms: first in a normal login, then under attack with several threat model. Choose a diagram from the menus; a click on the diagram opens it at full size.



## Mechanisms

<div class="mfa" data-kind="mechanisms"><b>[MENU, do not delete]</b> Choose a mechanism: its normal login is shown. The menu appears only on the website.</div>

## Attacks

The second menu lists only the mechanisms for which there is a diagram with the chosen threat model.

<div class="mfa" data-kind="attacks"><b>[MENU, do not delete]</b> Choose a threat model and a mechanism: the attack is shown. The menu appears only on the website.</div>

## Summary

Does the mechanism solve the threat model? A click on a symbol opens the diagram, when there is one.

✅ solved &nbsp; ❌ not solved &nbsp; ⚠️ depends on the fallback &nbsp; – not applicable

| Threat model | Description | SMS | Authenticator app | Security key | Smartphone app | Trusted device |
|---|---|:-:|:-:|:-:|:-:|:-:|
| Password only | The attacker knows the password and nothing else | [✅](figures-MFA/2-password-only/all-mechanisms.svg "solved") | [✅](figures-MFA/2-password-only/all-mechanisms.svg "solved") | [✅](figures-MFA/2-password-only/all-mechanisms.svg "solved") | [✅](figures-MFA/2-password-only/all-mechanisms.svg "solved") | [✅](figures-MFA/2-password-only/all-mechanisms.svg "solved") |
| Evil proxy | A fake website relays every message between user and real server | [❌](figures-MFA/3-evil-proxy/sms.svg "not solved") | [❌](figures-MFA/3-evil-proxy/authenticator-app.svg "not solved") | [✅](figures-MFA/3-evil-proxy/security-key.svg "solved") | [❌](figures-MFA/3-evil-proxy/smartphone-app.svg "not solved") | [⚠️](figures-MFA/3-evil-proxy/trusted-device.svg "depends on the fallback") |
| Voice phishing | The attacker knows the password and phones the user | [❌](figures-MFA/4-voice-phishing/sms.svg "not solved") | [❌](figures-MFA/4-voice-phishing/authenticator-app.svg "not solved") | ✅ | [❌](figures-MFA/4-voice-phishing/smartphone-app.svg "not solved") | ⚠️ |
| MFA bombing | The attacker knows the password and sends repeated approval requests | – | – | – | [❌](figures-MFA/5-mfa-bombing/smartphone-app.svg "not solved") | – |
| SIM swap | The attacker knows the password and gets the user's number moved to their own SIM | [❌](figures-MFA/6-sim-swap/sms.svg "not solved") | – | – | – | – |
| Screen grabbing | The attacker knows the password and has malware that captures the phone's screen | [❌](figures-MFA/7-screen-grabbing/sms.svg "not solved") | [✅](figures-MFA/7-screen-grabbing/authenticator-app.svg "solved") | – | – | – |
| SS7 routing | The attacker knows the password and diverts the user's SMS in the phone network | [❌](figures-MFA/8-ss7-routing/sms.svg "not solved") | – | – | – | – |

* **Depends on the fallback**: when the trusted device does not sign, the server may ask for the usual second factor. The login is then only as strong as that second factor.
* The other columns assume that no weaker alternative is enabled for the account.
* **Screen grabbing, authenticator app**: solved provided that the phone prevents other apps from capturing the screen. A known exception is the Pixnapping attack on Android (October 2025).
