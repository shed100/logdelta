# logdelta

Compare event counts across two runs of an Android or embedded device.
Logdelta reads local UTF-8 text files using Python 3.8+ and the standard library.
No installation or network connection is required.

## Quick start

```sh
python logdelta.py examples/before.log examples/after.log
```

```text
  BEFORE    AFTER    DELTA  EVENT
       0        1       +1  ERROR Device timeout
       1        2       +1  W Audio: buffer low
       1        0       -1  usb: retry
```

The audio startup event appears once in each run, so it is omitted.
Positive deltas appear first. Compare similar capture durations and workloads.
A longer capture alone can increase the counts.

## Filter and automate

```sh
python logdelta.py examples/before.log examples/after.log --match 'ERROR|^W ' --json --fail-on-increase
```

- `--match` filters events with a case-insensitive Python regular expression.
- `--json` emits an array of changed events, including their original and new counts.
- `--fail-on-increase` returns exit code 1 if any matching count increases.
  Normal completion returns 0. Invalid arguments and file errors return 2.
- `--raw` preserves prefixes and spacing, excluding line endings.

## Matching rules

Each nonblank line counts as one event. By default, the tool strips common Android
logcat threadtime prefixes (date, time, PID and TID), ISO-style timestamps, or
bracketed kernel timestamps in seconds. It trims outer whitespace and compares
the rest exactly. Different device addresses, IDs and error codes remain distinct.
Unrecognized prefixes remain in the output. Invalid UTF-8 bytes become replacement
characters. Memory usage grows with the number of distinct events.

The example logs are synthetic. Reports can contain identifiers from your logs.
Review them before sharing.

## 中文速查

用前后两份日志比较同一事件出现的次数。默认忽略常见时间戳和 logcat 的进程、线程编号。
只显示次数发生变化的行。可用 `--match 'timeout|disconnect'` 筛选超时和断连事件。
请尽量选择时长和负载相近的日志，避免把采集时间差异误判为故障增加。
