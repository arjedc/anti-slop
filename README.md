# anti-slop

A Claude Code skill that keeps AI tells out of your code, UI and writing. It also ships a checker script you can run on any file or git diff.

It catches things like:

- "delve", "seamless", "robust", "Great question!"
- em dashes everywhere
- comments that restate the code (`// loop through each item`)
- step narration and banner comments
- purple gradient heroes, "Acme Corp", "Unlock the power of AI"
- emoji bullets and "successfully!" in UI strings
- `UserServiceFactoryImpl`-style abstraction nobody asked for

## Install

```sh
git clone https://github.com/unknowndevice077/anti-slop ~/.claude/skills/anti-slop
```

That's it. Claude Code picks it up next session. No API key, no config.

## Run the checker

```sh
python slop_check.py README.md src/Hero.tsx
git diff | python slop_check.py -
```

Each hit prints as `file:line  severity  rule  'match'`. It exits 1 when it finds warnings, so it works as a pre-commit hook:

```sh
# .git/hooks/pre-commit
git diff --cached | python ~/.claude/skills/anti-slop/slop_check.py -
```

Useful flags:

- `--min warn` hides the softer notes
- `--json` for tooling
- put `slop-ignore` on a line to skip it

Test, seed and fixture files get a pass on placeholder names like Acme.

## Tests

```sh
python -m unittest test_slop_check
```

27 tests. The rules were tuned against about 600 real files to cut false alarms.

## License

MIT
