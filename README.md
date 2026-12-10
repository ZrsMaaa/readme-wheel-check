# readme-wheel-check

Does the wheel you ship contain the Python modules your README tells users to run?

A reader following KB Arena's README could install the PyPI release and try `python -m kb_arena.benchmark.dated_replay`. The command existed in the source checkout. The published 0.11.0 wheel predated that feature. This tool locates commands like that in Markdown and reports the path it found in a wheel, or the line that needs a closer look. [Original documentation PR](https://github.com/xmpuspus/kb-arena/pull/98)

## Try two real releases

From a checkout with Python 3.11+, run the replay. It downloads four small files from GitHub and PyPI, verifies their hashes and checks both outcomes. Use `--cache PATH` to keep the inputs for offline use.

```shell
python examples/replay.py
```

| README and wheel | Line | Observed result |
| --- | ---: | --- |
| PyPA build, matching release 1.2.2.post1 | 26 | Found `build/__main__.py` |
| KB Arena, later README with release 0.11.0 | 140 | Missing `kb_arena.benchmark.dated_replay` |

The second result identifies a documentation/version mismatch. Maintainers can either specify a source checkout or update the installation instructions when they cut a release. [可复跑的中文案例与固定来源](examples/README.md)

## Check your own package

Run from this checkout, or install the checker with `python -m pip install .` and use the `readme-wheel-check` console command. Supply an existing wheel, the README you want to compare, and the top-level **import** name owned by that wheel.

```shell
python -m readme_wheel_check --readme README.md --wheel dist/readme_wheel_check-0.1.0-py3-none-any.whl --package readme_wheel_check
```

Build that example wheel first with `python -m pip wheel --no-deps . -w dist`. Repeat `--package` when a distribution owns several import names. The JSON report includes every matched occurrence, its 1-based line number, the module name and the wheel member used as evidence.

| Exit | Meaning |
| ---: | --- |
| 0 | Every matched entry has a Python entry file in the wheel. |
| 1 | At least one documented entry is missing. |
| 2 | Invalid input, unreadable files or arguments. |
| 3 | No commands matched, or at least one is indeterminate and none are missing. |

The scanner recognizes literal commands at the beginning of an inline code span or a line in a shell or unlabelled code fence. It checks ordinary Python modules, package `__main__.py` files and wheel installation paths under `.data/purelib` and `.data/platlib`. Native modules and cases that depend on runtime path changes can return `unknown`. Commands embedded in prose, notebooks, multi-line shell expressions and console-script aliases are outside this check.

The checker reads the wheel's list of filenames. A `present` result is evidence of a packaged entry file. Install-and-run tests are still needed to check dependencies and runtime behavior. Run `python -m unittest discover -s tests -v` for the offline CLI tests.
