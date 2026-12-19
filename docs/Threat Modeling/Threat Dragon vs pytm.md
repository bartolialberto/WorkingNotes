## Threat Dragon
- Threat Dragon is mostly a GUI for drawing DFD diagrams.
- **It does not execute any analysis autonomously**. It contains a checklist of potentially relevant threats for each element, based on the type of the element and on the methodology of interest (STRIDE).
- It is up to the analyst to analyze the potentially relevant threat and decide on its relevance.
- For each identified threat there is a predefined set of slots, including threat severity, mitigations, status and so on.
- Threat Dragon is a **living register of threats and mitigations**. Suitable for collaborative sessions involving security engineers, architects and developers.

![462](threat_dragon_snippet.png)

## pytm
- Pytm is a Python tool where one defines a DFD in the form of declarative Python objects.
- It has a set of predefined attributes and security controls that can be associated with each DFD element; it also has a set of predefined threats for each DFD element.
- It generates automatically a list of relevant threats by matching elements, security controls, potential threats.
- pytm is a **stateless threat generator**. It is not meant to keep track of threats and mitigations. Mitigations may be encoded as new security attributes. More suitable for developers, that write pytm scripts alongside application code.

![560](pytm_snippet.png)
![](Pasted%20image%2020261219180028.png)
## Other tools

From "State of Threat Modeling 2024-2025

![](Pasted%20image%2020261219175639.png)
![](Pasted%20image%2020261219175845.png)