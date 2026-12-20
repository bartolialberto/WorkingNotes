# Accuracy

* [TheAgentCompany: Benchmarking LLM Agents on Consequential Real World Tasks](https://arxiv.org/pdf/2412.14161) We introduce TheAgentCompany, an extensible benchmark for evaluating AI agents that interact with the world in similar ways to those of a digital worker: by browsing the Web, writing code, running programs, and communicating with other coworkers. … We find that the most competitive agent can complete 30% of tasks autonomously  (September 2025, Carnegie-Mellon, Duke). [Leaderboard](https://the-agent-company.com/#/leaderboard).  
* [CRMArena-Pro: Holistic Assessment of LLM Agents Across Diverse Business Scenarios and Interactions](https://arxiv.org/pdf/2505.18878) We introduce CRMArena-Pro, a novel benchmark for holistic and realistic assessment of LLM agents in diverse professional settings. Experiments show leading LLM agents achieve approximately solely 58% single-turn success rate on CRMArena-Pro, with significant performance drops in multi-turn settings to 35% (May 2025, Salesforce).  
* [SpreadsheetBench](https://spreadsheetbench.github.io) evaluates large language model agents' capabilities in manipulating complex real-world spreadsheets and business spreadsheet workflows. Leaderboard March 2026: 35%.

* [Error by AI scribe during medical appointment leaves patient devastated](https://www.abc.net.au/news/2026-08-14/ai-medical-scribe-error-leaves-patient-devastated/107031672) When Rebecca Green arrived for her first appointment with a urologist, she was asked whether she consented to having the appointment transcribed by artificial intelligence (AI). She said yes without hesitation….But that decision would cause her a lot of stress, with the AI scribe making up the serious but false claim that Ms Green was taking illegal drugs (August 2026).  
* [Chinese farmer kills 25 acres of crops after following AI-generated weed and pest control advice](https://www.tomshardware.com/tech-industry/artificial-intelligence/chinese-farmer-kills-25-acres-of-crops-after-following-ai-generated-weed-and-pest-control-advice-farmer-trusted-pesticide-recipe-after-months-of-successful-advice) Wu asked the AI for advice on weed and pest control, after which it … recommended that they use “high-efficiency flupyrimethalin” and “flusulfasulfaether” to kill weeds and mixed it with “thiamethoxazine” and “methyl salt.” The farmer followed the AI’s advice to the letter without confirming the information via agricultural technicians (or even just counter-checking its answers online). The result of the AI’s mistake was quickly apparent, as, just the following day, the weeds and the sesame seedlings died en masse (August 2026).
* [Exclusive: US military had close call after using AI for false intelligence report, sources say](https://edition.cnn.com/2026/09/18/politics/us-military-ai-false-intelligence-china-ship) Armed members of the US military were preparing to board the ship. Military planes were in the air...It was only just before the planned operation that officials dug deeper into the report put together by a special operations command analyst and found it had been generated with the help of artificial intelligence (AI) — and that a chatbot the analyst had used inaccurately identified the material the ship was carrying...The report, according to one of the sources, was “entirely false.” But it also “almost started a war,” the source said. (September 2026).

## Analyses

- [AI Democratization and Its Discontents - On the feedback loop that AI’s democratization left behind](https://voiceinthemachine.com/2026/06/29/ai-democratization-and-its-discontents/) Roberto Pieraccini (June 2026)

    - Let me stay with speech recognition, because the contrast is sharp. When we deployed ASR into call centers, the failures were visible, local, and bounded. The system either understood the caller or it did not, and everyone involved could tell which had happened. **The error was legible: it could be measured, reported, and routed back to someone who knew what to do with it**....it was tractable mostly because the domain, customer care, was small and manageable.

    - AI’s failure mode is different...LLM-based products can fail at **some low but irreducible rate, producing outputs that are subtly wrong rather than obviously broken**: a legal summary that quietly omits a liability clause, a medical assistant that states the wrong drug interaction with complete confidence, a financial forecast that gets the number wrong and nobody notices. **None of these announce themselves the way a crashed program or a garbled phone call would**. The people on the receiving end usually have no way of knowing it is happening... **And the domain, unlike call centers, is practically unbounded**: document compliance, sales, attrition, and an endless list of others. It is virtually impossible to make a single AI work equally well across such a myriad of uses.
    - There is also a deeper reason these failures stay buried. **To catch an error you need a way to verify the output, and for most uses of AI no such verification exists**; someone has to know the domain well enough to judge, and often no one checks at all. **Code is the great exception**: a program compiles or it does not, the tests pass or they fail, and the verdict comes back in seconds. That, I think, is the real reason AI has been so transformative for software, not because writing code is easier than writing prose, but because code carries its own feedback loop, built in. Where the output can be checked, the loop closes on its own; where it cannot, the error has no way of making itself known.

## Personal experiences

### Windows Security (September 2026)

I asked Claude _"Is there a GUI for configuring and managing ASR?"_ (ASR stands for Attack Surface Reduction, one of the many security technologies in Windows). Claude answered confidently:

![img_asr.png](img_asr.png)

I then continued the chat and at some point I wanted to see the GUI but could not find it. Thus, I asked _"I am using Windows 11 pro but I do not find the GUI you mentioned in Manage Settings"_. The answer was:

![.img_asr2.png](img_asr2.png)

### Threat Intelligence Extraction (April 2026)

I play with Gemini for extracting MITRE ATT&CK techniques from cybersecurity incident reports automatically (MITRE ATT&CK is a powerful framework for reasoning about attacks and I use this framework intensively in my Cybersecurity course): you give Gemini the URL of a report and it will immediately obtain the attack techniques used in that attack campaign…. I experienced subtle extraction errors, that I detected only because I compared the answer to the original document. See [A subtle hallucination by the “AI”](https://bartoli-alberto.blogspot.com/2026/04/a-subtle-hallucination-by-ai.html) 

### Tourism (September 2026)

I was in Napoli for tourism. I had selected a list of 18 museums and asked Claude to build a table of their opening hours and closing days. I checked a few of them and they looked correct. I decided to go to Certosa di San Martino on a Tuesday afternoon, because I knew it would be open:

![img_n1.png](../../site/LLM/img_n1.png)

It was closed (!). The reason is because Claude was wrong:

![img_n2.png](../../site/LLM/img_n2.png)

### Data Analysis (September, October 2026)

Too many to comment.

![img_3.png](../../site/LLM/img_3.png)

![img_st1.png](../../site/LLM/img_st1.png)

![img_st2.png](../../site/LLM/img_st2.png)

### Threat Modeling (November 2026)

Too many to comment.

![img_4.png](../../site/LLM/img_4.png)

![img_5.png](../../site/LLM/img_5.png)
