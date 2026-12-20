# LLM vs AI Agents

## Internal Architeture
While a LLM serves as the core engine, tools like Claude, Gemini, ChatGPT (chatbots), Claude Code (agentic coding), NotebookLM (retrieval-grounded) are comprehensive AI tools built by layering additional modules onto that core model.

Standalone LLMs have several **inherent limitations**:

* **Static Knowledge:** Their internal knowledge is fixed at the time of training.  
* **Action Limitation:** They cannot inherently send emails, fetch real-time data, or interact with other software.  
* **Reasoning Gaps:** They can be "distracted" by useless information or fail at multi-step logic without a structured reasoning framework.

An AI tool is composed of several additional modules, primarily an **orchestrator** (also called a **router**) that:

* determines how many times the LLM has to be invoked, with which inputs and how the outputs have to be used;   
* determines which external commands have to be invoked, with which inputs and how the outputs have to be used;  
* determines how the text produced by an LLM invocation has to be used for the next LLM or external command invocation;  
* enforces safety/resource limits (number of iterations, safety guardrails, permission checks on tool calls)

## How an LLM invokes a software

An LLM **cannot** invoke an external software command. The actual invocation is done by an **orchestrator**. 

The invocation is triggered when the LLM generates a specific **predefined marker** or **command string** instead of standard natural language. This occurs when the LLM determines that its internal knowledge is insufficient and external data or computation is required. During text generation, the LLM outputs a structured string, such as `{tool: calculator, expression: 10 * 4 * 2}`. The orchestrator detects this specific pattern, pauses text generation, and executes the requested command.

LLMs are not naturally trained to produce these markers, they are typically **fine-tuned** using supervised data where parts of the desired output are replaced with these commands. Alternatively, they can be **prompted** with a list of available function APIs and instructions on how to call them.

The **input** for the command is constructed dynamically by the LLM based on the tool, the user's query and the current context. For example, if a user says, `"Find my bear in the living room,"` and the tool is `find_object(item, location)`, the LLM extracts "`bear`" and "`living room`" from the conversation history to populate the command.

Once the external software executes the command, the **result** of the command (e.g., the answer from a calculator or a database snippet or a value returned from an API) is integrated back into the workflow by the orchestrator. The result is usually fed back to the LLM so that the LLM then continues predicting the next tokens based on this new, grounded information. 

If the external software returns an error or no response, the orchestrator or the LLM must be capable of realizing the failure and either trying a different approach or informing the user, though "hallucinating" a response despite a tool failure is a known risk.

## Web search

This is an example of a chatbot that receives a question whose response requires executing and summarizing a web search*.* An **orchestrator** invokes several times the LLM and external commands for the actual execution of web searches.

We will consider this example: `"What's the current inflation rate in the US, and how does it compare to a year ago?".` This clearly needs live data.

<table>
<thead>
<tr><th>#</th><th>Call target</th><th>Step</th><th>Description</th></tr>
</thead>
<tbody>
<tr>
<td>1</td>
<td>LLM</td>
<td>Query planning</td>
<td>The orchestrator asks the LLM whether a search is needed and, if so, to generate one or more effective search queries (the user's raw question is often a bad search query as-is).</td>
</tr>
<tr>
<td colspan="4" style="background: rgba(249, 168, 37, 0.08);">
<div style="display: flex; flex-wrap: wrap; gap: 1em;">
<div style="flex: 1 1 20em; min-width: 0;">
<strong>LLM input</strong>
<pre><code style="white-space: pre-wrap; word-break: break-word;">System: You are a query planner. Given a user question, decide if a web search is needed. If so, output 1-3 concise search queries as JSON.

User question: "What's the current inflation rate in the US, and how does it compare to a year ago?"</code></pre>
</div>
<div style="flex: 1 1 20em; min-width: 0;">
<strong>LLM output</strong>
<pre><code style="white-space: pre-wrap; word-break: break-word;">{
  "needs_search": true,
  "queries": [
    "US inflation rate August 2026",
    "US inflation rate one year ago comparison"
  ]
}</code></pre>
</div>
</div>
</td>
</tr>
<tr style="background: rgba(38, 166, 154, 0.08);">
<td></td>
<td>External tool</td>
<td>Execute web searches</td>
<td>The orchestrator invokes an external command, (e.g., Bing API, Google Custom Search) with each query from Call 1. Returns, say, 10 results per query: titles, URLs, snippets.</td>
</tr>
<tr>
<td>2</td>
<td>LLM</td>
<td>Relevance filtering &amp; Re-ranking</td>
<td>The orchestrator asks the LLM to choose which results are actually worth reading in full, since fetching and processing every page is expensive.</td>
</tr>
<tr>
<td colspan="4" style="background: rgba(249, 168, 37, 0.08);">
<div style="display: flex; flex-wrap: wrap; gap: 1em;">
<div style="flex: 1 1 20em; min-width: 0;">
<strong>LLM input</strong>
<pre><code style="white-space: pre-wrap; word-break: break-word;">System: Given these search results, select the 4 most relevant and authoritative sources for answering the question below. Return their indices only.

Question: "What's the current inflation rate in the US..."

Results:
1. [BLS.gov] "Consumer Price Index Summary" - bls.gov/news.release/cpi.nlm...
2. [Reuters] "US inflation eases to X% in July" - reuters.com/...
3. [random blog] "My thoughts on the economy" - medium.com/...
... (17 more)</code></pre>
</div>
<div style="flex: 1 1 20em; min-width: 0;">
<strong>LLM output</strong>
<pre><code style="white-space: pre-wrap; word-break: break-word;">{
  "selected_indices": [1, 2, 5, 8]
}</code></pre>
</div>
</div>
</td>
</tr>
<tr style="background: rgba(38, 166, 154, 0.08);">
<td></td>
<td>External tool</td>
<td>Fetch full web page content</td>
<td>The orchestrator invokes an external tool for fetching the actual page content for the selected URLs (via <code>web_fetch</code>-style tool), possibly stripping HTML/boilerplate.</td>
</tr>
<tr>
<td>3</td>
<td>LLM</td>
<td>Per-source extraction/summarization</td>
<td>The orchestrator asks the LLM to extract just the relevant facts from each fetched page, so that the final synthesis LLM call will have a context small and focused.</td>
</tr>
<tr>
<td colspan="4" style="background: rgba(249, 168, 37, 0.08);">
<p><em>(run once per source, so potentially 4 separate calls here)</em></p>
<div style="display: flex; flex-wrap: wrap; gap: 1em;">
<div style="flex: 1 1 20em; min-width: 0;">
<strong>LLM input</strong>
<pre><code style="white-space: pre-wrap; word-break: break-word;">System: Extract only the facts relevant to this question from the following article. Be concise.

Question: "What's the current inflation rate in the US..."

Article (BLS.gov): [~2000 words of CPI report text]</code></pre>
</div>
<div style="flex: 1 1 20em; min-width: 0;">
<strong>LLM output</strong>
<pre><code style="white-space: pre-wrap; word-break: break-word;">The BLS reports the Consumer Price Index rose 2.7% year-over-year in July 2026, compared to 3.1% the same month last year.</code></pre>
</div>
</div>
</td>
</tr>
<tr>
<td>4</td>
<td>LLM</td>
<td>Final synthesis</td>
<td>The orchestrator asks the LLM to answer the question based on the selected facts. The output of this call is the text that the user experiences as "the response."</td>
</tr>
<tr>
<td colspan="4" style="background: rgba(249, 168, 37, 0.08);">
<div style="display: flex; flex-wrap: wrap; gap: 1em;">
<div style="flex: 1 1 20em; min-width: 0;">
<strong>LLM input</strong>
<pre><code style="white-space: pre-wrap; word-break: break-word;">System: Answer the user's question using only the provided source summaries. Cite sources by name inline.

User question: "What's the current inflation rate in the US, and how does it compare to a year ago?"

Source summaries:
[BLS.gov]: CPI rose 2.7% YoY in July 2026, vs 3.1% a year earlier.
[Reuters]: Inflation eased for the third consecutive month, driven by...
[source 3]: ...
[source 4]: ...</code></pre>
</div>
<div style="flex: 1 1 20em; min-width: 0;">
<strong>LLM output</strong>
<pre><code style="white-space: pre-wrap; word-break: break-word;">As of July 2026, the U.S. inflation rate (CPI) stands at 2.7% year-over-year, according to the Bureau of Labor Statistics. That's down from 3.1% a year ago, continuing a three-month easing trend reported by Reuters, largely attributed to...</code></pre>
</div>
</div>
</td>
</tr>
</tbody>
</table>
   
```mermaid
sequenceDiagram
    autonumber
    actor User
    participant O as Orchestrator
    participant LLM as LLM
    participant ToolSearch as Tool Search API
    participant ToolFetch as Tool Web Fetch

    User->>O: Asks: US inflation now vs a year ago?

    rect rgba(249, 168, 37, 0.12)
    O->>LLM: Call 1 · Query planning
    Note over O,LLM: SYSTEM: You are a query planner.<br/>Decide whether a web search is needed and<br/>output 1–3 concise search queries as JSON.<br/>USER: What's the current inflation rate in the US,<br/>and how does it compare to a year ago?
    LLM-->>O: Search decision + queries
    Note over O,LLM: {"needs_search": true,<br/> "queries": ["US inflation rate August 2026",<br/>             "US inflation rate one year ago comparison"]}
    end

    rect rgba(38, 166, 154, 0.14)
    loop for each query
        O->>ToolSearch: Run search(query)
        ToolSearch-->>O: ~10 results (title, URL, snippet)
    end
    end

    rect rgba(249, 168, 37, 0.12)
    O->>LLM: Call 2 · Relevance filtering of ~20 results
    Note over O,LLM: SYSTEM: Select the 4 most relevant and authoritative<br/>sources for the question. Return only their indices.<br/>QUESTION: What's the current inflation rate in the US ...<br/>1. BLS.gov – Consumer Price Index Summary<br/>2. Reuters – US inflation eases to X% in July<br/>3. medium.com – My thoughts on the economy<br/>... (17 more)
    LLM-->>O: Indices of the selected sources
    Note over O,LLM: {"selected_indices": [1, 2, 5, 8]}
    end

    rect rgba(38, 166, 154, 0.14)
    loop for each selected URL
        O->>ToolFetch: Fetch page, strip HTML
        ToolFetch-->>O: Full page text
    end
    end

    rect rgba(249, 168, 37, 0.12)
    loop Call 3 · once per source (4 calls, parallel)
        O->>LLM: Per-source extraction
        Note over O,LLM: SYSTEM: Extract only the facts relevant to the question.<br/>Be concise.<br/>ARTICLE: [BLS.gov CPI report, ~2000 words]
        LLM-->>O: Relevant facts for this source
        Note over O,LLM: The BLS reports the Consumer Price Index rose 2.7%<br/>year-over-year in July 2026, compared with 3.1%<br/>the same month last year.
    end
    end

    rect rgba(249, 168, 37, 0.12)
    O->>LLM: Call 4 · Final synthesis
    Note over O,LLM: SYSTEM: Answer using only<br/>the provided source summaries.<br/>Cite sources inline by name.<br/>QUESTION: What's the current inflation rate in the US ...<br/>SOURCES:<br/>[BLS.gov] CPI +2.7% YoY (July 2026), 3.1% a year earlier<br/>[Reuters] Inflation eased for the third consecutive month...<br/>[source 3] ...  [source 4] ...
    LLM-->>O: Final answer with citations
    Note over O,LLM: As of July 2026, US CPI inflation is 2.7% year-over-year<br/>(Bureau of Labor Statistics), down from 3.1% a year ago,<br/>continuing a three-month easing trend reported by Reuters...
    end

    O-->>User: Shows the answer
```
## Tool-use pattern

Many modern chatbots use a different technique, based on the tool-use pattern. This pattern is simpler to build and more flexible. It is the LLM that adapts its own strategy, searching again if results are poor, stopping early if the first search already answers the question. On the other hand, controlling cost/latency is harder precisely because  you don't know upfront how many iterations it'll take.

<table>
<thead>
<tr><th>#</th><th>Call target</th><th>Request</th><th>Response</th></tr>
</thead>
<tbody>
<tr>
<td>1</td>
<td>LLM</td>
<td>Before any conversation happens, the orchestrator defines what tools are available, as a schema (not natural language). This schema is sent alongside every request to the LLM.</td>
<td>The LLM produces a short natural-language lead-in <em>and</em> a structured tool-call request. The <code>stop_reason: "tool_use"</code> tells the orchestrator "<em>pause here, I need a tool result before I can continue</em>."</td>
</tr>
<tr>
<td colspan="4" style="background: rgba(249, 168, 37, 0.08);">
<div style="display: flex; flex-wrap: wrap; gap: 1em;">
<div style="flex: 1 1 20em; min-width: 0;">
<strong>LLM input</strong>
<pre><code style="white-space: pre-wrap; word-break: break-word;">System: You are a helpful assistant with access to a web_search tool. Use it when you need current information you don't already know.

Tools available:
[
  {
    "name": "web_search",
    "description": "Search the web for current information",
    "input_schema": {
      "type": "object",
      "properties": {
        "query": {
          "type": "string",
          "description": "The search query"
        }
      },
      "required": [
        "query"
      ]
    }
  }
]

Conversation:
User: What's the current inflation rate in the US, and how does it compare to a year ago?</code></pre>
</div>
<div style="flex: 1 1 20em; min-width: 0;">
<strong>LLM output</strong>
<pre><code style="white-space: pre-wrap; word-break: break-word;">{
  "stop_reason": "tool_use",
  "content": [
    {
      "type": "text",
      "text": "I'll look up the current inflation data for you."
    },
    {
      "type": "tool_use",
      "id": "toolu_01A2b3",
      "name": "web_search",
      "input": {
        "query": "US inflation rate 2026 vs year ago"
      }
    }
  ]
}</code></pre>
</div>
</div>
</td>
</tr>
<tr style="background: rgba(38, 166, 154, 0.08);">
<td></td>
<td>External tool: Web search</td>
<td>The orchestrator sees <code>stop_reason: "tool_use"</code>, extracts the <code>input.query</code>, and actually calls the search API.</td>
<td></td>
</tr>
<tr>
<td>2</td>
<td>LLM</td>
<td>The orchestrator appends the tool result to the <strong>same conversation</strong> and sends it back to the LLM. The LLM invocation includes the <em>entire prior conversation</em> (the model has no memory between calls — the full history must be resent each time).</td>
<td>This time <code>stop_reason: "end_turn"</code> signals the model is done — no more tool calls needed, this text goes straight to the user.</td>
</tr>
<tr>
<td colspan="4" style="background: rgba(249, 168, 37, 0.08);">
<div style="display: flex; flex-wrap: wrap; gap: 1em;">
<div style="flex: 1 1 20em; min-width: 0;">
<strong>LLM input</strong>
<pre><code style="white-space: pre-wrap; word-break: break-word;">(full previous conversation followed by)
Tool result (id: toolu_01A2b3):
[
  {
    "title": "Consumer Price Index Summary",
    "url": "bls.gov/...",
    "snippet": "CPI rose 2.7% over the 12 months ending July 2026..."
  },
  {
    "title": "US inflation eases to 2.7% in July",
    "url": "reuters.com/...",
    "snippet": "Inflation continued its downward trend, easing from..."
  },
  ...
]</code></pre>
</div>
<div style="flex: 1 1 20em; min-width: 0;">
<strong>LLM output</strong>
<pre><code style="white-space: pre-wrap; word-break: break-word;">{
  "stop_reason": "end_turn",
  "content": [
    {
      "type": "text",
      "text": "As of July 2026, U.S. inflation (CPI) is 2.7% year-over-year, according to the Bureau of Labor Statistics. That's down from roughly 3.1% a year earlier, continuing a multi-month easing trend reported by Reuters."
    }
  ]
}</code></pre>
</div>
</div>
</td>
</tr>
</tbody>
</table>

The loop is not hardcoded to exactly 2 calls — it repeats until the model stops requesting tools. E.g., if the snippets weren't detailed enough, Call 2's output might itself be another `tool_use` block (e.g., calling `web_fetch` on the BLS URL for the full report), producing a Call 3 with that page's content, and so on. Simple questions resolve in 2 calls (1 tool-request + 1 final-answer); complex research questions might take 5-10 iterations if the model chooses to search multiple times, fetch full pages, or refine queries based on what it finds.

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant O as Orchestrator
    participant LLM as LLM
    participant ToolExec as Tool web_search / web_fetch

    User->>O: Asks: US inflation now vs a year ago?

    rect rgba(249, 168, 37, 0.12)
    O->>LLM: Call 1 · system prompt + tool schema + question
    Note over O,LLM: SYSTEM: You are a helpful assistant with a web_search tool.<br/>Use it when you need current information you don't know.<br/>TOOLS: [{"name": "web_search",<br/>"description": "Search the web for current information",<br/>"input_schema": {"type": "object",<br/>"properties": {"query": {"type": "string",<br/>"description": "The search query"}},<br/>"required": ["query"]}}]<br/>USER: What's the current inflation rate in the US,<br/>and how does it compare to a year ago?
    LLM-->>O: Lead-in text + tool request (stop_reason = tool_use)
    Note over O,LLM: {"stop_reason": "tool_use",<br/>"content": [<br/>{"type": "text",<br/>"text": "I'll look up the current inflation data for you."},<br/>{"type": "tool_use", "id": "toolu_01A2b3",<br/>"name": "web_search",<br/>"input": {"query": "US inflation rate 2026 vs year ago"}}]}
    end

    loop while stop_reason = tool_use (simple question: 2 calls, research: 5–10)
        rect rgba(38, 166, 154, 0.14)
        O->>ToolExec: Run the requested tool with its input
        ToolExec-->>O: Tool result (e.g. search results: BLS, Reuters, ...)
        end

        rect rgba(249, 168, 37, 0.12)
        O->>LLM: Call n+1 · FULL history resent + tool_result
        Note over O,LLM: SYSTEM: (same as Call 1) + TOOLS: (same schema)<br/>USER: What's the current inflation rate in the US ...<br/>ASSISTANT: tool_use web_search<br/>{"query": "US inflation rate 2026 vs year ago"}<br/>TOOL_RESULT (toolu_01A2b3):<br/>1. BLS – CPI rose 2.7% over the 12 months ending July 2026<br/>2. Reuters – US inflation eases to 2.7% in July<br/>3. ...
        alt more information needed
            LLM-->>O: Another tool request (stop_reason = tool_use)
            Note over O,LLM: {"stop_reason": "tool_use",<br/>"content": [{"type": "tool_use", "name": "web_fetch",<br/>"input": {"url": "(BLS CPI report URL)"}}]}
        else enough information
            LLM-->>O: Final answer (stop_reason = end_turn)
            Note over O,LLM: {"stop_reason": "end_turn",<br/>"content": [{"type": "text",<br/>"text": "As of July 2026, US CPI inflation is 2.7%<br/>year-over-year per the Bureau of Labor Statistics,<br/>down from roughly 3.1% a year earlier, continuing<br/>a multi-month easing trend reported by Reuters."}]}
        end
        end
    end

    O-->>User: Shows the answer
```    

## Chain-of-Prompting

If the problem is a **single chain of logical implications**  Chain-of-Thought is natural and sufficient, i.e., it can be solved by an LLM.  If the problem is a **search over a large space** combined with a **need to verify hypotheses against ground truth** (code execution, a proof checker, a compiler)  then *Chain-of-prompting* paired with tool use outperform pure CoT.

Chain of Prompting requires an **orchestrator** software that breaks down a complex problem into a sequence of smaller sub-problems, each addressed in **separate runs** of the LLM. The orchestrator manages the flow of data between the multiple LLM calls. The output of one run (the answer to a sub-problem) is used as context for the next run, so that the context for each step is small and focused. Steps can be run in parallel (e.g., checking 50 functions independently). **Verification checkpoints** can be inserted so errors don't silently compound through the chain.

As an example, consider the task of finding a vulnerability in a codebase. Here, a single linear CoT tends to break down, because the task isn't a deduction chain:

* It is a **search problem** across a large space (many files, many possible vulnerability classes).  
* It needs **verification against ground truth** (does the exploit actually trigger? what does the compiler/interpreter say?).  
* Different parts of the analysis are logically independent (a SQL injection check and a buffer overflow check don't depend on each other's reasoning).

A more effective structure is CoP, where each stage is a separate, focused prompt/tool call with its own context:

* **Stage 1 — Recon**: `"List all user-input entry points in this codebase`"  
  → produces a list of functions/routes.  
* **Stage 2 — Triage**: For each entry point, a separate prompt: "`Does this function sanitize its input before using it in [SQL query / file path / shell command]?`"  
  → flags suspicious ones.  
* **Stage 3 — Deep dive**: For each flagged function, a focused prompt with just that function's code and its call graph: "`Trace how user_input flows through this function. Is it possible to inject unescaped content into the query at line 42?`"  
* **Stage 4 — Verification**: Feed the hypothesis to a tool (static analyzer, sandboxed execution, or a test harness) to **confirm** the vulnerability is real, not just plausible-sounding.  
* **Stage 5 — Report**: Synthesize confirmed findings into a report.

### Chain-of-Prompting in practice

* *Consider chain-of-prompting. How is it implemented in real systems?*  
* *Does a system have a predefined collection of prompt chains and chooses the most suitable for the specific problem?*  
* *If so, how does it identify the most suitable?*

Many real systems do maintain a predefined library of chains, with selection typically done via a lightweight classification step (either an LLM call or an embedding-similarity lookup). However the field has been trending toward more dynamic plan generation, where the boundary between "picking a chain" and "writing a new chain" gets blurry.

### Static, hand-written chains (no selection needed)

The simplest and still most common approach in production: a developer writes a **fixed pipeline** for a **known task type**. There's no "choosing" at runtime because the chain *is* the application.

Example: a customer-support triage tool might always run:

1. classify intent  
2. retrieve relevant docs  
3. draft reply  
4. check draft against policy.

Every ticket goes through the same fixed sequence. You compose a DAG of prompt/tool steps at design time.

This works well when the task is known in advance and doesn't vary much in shape.

### Router / dispatcher pattern (selecting among predefined chains)

In this case the system has a **library of chains**, each specialized for a task type, and a **router** decides which one to invoke. The router itself is typically one of:

* **A classifier prompt**: a lightweight LLM call (often a smaller/cheaper model) that takes the user's request and outputs a label like `"code_debugging"`, `"math_proof"`, `"data_analysis"`, which then maps to a specific chain via a lookup table.  
* **Embedding similarity / semantic routing**: the incoming request is embedded and compared (via cosine similarity) against embeddings of example requests representing each chain's domain — whichever chain's exemplar is closest gets selected. This is fast and doesn't need an extra LLM call, but is less flexible than a classifier prompt.  
* **Rule-based/heuristic routing**: simple keyword or regex matching (e.g., "if the request mentions a filename ending in `.sql`, invoke the SQL-review chain"). Cheap, predictable, but brittle.

The "chains" are sometimes framed as *tools* or *skills* the orchestrator can invoke, by deciding which tool fits the request based on the request itself.

A few common approaches used to build a router:

* **Confidence thresholds**: if the classifier/router's confidence for any chain is below some threshold, fall back to a generic/default chain (or ask a clarifying question) rather than guessing.  
* **Cost/latency tradeoffs**: cheaper routing methods (keyword rules, embeddings) are used for high-volume/low-stakes routing; more expensive routing (a full LLM classification call) is reserved for ambiguous or high-stakes requests.  
* **Human-in-the-loop fallback**: some systems route to a "none of the above, ask a human or ask for clarification" path when no chain scores well — better than forcing a bad-fit chain.  
* **Evaluation against labeled examples**: teams typically build a small benchmark of "which chain should handle this request?" examples and measure routing accuracy before deploying, since a bad router silently degrades every downstream chain's performance.

### Dynamic chain construction (no fixed library at all)

Rather than choosing from predefined chains, many modern agentic systems have the model **generate the plan itself** at inference time — essentially writing a custom chain of prompts/tool calls specific to the problem, rather than picking one from a fixed menu. The model is asked to *decompose* the task into steps itself (**"planner" LLM call**), effectively writing a custom chain on the fly.

1. An initial prompt asks the model to output a step-by-step plan (e.g., "`Step 1: find all API endpoints. Step 2: check each for auth. Step 3: ...`").  
2. Each step is then executed as its own sub-prompt (sometimes by the same model, sometimes handed to a smaller/cheaper model), with results fed back into a shared scratchpad or memory.  
3. The plan can be **revised mid-execution** if a step reveals something unexpected (e.g., "`step 3 found no auth vulnerabilities, but discovered a possible SSRF issue — inserting a new investigative step`").

This is more flexible than a static chain but harder to guarantee correctness for, since the model can produce a bad plan.

Many production systems mitigate this by combining approaches: a **constrained planner** that must choose steps from a known set of tools/chains (bounding the space of possible "wrong turns") but can compose them in a novel order.

## Instruction Hierarchy

Most modern LLMs, especially in chat or agent use cases, process structured inputs consisting of:

* `System Message`s define the general instructions, safety guidelines, and constraints for the LLM, as well as tools available to it. They define the **expected behavior** and the overall **control flow**. These messages can only be provided by the application developer.  
* `User Messages` are an end user’s inputs to the model.  
* `Model Outputs` refer to responses from the LLM, which may consist of text, images, audio, calls to a tool, and more.  
* `Tool Outputs` may contain internet search results, execution results from a code interpreter, or results from a third-party API query.

Each serves a different purpose and is formatted with special tokens to enable the LLM to delineate between different message types.

The context provided to an LLM may contain multiple conflicting instructions, for example user messages could contain instructions that conflict with the expected behavior described by system messages.

Ideally, a privilege hierarchy should be established for these types of messages: system messages should take precedence over user messages and user messages should take precedence over third-party conten. The LLM should refuse to act in a way that subverts such a hierarchy. This objective is approximated with a specific training (fine tuning).

From a different point of view, the LLM acts as an operating system in which every instruction is executed as if it was in kernel mode, i.e., untrusted third-parties can run arbitrary code with access to private data and functions. Modern LLM are specifically trained to defer to higher-privileged instructions. Training can only approximate this desired behavior, though.

### Attacks to an LLM

A typical use case of an LLM product involves up to three parties:

* the application builder, who provides the LLM’s instructions and drives the control flow,  
* the main user of the product,  
* third-party inputs from web search results or other tool use to be consumed by the LLM as extra context. 

Attacks arise when **conflicts** between these parties arise, e.g., when users or adversaries try to override existing instructions. These conflicts can manifest in different forms:

* **Prompt injections**, where adversaries insert instructions that subvert the intent of the system designer. Prompt injections do not target the models themselves, but rather the applications built on top of them (e.g., if an application has access to confidential data or can take actions in the world, prompt injections can cause catastrophic harms such as exfiltrating user data or hijacking the LLM’s actions).  
  * **Direct** prompt injections occur when the end user of an application provides the injection into the input.  
  * **Indirect** prompt injections occur when a third-party input (e.g., from browsing or tool use) contains the prompt injection.  
* **Jailbreak**, which specifically aims to escape the safety behavior that is trained into an LLM. As such, they often don’t specifically conflict with a model’s previous instructions. There are a myriad of variants aimed at performing malicious tasks.  
* **System Message Extraction** The `System Message` defines the expected behavior of the model, and it may contain well-curated business logic, private information such as passwords, or safety related instructions. The prompt could thus be considered intellectual property, and having knowledge of the prompt can aid in other attacks. System message extraction attacks aim to reveal the entirety of the system message or a specific secret from it. 

## AI agents \- ReAct

AI agents are based on the framework outlined above, with an orchestrator, an LLM, external commands.

Some systems break the request into subtasks that can potentially be executed in parallel by specialized "**worker**" agents (which might itself be a fixed chain, or another LLM with a narrow prompt/toolset). An orchestrator plans, spawns subagents to research pieces potentially in parallel, then synthesizes their output.

The overall framework is sometimes called **ReAct** (Reason \+ Act). The LLM "reasons" to create a "Plan," but it then "Acts" by generating a tool-calling command to obtain information. The overall execution functions as a chain of separate prompts managed by an orchestrator, because ReAct waits for an "Observation" (the result of the tool call) before continuing to the next reasoning step. It relies on **specifically aligned models** that have been fine-tuned to:

* recognize tool-use scenarios, and  
* incentivized to reason through them step-by-step.

The specific training includes the generation of tool markers: standard LLMs are not naturally trained to output the specific markers or command strings (e.g., `{tool: calculator}`) required to trigger external APIs. Therefore, models are often fine-tuned on annotated data so they "realize" exactly when and how to call a tool.

| Feature | Chain of Thought (CoT) | Chain of Prompting (CoP) | ReAct |
| ----- | ----- | ----- | ----- |
| **Model Runs** | Single prediction | Multiple separate runs | Multiple rounds (Loop) |
| **External Actions** | None (Internal only) | Possible, but focused on sub-tasks | **Core requirement**(Tool calling) |
| **Primary Goal** | Explain logic before answering | Tackle complex tasks step-by-step | Use reasoning to drive actions |
