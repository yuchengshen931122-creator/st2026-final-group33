# Demo

One mutant goes through the whole pipeline, then one finding is reproduced live.
It needs the repository with its submodule and `pip install -r requirements.txt`;
no network and no model call (the model's saved answer is replayed).

```bash
python demo/demo.py                       # pauses after each step
python demo/demo.py --no-pause            # about 10 seconds; on stage, run it without --no-pause
python demo/demo.py --mutant email:63.0   # any mutant id from results/mutation/baseline/
```

1. **The mutant.** mutmut changed the default of `rfc_1034` in `hostname` from `False` to `True`.
2. **It survives.** All 1,574 upstream tests pass on the mutated library.
3. **The LLM.** The prompt (module source, mutant diff, existing tests) and the test the
   model answered with, exactly as saved in `llm/runs/opus-5-5/`.
4. **The filters.** The test passes on the original code and fails on the mutant: killed.
5. **A finding.** `url(..., private=False)` refuses the IPv4 loopback address but accepts
   every IPv6 literal (finding F-09), which the specification track found with a decision
   table and no mutant could have shown.

For the presentation the demo is a video on the Demo slide: `demo.mp4`, a recording of a
real run of `python demo/demo.py --delay 8` (5 December 2026, about 53 seconds, not edited),
with subtitles in Traditional Chinese that explain each step (also in `demo.zh-TW.srt`).
`record_video.py` made it: it runs the demo once, stores every piece of output with the time
it arrived (`recording.json`), and draws that as a terminal into an H.264 video with ffmpeg.

```bash
python demo/record_video.py --delay 8      # run, record and render again
python demo/record_video.py --render-only  # render recording.json again
```

`sample_output.txt` is the output of a run, in case neither the video nor a live run can be
shown.

Other things worth showing:

```bash
python -m pipeline.probe domain:20.0 "domain('example.xxcomxx', consider_tld=True)"
python -m pipeline.findings               # re-runs the reproduction of all 21 findings
python -m pytest tests/spec/test_spec_hostname.py -q -rx    # the strict-xfail findings
```
