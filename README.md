## Inspiration

We came across a recent research paper, CodeOCR, which found something 
surprising: when source code is rendered as an image instead of raw text, 
state-of-the-art multimodal LLMs like Gemini-3-Pro and GPT-5-mini can 
understand it just as well — sometimes even better — while using up to 
87.5% fewer tokens. GPT-5-mini even showed a 42% F1 improvement on clone 
detection with image input over text. This felt like an underused idea 
with huge practical value: developers using Codex constantly hit context 
window limits and API cost ceilings when working with large codebases. 
We asked ourselves — what if we could turn this research finding into a 
tool that developers can actually use today?

## What it does

CodexLens is a context-compression layer for Codex. When a developer 
works on a large repository, CodexLens automatically identifies which 
files are "background reference" versus "active focus," then renders 
the background files into syntax-highlighted, compressed code images 
(adjustable from 1x to 8x compression) while keeping the active file as 
plain text. This lets Codex agents process far more repository context 
within the same token budget, cutting costs by 60-70% in our tests 
without sacrificing task accuracy.

## How we built it

We built CodexLens as an MCP (Model Context Protocol) tool that plugs 
directly into Codex CLI and Codex agent workflows. The rendering pipeline 
uses Pygments for syntax tokenization and Pillow for image generation, 
following the rendering methodology validated in the CodeOCR paper 
(2240x2240 base resolution, VS Code Default Light theme, bilinear 
downsampling for compression). A lightweight heuristic scores each file 
by "edit relevance" to decide which files get compressed versus kept as 
text. We also built a token-budget dashboard that visualizes 
text-vs-image token counts in real time.

## Challenges we ran into

The biggest challenge was replicating the paper's finding that 
compression resilience varies significantly by task and model — some 
models degrade sharply above 4x compression, while Gemini-3-Pro actually 
improves at 8x. We had to build a "safety valve" that monitors for 
early signs of block-level errors (as described in the paper's error 
hierarchy: token-level errors first, then line-level, then block-level) 
and automatically falls back to a lower compression ratio or plain text 
when accuracy risk increases. Tuning this fallback threshold without a 
lot of manual testing was tricky given our one-week timeline.

## Accomplishments that we're proud of

We're proud that we turned an academic empirical study into a working, 
installable Codex tool within a week, and that our internal benchmark 
numbers roughly track the paper's findings — we saw about a 65% token 
reduction with less than 3% accuracy drop on a mid-size open-source repo. 
We're also proud of the token-budget visualization, which makes an 
abstract cost-saving idea immediately tangible to developers.

## What we learned

We learned that image-based code representation isn't just a 
compression trick — it changes how models "see" code structurally 
(indentation, block boundaries, long-range dependencies) rather than 
processing it token-by-token. We also learned that not all models are 
equally ready for this paradigm, which shaped how we designed our 
fallback logic to be model-aware rather than one-size-fits-all.

## What's next for CodexLens

Next, we want to extend support beyond Python and Java to more 
languages, build a VS Code extension on top of the CLI core for 
non-terminal users, and explore adaptive rendering (auto-switching 
between plain, bold, and syntax-highlighted rendering based on live 
compression level) as suggested by the original research.

Just DO It
