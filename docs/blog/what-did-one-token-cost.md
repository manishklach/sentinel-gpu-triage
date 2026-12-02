# What did one generated token cost?

The H200 drew 135 W while generating one sequence and 146 W while generating eight together. That extra 11 W bought a jump from 95 to 694 output tokens per second. The GPU spent **1.424 joules per token at batch 1 and 0.211 at batch 8**. A power chart alone would show a modest increase and miss the largest change in the experiment.

![Three paired bar charts show throughput, mean GPU watts and gross joules per output token for both GPUs at batch 1 and batch 8.](token-energy-comparison.png)

## Two ways to read the same run

At batch 8 the B300 SXM6 AC finished 779 output tokens per second, about 12% more than the H200. It drew 259 W across the request window, versus 146 W on H200. Dividing watts by aggregate tokens per second gives 0.332 J/token on B300 and 0.211 on H200. A throughput target and an energy budget would favor different placements in this particular trial.

At batch 1 the devices delivered nearly identical throughput, 94 and 95 tokens/s. Their loaded-model idle readings already differed by 116 W. At batch 1 the four full-request measurements ranged from 2.4875 to 2.8440 J/token on B300 SXM6 AC and 1.4079 to 1.4332 on H200. The decode-only ranges were 2.4891–2.8496 and 1.4106–1.4360, respectively. Loaded-idle power was about 95% of mean request power on B300 (231.43/244.40 W) and 85% on H200 (115.11/135.36 W). Those ratios compare separately measured windows. Attributing a fraction of request energy to idle would require assuming the idle draw persisted during execution. They cannot establish how much of the gap came from silicon, clocks, placement, or software.

## Where a token enters the denominator

```mermaid
flowchart LR
    A["Start counter and timer"] --> B["128 prompt tokens per sequence"]
    B --> C["Select first output token and read counter"]
    C --> D["Generate 511 more tokens using cached keys and values"]
    D --> E["Synchronize and read final counter"]
```

We held the checkpoint, FP16 precision, prompt, greedy decoding rule and fixed output length constant. Each device completed four repeats at each batch size, alternating which batch size ran first. The full-request denominator includes all 512 outputs per sequence. The decode denominator counts 511. The benchmark generates the full length even if an end-of-sequence token appears. Aggregate tokens/s therefore describes work completed across the batch, while an individual sequence still waits for its successive decoding steps.

H200 used PyTorch 2.4.1 and CUDA 12.4. B300 used PyTorch 2.9.1 and CUDA 13.0. Both used Transformers 4.46.3. Each device had one placement. The earlier A100 pilot used half the output length and two repeats, so its numbers are available separately. [H200 and B300 evidence](../../results/h200-b300-token-energy-2026-12-02/README.md) · [A100 pilot](../../results/a100-token-energy-2026-12-02/README.md) · [How to replay a measurement](replaying-a-token.md)
