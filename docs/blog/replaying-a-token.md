# From a millijoule counter to a reproducible token measurement

One H200 batch-1 run can leave the energy counter unchanged while the GPU processes the prompt. Reading that short interval as zero-watt inference would be a mistake. The timer and the device energy counter can resolve different intervals. SENTINEL keeps both boundaries so the reader can inspect precisely where the counter advanced.

## Follow the numerator

The replay starts with cumulative NVIDIA device readings in millijoules. Subtract the opening value from the closing value and divide by 1,000. For the four H200 batch-1 requests, those differences add to 2,916.792 J over 21.5487 seconds and 2,048 generated tokens. The same numerator yields 135.36 W when divided by seconds and 1.4242 J/token when divided by tokens. Neither calculation subtracts idle power. Both cover the GPU during inference and exclude host and facility energy.

```mermaid
flowchart TD
    A["Raw packet: timestamps, millijoules, token IDs and run order"] --> B["Check SHA-256 against acquisition digest"]
    B --> C["Validate token counts, timestamps and counter monotonicity"]
    C --> D["Accumulate energy, elapsed time and tokens per window"]
    D --> E["Pooled watts and joules per token"]
    C --> F["Retain each repeat for inspection"]
```

![Per-repeat joules per output token on H200 and B300. Separate panels use different vertical scales for batch 1 and batch 8.](token-energy-repeats.png)

B300 batch 1 ranged from 2.4875 to 2.8440 J/token across four repeats. Batch 8 ranged from 0.3276 to 0.3341. Those ranges describe repeat variation on one placement. Repeating on independent placements would address a different source of uncertainty.

## Replay a published result

From the repository root, this command checks the B300 acquisition digest and reconstructs each window using only the Python standard library.

```sh
python results/summarize_token_energy.py results/h200-b300-token-energy-2026-12-02/b300/evidence.json --sha256 1d36025f01e91ae18cc4ae275e0f1abb091a94f7e5ee2035c410565c720e8e7b
```

The verifier rejects an incomplete run sequence, a decreasing energy counter, and non-increasing timestamps. Each reported repeat contributes its actual elapsed seconds and token count to the pooled ratios. To rebuild both figures, install Matplotlib and run `python docs/blog/plot_token_energy.py`. The plotter checks each saved summary against the replay before drawing the figures. [Raw measurements and summaries](../../results/h200-b300-token-energy-2026-12-02/README.md) · [Trial comparison](what-did-one-token-cost.md)

## Two H200 pilot allocations

The matched pilot compares inference throughput, gross GPU energy and token-ready latency across three repeat windows, with phase recovery for each allocation. [Two H200s, one prompt, and a 40-token/s gap](two-h200s.md)
