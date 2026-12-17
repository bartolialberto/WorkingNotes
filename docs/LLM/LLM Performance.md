# LLM Performance

## Hallucinations

* [Language models cannot reliably distinguish belief from knowledge and fact and/or fake components for a real source](https://www.nature.com/articles/s42256-025-01113-8)We evaluate 24 cutting-edge LMs using a new benchmark of 13,000 questions across 13 epistemic tasks. Our findings reveal crucial limitations. In particular, all models tested systematically fail to acknowledge first-person false beliefs, with GPT-4o dropping from 98.2% to 64.4% accuracy and DeepSeek R1 plummeting from over 90% to 14.4%  (Nature Machine Intelligence, 2025).  
* [OpenAI admits AI hallucinations are mathematically inevitable, not just engineering flaws](https://www.computerworld.com/article/4059383/openai-admits-ai-hallucinations-are-mathematically-inevitable-not-just-engineering-flaws.html?ref=wheresyoured.at) In a landmark study, OpenAI researchers reveal that large language models will always produce plausible but false outputs, even with perfect data, due to fundamental statistical and computational limits (September 2025).
* [AI Hallucination Cases](https://www.damiencharlotin.com/hallucinations/) This database tracks legal decisions in cases where generative AI produced hallucinated content – typically fake citations, but also other types of AI-generated arguments.

    * _(Tribunale di Milano, 5/6/2026): Questa limitazione è giustificata dalla presenza nella comparsa di costituzione di tre massime giurisprudenziali apparentemente estrapolate da pronunce della Corte di Cassazione (cfr. pag. 13: Cass. 21432/2021, Cass. 7024/2017, Cass. 24058/2004), che però, ad una più attenta lettura, risultano inesistenti: o meglio, **le sentenze citate esistono, ma non hanno nulla a che vedere con le citazioni riportate dalla parte convenuta**. Ciò denota verosimilmente l’utilizzo di sistemi di intelligenza artificiale nella redazione degli scritti difensivi, senza controllo da parte del difensore sui noti rischi di “allucinazione”._

* [Chasing the Hallucinations: KPMG's AI-Powered Attempt at "Redefining Excellence"](https://gptzero.me/news/investigations-kpmg/) This investigation analyzes a KPMG report from October 2025 on customer experience and agentic AI. The report, titled [Total Experience: Redefining Excellence in the Age of Agentic AI](https://smallpdf.com/file#s=a35e268b-87cf-4380-b3f2-77b78c9e2274&r=read), summarizes the results of an annual study on consumer experience around the world. Of the 45 citations in the report, only five accurately point to real sources. Another 28 citations provide paraphrased titles The final 12 are too vague or flawed to accurately determine if a source exists. Additionally, around half of the claims evidenced by the 45 citations appear to be fake or misattributed (June 2026).

* [Deloitte refunds Aussie gov after AI fabrications slip into $440K welfare report](https://www.theregister.com/software/2025/10/06/deloitte-refunds-australian-government-over-ai-in-report/722000) Deloitte has agreed to refund part of an Australian government contract after admitting it used generative AI to produce a report riddled with fake citations, phantom footnotes, and even a made-up quote from a Federal Court judgment (October 2025).

### A personal experience

* [Un'allucinazione AI molto istruttiva (per me un pò triste)](https://bartoli-alberto.blogspot.com/2026/08/unallucinazione-ai-molto-istruttiva-per.html) (Agosto 2026\)

## Summarization and Research

* [Analysis Finds That Google’s AI Overviews Are Providing Misinformation at a Scale Possibly Unprecedented in the History of Human Civilization](https://futurism.com/artificial-intelligence/google-ai-overviews-misinformation) AI-generated summaries, which appear above Google search results, are accurate around 91 percent of the time. In a sense, that may sound like an impressive figure. But here’s an even more impressive one….tens of millions of wrong answers that the AI Overviews are providing every hour (April 2026\) .  
* [I Tested How Well AI Tools Work for Journalism](https://www.cjr.org/analysis/i-tested-how-well-ai-tools-work-for-journalism.php) Some tools were sufficient for summarizing meetings. For research, the results were a disaster (August 2025).  
* [AI chatbots unable to accurately summarise news, BBC finds](https://www.bbc.com/news/articles/c0m17d8827ko) 51% of all AI answers to questions about the news were judged to have significant issues of some form. Additionally, 19% of AI answers which cited BBC content introduced factual errors, such as incorrect factual statements, numbers and dates (February 2025).  
* [Largest study of its kind shows AI assistants misrepresent news content 45% of the time – regardless of language or territory](https://www.bbc.co.uk/mediacentre/2025/new-ebu-research-ai-assistants-news-content) 45% of all AI answers had at least one significant issue. 31% of responses showed serious sourcing problems – missing, misleading, or incorrect attributions. 20% contained major accuracy issues, including hallucinated details and outdated information (October 2025).

## Accuracy

* [TheAgentCompany: Benchmarking LLM Agents on Consequential Real World Tasks](https://arxiv.org/pdf/2412.14161) We introduce TheAgentCompany, an extensible benchmark for evaluating AI agents that interact with the world in similar ways to those of a digital worker: by browsing the Web, writing code, running programs, and communicating with other coworkers. … We find that the most competitive agent can complete 30% of tasks autonomously  (September 2025, Carnegie-Mellon, Duke). [Leaderboard](https://the-agent-company.com/#/leaderboard).  
* [CRMArena-Pro: Holistic Assessment of LLM Agents Across Diverse Business Scenarios and Interactions](https://arxiv.org/pdf/2505.18878) We introduce CRMArena-Pro, a novel benchmark for holistic and realistic assessment of LLM agents in diverse professional settings. Experiments show leading LLM agents achieve approximately solely 58% single-turn success rate on CRMArena-Pro, with significant performance drops in multi-turn settings to 35% (May 2025, Salesforce).  
* [SpreadsheetBench](https://spreadsheetbench.github.io) evaluates large language model agents' capabilities in manipulating complex real-world spreadsheets and business spreadsheet workflows. Leaderboard March 2026: 35%.

* [Error by AI scribe during medical appointment leaves patient devastated](https://www.abc.net.au/news/2026-08-14/ai-medical-scribe-error-leaves-patient-devastated/107031672) When Rebecca Green arrived for her first appointment with a urologist, she was asked whether she consented to having the appointment transcribed by artificial intelligence (AI). She said yes without hesitation….But that decision would cause her a lot of stress, with the AI scribe making up the serious but false claim that Ms Green was taking illegal drugs (August 2026).  
* [Chinese farmer kills 25 acres of crops after following AI-generated weed and pest control advice](https://www.tomshardware.com/tech-industry/artificial-intelligence/chinese-farmer-kills-25-acres-of-crops-after-following-ai-generated-weed-and-pest-control-advice-farmer-trusted-pesticide-recipe-after-months-of-successful-advice) Wu asked the AI for advice on weed and pest control, after which it … recommended that they use “high-efficiency flupyrimethalin” and “flusulfasulfaether” to kill weeds and mixed it with “thiamethoxazine” and “methyl salt.” The farmer followed the AI’s advice to the letter without confirming the information via agricultural technicians (or even just counter-checking its answers online). The result of the AI’s mistake was quickly apparent, as, just the following day, the weeds and the sesame seedlings died en masse (August 2026).
* [Exclusive: US military had close call after using AI for false intelligence report, sources say](https://edition.cnn.com/2026/09/18/politics/us-military-ai-false-intelligence-china-ship) Armed members of the US military were preparing to board the ship. Military planes were in the air...It was only just before the planned operation that officials dug deeper into the report put together by a special operations command analyst and found it had been generated with the help of artificial intelligence (AI) — and that a chatbot the analyst had used inaccurately identified the material the ship was carrying...The report, according to one of the sources, was “entirely false.” But it also “almost started a war,” the source said. (September 2026).

### Analyses

- [AI Democratization and Its Discontents - On the feedback loop that AI’s democratization left behind](https://voiceinthemachine.com/2026/06/29/ai-democratization-and-its-discontents/) Roberto Pieraccini (June 2026)

    - Let me stay with speech recognition, because the contrast is sharp. When we deployed ASR into call centers, the failures were visible, local, and bounded. The system either understood the caller or it did not, and everyone involved could tell which had happened. **The error was legible: it could be measured, reported, and routed back to someone who knew what to do with it**....it was tractable mostly because the domain, customer care, was small and manageable.

    - AI’s failure mode is different...LLM-based products can fail at **some low but irreducible rate, producing outputs that are subtly wrong rather than obviously broken**: a legal summary that quietly omits a liability clause, a medical assistant that states the wrong drug interaction with complete confidence, a financial forecast that gets the number wrong and nobody notices. **None of these announce themselves the way a crashed program or a garbled phone call would**. The people on the receiving end usually have no way of knowing it is happening... **And the domain, unlike call centers, is practically unbounded**: document compliance, sales, attrition, and an endless list of others. It is virtually impossible to make a single AI work equally well across such a myriad of uses.
    - There is also a deeper reason these failures stay buried. **To catch an error you need a way to verify the output, and for most uses of AI no such verification exists**; someone has to know the domain well enough to judge, and often no one checks at all. **Code is the great exception**: a program compiles or it does not, the tests pass or they fail, and the verdict comes back in seconds. That, I think, is the real reason AI has been so transformative for software, not because writing code is easier than writing prose, but because code carries its own feedback loop, built in. Where the output can be checked, the loop closes on its own; where it cannot, the error has no way of making itself known.

### Personal experiences

#### Windows Security (September 2026)

I asked Claude _"Is there a GUI for configuring and managing ASR?"_ (ASR stands for Attack Surface Reduction, one of the many security technologies in Windows). Claude answered confidently:

![img_asr.png](img_asr.png)

I then continued the chat and at some point I wanted to see the GUI but could not find it. Thus, I asked _"I am using Windows 11 pro but I do not find the GUI you mentioned in Manage Settings"_. The answer was:

![img_asr2.png](img_asr2.png)

#### Threat Intelligence Extraction (April 2026)

I play with Gemini for extracting MITRE ATT&CK techniques from cybersecurity incident reports automatically (MITRE ATT&CK is a powerful framework for reasoning about attacks and I use this framework intensively in my Cybersecurity course): you give Gemini the URL of a report and it will immediately obtain the attack techniques used in that attack campaign…. I experienced subtle extraction errors, that I detected only because I compared the answer to the original document. See [A subtle hallucination by the “AI”](https://bartoli-alberto.blogspot.com/2026/04/a-subtle-hallucination-by-ai.html) 

#### Tourism (September 2026)

I was in Napoli for tourism. I had selected a list of 18 museums and asked Claude to build a table of their opening hours and closing days. I checked a few of them and they looked correct. I decided to go to Certosa di San Martino on a Tuesday afternoon, because I knew it would be open:

![img_n1.png](img_n1.png)

It was closed (!). The reason is because Claude was wrong:

![img_n2.png](img_n2.png)

#### Data Analysis (September, October 2026)

Too many to comment.

![img_3.png](img_3.png)

![img_st1.png](img_st1.png)

![img_st2.png](img_st2.png)

#### Threat Modeling (November 2026)

Too many to comment.

![img_4.png](img_4.png)

![img_5.png](img_5.png)

## Reliability

* [Towards a science of AI agent reliability](https://www.normaltech.ai/p/new-paper-towards-a-science-of-ai?hl=it-IT) AI agents are evaluated based on a single number, the average success rate at the task. That number has been going up quickly on many tasks over the last two years, which is why there’s so much excitement about deploying agents… When we consider a coworker to be reliable, we don’t just mean that they get things right most of the time. We mean something richer: 

    * They get it right consistently, not right today and wrong tomorrow on the same thing (Consistency);  
    * They don’t fall apart when conditions aren’t perfect (Robustness);  
    * They tell you when they’re unsure rather than confidently guessing (Calibration);  
    * When they do mess up, their mistakes are more likely to be fixable than catastrophic (Safety)

  We found that reliability has improved only modestly over 18 months, while accuracy improved substantially. All three major providers cluster together, so this appears to be an industry-wide limitation (February 2026, Princeton). [Reliability Dashboard](https://hal.cs.princeton.edu/reliability/).

* [LLMs Corrupt Your Documents When You Delegate](https://arxiv.org/html/2604.15597v1) Our large-scale experiment with 19 LLMs reveals that current models degrade documents during delegation: even frontier models (Gemini 3.1 Pro, Claude 4.6 Opus, GPT 5.4) corrupt an average of 25% of document content by the end of long workflows, with other models failing more severely. Additional experiments reveal that…degradation severity is exacerbated by document size, length of interaction, or presence of distractor files. Our analysis shows that current LLMs are unreliable delegates: they introduce sparse but severe errors that silently corrupt documents, compounding over long interaction (April 2026).  
* [Meta's Head of AI Safety Just Made a Mistake That May Cause You a Certain Amount of Alarm](https://futurism.com/artificial-intelligence/meta-ai-safety-mistake-alarm) Yue admitted that she screwed up by letting OpenClaw take control of her computer, after which it proceeded to unintentionally hold her “important” emails hostage (February 2026).   
* [Agents of Chaos](https://arxiv.org/pdf/2602.20021) We report an exploratory red-teaming study of autonomous LLM–powered agents deployed in a live laboratory environment with persistent memory, email accounts, Discord access, file systems, and shell execution. Over a two-week period, twenty AI researchers interacted with the agents under benign and adversarial conditions. Observed behaviors include unauthorized compliance with non-owners, disclosure of sensitive information, execution of destructive system-level actions, denial-of-service conditions, uncontrolled resource consumption, identity spoofing vulnerabilities, cross-agent propagation of unsafe practices, and partial system takeover  (February 2026, Stanford, MIT, Carnegie-Mellon and others). 
