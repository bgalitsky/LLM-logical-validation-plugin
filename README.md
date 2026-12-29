# LLM logical validation plugin

Check a browser answer against evidence with ValidLLP4LLM, OpenAI and SWI-Prolog. Inspect the proof behind each suggested correction.

[Project page](https://bgalitsky.github.io/LLM-logical-validation-plugin/) · [Download the local edition](docs/ValidLLP4LLM_Plugin.zip?raw=true) · [Standalone HSE example](hse.pl)

[![Watch the LLM logical validation plugin video on YouTube](https://i.ytimg.com/vi/zSQJWtibhpk/hqdefault.jpg)](https://youtu.be/zSQJWtibhpk)

[Watch the video on YouTube](https://youtu.be/zSQJWtibhpk)

## Hosted edition 2.1.0

[Download the hosted extension](docs/ValidLLP4LLM_Hosted_2.1.0.zip?raw=true) · [Server setup](hosted/DEPLOY.md) · [Restart script](restart)

The hosted extension sends submitted checks to Knowledge Trail. Users need a personal validator token from the administrator. The server handles evidence retrieval, model calls, labeled Prolog execution and review. Keep the OpenAI key on the server.

1. Extract the hosted ZIP and load the folder containing manifest.json in Chrome or Edge using Developer mode.
2. Select a question or answer and click the extension. With no selection, it tries the latest visible turn. Check both fields and remove unrelated links.
3. If detection misses the turn, right-click selected text and choose **Remember selected question**. Within ten minutes choose **Check selected answer** on the same page.
4. Enter the personal access token. Use **Server demo** for the bundled HSE case or **Validate** to submit the reviewed fields.

Capture includes layout heuristics for ChatGPT, Qwen, DeepSeek, Google Search, Gemini, GigaChat, Claude, Copilot, Perplexity, Grok and Alice. Layouts change. Review the extraction even when it looks complete.

### Restart an installed server

Run `./restart` in the repository or extracted server folder. If your download lost executable permissions, use `bash restart`. The script restarts only validllp.service and waits for its local JSON health response. It works with the existing 2.0.0 installation. It does not copy edits from the working directory. To deploy updated code, follow the [deployment guide](hosted/DEPLOY.md).

### Local edition 1.1.0

The original desktop package below runs on the user's computer with a local pairing code. Use the hosted ZIP above for multi-site capture and server accounts.

Select an answer in Chrome or Edge and review detected citation links. Add source excerpts if needed. OpenAI converts the claims and evidence into structured rules. The local interpreter evaluates each claim and its opposite. OpenAI receives both proof traces and proposes an answer for you to review.

| HSE demonstration | Result |
| --- | --- |
| Universal DSc talk requirement | Refuted by a zero-talk witness |
| Candidate routes 2 and 3 | Supported separately |
| DSc without the witness | Unknown |

These results use the bundled assumptions. They do not establish university policy.

## Citation retrieval

The default API model is `gpt-6.2-sol`. To upgrade, extract the new ZIP, stop the previous server, start the new server, and reload the extension from the new extension directory. Clear any old OPENAI_MODEL override to use the default. Check the model printed in the console.

**Try the HSE case.** Use the original question mentioning Dr Sci in Computing at HSE in 2027. Select the paragraph alleging compulsory CORE A/A* talks. Leave manual evidence blank, enable retrieval and click Validate. Inspect the source links, Retrieved evidence and proof. Offline demo remains a separate fixture.

- The extension suggests up to eight HTTPS links from the page. These can include unrelated links and can miss collapsed citations. It strips query strings and fragments, which may also remove document identifiers. Edit the list before sending.
- For matching HSE 2027 computer science talk questions, the server checks the [council notice](https://www.hse.ru/science/disscoun/council_computerscience/applicant), confirms its PDF link, downloads that document and compares its SHA-256 with the reviewed June 24, 2026 version. A match activates an English paraphrase and a constructed zero-talk witness. The proof concerns this publication rule alone. It depends on the model identifying the corresponding DSc talk claim. Other subjects or claims can remain unknown. A changed or inaccessible source disables this rule and triggers search.
- For other requests, a separate OpenAI web search is asked to open relevant links and find primary materials. Its cited summary is provisional. The app verifies quote matching against the summary, not against raw pages. It cannot guarantee every link was opened. Search adds cost and may involve external services. With retrieval off, only supplied text is used.
- The local service contacts only fixed HSE URLs and OpenAI. Never enter confidential URLs or personal records. Keep the API key in the server process. The extension displays sources and the JSON export includes the research record.

## Windows quick start

1. Extract the whole ZIP. Install Python 3.10+ and SWI-Prolog 9.x (including library(http/json)). No pip dependencies. If SWI is outside PATH and C:\Program Files\swipl\bin, set the environment variable SWIPL to the full path of swipl.exe.
2. Double-click Start.cmd. Enter your OpenAI API key at the hidden prompt, or press Enter for offline use. Keep the console open. The short-lived pairing code printed here is separate from the API key.
3. In chrome://extensions or edge://extensions enable Developer mode, select Load unpacked and choose the extension subfolder containing manifest.json. Pin ValidLLP4LLM.
4. On an ordinary webpage select the answer paragraph, then click the extension. Paste the pairing code in the opened tab. A server restart changes this code. Restricted pages may require manual paste.
5. Click Offline demo first. Its fixed example runs real SWI with a prepared plan and prepared review. Expect claim 1 refuted and two supported controls. Click Copy demo inputs to editor then Validate for a live, billable run with both OpenAI calls. Outputs may differ. To switch from offline-only to live, restart with a key and enter the new pairing code.
6. For your own validation check the question (Google q parameter when available), trim the answer, and review the suggested URLs. Leave Retrieve public evidence checked, or uncheck it and supply your own excerpts. Click Validate. Expand the labels and compare the clauses to their sources before using the suggested replacement. The extension does not post to Google or change an existing chat.

On Linux or macOS run python3 server.py. OPENAI_API_KEY skips the prompt. OPENAI_MODEL overrides gpt-6.2-sol and must support strict JSON schemas on the Responses API. In Windows Command Prompt use set "OPENAI_MODEL=your-model" before running Start.cmd from that same shell. Stop with Ctrl+C.

## What the proof means

The formalization Responses call creates a restricted labeled logic program as JSON. Python checks the atom grammar, exact evidence substrings, dates, fragments and size limits, then emits a standalone .pl with a fixed interpreter. Model text never runs as arbitrary Prolog. Facts and positive Horn rules use prop(Scope,Day,Sign,Key). Every premise shares its rule's scope and date. Day 0 means timeless and matches only day 0. Dates are query snapshots, not interval inference. Rules and facts receive source IDs in clause order. The interpreter is adapted from your llp_labeled_lp.pl with the module wrapper and original demo removed. It uses prove/3 in the hybrid profile, combine_labels/4 and blocked/4. The generated subset uses explicit opposite signs, no default negation, and no priority-based resolution. Unit weights are neutral bookkeeping, not factual confidence.

The solver finds the first proof for each sign. Support alone yields supported, opposition alone refuted, both conflict, neither unknown. The review call receives input, clauses, labels and verdicts and proposes a review. A refutation triggers correction, otherwise any conflict or unknown requires review. A supported result covers only the extracted claims. Neither exact-quote checks nor formal proofs guarantee a faithful translation or complete sources. If review fails you can still save the proof. Save audit JSON includes the input text, source mapping, review and code. Save Prolog exports executable code without raw quotes.

The offline HSE example tests one paragraph only. It assumes the supplied eligible zero-talk witness and route rules. It does not establish actual HSE policy, derive eligibility from a full dossier, or verify the remaining Google paragraphs. The two Candidate controls are auxiliary queries. Removing the witness leaves DSc unknown even with both Candidate rules present.

## Local checks

- Run swipl -q -s hse.pl for the standalone JSON proof. To explore interactively, consult [hse]. then call run_validation. in SWI.
- Run python validator.py to regenerate hse.pl from example.json.
- Run python -m unittest test_validation test_sources -v to test the solver, compilation and simulated OpenAI HTTP round trip.

## Local edition data handling

The service listens only on 127.0.0.1 port 8765. Keep the pairing code private. The browser uses session storage for pairing and temporary page transfer. Capture occurs on click only. Without a selection the first 12,000 characters of the main page or body are offered for editing. Review text for private information. Live mode sends question, answer and evidence to OpenAI, then includes them again with the audit for review (store=false). Standard API provider data policies still apply. The local service uses temporary files and an eight-second solver timeout. Downloaded reports persist until you remove them.
