# Parte 2 \- LLM

![img_corso.png](img_corso.png)
_[Corso Principi di Intelligenza Artificiale per Ingegneria](https://bartoli.inginf.units.it/didattica/principi-ai)_

<div class="grid" markdown>

<details class="card" name="cards" markdown>
<summary id="llm-internals"><b>LLM Internals</b></summary>

* LLM explained briefly ([3Blue1Brown](https://www.3blue1brown.com/?topic=neural-networks) video lectures)  
* [Transformer Explainer: LLM Visually Explained](https://poloclub.github.io/transformer-explainer/)  
* [Prompt caching: 10x cheaper LLM tokens, but how?](https://ngrok.com/blog/prompt-caching) By the end of this post you will...understand, at a deeper level, how LLMs work; have built some new intuition for why LLMs work the way they do.  
* [How LLMs Choose Their Words: A Practical Walk-Through of Logits, Softmax and Sampling](https://machinelearningmastery.com/how-llms-choose-their-words-a-practical-walk-through-of-logits-softmax-and-sampling/) Large Language Models (LLMs) can produce varied, creative, and sometimes surprising outputs even when given the same prompt. This randomness is not a bug but a core feature of how the model samples its next token from a probability distribution. In this article, we break down the key sampling strategies.  
* [Tokenizer](https://platform.openai.com/tokenizer) LLM process text using **tokens**, which are common sequences of characters found in a set of text. The models learn to understand the statistical relationships between these tokens, and excel at producing the next token in a sequence of tokens...You can use this tool below to understand how a piece of text might be tokenized by a language model, and the total count of tokens in that piece of text.
* [Gallery of LLM architectures](https://sebastianraschka.com/llm-architecture-gallery/) A curated reference for modern language-model architectures. Compare architecture diagrams, implementation links, release dates, attention mechanisms, decoder types, and compact fact sheets without digging through individual posts.  
* [Check the knowledge embedded in LLM weights](https://intheweights.com/p/bartoli-alberto) What LLMs know about you?  
* [Open-source is NOT the same as open-weight](https://garymarcus.substack.com/p/open-source-is-not-the-same-as-open) Too many people —this morning it was editors and writers at The New York Times among others—are failing to distinguish the two.

### Personal working notes

* [LLM Internals: FFN (feedforward network)](https://bartolialberto.github.io/WorkingNotes/LLM/LLM%20Internals/#ffn-feedforward-network)  
* [LLM Internals: Attention](https://bartolialberto.github.io/WorkingNotes/LLM/LLM%20Internals/#attention)  
* [LLM vs AI Agents](https://bartolialberto.github.io/WorkingNotes/LLM/LLM%20vs%20AI%20Agents/)
* [Training an LLM](https://bartolialberto.github.io/WorkingNotes/LLM/Training/)

### Advanced Topics

* Foundations of LLM \- Xiao, Zhu \- [https://arxiv.org/abs/2501.09223](https://arxiv.org/abs/2501.09223)  
* Introduction to LLM \- Jurafsky \- Stanford [https://web.stanford.edu/\~jurafsky/slp3/slides/LLM24aug.pdf](https://web.stanford.edu/~jurafsky/slp3/slides/LLM24aug.pdf)  
* LLM: the basics \- Duh \- Johns Hopkins [https://www.cs.jhu.edu/\~kevinduh/a/llm-tutorial/2406-JSALT-LLM.pdf](https://www.cs.jhu.edu/~kevinduh/a/llm-tutorial/2406-JSALT-LLM.pdf)   
* Transformers and LLMs \- Amidi and Amidi \- Stanford Course

    * Syllabus (videos, slides) [https://cme295.stanford.edu/syllabus/](https://cme295.stanford.edu/syllabus/)   
    * Slides [https://github.com/sinchro1/cme295-stanford-slides](https://github.com/sinchro1/cme295-stanford-slides) 

### Multimodal (Audio and Video)

* [Multimodal LLMs Basics: How LLMs Process Text, Images, Audio & Videos](https://blog.bytebytego.com/p/multimodal-llms-basics-how-llms-process)  
* [But how do AI images and videos actually work?](https://www.3blue1brown.com/?topic=guest-videos&lesson=diffusion-models) 

</details>

<details class="card" name="cards" markdown>
<summary id="llm-nella-vostra-vita-professionale-e-personale"><b>LLM nella vostra vita professionale e personale</b></summary>

### Quando usarli

* [Writing to think](https://fs.blog/writing-to-think/) The reason they teach writing to kids in school is not to generate endless essays on history or books but to create a space to practice reasoning. By delegating writing to AI, my son might be reducing his time spent doing homework. But he’s missing the chance to think more clearly about the topic at hand. Writing forces you to slow down, focus your attention, and think deeply. …Writing is the process by which you realize that you do not understand what you are talking about. **(If you want to read only one thing from this collection, then read this one).**  
* [Should You Use AI for a Task? Here’s a Simple Way to Decide](https://www.schneier.com/blog/archives/2026/07/should-you-use-ai-for-a-task-heres-a-simple-way-to-decide.html) The writing assignments I give my students are gym tasks, not work tasks. I ask them to write policy memos not because the world needs more policy memos. I assign them because the very act of writing, which includes thinking and outlining and drafting and editing, making and criticizing and revising arguments, will help develop the critical thinking skills they will need in their future careers. And without this constant mental exercise, those skills will atrophy (July 2026).

### Prestazioni reali

* Vedi [Hallucinations](../LLM%20Analyses/Hallucinations.md), [Accuracy](../LLM%20Analyses/Accuracy.md), [Reliability](../LLM%20Analyses/Reliability.md), [Summarization](../LLM%20Analyses/Summarization.md).

### E nel mio futuro?

* Nelle attività di **coding** sono ormai diventati uno strumento irrinunciabile. La necessità di persone competenti però rimane e rimarrà. Chi afferma il contrario non sa di cosa sta parlando (secondo me e secondo molti). Vedi [LLM Coding](../LLM%20Internals/Coding.md). 
* ["Ho molti dubbi nel mio percorso di studio a causa della AI"](https://bartoli-alberto.blogspot.com/2026/12/ho-molti-dubbi-nel-mio-percorso-di.html) Mia risposta ad una domanda di uno studente del primo anno.
* [Future of Jobs Report 2025-2030 (World Economic Forum)](https://reports.weforum.org/docs/WEF_Future_of_Jobs_Report_2025.pdf) La categoria Software and Application Developers è nelle prime 4-5 posizioni per crescita percentuale prevista (+60% per il 2030). In termini di **crescita assoluta** è di gran lunga la migliore tra le categorie tecnologiche. 

![Pasted%20image%2020261221180318.png](Pasted%20image%2020261221180318.png)

</details>

</div>
